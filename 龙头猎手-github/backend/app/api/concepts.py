"""??API"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import date
from typing import Optional
from app.database import get_db

router = APIRouter()


@router.get("/heat")
def get_concept_heat(
    top_n: int = Query(10, description="????"),
    trade_date: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """???????"""
    from app.models.concept import ConceptHeat

    d = date.fromisoformat(trade_date) if trade_date else date.today()
    concepts = db.query(ConceptHeat).filter(
        ConceptHeat.date == d
    ).order_by(ConceptHeat.rank).limit(top_n).all()

    return [
        {
            "rank": c.rank,
            "name": c.concept_name,
            "score": c.hot_score,
            "limit_up_count": c.limit_up_count,
            "board_count": c.board_count,
            "leader_stock": c.leader_stock,
            "leader_name": c.leader_name,
        }
        for c in concepts
    ]


@router.get("/stocks/{concept_name}")
def get_concept_stocks(concept_name: str, db: Session = Depends(get_db)):
    """????????"""
    from app.models.stock import StockBasic

    stocks = db.query(StockBasic).filter(
        StockBasic.concept.contains(concept_name),
        StockBasic.is_active == 1,
    ).all()
    return [
        {"code": s.code, "name": s.name}
        for s in stocks
    ]
