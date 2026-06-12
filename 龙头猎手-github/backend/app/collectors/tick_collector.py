"""Tick数据采集器"""
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from app.collectors.base import BaseCollector
from app.models.tick import TickData
from app.database import SessionLocal
import logging

logger = logging.getLogger(__name__)


class TickCollector(BaseCollector):
    """逐笔成交数据采集器
    数据源: miniQMT / xtquant
    频率: 每3秒
    生产环境中, miniQMT通过xtdatacenter提供Tick数据
    """

    def __init__(self):
        super().__init__()

    def collect_from_xtquant(self, codes: List[str]) -> List[Dict[str, Any]]:
        """通过xtquant采集Tick"""
        try:
            from xtquant import xtdata
            # xtdata.get_local_data 获取本地Tick数据
            # xtdata.get_full_tick 获取全推Tick
            tick = xtdata.get_full_tick(codes)
            records = []
            for code, data in tick.items():
                now = datetime.now()
                records.append({
                    "code": code,
                    "time": now,
                    "price": data.get("lastPrice", 0),
                    "volume": data.get("volume", 0),
                    "amount": data.get("amount", 0),
                    "bid1": data.get("bid1", 0),
                    "bid1_vol": data.get("bid1_vol", 0),
                    "ask1": data.get("ask1", 0),
                    "ask1_vol": data.get("ask1_vol", 0),
                })
            return records
        except ImportError:
            logger.warning("xtquant未安装, 使用模拟数据")
            return []
        except Exception as e:
            logger.error(f"xtquant Tick采集失败: {e}")
            return []

    def collect(self, codes: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """执行Tick采集"""
        if codes is None:
            codes = []
        return self.collect_from_xtquant(codes)

    def save_to_db(self, records: List[Dict[str, Any]]):
        """保存Tick数据到数据库"""
        from sqlalchemy.dialects.postgresql import insert
        db = SessionLocal()
        try:
            for r in records:
                stmt = insert(TickData).values(**r)
                stmt = stmt.on_conflict_do_update(
                    constraint="uq_tick_data",
                    set_={
                        "price": r["price"],
                        "volume": r["volume"],
                        "amount": r["amount"],
                        "bid1": r.get("bid1", 0),
                        "ask1": r.get("ask1", 0),
                    }
                )
                db.execute(stmt)
            db.commit()
        except Exception as e:
            db.rollback()
            logger.error(f"Tick入库失败: {e}")
        finally:
            db.close()
