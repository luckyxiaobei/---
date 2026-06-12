"""买入信号检测引擎
多因子评分，判断盘中个股的买入信号强度
适用于半路打板、快速拉升、梯队接力等场景
"""

from dataclasses import dataclass
from typing import List, Dict, Optional, Any
from enum import Enum
import logging
import math
from datetime import datetime

logger = logging.getLogger(__name__)


class BuySignalLevel(str, Enum):
    STRONG_BUY = "强烈推荐"
    BUY = "推荐买入"
    WATCH = "关注"
    OBSERVE = "观望"


@dataclass
class TickSnapshot:
    """一次Tick快照"""
    code: str
    name: str
    price: float
    pre_close: float
    high: float
    low: float
    open: float
    volume: int
    amount: float
    bid1: float
    bid1_vol: int
    ask1: float
    ask1_vol: int
    timestamp: datetime
    limit_up_price: float = 0.0
    board_count: int = 1
    concept: str = ""

    @property
    def change_pct(self) -> float:
        if self.pre_close == 0:
            return 0.0
        return (self.price - self.pre_close) / self.pre_close * 100

    @property
    def distance_to_limit_pct(self) -> float:
        if self.limit_up_price <= 0 or self.limit_up_price <= self.price:
            return 0.0
        return (self.limit_up_price - self.price) / self.price * 100

    @property
    def intraday_position_pct(self) -> float:
        span = self.high - self.low
        if span <= 0:
            return 100.0 if self.price >= self.high else 50.0
        return (self.price - self.low) / span * 100


@dataclass
class BuySignalResult:
    """买入信号检测结果"""
    code: str
    name: str
    total_score: float
    level: BuySignalLevel
    breakdown: Dict[str, float]
    detected_by: List[str]
    is_strong_recommend: bool
    current_price: float
    change_pct: float
    distance_to_limit: float
    board_count: int
    concept: str
    timestamp: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "name": self.name,
            "total_score": round(self.total_score, 1),
            "level": self.level.value,
            "breakdown": {k: round(v, 1) for k, v in self.breakdown.items()},
            "detected_by": self.detected_by,
            "is_strong_recommend": self.is_strong_recommend,
            "current_price": self.current_price,
            "change_pct": round(self.change_pct, 2),
            "distance_to_limit": round(self.distance_to_limit, 2),
            "board_count": self.board_count,
            "concept": self.concept,
            "timestamp": self.timestamp,
        }


