"""分钟K线和Tick数据模型"""
from sqlalchemy import Column, String, Integer, Float, DateTime, UniqueConstraint
from sqlalchemy.sql import func
from app.database import Base


class MinuteKline(Base):
    """分钟线K线（1分钟/5分钟）"""
    __tablename__ = "minute_kline"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(10), nullable=False, index=True, comment="股票代码")
    datetime = Column(DateTime, nullable=False, comment="时间")
    open = Column(Float, comment="开盘价")
    high = Column(Float, comment="最高价")
    low = Column(Float, comment="最低价")
    close = Column(Float, comment="收盘价")
    volume = Column(Integer, comment="成交量(手)")
    amount = Column(Float, comment="成交额(元)")
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("code", "datetime", name="uq_minute_kline"),
        {"comment": "分钟K线数据"},
    )


class TickData(Base):
    """逐笔成交数据"""
    __tablename__ = "tick_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(10), nullable=False, index=True, comment="股票代码")
    time = Column(DateTime, nullable=False, comment="成交时间")
    price = Column(Float, comment="成交价")
    volume = Column(Integer, comment="成交量(手)")
    amount = Column(Float, comment="成交额(元)")
    bs_flag = Column(String(4), comment="买卖方向: B/S")
    bid1 = Column(Float, comment="买一价")
    bid1_vol = Column(Integer, comment="买一量(手)")
    ask1 = Column(Float, comment="卖一价")
    ask1_vol = Column(Integer, comment="卖一量(手)")
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("code", "time", name="uq_tick_data"),
        {"comment": "逐笔成交数据"},
    )
