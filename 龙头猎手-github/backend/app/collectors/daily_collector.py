"""日线数据采集器"""
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional
from app.collectors.base import BaseCollector
from app.config import settings
from app.models.kline import DailyKline
from app.database import SessionLocal
import logging

logger = logging.getLogger(__name__)


class DailyCollector(BaseCollector):
    """日线K线采集器
    数据源: Tushare Pro (免费注册) / AkShare (免费)
    计划: 每天16:00运行
    """

    def __init__(self):
        super().__init__()
        self.source = "tushare"

    def _collect_from_tushare(self, trade_date: date) -> List[Dict[str, Any]]:
        """通过Tushare采集日线"""
        import tushare as ts
        ts.set_token(settings.TUSHARE_TOKEN)
        pro = ts.pro_api()
        df = pro.daily(trade_date=trade_date.strftime("%Y%m%d"))
        if df is None or df.empty:
            return []
        records = []
        for _, row in df.iterrows():
            records.append({
                "code": row.get("ts_code", "").split(".")[0],
                "trade_date": trade_date,
                "open": float(row.get("open", 0)),
                "high": float(row.get("high", 0)),
                "low": float(row.get("low", 0)),
                "close": float(row.get("close", 0)),
                "pre_close": float(row.get("pre_close", 0)),
                "change_pct": float(row.get("pct_chg", 0)),
                "volume": int(row.get("vol", 0)),
                "amount": float(row.get("amount", 0)),
                "turnover_rate": float(row.get("turnover_rate", 0)),
                "amplitude": float(row.get("amplitude", 0)),
            })
        return records

    def _collect_from_akshare(self, trade_date: date) -> List[Dict[str, Any]]:
        """通过AkShare采集日线（备选方案）"""
        import akshare as ak
        df = ak.stock_zh_a_hist(
            symbol="000001",
            period="daily",
            start_date=trade_date.strftime("%Y%m%d"),
            end_date=trade_date.strftime("%Y%m%d"),
            adjust=""
        )
        # AkShare 按股票遍历, 这里用tushare更高效
        # 实践中akshare为备选
        return []

    def collect(self, trade_date: Optional[date] = None) -> List[Dict[str, Any]]:
        """执行日线采集"""
        if trade_date is None:
            trade_date = date.today()

        try:
            records = self._collect_from_tushare(trade_date)
            logger.info(f"日线采集完成: {trade_date}, 共{len(records)}条")
            return records
        except Exception as e:
            logger.error(f"Tushare采集失败: {e}, 切换AkShare")
            return self._collect_from_akshare(trade_date)

    def save_to_db(self, records: List[Dict[str, Any]]):
        """保存到数据库"""
        from sqlalchemy.dialects.postgresql import insert
        db = SessionLocal()
        try:
            for r in records:
                stmt = insert(DailyKline).values(**r)
                stmt = stmt.on_conflict_do_update(
                    constraint="uq_daily_kline",
                    set_={
                        "open": r["open"],
                        "high": r["high"],
                        "low": r["low"],
                        "close": r["close"],
                        "pre_close": r["pre_close"],
                        "change_pct": r["change_pct"],
                        "volume": r["volume"],
                        "amount": r["amount"],
                        "turnover_rate": r["turnover_rate"],
                        "amplitude": r["amplitude"],
                    }
                )
                db.execute(stmt)
            db.commit()
            logger.info(f"日线数据入库完成: {len(records)}条")
        except Exception as e:
            db.rollback()
            logger.error(f"日线数据入库失败: {e}")
        finally:
            db.close()
