"""股票基本信息模型"""
from sqlalchemy import Column, String, Float, Integer, Date, DateTime, Text
from sqlalchemy.sql import func
from app.database import Base


class StockBasic(Base):
    """股票基本信息"""
    __tablename__ = "stock_basic"
    __table_args__ = {"extend_existing": True}

    code = Column(String(10), primary_key=True, comment="股票代码")
    name = Column(String(50), nullable=False, comment="股票名称")
    industry = Column(String(100), comment="所属行业")
    concept = Column(Text, comment="所属概念")
    market = Column(String(10), comment="市场类型")
    listing_date = Column(Date, comment="上市日期")
    total_mv = Column(Float, comment="总市值(元)")
    circ_mv = Column(Float, comment="流通市值(元)")
    is_active = Column(Integer, server_default="1", comment="是否活跃")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<StockBasic(code='{self.code}', name='{self.name}')>"