"""盘中实时监控数据模型"""
from sqlalchemy import Column, String, Integer, Float, DateTime, Text, JSON, UniqueConstraint
from sqlalchemy.sql import func
from app.database import Base


class IntradayAlertRecord(Base):
    """盘中预警记录"""
    __tablename__ = "intraday_alert"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(10), nullable=False, index=True, comment="股票代码")
    name = Column(String(50), comment="股票名称")
    alert_type = Column(String(30), comment="预警类型: rapid_rise/tier_change/sector_link/large_order/buy_signal")
    message = Column(Text, comment="预警消息")
    level = Column(String(10), comment="级别: info/warning/danger")
    score = Column(Float, default=0, comment="买入信号评分(如有)")
    detail = Column(JSON, comment="详细数据")
    trade_date = Column(String(10), comment="交易日期 YYYYMMDD")
    alert_time = Column(String(10), comment="预警时间 HH:MM:SS")
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        {"comment": "盘中预警记录"},
    )


class IntradaySnapshot(Base):
    """盘中快照（每个监控周期保存一次）"""
    __tablename__ = "intraday_snapshot"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(10), nullable=False, index=True, comment="股票代码")
    name = Column(String(50), comment="股票名称")
    price = Column(Float, comment="当前价")
    change_pct = Column(Float, comment="涨幅%")
    volume = Column(Integer, comment="成交量(手)")
    amount = Column(Float, comment="成交额(元)")
    buy_signal_score = Column(Float, default=0, comment="买入信号评分")
    buy_signal_level = Column(String(10), comment="买入信号等级")
    tier_status = Column(String(20), comment="梯队状态")
    rapid_rise = Column(Integer, default=0, comment="是否快速拉升")
    big_net = Column(Integer, default=0, comment="大单净买入(手)")
    trade_date = Column(String(10), comment="交易日期 YYYYMMDD")
    snapshot_time = Column(String(10), comment="快照时间 HH:MM:SS")
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        {"comment": "盘中快照数据"},
    )
