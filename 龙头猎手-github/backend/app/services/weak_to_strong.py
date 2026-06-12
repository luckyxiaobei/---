"""弱转强模型 - 日线级别识别
定义：前期有连板→今日断板/炸板但资金承接良好→次日有望反包
"""
from datetime import date, timedelta
from typing import List, Dict, Optional
from sqlalchemy import desc
from app.database import SessionLocal
from app.models.kline import DailyKline
from app.models.concept import LimitUpPool
from app.models.strategy import StrategyResult
from app.models.stock import StockBasic
import logging

logger = logging.getLogger(__name__)


class WeakToStrongModel:
    """弱转强识别
    核心逻辑：
    1. 找前几日有连板的股票（辨识度高）
    2. 今日断板（没涨停）或炸板（封不住）
    3. 但换手率高、放量充分、收盘不低（资金承接）
    4. 次日有反包预期
    """

    def run_analysis(self, trade_date: Optional[date] = None) -> List[Dict]:
        """运行弱转强分析"""
        if trade_date is None:
            trade_date = date.today()

        logger.info(f"=== 弱转强分析: {trade_date} ===")

        db = SessionLocal()
        try:
            # 获取最近的交易日
            trading_days = [
                r[0] for r in db.query(DailyKline.trade_date)
                .distinct().order_by(desc(DailyKline.trade_date)).limit(5).all()
            ]
            if len(trading_days) < 2:
                logger.warning("交易日数据不足")
                return []

            today, yesterday = trading_days[0], trading_days[1]

            # 1. 找出近期有连续涨停的股票（前期有连板）
            # 条件：昨天或前天涨停，且板数 >= 2
            strong_stocks = self._find_past_strong_stocks(db, today, yesterday, trading_days)
            if not strong_stocks:
                logger.info("未发现近期连板股票")
                return []

            strong_codes = list(set(s["code"] for s in strong_stocks))
            stock_name_map = {s["code"]: s["name"] for s in strong_stocks}
            stock_board_map = {s["code"]: s["max_board"] for s in strong_stocks}
            stock_concept_map = {s["code"]: s["concept"] for s in strong_stocks}

            # 2. 获取今日和昨日的K线数据
            today_klines = {
                k.code: k for k in db.query(DailyKline)
                .filter(DailyKline.trade_date == today, DailyKline.code.in_(strong_codes)).all()
            }
            yest_klines = {
                k.code: k for k in db.query(DailyKline)
                .filter(DailyKline.trade_date == yesterday, DailyKline.code.in_(strong_codes)).all()
            }

            # 今日涨停池
            today_limit = {
                l.code: l for l in db.query(LimitUpPool)
                .filter(LimitUpPool.date == today, LimitUpPool.is_limit_up == 1).all()
            }

            results = []
            for code in strong_codes:
                today_k = today_klines.get(code)
                yest_k = yest_klines.get(code)
                if not today_k or not yest_k:
                    continue

                turnover = today_k.turnover_rate or 0
                change_pct = today_k.change_pct or 0
                volume = today_k.volume or 0
                yest_volume = yest_k.volume or 0
                vol_ratio = volume / max(1, yest_volume)
                high, low, close = today_k.high or 0, today_k.low or 0, today_k.close or 0

                # 是否今日涨停/在涨停池
                limit_today = today_limit.get(code)
                is_zhangting = limit_today is not None

                # === 筛除条件 ===
                # 条件1：今日继续涨停且没炸板 → 不属于弱转强（连板加速、不是断板）
                if is_zhangting and (limit_today.open_board_count or 0) == 0:
                    continue
                # 条件2：跌太惨的不要
                if change_pct < -4:
                    continue
                # 条件3：缩量的不要（说明资金没进场）
                if vol_ratio < 0.8:
                    continue
                # 条件4：需要至少一个积极信号（放量/换手高/收盘高）
                has_signal = vol_ratio > 1.2 or turnover > 10 or close_pos >= 0.4
                if not has_signal:
                    continue

                # === 评分 ===
                # 1. 连板辨识度 (0-30分)
                max_board = stock_board_map.get(code, 1)
                if max_board >= 4: board_score = 30
                elif max_board == 3: board_score = 25
                elif max_board == 2: board_score = 18
                else: board_score = 10

                # 2. 资金承接 (0-25分)
                if vol_ratio >= 2.0: volume_score = 25
                elif vol_ratio >= 1.5: volume_score = 20
                elif vol_ratio >= 1.2: volume_score = 15
                else: volume_score = 8

                # 3. 换手活性 (0-20分)
                if 12 <= turnover <= 25: turn_score = 20
                elif 8 <= turnover <= 35: turn_score = 15
                elif turnover > 35: turn_score = 8
                else: turn_score = 5

                # 4. 收盘位置 (0-15分) - 收盘在中上位置说明承接好
                range_h = max(high - low, 0.01)
                close_pos = (close - low) / range_h
                if close_pos >= 0.6: pos_score = 15
                elif close_pos >= 0.4: pos_score = 12
                elif close_pos >= 0.25: pos_score = 8
                else: pos_score = 3

                # 5. 辨识度加分 (0-10分)
                recog_score = 0
                if max_board >= 3: recog_score += 5
                if is_zhangting and limit_today.open_board_count > 0: recog_score += 3  # 炸板也是辨识度
                if stock_concept_map.get(code): recog_score += 2

                total = round(min(100, board_score + volume_score + turn_score + pos_score + recog_score), 1)

                detail = {
                    "max_board": max_board,
                    "vol_ratio": round(vol_ratio, 2),
                    "turnover_rate": round(turnover, 1),
                    "close_position": round(close_pos, 2),
                    "change_pct": round(change_pct, 2),
                    "is_zhangting_today": is_zhangting,
                    "is_weak_to_strong": total >= 55,
                }

                results.append({
                    "code": code,
                    "name": stock_name_map.get(code, ""),
                    "score": total,
                    "expected_level": self.get_level(total),
                    "detail": detail,
                    "reason": self.generate_reason(code, stock_name_map.get(code, ""), detail),
                    "max_board": max_board,
                    "vol_ratio": round(vol_ratio, 2),
                    "turnover": round(turnover, 1),
                })

            results.sort(key=lambda x: x["score"], reverse=True)

        finally:
            db.close()

        if results:
            self.save_results(results, trade_date)
        logger.info(f"弱转强分析完成: {len(results)}只")
        return results

    def _find_past_strong_stocks(self, db, today: date, yesterday: date, trading_days: List[date]) -> List[Dict]:
        """查找近期有连板的股票（过去2天内有板）"""
        strong = []

        # 选股范围：昨天涨停的股票（含当天断板但前期连板的）
        yest_limits = db.query(LimitUpPool).filter(
            LimitUpPool.date == yesterday,
            LimitUpPool.is_limit_up == 1,
        ).all()

        for l in yest_limits:
            # 查前一天的涨停记录（看是否连板）
            if len(trading_days) >= 3:
                prev_day = trading_days[2]
                prev_limit = db.query(LimitUpPool).filter(
                    LimitUpPool.date == prev_day,
                    LimitUpPool.code == l.code,
                    LimitUpPool.is_limit_up == 1,
                ).first()
                if prev_limit:
                    # 两天连板
                    board_count = max(l.board_count or 1, prev_limit.board_count or 1) + 1
                    strong.append({"code": l.code, "name": l.name or "", "max_board": board_count, "concept": ""})
                    continue

            # 单日板（含首板），但也算有辨识度
            if (l.board_count or 1) >= 2:
                stock = db.query(StockBasic).filter(StockBasic.code == l.code).first()
                strong.append({
                    "code": l.code, "name": l.name or "",
                    "max_board": l.board_count or 1, "concept": (stock.concept or "") if stock else "",
                })

        # 补充：前天涨停昨天没涨停但前天>=2板的（断板型）
        if len(trading_days) >= 3:
            two_days_ago = trading_days[2]
            prev_limits = db.query(LimitUpPool).filter(
                LimitUpPool.date == two_days_ago,
                LimitUpPool.is_limit_up == 1,
                LimitUpPool.board_count >= 2,
            ).all()
            for l in prev_limits:
                if l.code not in {s["code"] for s in strong}:
                    # 验证昨天不在涨停池（确认断板）
                    not_in = db.query(LimitUpPool).filter(
                        LimitUpPool.date == yesterday,
                        LimitUpPool.code == l.code,
                        LimitUpPool.is_limit_up == 1,
                    ).first() is None
                    if not_in:
                        stock = db.query(StockBasic).filter(StockBasic.code == l.code).first()
                        strong.append({
                            "code": l.code, "name": l.name or "",
                            "max_board": l.board_count or 1,
                            "concept": (stock.concept or "") if stock else "",
                        })

        return strong

    def get_level(self, score: float) -> str:
        if score >= 80: return "强烈反包"
        elif score >= 65: return "有望反包"
        elif score >= 50: return "关注"
        else: return "观察"

    def generate_reason(self, code: str, name: str, detail: Dict) -> str:
        parts = [f"{name}({code})"]
        if detail.get("max_board", 0) >= 3:
            parts.append(f"前期{detail['max_board']}连板")
        elif detail.get("max_board", 0) >= 2:
            parts.append(f"前期{detail['max_board']}板")
        else:
            parts.append("前期涨停")
        if detail.get("vol_ratio", 0) >= 1.5:
            parts.append(f"放量{detail['vol_ratio']}倍")
        if detail.get("is_zhangting_today"):
            parts.append("今日炸板")
        else:
            parts.append("今日断板")
        if detail.get("close_position", 0) >= 0.4:
            parts.append("收盘承接好")
        parts.append(f"换手{detail.get('turnover_rate',0)}%")
        return "；".join(parts)

    def save_results(self, results: List[Dict], trade_date: date):
        """保存弱转强结果"""
        db = SessionLocal()
        try:
            # 清旧数据
            db.query(StrategyResult).filter(
                StrategyResult.date == trade_date,
                StrategyResult.strategy_type == "weak_to_strong",
            ).delete()
            db.commit()

            for i, r in enumerate(results):
                sr = StrategyResult(
                    date=trade_date, code=r["code"], name=r.get("name", ""),
                    strategy_type="weak_to_strong", score=r["score"], rank=i + 1,
                    reason=r.get("reason", ""), detail=r.get("detail", {}),
                    expected_level=r.get("expected_level", "C"),
                )
                db.add(sr)
            db.commit()
        except Exception as e:
            db.rollback()
            logger.error(f"弱转强结果入库失败: {e}")
        finally:
            db.close()