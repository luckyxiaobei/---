"""QMT交易API"""
from fastapi import APIRouter, Depends, Query
from datetime import date
from typing import Optional
from app.services.qmt_trader import QMTTrader

router = APIRouter()


@router.get("/status")
def get_status():
    """获取QMT连接状态"""
    trader = QMTTrader()
    connected = trader.connect()
    if connected:
        balance = trader.get_balance()
        positions = trader.get_positions()
        trader.disconnect()
        return {
            "connected": True,
            "balance": balance,
            "positions": positions,
        }
    return {"connected": False, "error": "QMT未连接"}


@router.get("/positions")
def get_positions():
    """获取持仓"""
    trader = QMTTrader()
    if trader.connect():
        positions = trader.get_positions()
        trader.disconnect()
        return {"positions": positions}
    return {"error": "QMT未连接"}


@router.post("/buy")
def buy_stock(code: str, price: float, volume: int):
    """买入"""
    trader = QMTTrader()
    if trader.connect():
        passed, reason = trader.check_risk_control(code, price, volume)
        if not passed:
            return {"status": "rejected", "reason": reason}
        order_id = trader.place_order(code, price, volume, "buy")
        trader.disconnect()
        return {"status": "submitted" if order_id else "failed", "order_id": order_id}
    return {"error": "QMT未连接"}


@router.post("/sell")
def sell_stock(code: str, price: float, volume: int):
    """卖出"""
    trader = QMTTrader()
    if trader.connect():
        order_id = trader.place_order(code, price, volume, "sell")
        trader.disconnect()
        return {"status": "submitted" if order_id else "failed", "order_id": order_id}
    return {"error": "QMT未连接"}


@router.post("/cancel")
def cancel_order(order_id: str):
    """撤单"""
    trader = QMTTrader()
    if trader.connect():
        success = trader.cancel_order(order_id)
        trader.disconnect()
        return {"status": "cancelled" if success else "failed"}
    return {"error": "QMT未连接"}


@router.get("/stop-loss-check")
def check_stop_loss():
    """执行止损检查"""
    trader = QMTTrader()
    if trader.connect():
        results = trader.auto_stop_loss()
        trader.disconnect()
        return {"stop_loss_executed": results}
    return {"error": "QMT未连接"}
