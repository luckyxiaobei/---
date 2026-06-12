"""??API"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import date
from typing import Optional
from app.database import get_db
from app.services.scoring import ScoringService
from app.services.first_to_second import FirstToSecondEngine
from app.services.weak_to_strong import WeakToStrongModel
from app.services.dragon_identification import DragonIdentificationSystem

router = APIRouter()


@router.get("/first-to-second")
def get_first_to_second(
    trade_date: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """?????????"""
    from app.models.strategy import StrategyResult

    d = date.fromisoformat(trade_date) if trade_date else date.today()
    results = db.query(StrategyResult).filter(
        StrategyResult.date == d,
        StrategyResult.strategy_type == "first_to_second",
    ).order_by(StrategyResult.rank).all()

    return [
        {
            "rank": r.rank,
            "code": r.code,
            "name": r.name,
            "score": r.score,
            "level": r.expected_level,
            "reason": r.reason,
        }
        for r in results
    ]


@router.get("/weak-to-strong")
def get_weak_to_strong(
    trade_date: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """???????"""
    from app.models.strategy import StrategyResult

    d = date.fromisoformat(trade_date) if trade_date else date.today()
    results = db.query(StrategyResult).filter(
        StrategyResult.date == d,
        StrategyResult.strategy_type == "weak_to_strong",
    ).order_by(StrategyResult.rank).all()

    return [
        {
            "rank": r.rank,
            "code": r.code,
            "name": r.name,
            "score": r.score,
            "level": r.expected_level,
            "detail": r.detail,
        }
        for r in results
    ]


@router.get("/dragons")
def get_dragons(
    trade_date: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """????????"""
    from app.models.strategy import StrategyResult

    d = date.fromisoformat(trade_date) if trade_date else date.today()
    results = db.query(StrategyResult).filter(
        StrategyResult.date == d,
        StrategyResult.strategy_type == "dragon",
    ).order_by(StrategyResult.rank).all()

    return [
        {
            "rank": r.rank,
            "code": r.code,
            "name": r.name,
            "score": r.score,
            "level": r.expected_level,
            "reason": r.reason,
        }
        for r in results
    ]


@router.post("/run-all")
def run_all_strategies():
    """??????"""
    service = ScoringService()
    results = service.run_all()
    return {"status": "success", "results": results}
