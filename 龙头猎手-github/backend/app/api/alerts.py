"""预警API"""
from fastapi import APIRouter, Depends, Query
from datetime import date
from typing import Optional
from app.services.alert_service import AlertService

router = APIRouter()
alert_service = AlertService()


@router.post("/send-summary")
def send_daily_summary(trade_date: Optional[str] = None):
    """推送每日选股总结"""
    d = date.fromisoformat(trade_date) if trade_date else date.today()
    summary = alert_service.get_daily_summary(d)
    alert_service.broadcast("📊 每日选股总结", summary)
    return {"status": "sent", "content": summary}
