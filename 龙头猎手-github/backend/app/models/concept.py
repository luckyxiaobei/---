"""涨停池和题材热度模型"""
from sqlalchemy import Column, String, Integer, Float, Date, DateTime, Text, UniqueConstraint
from sqlalchemy.sql import func
from app.database import Base


class LimitUpPool(Base):
    """涨停板池"""
    __tablename__ = "limit_up_pool"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(10), nullable=False, index=True, comment="股票代码")
    date = Column(Date, nullable=False, comment="日期")
    name = Column(String(50), comment="股票名称")
    first_limit_time = Column(String(10), comment="首次涨停时间 HH:MM:SS")
    last_limit_time = Column(String(10), comment="最后涨停时间 HH:MM:SS")
    open_board_count = Column(Integer, default=0, comment="炸板次数")
    seal_amount = Column(Float, comment="封单金额(元)")
    seal_volume = Column(Integer, comment="封单手数")
    limit_type = Column(String(10), comment="涨停类型: 自然/一字/ST")
    board_count = Column(Integer, default=1, comment="连板数")
    is_limit_up = Column(Integer, default=1, comment="是否涨停")
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("code", "date", name="uq_limit_up"),
        {"comment": "涨停板池"},
    )


class ConceptHeat(Base):
    """题材热度排名"""
    __tablename__ = "concept_heat"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, comment="日期")
    concept_name = Column(String(100), nullable=False, comment="题材名称")
    hot_score = Column(Float, default=0, comment="热度评分")
    limit_up_count = Column(Integer, default=0, comment="涨停数")
    board_count = Column(Integer, default=0, comment="连板数")
    total_amount = Column(Float, default=0, comment="总成交额")
    avg_change_pct = Column(Float, default=0, comment="平均涨幅")
    leader_stock = Column(String(10), comment="龙头股票代码")
    leader_name = Column(String(50), comment="龙头股票名称")
    rank = Column(Integer, comment="排名")
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("date", "concept_name", name="uq_concept_heat"),
        {"comment": "题材热度排名"},
    )
