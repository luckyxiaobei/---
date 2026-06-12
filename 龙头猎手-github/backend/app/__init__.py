"""应用初始化"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import market, stocks, concepts, strategy, backtest, alerts, trading, intraday
from app.config import settings
import asyncio
import logging

logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="A股短线情绪量化系统 - 一进二龙头猎手",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(market.router, prefix="/api/market", tags=["市场"])
app.include_router(stocks.router, prefix="/api/stocks", tags=["股票"])
app.include_router(concepts.router, prefix="/api/concepts", tags=["题材"])
app.include_router(strategy.router, prefix="/api/strategy", tags=["策略"])
app.include_router(backtest.router, prefix="/api/backtest", tags=["回测"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["预警"])
app.include_router(trading.router, prefix="/api/trading", tags=["交易"])
app.include_router(intraday.router, prefix="/api", tags=["盘中监控"])


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}


# ─── 盘中监控: 自动轮询 ───

@app.on_event("startup")
async def start_intraday_monitor():
    monitor = intraday.monitor
    try:
        count = monitor.load_yesterday_limit_up_pool()
        logger.info("盘中监控池已加载: %d 只股票" % count)
    except Exception as e:
        logger.warning("盘中监控池加载失败(可能在非交易日): %s" % e)

    try:
        asyncio.create_task(monitor.start_polling())
        logger.info("盘中监控轮询已启动 (每 %.1fs)" % 1.2)
    except Exception as e:
        logger.error("盘中监控轮询启动失败: %s" % e)


@app.on_event("shutdown")
async def stop_intraday_monitor():
    try:
        await intraday.monitor.stop_polling()
        logger.info("盘中监控轮询已停止")
    except Exception as e:
        logger.error("盘中监控停止失败: %s" % e)
