"""题材热度引擎 - 量化计算题材热度"""
from datetime import date, datetime
from typing import Dict, List, Optional, Tuple
from sqlalchemy import func, desc
from app.database import SessionLocal
from app.models.kline import DailyKline
from app.models.concept import LimitUpPool, ConceptHeat
from app.models.stock import StockBasic
import logging
import numpy as np

logger = logging.getLogger(__name__)


class ConceptHeatEngine:
    """题材热度引擎
    热度公式:
    题材热度 = 涨停数*40% + 连板数*30% + 成交额*20% + 涨幅*10%
    """

    def __init__(self):
        self.weights = {
            "limit_up_count": 0.40,   # 涨停数权重
            "board_count": 0.30,      # 连板数权重
            "total_amount": 0.20,     # 成交额权重
            "avg_change": 0.10,       # 涨幅权重
        }

    def calculate_heat_score(
        self,
        limit_up_count: float,
        board_count: float,
        total_amount: float,
        avg_change: float,
        max_values: Dict[str, float]
    ) -> float:
        """归一化后计算综合热度分数(0-100)"""
        lu = (limit_up_count / max_values.get("limit_up_count", 1)) * self.weights["limit_up_count"]
        bc = (board_count / max_values.get("board_count", 1)) * self.weights["board_count"]
        ta = (total_amount / max_values.get("total_amount", 1)) * self.weights["total_amount"]
        ac = (avg_change / max_values.get("avg_change", 1)) * self.weights["avg_change"]
        return round((lu + bc + ta + ac) * 100, 2)

    def get_concept_data(self, trade_date: Optional[date] = None) -> List[Dict]:
        """获取所有题材的实时数据"""
        if trade_date is None:
            trade_date = date.today()

        db = SessionLocal()
        try:
            # 获取所有股票及其概念
            stocks = db.query(StockBasic).filter(
                StockBasic.is_active == 1,
                StockBasic.concept.isnot(None)
            ).all()

            # 构建 题材 -> 股票列表 的映射
            concept_stocks: Dict[str, List[str]] = {}
            for s in stocks:
                if s.concept:
                    for c in s.concept.split(","):
                        c = c.strip()
                        if c:
                            if c not in concept_stocks:
                                concept_stocks[c] = []
                            concept_stocks[c].append(s.code)

            # 获取当日涨停数据
            limit_stocks = db.query(LimitUpPool).filter(
                LimitUpPool.date == trade_date,
                LimitUpPool.is_limit_up == 1
            ).all()
            limit_code_map = {s.code: s for s in limit_stocks}

            # 获取当日涨跌幅数据
            kline_data = db.query(DailyKline).filter(
                DailyKline.trade_date == trade_date
            ).all()
            kline_map = {k.code: k for k in kline_data}

            # 计算每个题材的指标
            concept_stats = []
            for c_name, codes in concept_stocks.items():
                limit_up_count = 0
                total_board_count = 0
                total_amount = 0.0
                changes = []

                for code in codes:
                    # 涨停统计
                    if code in limit_code_map:
                        lu = limit_code_map[code]
                        limit_up_count += 1
                        total_board_count += lu.board_count or 1

                    # 成交额和涨幅
                    if code in kline_map:
                        k = kline_map[code]
                        total_amount += k.amount or 0
                        changes.append(k.change_pct or 0)

                avg_change = np.mean(changes) if changes else 0

                if limit_up_count > 0:  # 只有有涨停的题材才有热度
                    concept_stats.append({
                        "concept_name": c_name,
                        "limit_up_count": limit_up_count,
                        "board_count": total_board_count,
                        "total_amount": total_amount,
                        "avg_change_pct": round(avg_change, 2),
                        "hot_score": 0,  # 待计算
                        "leader_stock": "",
                        "leader_name": "",
                    })

            if not concept_stats:
                return []

            # 计算最大值为归一化分母
            max_values = {
                "limit_up_count": max(s["limit_up_count"] for s in concept_stats) or 1,
                "board_count": max(s["board_count"] for s in concept_stats) or 1,
                "total_amount": max(s["total_amount"] for s in concept_stats) or 1,
                "avg_change": max(abs(s["avg_change_pct"]) for s in concept_stats) or 1,
            }

            # 找到每个题材的龙头股（连板数最高的股票）
            for stat in concept_stats:
                stat["hot_score"] = self.calculate_heat_score(
                    stat["limit_up_count"],
                    stat["board_count"],
                    stat["total_amount"],
                    stat["avg_change_pct"],
                    max_values,
                )

            # 排名
            concept_stats.sort(key=lambda x: x["hot_score"], reverse=True)
            for i, s in enumerate(concept_stats):
                s["rank"] = i + 1

            return concept_stats

        except Exception as e:
            logger.error(f"题材热度计算失败: {e}")
            return []
        finally:
            db.close()

    def save_heat_results(self, results: List[Dict], trade_date: Optional[date] = None):
        """保存热度结果到数据库"""
        if trade_date is None:
            trade_date = date.today()
        db = SessionLocal()
        try:
            for r in results:
                existing = db.query(ConceptHeat).filter(
                    ConceptHeat.date == trade_date,
                    ConceptHeat.concept_name == r["concept_name"]
                ).first()
                if existing:
                    existing.hot_score = r["hot_score"]
                    existing.limit_up_count = r["limit_up_count"]
                    existing.board_count = r["board_count"]
                    existing.total_amount = r["total_amount"]
                    existing.avg_change_pct = r["avg_change_pct"]
                    existing.rank = r["rank"]
                else:
                    ch = ConceptHeat(
                        date=trade_date,
                        concept_name=r["concept_name"],
                        hot_score=r["hot_score"],
                        limit_up_count=r["limit_up_count"],
                        board_count=r["board_count"],
                        total_amount=r["total_amount"],
                        avg_change_pct=r["avg_change_pct"],
                        rank=r["rank"],
                    )
                    db.add(ch)
            db.commit()
            logger.info(f"题材热度入库完成: {len(results)}个题材")
        except Exception as e:
            db.rollback()
            logger.error(f"题材热度入库失败: {e}")
        finally:
            db.close()

    def get_top_concepts(self, top_n: int = 10) -> List[Dict]:
        """获取热度排名前N的题材"""
        trade_date = date.today()
        db = SessionLocal()
        try:
            results = db.query(ConceptHeat).filter(
                ConceptHeat.date == trade_date
            ).order_by(ConceptHeat.rank).limit(top_n).all()
            return [
                {
                    "concept_name": r.concept_name,
                    "hot_score": r.hot_score,
                    "limit_up_count": r.limit_up_count,
                    "board_count": r.board_count,
                    "rank": r.rank,
                    "leader_stock": r.leader_stock,
                    "leader_name": r.leader_name,
                }
                for r in results
            ]
        finally:
            db.close()
