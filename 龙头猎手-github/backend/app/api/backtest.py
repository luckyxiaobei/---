"""??API"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import date
from typing import Optional
from app.database import get_db
from app.services.backtest_engine import BacktestEngine

router = APIRouter()


@router.post("/run")
def run_backtest(
    start_date: str = Query("2024-01-01"),
    end_date: str = Query("2025-12-31"),
    initial_capital: float = Query(100000.0),
):
    """????"""
    engine = BacktestEngine(initial_capital)
    result = engine.run_backtest(
        date.fromisoformat(start_date),
        date.fromisoformat(end_date),
    )
    return {"status": "success", "result": result}


@router.get("/history")
def get_backtest_history(db: Session = Depends(get_db)):
    """??????"""
    from app.models.strategy import BacktestResult

    results = db.query(BacktestResult).order_by(desc(BacktestResult.created_at)).limit(20).all()
    return [
        {
            "id": r.id,
            "strategy": r.strategy_name,
            "start_date": r.start_date.isoformat() if r.start_date else "",
            "end_date": r.end_date.isoformat() if r.end_date else "",
            "win_rate": r.win_rate,
            "total_return": r.total_return,
            "max_drawdown": r.max_drawdown,
            "sharpe_ratio": r.sharpe_ratio,
            "total_trades": r.total_trades,
        }
        for r in results
    ]
