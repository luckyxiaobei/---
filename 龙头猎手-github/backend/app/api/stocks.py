"""????API"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import date
from typing import Optional
from app.database import get_db

router = APIRouter()


@router.get("/list")
def get_stock_list(
    industry: Optional[str] = None,
    market: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """??????"""
    from app.models.stock import StockBasic
    query = db.query(StockBasic).filter(StockBasic.is_active == 1)
    if industry:
        query = query.filter(StockBasic.industry == industry)
    if market:
        query = query.filter(StockBasic.market == market)
    stocks = query.limit(100).all()
    return [
        {"code": s.code, "name": s.name, "industry": s.industry,
         "concept": s.concept, "market": s.market}
        for s in stocks
    ]


@router.get("/kline/{code}")
def get_stock_kline(
    code: str,
    start: Optional[str] = None,
    end: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """????K???"""
    from app.models.kline import DailyKline
    query = db.query(DailyKline).filter(DailyKline.code == code)
    if start:
        query = query.filter(DailyKline.trade_date >= date.fromisoformat(start))
    if end:
        query = query.filter(DailyKline.trade_date <= date.fromisoformat(end))
    klines = query.order_by(DailyKline.trade_date).limit(120).all()
    return [
        {
            "time": k.trade_date.isoformat(),
            "open": k.open,
            "high": k.high,
            "low": k.low,
            "close": k.close,
            "volume": k.volume,
            "amount": k.amount,
        }
        for k in klines
    ]
