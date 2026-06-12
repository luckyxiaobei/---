# Celery Beat 定时任务配置
from datetime import timedelta
from app.celery_app import celery_app

celery_app.conf.beat_schedule = {
    # ─── 日线采集 (每天16:00) ───
    "collect-daily-kline": {
        "task": "app.tasks.collector_tasks.collect_daily_kline",
        "schedule": timedelta(hours=24),
        "args": (),
    },

    # ─── 涨停数据 (每天15:10收盘后) ───
    "collect-limit-up": {
        "task": "app.tasks.collector_tasks.collect_limit_up",
        "schedule": timedelta(hours=24),
        "args": (),
    },

    # ─── 策略运行 (每天16:30) ───
    "run-daily-strategy": {
        "task": "app.tasks.strategy_tasks.run_daily_strategy",
        "schedule": timedelta(hours=24),
        "args": (),
    },

    # ─── 晚间推送 (每天17:00) ───
    "send-evening-summary": {
        "task": "app.tasks.strategy_tasks.send_evening_summary",
        "schedule": timedelta(hours=24),
        "args": (),
    },

    # ─── 竞价预警 (09:15) ───
    "auction-alert": {
        "task": "app.tasks.strategy_tasks.run_auction_alert",
        "schedule": timedelta(hours=24),
        "args": (),
    },

    # ─── 弱转强预警 (09:25) ───
    "weak-to-strong-alert": {
        "task": "app.tasks.strategy_tasks.run_weak_to_strong_alert",
        "schedule": timedelta(hours=24),
        "args": (),
    },

    # ─── 开盘预警 (09:30) ───
    "open-alert": {
        "task": "app.tasks.strategy_tasks.run_open_alert",
        "schedule": timedelta(hours=24),
        "args": (),
    },
}
