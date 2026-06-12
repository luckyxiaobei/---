"""一进二选股引擎 - 核心策略"""
from datetime import date, datetime, timedelta
from typing import List, Dict, Optional, Tuple
from sqlalchemy import desc, and_
from app.database import SessionLocal
from app.models.kline import DailyKline
from app.models.concept import LimitUpPool, ConceptHeat
from app.models.stock import StockBasic
from app.models.strategy import StrategyResult
from app.services.concept_heat import ConceptHeatEngine
import logging
from dateutil.relativedelta import relativedelta

logger = logging.getLogger(__name__)


class FirstToSecondEngine:
    """一进二选股引擎
    核心逻辑:
    1. 昨日首板股票池
    2. 条件筛选（非一字、换手>8%、封单>2000万、10:30前涨停、热点题材）
    3. 综合打分
    """

    def __init__(self):
        self.concept_engine = ConceptHeatEngine()

    def get_yesterday_first_boards(self, trade_date: date) -> List[Dict]:
        """获取昨日首板股票列表"""
        yesterday = trade_date - timedelta(days=1)

        # 避开周末
        while yesterday.weekday() >= 5:
            yesterday -= timedelta(days=1)

        db = SessionLocal()
        try:
            first_boards = db.query(LimitUpPool).filter(
                LimitUpPool.date == yesterday,
                LimitUpPool.is_limit_up == 1,
                LimitUpPool.board_count == 1,  # 只取首板（非连板）
            ).all()

            results = []
            for fb in first_boards:
                stock = db.query(StockBasic).filter(
                    StockBasic.code == fb.code
                ).first()

                # 获取昨日K线
                kline = db.query(DailyKline).filter(
                    DailyKline.code == fb.code,
                    DailyKline.trade_date == yesterday
                ).first()

                if stock and kline:
                    results.append({
                        "code": fb.code,
                        "name": fb.name or stock.name,
                        "concept": stock.concept or "",
                        "industry": stock.industry or "",
                        "first_limit_time": fb.first_limit_time or "",
                        "last_limit_time": fb.last_limit_time or "",
                        "open_board_count": fb.open_board_count or 0,
                        "seal_amount": fb.seal_amount or 0,
                        "close": kline.close or 0,
                        "open": kline.open or 0,
                        "high": kline.high or 0,
                        "low": kline.low or 0,
                        "volume": kline.volume or 0,
                        "amount": kline.amount or 0,
                        "turnover_rate": kline.turnover_rate or 0,
                        "change_pct": kline.change_pct or 0,
                        "circ_mv": stock.circ_mv or 0,
                    })
            return results
        finally:
            db.close()

    def screen_first_boards(self, candidates: List[Dict]) -> List[Dict]:
        """条件筛选: 50只 -> 20只 -> 8只"""
        # 条件1: 涨幅 >= 9%
        step1 = [c for c in candidates if (c.get("change_pct") or 0) >= 9.0]
        logger.info(f"条件1(涨幅>=9%): {len(candidates)} -> {len(step1)}")

        # 条件2: 非一字板, 换手 > 8%
        step2 = [
            c for c in step1
            if c.get("turnover_rate", 0) > 8.0
            and c.get("open_board_count", 0) < 5  # 炸板少于5次
        ]
        logger.info(f"条件2(换手>8%,非一字): {len(step1)} -> {len(step2)}")

        # 条件3: 封单金额 > 2000万
        step3 = [c for c in step2 if (c.get("seal_amount") or 0) > 20_000_000]
        logger.info(f"条件3(封单>2000万): {len(step2)} -> {len(step3)}")

        # 条件4: 首次涨停时间 <= 10:30
        step4 = [
            c for c in step3
            if c.get("first_limit_time", "11:30") <= "10:30"
        ]
        logger.info(f"条件4(10:30前涨停): {len(step3)} -> {len(step4)}")

        return step4

    def calculate_score(self, stock: Dict, concept_scores: Dict[str, float]) -> Tuple[float, Dict]:
        """计算一进二综合评分"""
        details = {}

        # 1. 封板质量 (20分)
        seal_amount = stock.get("seal_amount", 0) or 0
        seal_score = min(20, (seal_amount / 100_000_000) * 10)  # 1亿封单得10分
        details["封单金额得分"] = round(seal_score, 2)

        board_times = stock.get("open_board_count", 0) or 0
        board_penalty = board_times * 5  # 每次炸板扣5分
        details["炸板扣分"] = -board_penalty

        # 2. 换手率因子 (20分)
        turnover = stock.get("turnover_rate", 0) or 0
        if 8 <= turnover <= 30:
            turnover_score = 20
        elif 5 <= turnover <= 50:
            turnover_score = 15
        else:
            turnover_score = 5
        details["换手率得分"] = turnover_score

        # 3. 首次涨停时间 (20分)
        limit_time = stock.get("first_limit_time", "14:00")
        try:
            hour, minute = map(int, limit_time.split(":"))
            time_minutes = hour * 60 + minute
            if time_minutes <= 9 * 60 + 45:  # 9:45前
                time_score = 20
            elif time_minutes <= 10 * 60:  # 10:00前
                time_score = 15
            elif time_minutes <= 10 * 60 + 30:  # 10:30前
                time_score = 10
            else:
                time_score = 5
        except:
            time_score = 5
        details["涨停时间得分"] = time_score

        # 4. 题材热度 (20分)
        concept = stock.get("concept", "")
        concept_max_score = 0
        if concept:
            for c_name in concept.split(","):
                c_name = c_name.strip()
                score = concept_scores.get(c_name, 0)
                concept_max_score = max(concept_max_score, score)
        concept_score = min(20, concept_max_score / 5)  # 热度100得20分
        details["题材热度得分"] = round(concept_score, 2)

        # 5. 成交额因子 (20分)
        amount = stock.get("amount", 0) or 0
        if amount >= 5_000_000_000:  # 50亿
            amount_score = 20
        elif amount >= 2_000_000_000:
            amount_score = 15
        elif amount >= 1_000_000_000:
            amount_score = 10
        else:
            amount_score = 5
        details["成交额得分"] = amount_score

        total = seal_score + board_penalty + turnover_score + time_score + concept_score + amount_score
        total = max(0, min(100, total))
        details["总分"] = round(total, 2)

        return round(total, 2), details

    def generate_reason(self, stock: Dict, score: float, details: Dict) -> str:
        """生成AI选股理由"""
        parts = [f"一进二选股评分: {score}"]

        if stock.get("seal_amount", 0) > 50_000_000:
            parts.append(f"封单金额{(stock['seal_amount']/100_000_000):.1f}亿，封板力度强")
        if stock.get("turnover_rate", 0) < 15:
            parts.append(f"换手率{stock['turnover_rate']}%，筹码相对稳定")
        if stock.get("first_limit_time", "") <= "09:45":
            parts.append(f"早盘{stock['first_limit_time']}涨停，资金抢筹意愿强")
        if stock.get("open_board_count", 0) == 0:
            parts.append("零炸板，封板质量极好")
        if stock.get("concept", ""):
            top_concepts = stock["concept"].split(",")[:2]
            parts.append(f"所属题材: {','.join(top_concepts)}")

        return "；".join(parts)

    def get_expected_level(self, score: float) -> str:
        """根据评分确定预期等级"""
        if score >= 85:
            return "S"
        elif score >= 70:
            return "A"
        elif score >= 55:
            return "B"
        else:
            return "C"

    def run_strategy(self, trade_date: Optional[date] = None) -> List[Dict]:
        """运行一进二选股策略"""
        if trade_date is None:
            trade_date = date.today()

        logger.info(f"=== 开始一进二选股: {trade_date} ===")

        # 1. 获取昨日首板
        candidates = self.get_yesterday_first_boards(trade_date)
        logger.info(f"昨日首板数: {len(candidates)}")

        # 2. 条件筛选
        screened = self.screen_first_boards(candidates)
        logger.info(f"筛选后: {len(screened)}只")

        if not screened:
            return []

        # 3. 获取题材热度
        top_concepts = self.concept_engine.get_top_concepts(top_n=10)
        concept_scores = {c["concept_name"]: c["hot_score"] for c in top_concepts}

        # 4. 打分排名
        results = []
        for s in screened:
            score, details = self.calculate_score(s, concept_scores)
            reason = self.generate_reason(s, score, details)
            level = self.get_expected_level(score)
            results.append({
                "code": s["code"],
                "name": s["name"],
                "concept": s["concept"],
                "score": score,
                "details": details,
                "reason": reason,
                "expected_level": level,
                "seal_amount": s.get("seal_amount", 0),
                "turnover_rate": s.get("turnover_rate", 0),
                "first_limit_time": s.get("first_limit_time", ""),
                "change_pct": s.get("change_pct", 0),
                "amount": s.get("amount", 0),
            })

        # 按分数排序
        results.sort(key=lambda x: x["score"], reverse=True)

        # 5. 保存结果
        self.save_results(results, trade_date)

        logger.info(f"一进二选股完成, 共{len(results)}只推荐")
        return results

    def save_results(self, results: List[Dict], trade_date: date):
        """保存选股结果到数据库"""
        db = SessionLocal()
        try:
            for i, r in enumerate(results):
                sr = StrategyResult(
                    date=trade_date,
                    code=r["code"],
                    name=r["name"],
                    strategy_type="first_to_second",
                    score=r["score"],
                    rank=i + 1,
                    reason=r["reason"],
                    detail=r["details"],
                    expected_level=r["expected_level"],
                )
                db.add(sr)
            db.commit()
            logger.info(f"一进二选股结果入库完成: {len(results)}条")
        except Exception as e:
            db.rollback()
            logger.error(f"一进二选股入库失败: {e}")
        finally:
            db.close()