class BuySignalEngine:
    """买入信号计算引擎"""

    WEIGHTS = {
        "position": 25,
        "pullup_speed": 25,
        "limit_distance": 20,
        "large_order": 20,
        "volume_ratio": 10,
    }

    COOLDOWN_SECONDS = 300

    def __init__(self):
        self._cooldown: Dict[str, Dict] = {}

    def calculate(
        self,
        tick: TickSnapshot,
        prev_1m: Optional[TickSnapshot] = None,
        prev_3m: Optional[TickSnapshot] = None,
        large_buy_vol: int = 0,
        large_sell_vol: int = 0,
        total_buy_vol: int = 0,
        volume_ratio: float = 1.0,
        intraday_shape: str = "normal",
        detected_by: Optional[List[str]] = None,
    ) -> Optional[BuySignalResult]:
        """计算买入信号"""
        if detected_by is None:
            detected_by = []

        # 1. 位置分 (0-25)
        pos = tick.intraday_position_pct
        if pos <= 30:
            position_score = 8
        elif pos <= 50:
            position_score = 15
        elif pos <= 70:
            position_score = 22
        elif pos <= 88:
            position_score = 25
        else:
            position_score = 10

        # 2. 拉升速度分 (0-25)
        pullup_score = self._calc_pullup_speed(tick, prev_1m, prev_3m, intraday_shape)

        # 3. 距涨停分 (0-20)
        limit_dist = tick.distance_to_limit_pct
        if 3.5 <= limit_dist <= 6.5:
            limit_score = 20
        elif 1.5 <= limit_dist < 3.5:
            limit_score = 15
        elif 6.5 < limit_dist <= 10:
            limit_score = 12
        elif 0.5 <= limit_dist < 1.5:
            limit_score = 8
        elif limit_dist < 0.5:
            limit_score = 0
        else:
            limit_score = 5

        # 4. 大单强度分 (0-20)
        large_score = self._calc_large_order(large_buy_vol, large_sell_vol, total_buy_vol)

        # 5. 量比分 (0-10)
        if volume_ratio >= 5:
            vol_score = 10
        elif volume_ratio >= 3.5:
            vol_score = 8
        elif volume_ratio >= 2.0:
            vol_score = 6
        elif volume_ratio >= 1.5:
            vol_score = 3
        else:
            vol_score = 0

        # 总分
        total = max(0, min(100, position_score + pullup_score + limit_score + large_score + vol_score))

        # 等级
        if total >= 85:
            level = BuySignalLevel.STRONG_BUY
            is_strong = True
        elif total >= 70:
            level = BuySignalLevel.BUY
            is_strong = False
        elif total >= 55:
            level = BuySignalLevel.WATCH
            is_strong = False
        else:
            level = BuySignalLevel.OBSERVE
            is_strong = False

        # 免打扰
        code = tick.code
        now = datetime.now()
        if code in self._cooldown:
            last = self._cooldown[code]
            elapsed = (now - last["timestamp"]).total_seconds()
            if elapsed < self.COOLDOWN_SECONDS:
                if self._level_rank(level) <= self._level_rank(last["level"]):
                    logger.debug(f"[冷却] {code} 上次{last['level'].value}推送后仅{elapsed:.0f}s，跳过")
                    return None

        self._cooldown[code] = {"level": level, "timestamp": now}

        return BuySignalResult(
            code=code,
            name=tick.name,
            total_score=total,
            level=level,
            breakdown={
                "位置分": position_score,
                "拉升速度分": pullup_score,
                "距涨停分": limit_score,
                "大单强度分": large_score,
                "量比分": vol_score,
            },
            detected_by=detected_by,
            is_strong_recommend=is_strong,
            current_price=tick.price,
            change_pct=tick.change_pct,
            distance_to_limit=limit_dist,
            board_count=tick.board_count,
            concept=tick.concept,
            timestamp=now.strftime("%H:%M:%S"),
        )

    def _calc_pullup_speed(
        self, tick: TickSnapshot,
        prev_1m: Optional[TickSnapshot],
        prev_3m: Optional[TickSnapshot],
        shape: str,
    ) -> int:
        if shape == "rapid_rise":
            return 25
        elif shape == "slow_rise":
            return 18
        if prev_1m is None:
            return 15
        change_1m = (tick.price - prev_1m.price) / max(prev_1m.price, 0.01) * 100
        if prev_3m is not None:
            change_3m = (tick.price - prev_3m.price) / max(prev_3m.price, 0.01) * 100
            if change_1m > change_3m * 1.2 and change_1m > 2:
                return 25
            elif change_1m > 2:
                return 20
            elif change_1m > 1:
                return 12
            else:
                return 5
        else:
            if change_1m > 3:
                return 22
            elif change_1m > 2:
                return 18
            elif change_1m > 1:
                return 12
            else:
                return 5

    def _calc_large_order(self, large_buy_vol: int, large_sell_vol: int, total_buy_vol: int) -> int:
        if total_buy_vol <= 0:
            return 5
        net_big = large_buy_vol - large_sell_vol
        if net_big <= 0:
            return 0
        ratio = net_big / max(total_buy_vol, 1)
        if ratio >= 0.5:
            return 20
        elif ratio >= 0.3:
            return 15
        elif ratio >= 0.1:
            return 10
        else:
            return 5

    def _level_rank(self, level: BuySignalLevel) -> int:
        mapping = {
            BuySignalLevel.STRONG_BUY: 5,
            BuySignalLevel.BUY: 4,
            BuySignalLevel.WATCH: 3,
            BuySignalLevel.OBSERVE: 2,
        }
        return mapping.get(level, 0)

    def clear_cooldown(self, code: str = None):
        if code:
            self._cooldown.pop(code, None)
        else:
            self._cooldown.clear()
