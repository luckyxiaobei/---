"""日线K线模型"""
from sqlalchemy import Column, String, Integer, Date, Float, DateTime, UniqueConstraint
from sqlalchemy.sql import func
from app.database import Base


class DailyKline(Base):
    """日线K线数据"""
    __tablename__ = "daily_kline"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(10), nullable=False, index=True, comment="股票代码")
    trade_date = Column(Date, nullable=False, comment="交易日期")
    open = Column(Float, comment="开盘价")
    high = Column(Float, comment="最高价")
    low = Column(Float, comment="最低价")
    close = Column(Float, comment="收盘价")
    pre_close = Column(Float, comment="昨收价")
    change_pct = Column(Float, comment="涨跌幅(%)")
    volume = Column(Integer, comment="成交量(手)")
    amount = Column(Float, comment="成交额(元)")
    turnover_rate = Column(Float, comment="换手率(%)")
    amplitude = Column(Float, comment="振幅(%)")
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("code", "trade_date", name="uq_daily_kline"),
        {"comment": "日线K线数据"},
    )
