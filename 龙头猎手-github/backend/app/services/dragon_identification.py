"""龙头识别系统 - 多维评分"""
from datetime import date, timedelta
from typing import List, Dict, Optional
from sqlalchemy import desc, and_
from app.database import SessionLocal
from app.models.concept import LimitUpPool, ConceptHeat
from app.models.kline import DailyKline
from app.models.strategy import StrategyResult
from app.models.stock import StockBasic
from app.services.concept_heat import ConceptHeatEngine
import logging

logger = logging.getLogger(__name__)


class DragonIdentificationSystem:
    """龙头识别系统
    维度 (总分100):
    - 连板高度 height 30%: 板数越高越强
    - 龙头地位 leader 15%: 最高板+涨停时间
    - 题材热度 theme 20%: 所属概念热度
    - 封板质量 seal 12%: 封单强度+炸板次数
    - 成交额 amount 13%: 成交额适中为佳
    - 换手质量 turnover 10%: 换手率适中为佳
    额外加分: 量比、市值、龙虎榜
    """

    def __init__(self):
        self.weights = {
            "height": 0.30,
            "leader": 0.15,
            "theme": 0.20,
            "seal_quality": 0.12,
            "amount": 0.13,
            "turnover": 0.10,
        }

    def get_all_limit_up_stocks(self, trade_date: date) -> List[Dict]:
        """获取当日所有涨停股票"""

        db = SessionLocal()
        try:
            limit_stocks = db.query(LimitUpPool).filter(
                LimitUpPool.date == trade_date,
                LimitUpPool.is_limit_up == 1,
            ).order_by(desc(LimitUpPool.board_count)).all()

            # 获取当日最高板
            max_board = max((l.board_count or 1) for l in limit_stocks) if limit_stocks else 0

            return [
                {
                    "code": l.code,
                    "name": l.name or "",
                    "board_count": l.board_count or 1,
                    "first_limit_time": l.first_limit_time or "",
                    "seal_amount": l.seal_amount or 0,
                    "open_board_count": l.open_board_count or 0,
                    "is_highest": (l.board_count or 1) == max_board and max_board > 0,
                }
                for l in limit_stocks
            ]
        finally:
            db.close()

    def calculate_height_score(self, board_count: int, is_highest: bool, max_board: int) -> float:
        """连板高度评分 (0-100)
        1板=15, 2板=35, 3板=55, 4板=70, 5板=80, 6板=90, 7板+=95
        最高板额外加5分
        """
        base = {1: 15, 2: 35, 3: 55, 4: 70, 5: 80, 6: 90, 7: 95, 8: 97, 9: 99, 10: 100}
        score = base.get(board_count, min(100, board_count * 10))
        if is_highest and board_count >= 3:
            score += 5
        return min(100, score)

    def calculate_leader_score(self, board_count: int, is_highest: bool, first_limit_time: str) -> float:
        """市场地位评分 (0-100)
        - 最高板得基础分60
        - 每板+8分
        - 涨停时间越早加分越多
        """
        base = 40 if is_highest else 20
        board_bonus = min(30, (board_count - 1) * 8)

        # 涨停时间加分
        time_bonus = 0
        try:
            h, m = map(int, first_limit_time.split(":"))
            time_val = h * 60 + m
            if time_val > 0:  # 有涨停时间
                if time_val <= 9 * 60 + 25:  # 9:25前（竞价直接涨停）
                    time_bonus = 30
                elif time_val <= 9 * 60 + 35:  # 9:35前
                    time_bonus = 28
                elif time_val <= 10 * 60:  # 10:00前
                    time_bonus = 20
                elif time_val <= 11 * 60 + 30:  # 午盘前
                    time_bonus = 10
                else:  # 午后涨停
                    time_bonus = 5
        except:
            time_bonus = 0

        return min(100, base + board_bonus + time_bonus)

    def calculate_seal_quality_score(self, seal_amount: float, open_board_count: int) -> float:
        """封板质量评分 (0-100)
        - 封单金额越大越好 (0-60分)
        - 炸板次数越少越好 (0-40分)
        """
        # 封单金额评分
        if seal_amount >= 200_000_000:  # 2亿+
            seal_score = 60
        elif seal_amount >= 100_000_000:  # 1亿+
            seal_score = 50
        elif seal_amount >= 50_000_000:  # 5000万+
            seal_score = 35
        elif seal_amount >= 10_000_000:  # 1000万+
            seal_score = 20
        elif seal_amount > 0:
            seal_score = 10
        else:
            seal_score = 0  # 无封单数据

        # 炸板扣分
        if open_board_count == 0:
            open_score = 40  # 零炸板满分
        elif open_board_count <= 2:
            open_score = 25
        elif open_board_count <= 5:
            open_score = 10
        elif open_board_count <= 10:
            open_score = 5
        else:
            open_score = 0

        return min(100, seal_score + open_score)

    def calculate_amount_score(self, amount: float, board_count: int) -> float:
        """成交额评分 (0-100)
        考虑连板股和首板股的不同合理成交额区间
        """
        if board_count >= 3:
            # 连板股: 换手充分但不过大
            if 300_000_000 <= amount <= 2_000_000_000:
                return 90
            elif 100_000_000 <= amount <= 5_000_000_000:
                return 70
            elif amount < 50_000_000:
                return 30  # 缩量连板质量一般
            else:
                return 50
        else:
            # 首板: 放量但不过大
            if 200_000_000 <= amount <= 3_000_000_000:
                return 85
            elif 100_000_000 <= amount <= 5_000_000_000:
                return 65
            elif amount >= 5_000_000_000:
                return 40  # 超大成交额抛压大
            else:
                return 30

    def calculate_turnover_score(self, turnover_rate: float, board_count: int) -> float:
        """换手率评分 (0-100)
        不同板数的合理换手区间不同
        """
        if board_count >= 4:
            # 高位连板: 低换手更稳
            if 2 <= turnover_rate <= 15:
                return 90
            elif turnover_rate <= 25:
                return 70
            else:
                return 30
        elif board_count >= 2:
            # 中位: 适中换手
            if 5 <= turnover_rate <= 25:
                return 85
            elif 2 <= turnover_rate <= 40:
                return 60
            else:
                return 25
        else:
            # 首板
            if 8 <= turnover_rate <= 30:
                return 80
            elif 3 <= turnover_rate <= 50:
                return 55
            else:
                return 20

    def run_identification(self, trade_date: Optional[date] = None) -> List[Dict]:
        """运行龙头识别"""
        if trade_date is None:
            trade_date = date.today()

        logger.info(f"=== 龙头识别: {trade_date} ===")

        limit_stocks = self.get_all_limit_up_stocks(trade_date)
        if not limit_stocks:
            return []

        max_board = max((s["board_count"] for s in limit_stocks), default=0)

        db = SessionLocal()
        try:
            codes = [s["code"] for s in limit_stocks]
            klines = db.query(DailyKline).filter(
                DailyKline.trade_date == trade_date,
                DailyKline.code.in_(codes),
            ).all()
            kline_map = {k.code: k for k in klines}

            # 获取昨日K线（计算量比）
            yesterday = trade_date - timedelta(days=1)
            klines_yest = db.query(DailyKline).filter(
                DailyKline.trade_date == yesterday,
                DailyKline.code.in_(codes),
            ).all()
            kline_yest_map = {k.code: k for k in klines_yest}

            # 获取股票基础信息（含概念/市值）
            stocks = db.query(StockBasic).filter(
                StockBasic.code.in_(codes)
            ).all()
            stock_map = {s.code: s for s in stocks}

            # 获取题材热度
            heat_engine = ConceptHeatEngine()
            top_concepts = heat_engine.get_top_concepts(top_n=15)
            concept_scores = {c["concept_name"]: c["hot_score"] for c in top_concepts}
        finally:
            db.close()

        results = []
        for s in limit_stocks:
            kline = kline_map.get(s["code"])
            kline_yest = kline_yest_map.get(s["code"])
            stock = stock_map.get(s["code"])

            amount = (kline.amount or 0) if kline else 0
            turnover = (kline.turnover_rate or 0) if kline else 0
            volume = (kline.volume or 0) if kline else 0
            volume_yest = kline_yest.volume if kline_yest else 0

            # 量比计算
            vol_ratio = volume / max(1, volume_yest) if volume > 0 else 0

            # 六大维度评分
            height_score = self.calculate_height_score(
                s["board_count"], s["is_highest"], max_board
            )
            leader_score = self.calculate_leader_score(
                s["board_count"], s["is_highest"], s["first_limit_time"]
            )
            theme_score = self.calculate_theme_score(
                (stock.concept or "") if stock else "", concept_scores
            )
            seal_quality = self.calculate_seal_quality_score(
                s["seal_amount"], s["open_board_count"]
            )
            amount_score = self.calculate_amount_score(amount, s["board_count"])
            turnover_score = self.calculate_turnover_score(turnover, s["board_count"])

            # 加权总分
            total = (
                height_score * self.weights["height"]
                + leader_score * self.weights["leader"]
                + theme_score * self.weights["theme"]
                + seal_quality * self.weights["seal_quality"]
                + amount_score * self.weights["amount"]
                + turnover_score * self.weights["turnover"]
            )

            # 额外加分项 (最高+10)
            bonus = 0
            # 量比加分
            if 1.5 <= vol_ratio <= 5:
                bonus += 3
            elif vol_ratio > 5:
                bonus += 2
            # 流通市值加分
            circ_mv = (stock.circ_mv or 0) if stock else 0
            if 1_000_000_000 <= circ_mv <= 10_000_000_000:
                bonus += 3
            elif circ_mv < 500_000_000:
                bonus += 2  # 小盘股加分
            # 行业龙头加分
            if s["is_highest"] and s["board_count"] >= 2:
                bonus += 4

            total = min(100, total + bonus)

            results.append({
                "code": s["code"],
                "name": s["name"],
                "concept": (stock.concept or "") if stock else "",
                "board_count": s["board_count"],
                "height_score": round(height_score, 1),
                "leader_score": round(leader_score, 1),
                "theme_score": round(theme_score, 1),
                "seal_quality": round(seal_quality, 1),
                "amount_score": round(amount_score, 1),
                "turnover_score": round(turnover_score, 1),
                "bonus_score": round(bonus, 1),
                "total_score": round(total, 1),
                "first_limit_time": s["first_limit_time"],
                "seal_amount": s["seal_amount"],
                "open_board_count": s["open_board_count"],
                "volume_ratio": round(vol_ratio, 2),
            })

        results.sort(key=lambda x: x["total_score"], reverse=True)

        self.save_results(results, trade_date)
        logger.info(f"龙头识别完成, 共识别{len(results)}只")
        return results

    def calculate_theme_score(self, concept: str, concept_scores: Dict[str, float]) -> float:
        """题材热度评分 (0-100)"""
        if not concept:
            return 0
        max_score = 0
        for c_name in concept.split(","):
            c_name = c_name.strip()
            if c_name in concept_scores:
                max_score = max(max_score, concept_scores[c_name])
        return min(100, max_score * 1.2)

    def save_results(self, results: List[Dict], trade_date: date):
        """保存龙头识别结果"""
        db = SessionLocal()
        try:
            # 清空当日旧数据
            db.query(StrategyResult).filter(
                StrategyResult.date == trade_date,
                StrategyResult.strategy_type == "dragon",
            ).delete()
            db.commit()

            for i, r in enumerate(results):
                sr = StrategyResult(
                    date=trade_date,
                    code=r["code"],
                    name=r.get("name", ""),
                    strategy_type="dragon",
                    score=r["total_score"],
                    rank=i + 1,
                    reason=self.generate_reason(r),
                    detail=r,
                    expected_level=self.get_dragon_level(r["total_score"]),
                )
                db.add(sr)
            db.commit()
        except Exception as e:
            db.rollback()
            logger.error(f"龙头结果入库失败: {e}")
        finally:
            db.close()

    def get_dragon_level(self, score: float) -> str:
        """龙头评级"""
        if score >= 90: return "总龙头"
        elif score >= 78: return "板块龙头"
        elif score >= 65: return "跟风龙"
        elif score >= 50: return "普通"
        else: return "杂毛"

    def generate_reason(self, result: Dict) -> str:
        """生成龙头识别理由"""
        parts = [f"评分{result['total_score']}"]
        parts.append(f"连板{result['board_count']}板")

        if result.get("height_score", 0) >= 70:
            parts.append("高度领先")
        if result.get("leader_score", 0) >= 70:
            parts.append("地位明确")
        if result.get("theme_score", 0) >= 60:
            parts.append("题材热门")
        if result.get("seal_quality", 0) >= 70:
            parts.append("封板质量好")
            if result.get("seal_amount", 0) > 50_000_000:
                parts.append(f"封单{result['seal_amount']/1e8:.1f}亿")
        if result.get("open_board_count", 0) == 0:
            parts.append("零炸板")
        if result.get("volume_ratio", 0) >= 1.5:
            parts.append(f"放量{result['volume_ratio']:.1f}倍")

        return "；".join(parts)