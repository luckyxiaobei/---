"""数据库模型 - 股票基础信息"""
from sqlalchemy import Column, String, Integer, Date, Float, DateTime, Text
from sqlalchemy.sql import func
from app.database import Base


class StockBasic(Base):
    """股票基础信息表"""
    __tablename__ = "stock_basic"

    code = Column(String(10), primary_key=True, comment="股票代码")
    name = Column(String(50), nullable=False, comment="股票名称")
    industry = Column(String(100), comment="行业")
    concept = Column(Text, comment="所属概念列表，逗号分隔")
    market = Column(String(10), comment="市场: SH/SZ/BJ")
    listing_date = Column(Date, comment="上市日期")
    total_mv = Column(Float, comment="总市值")
    circ_mv = Column(Float, comment="流通市值")
    is_active = Column(Integer, default=1, comment="是否正常交易")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
