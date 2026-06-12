"""策略结果和交易记录模型"""
from sqlalchemy import Column, String, Integer, Float, Date, DateTime, Text, JSON
from sqlalchemy.sql import func
from app.database import Base


class StrategyResult(Base):
    """选股策略结果"""
    __tablename__ = "strategy_result"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, comment="策略日期")
    code = Column(String(10), nullable=False, index=True, comment="股票代码")
    name = Column(String(50), comment="股票名称")
    strategy_type = Column(String(50), comment="策略类型: first_to_second/weak_to_strong/dragon")
    score = Column(Float, default=0, comment="综合评分(0-100)")
    rank = Column(Integer, comment="排名")
    reason = Column(Text, comment="AI选股理由")
    detail = Column(JSON, comment="详细打分因子")
    expected_level = Column(String(10), comment="预期等级: S/A/B/C")
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        {"comment": "选股策略结果"},
    )


class TradeRecord(Base):
    """交易记录（模拟盘/实盘）"""
    __tablename__ = "trade_record"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(10), nullable=False, index=True, comment="股票代码")
    name = Column(String(50), comment="股票名称")
    trade_type = Column(String(10), comment="交易类型: buy/sell")
    trade_date = Column(Date, comment="交易日期")
    trade_time = Column(String(10), comment="交易时间 HH:MM:SS")
    price = Column(Float, comment="成交价")
    volume = Column(Integer, comment="成交量(股)")
    amount = Column(Float, comment="成交额")
    status = Column(String(20), comment="状态: pending/done/cancelled/failed")
    order_id = Column(String(100), comment="订单ID")
    is_simulation = Column(Integer, default=1, comment="是否模拟盘")
    reason = Column(Text, comment="交易理由")
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        {"comment": "交易记录"},
    )


class BacktestResult(Base):
    """回测结果"""
    __tablename__ = "backtest_result"

    id = Column(Integer, primary_key=True, autoincrement=True)
    strategy_name = Column(String(100), comment="策略名称")
    start_date = Column(Date, comment="回测开始日期")
    end_date = Column(Date, comment="回测结束日期")
    total_trades = Column(Integer, default=0, comment="总交易次数")
    win_rate = Column(Float, comment="胜率(%)")
    profit_factor = Column(Float, comment="盈亏比")
    total_return = Column(Float, comment="总收益率(%)")
    annual_return = Column(Float, comment="年化收益率(%)")
    max_drawdown = Column(Float, comment="最大回撤(%)")
    sharpe_ratio = Column(Float, comment="夏普比率")
    detail = Column(JSON, comment="详细交易记录")
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        {"comment": "回测结果"},
    )
