"""涨停池采集器"""
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from app.collectors.base import BaseCollector
from app.models.concept import LimitUpPool
from app.database import SessionLocal
from sqlalchemy import or_
import logging
import pandas as pd

logger = logging.getLogger(__name__)


class LimitUpCollector(BaseCollector):
    """涨停板池采集器
    数据源: Tushare / AkShare
    频率: 每分钟（盘中） / 收盘后全量
    """

    def __init__(self):
        super().__init__()

    def collect_from_tushare(self, trade_date: date) -> List[Dict[str, Any]]:
        """通过Tushare采集涨停数据"""
        import tushare as ts
        from app.config import settings
        ts.set_token(settings.TUSHARE_TOKEN)
        pro = ts.pro_api()

        records = []
        try:
            # 获取当日所有涨停股票
            df = pro.limit_list(trade_date=trade_date.strftime("%Y%m%d"), limit_type="U")
            if df is not None and not df.empty:
                for _, row in df.iterrows():
                    records.append({
                        "code": row.get("ts_code", "").split(".")[0],
                        "name": row.get("name", ""),
                        "date": trade_date,
                        "first_limit_time": row.get("first_time", ""),
                        "last_limit_time": row.get("last_time", ""),
                        "open_board_count": int(row.get("open_times", 0)),
                        "seal_amount": float(row.get("amount", 0)),
                        "seal_volume": int(row.get("vol", 0)),
                        "limit_type": "自然" if int(row.get("limit", 1)) == 1 else "一字",
                        "board_count": int(row.get("count", 1)),
                        "is_limit_up": 1,
                    })
            return records
        except Exception as e:
            logger.error(f"Tushare涨停数据采集失败: {e}")
            return []

    def collect_from_akshare(self, trade_date: date) -> List[Dict[str, Any]]:
        """通过AkShare采集涨停数据（备选）"""
        import akshare as ak
        try:
            df = ak.stock_zt_pool_em(date=trade_date.strftime("%Y%m%d"))
            if df is None or df.empty:
                return []
            records = []
            for _, row in df.iterrows():
                records.append({
                    "code": str(row.get("代码", "")),
                    "name": row.get("名称", ""),
                    "date": trade_date,
                    "first_limit_time": row.get("首次涨停时间", ""),
                    "last_limit_time": row.get("最后封板时间", ""),
                    "open_board_count": int(row.get("炸板次数", 0)),
                    "seal_amount": float(row.get("封单资金", 0)),
                    "seal_volume": int(row.get("封单手数", 0)),
                    "limit_type": row.get("涨停类型", "自然"),
                    "board_count": int(row.get("连板数", 1)),
                    "is_limit_up": 1,
                })
            return records
        except Exception as e:
            logger.error(f"AkShare涨停数据采集失败: {e}")
            return []

    def collect(self, trade_date: Optional[date] = None) -> List[Dict[str, Any]]:
        """执行涨停数据采集"""
        if trade_date is None:
            trade_date = date.today()

        records = self.collect_from_tushare(trade_date)
        if not records:
            records = self.collect_from_akshare(trade_date)

        logger.info(f"涨停数据采集完成: {trade_date}, 共{len(records)}只涨停")
        return records

    def save_to_db(self, records: List[Dict[str, Any]]):
        """保存到数据库"""
        from sqlalchemy.dialects.postgresql import insert
        db = SessionLocal()
        try:
            for r in records:
                stmt = insert(LimitUpPool).values(**r)
                stmt = stmt.on_conflict_do_update(
                    constraint="uq_limit_up",
                    set_={
                        "first_limit_time": r["first_limit_time"],
                        "last_limit_time": r["last_limit_time"],
                        "open_board_count": r["open_board_count"],
                        "seal_amount": r["seal_amount"],
                        "seal_volume": r["seal_volume"],
                        "board_count": r["board_count"],
                    }
                )
                db.execute(stmt)
            db.commit()
            logger.info(f"涨停数据入库完成: {len(records)}条")
        except Exception as e:
            db.rollback()
            logger.error(f"涨停数据入库失败: {e}")
        finally:
            db.close()
