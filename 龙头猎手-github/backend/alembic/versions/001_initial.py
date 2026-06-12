"""初始数据库迁移
Revision ID: 001
Create Date: 2026-06-08
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # stock_basic
    op.create_table(
        "stock_basic",
        sa.Column("code", sa.String(10), primary_key=True),
        sa.Column("name", sa.String(50), nullable=False),
        sa.Column("industry", sa.String(100)),
        sa.Column("concept", sa.Text),
        sa.Column("market", sa.String(10)),
        sa.Column("listing_date", sa.Date),
        sa.Column("total_mv", sa.Float),
        sa.Column("circ_mv", sa.Float),
        sa.Column("is_active", sa.Integer, server_default="1"),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
        comment="股票基础信息",
    )

    # daily_kline
    op.create_table(
        "daily_kline",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(10), nullable=False, index=True),
        sa.Column("trade_date", sa.Date, nullable=False),
        sa.Column("open", sa.Float),
        sa.Column("high", sa.Float),
        sa.Column("low", sa.Float),
        sa.Column("close", sa.Float),
        sa.Column("pre_close", sa.Float),
        sa.Column("change_pct", sa.Float),
        sa.Column("volume", sa.Integer),
        sa.Column("amount", sa.Float),
        sa.Column("turnover_rate", sa.Float),
        sa.Column("amplitude", sa.Float),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.UniqueConstraint("code", "trade_date", name="uq_daily_kline"),
        comment="日线K线数据",
    )

    # minute_kline
    op.create_table(
        "minute_kline",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(10), nullable=False, index=True),
        sa.Column("datetime", sa.DateTime, nullable=False),
        sa.Column("open", sa.Float),
        sa.Column("high", sa.Float),
        sa.Column("low", sa.Float),
        sa.Column("close", sa.Float),
        sa.Column("volume", sa.Integer),
        sa.Column("amount", sa.Float),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.UniqueConstraint("code", "datetime", name="uq_minute_kline"),
        comment="分钟K线数据",
    )

    # tick_data
    op.create_table(
        "tick_data",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(10), nullable=False, index=True),
        sa.Column("time", sa.DateTime, nullable=False),
        sa.Column("price", sa.Float),
        sa.Column("volume", sa.Integer),
        sa.Column("amount", sa.Float),
        sa.Column("bs_flag", sa.String(4)),
        sa.Column("bid1", sa.Float),
        sa.Column("bid1_vol", sa.Integer),
        sa.Column("ask1", sa.Float),
        sa.Column("ask1_vol", sa.Integer),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.UniqueConstraint("code", "time", name="uq_tick_data"),
        comment="逐笔成交数据",
    )

    # limit_up_pool
    op.create_table(
        "limit_up_pool",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(10), nullable=False, index=True),
        sa.Column("date", sa.Date, nullable=False),
        sa.Column("name", sa.String(50)),
        sa.Column("first_limit_time", sa.String(10)),
        sa.Column("last_limit_time", sa.String(10)),
        sa.Column("open_board_count", sa.Integer, server_default="0"),
        sa.Column("seal_amount", sa.Float),
        sa.Column("seal_volume", sa.Integer),
        sa.Column("limit_type", sa.String(10)),
        sa.Column("board_count", sa.Integer, server_default="1"),
        sa.Column("is_limit_up", sa.Integer, server_default="1"),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.UniqueConstraint("code", "date", name="uq_limit_up"),
        comment="涨停板池",
    )

    # concept_heat
    op.create_table(
        "concept_heat",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("date", sa.Date, nullable=False),
        sa.Column("concept_name", sa.String(100), nullable=False),
        sa.Column("hot_score", sa.Float, server_default="0"),
        sa.Column("limit_up_count", sa.Integer, server_default="0"),
        sa.Column("board_count", sa.Integer, server_default="0"),
        sa.Column("total_amount", sa.Float, server_default="0"),
        sa.Column("avg_change_pct", sa.Float, server_default="0"),
        sa.Column("leader_stock", sa.String(10)),
        sa.Column("leader_name", sa.String(50)),
        sa.Column("rank", sa.Integer),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.UniqueConstraint("date", "concept_name", name="uq_concept_heat"),
        comment="题材热度排名",
    )

    # strategy_result
    op.create_table(
        "strategy_result",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("date", sa.Date, nullable=False),
        sa.Column("code", sa.String(10), nullable=False, index=True),
        sa.Column("name", sa.String(50)),
        sa.Column("strategy_type", sa.String(50)),
        sa.Column("score", sa.Float, server_default="0"),
        sa.Column("rank", sa.Integer),
        sa.Column("reason", sa.Text),
        sa.Column("detail", sa.JSON),
        sa.Column("expected_level", sa.String(10)),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        comment="选股策略结果",
    )

    # trade_record
    op.create_table(
        "trade_record",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(10), nullable=False, index=True),
        sa.Column("name", sa.String(50)),
        sa.Column("trade_type", sa.String(10)),
        sa.Column("trade_date", sa.Date),
        sa.Column("trade_time", sa.String(10)),
        sa.Column("price", sa.Float),
        sa.Column("volume", sa.Integer),
        sa.Column("amount", sa.Float),
        sa.Column("status", sa.String(20)),
        sa.Column("order_id", sa.String(100)),
        sa.Column("is_simulation", sa.Integer, server_default="1"),
        sa.Column("reason", sa.Text),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        comment="交易记录",
    )

    # backtest_result
    op.create_table(
        "backtest_result",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("strategy_name", sa.String(100)),
        sa.Column("start_date", sa.Date),
        sa.Column("end_date", sa.Date),
        sa.Column("total_trades", sa.Integer, server_default="0"),
        sa.Column("win_rate", sa.Float),
        sa.Column("profit_factor", sa.Float),
        sa.Column("total_return", sa.Float),
        sa.Column("annual_return", sa.Float),
        sa.Column("max_drawdown", sa.Float),
        sa.Column("sharpe_ratio", sa.Float),
        sa.Column("detail", sa.JSON),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        comment="回测结果",
    )

    # Indexes
    op.create_index("idx_daily_kline_date", "daily_kline", ["trade_date"])
    op.create_index("idx_limit_up_date", "limit_up_pool", ["date"])
    op.create_index("idx_concept_heat_date", "concept_heat", ["date"])
    op.create_index("idx_strategy_date_type", "strategy_result", ["date", "strategy_type"])


def downgrade() -> None:
    op.drop_table("backtest_result")
    op.drop_table("trade_record")
    op.drop_table("strategy_result")
    op.drop_table("concept_heat")
    op.drop_table("limit_up_pool")
    op.drop_table("tick_data")
    op.drop_table("minute_kline")
    op.drop_table("daily_kline")
    op.drop_table("stock_basic")
