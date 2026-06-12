"""分钟线数据采集器"""
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from app.collectors.base import BaseCollector
from app.config import settings
from app.models.tick import MinuteKline
from app.database import SessionLocal
import logging

logger = logging.getLogger(__name__)


class MinuteCollector(BaseCollector):
    """分钟线采集器（1分钟K线）
    数据源: AkShare / miniQMT-xtquant
    计划: 每分钟执行一次
    """

    def __init__(self):
        super().__init__()

    def _collect_from_akshare(self, code: str) -> List[Dict[str, Any]]:
        """通过AkShare采集分钟线"""
        import akshare as ak
        try:
            df = ak.stock_zh_a_hist_min_em(
                symbol=code,
                period="1",
                adjust=""
            )
            if df is None or df.empty:
                return []
            records = []
            for _, row in df.iterrows():
                dt = row.get("时间")
                if isinstance(dt, str):
                    dt = datetime.strptime(dt, "%Y-%m-%d %H:%M")
                records.append({
                    "code": code,
                    "datetime": dt,
                    "open": float(row.get("开盘", 0)),
                    "high": float(row.get("最高", 0)),
                    "low": float(row.get("最低", 0)),
                    "close": float(row.get("收盘", 0)),
                    "volume": int(row.get("成交量", 0)),
                    "amount": float(row.get("成交额", 0)),
                })
            return records
        except Exception as e:
            logger.error(f"AkShare分钟线采集失败 [{code}]: {e}")
            return []

    def collect(self, codes: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """执行分钟线采集"""
        if codes is None:
            codes = ["000001", "000300", "399001", "399006"]  # 默认指数
        all_records = []
        for code in codes:
            records = self._collect_from_akshare(code)
            all_records.extend(records)
        logger.info(f"分钟线采集完成: {len(codes)}个标的, 共{len(all_records)}条")
        return all_records

    def save_to_db(self, records: List[Dict[str, Any]]):
        """保存到数据库"""
        from sqlalchemy.dialects.postgresql import insert
        db = SessionLocal()
        try:
            for r in records:
                stmt = insert(MinuteKline).values(**r)
                stmt = stmt.on_conflict_do_update(
                    constraint="uq_minute_kline",
                    set_={
                        "open": r["open"],
                        "high": r["high"],
                        "low": r["low"],
                        "close": r["close"],
                        "volume": r["volume"],
                        "amount": r["amount"],
                    }
                )
                db.execute(stmt)
            db.commit()
        except Exception as e:
            db.rollback()
            logger.error(f"分钟线入库失败: {e}")
        finally:
            db.close()
