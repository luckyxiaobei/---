"""盘中实时监控API
包含WebSocket推送+REST查询
"""
from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from typing import Dict, List, Any, Optional
import asyncio
import json
import logging
from datetime import datetime, date

from app.services.intraday_monitor import IntradayMonitor, IntradayAlert
from app.models.intraday import IntradayAlertRecord, IntradaySnapshot
from app.database import SessionLocal

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/intraday", tags=["盘中监控"])

# ===== 全局监控服务实例 =====
monitor = IntradayMonitor()


# ===== WebSocket连接管理 =====

class ConnectionManager:
    """WebSocket连接管理器"""
    def __init__(self):
        self._connections: List[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self._connections.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self._connections:
            self._connections.remove(ws)

    async def broadcast(self, event_type: str, data: Any):
        """广播消息到所有连接"""
        msg = json.dumps({"type": event_type, "data": data}, ensure_ascii=False, default=str)
        stale = []
        for ws in self._connections:
            try:
                await ws.send_text(msg)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self.disconnect(ws)


ws_manager = ConnectionManager()


def _monitor_callback(event_type: str, data: Any):
    """监控事件回调 -> 转发到WebSocket"""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            asyncio.ensure_future(ws_manager.broadcast(event_type, data))
    except RuntimeError:
        pass  # 没有事件循环时忽略


# 注册回调
monitor.register_callback(_monitor_callback)


# ===== WebSocket端点 =====

@router.websocket("/ws")
async def intraday_websocket(websocket: WebSocket):
    """实时监控WebSocket"""
    await ws_manager.connect(websocket)
    try:
        # 连接后立即推送全量状态
        stocks_data = monitor.get_monitored_stocks()
        await websocket.send_text(json.dumps({
            "type": "init",
            "data": {
                "stocks": list(stocks_data.values()),
                "alerts": monitor.get_recent_alerts(50),
                "stats": monitor.debug_report(),
            }
        }, ensure_ascii=False, default=str))

        # 保持连接
        while True:
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                action = msg.get("action", "")
                if action == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))
                elif action == "get_stock_detail":
                    code = msg.get("code", "")
                    stocks = monitor.get_monitored_stocks()
                    if code in stocks:
                        await websocket.send_text(json.dumps({
                            "type": "stock_detail",
                            "data": stocks[code]
                        }, ensure_ascii=False, default=str))
                elif action == "get_strong_signals":
                    signals = monitor.get_strong_buy_signals()
                    await websocket.send_text(json.dumps({
                        "type": "strong_signals",
                        "data": signals
                    }, ensure_ascii=False, default=str))
            except json.JSONDecodeError:
                pass

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket异常: {e}")
        ws_manager.disconnect(websocket)


# ===== REST API端点 =====

@router.get("/monitor")
def get_monitored_stocks(
    only_detected: bool = Query(False, description="只返回有检测信号的"),
    strong_only: bool = Query(False, description="只返回强烈推荐的"),
):
    """获取所有监控股票状态"""
    stocks = list(monitor.get_monitored_stocks().values())

    if strong_only:
        stocks = [s for s in stocks if s.get("buy_signal") and s["buy_signal"].get("is_strong_recommend")]
    elif only_detected:
        stocks = [s for s in stocks if s.get("buy_signal")]

    # 按买入信号评分排序
    stocks.sort(
        key=lambda x: (x.get("buy_signal") or {}).get("total_score", 0) if x.get("buy_signal") else 0,
        reverse=True,
    )

    return {
        "count": len(stocks),
        "stocks": stocks,
        "stats": monitor.debug_report(),
    }


@router.get("/alerts")
def get_alerts(limit: int = Query(50, le=200)):
    """获取最近预警"""
    return {"alerts": monitor.get_recent_alerts(limit)}


@router.get("/signals/strong")
def get_strong_signals():
    """获取强烈推荐买入的信号"""
    signals = monitor.get_strong_buy_signals()
    return {"count": len(signals), "signals": signals}


@router.post("/load-pool")
def load_pool(trade_date: Optional[str] = None):
    """加载昨日涨停梯队到监控池"""
    if trade_date:
        d = datetime.strptime(trade_date, "%Y%m%d").date()
    else:
        d = date.today()
    count = monitor.load_yesterday_limit_up_pool(d)
    return {"status": "ok", "loaded_count": count}


@router.get("/report")
def get_debug_report():
    """获取监控状态报告"""
    return monitor.debug_report()


@router.post("/reset")
def reset_monitor():
    """重置监控状态"""
    monitor.buy_signal_engine.clear_cooldown()
    monitor._alert_history.clear()
    monitor.stats = {"rapid_rise_count": 0, "tier_change_count": 0,
                     "sector_link_count": 0, "large_order_count": 0,
                     "buy_signal_count": 0}
    return {"status": "ok"}
