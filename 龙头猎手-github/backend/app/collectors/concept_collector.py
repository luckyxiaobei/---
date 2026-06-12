"""题材板块数据采集器"""
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from app.collectors.base import BaseCollector
from app.models.stock import StockBasic
from app.database import SessionLocal
import logging
import pandas as pd

logger = logging.getLogger(__name__)


class ConceptCollector(BaseCollector):
    """题材板块数据采集器
    数据源: AkShare (东方财富板块)
    """

    def __init__(self):
        super().__init__()

    def collect_concept_list(self) -> List[Dict[str, Any]]:
        """获取所有题材板块列表"""
        import akshare as ak
        try:
            df = ak.stock_board_concept_name_em()
            if df is None or df.empty:
                return []
            concepts = []
            for _, row in df.iterrows():
                concepts.append({
                    "concept_name": row.get("板块名称", ""),
                    "code": row.get("板块代码", ""),
                })
            return concepts
        except Exception as e:
            logger.error(f"题材列表采集失败: {e}")
            return []

    def collect_concept_detail(self, concept_name: str) -> List[Dict[str, str]]:
        """获取某个题材下的成分股"""
        import akshare as ak
        try:
            df = ak.stock_board_concept_cons_em(symbol=concept_name)
            if df is None or df.empty:
                return []
            stocks = []
            for _, row in df.iterrows():
                stocks.append({
                    "code": str(row.get("代码", "")),
                    "name": row.get("名称", ""),
                    "concept_name": concept_name,
                })
            return stocks
        except Exception as e:
            logger.error(f"题材成分股采集失败 [{concept_name}]: {e}")
            return []

    def update_stock_concepts(self):
        """更新每只股票所属的题材概念"""
        concepts = self.collect_concept_list()
        db = SessionLocal()
        try:
            for c in concepts[:50]:  # 限制前50个热门板块
                stocks = self.collect_concept_detail(c["concept_name"])
                for s in stocks:
                    code = s["code"]
                    stock = db.query(StockBasic).filter(StockBasic.code == code).first()
                    if stock:
                        if stock.concept:
                            if c["concept_name"] not in stock.concept:
                                stock.concept = f"{stock.concept},{c['concept_name']}"
                        else:
                            stock.concept = c["concept_name"]
            db.commit()
            logger.info("股票题材概念更新完成")
        except Exception as e:
            db.rollback()
            logger.error(f"更新股票题材失败: {e}")
        finally:
            db.close()

    def collect(self, *args, **kwargs) -> List[Dict[str, Any]]:
        """执行题材数据采集"""
        return self.collect_concept_list()
