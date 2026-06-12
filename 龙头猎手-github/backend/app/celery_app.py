"""Celery任务配置"""
from celery import Celery
from app.config import settings
from celery.schedules import crontab

celery_app = Celery(
    "dragon_hunter",
    broker=settings.rabbitmq_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

# 自动发现任务
celery_app.autodiscover_tasks(["app.tasks"])

# 定时任务调度
celery_app.conf.beat_schedule = {
    # ── 数据采集 ──
    "collect-daily-kline": {
        "task": "app.tasks.collector_tasks.collect_daily_kline",
        "schedule": crontab(hour=16, minute=0),
        "options": {"queue": "celery"},
    },
    "collect-minute-kline": {
        "task": "app.tasks.collector_tasks.collect_minute_kline",
        "schedule": crontab(minute="*"),
        "options": {"queue": "celery"},
    },
    "collect-limit-up": {
        "task": "app.tasks.collector_tasks.collect_limit_up",
        "schedule": crontab(minute="*"),
        "options": {"queue": "celery"},
    },
    "collect-concepts": {
        "task": "app.tasks.collector_tasks.collect_concepts",
        "schedule": crontab(minute="*/5"),
        "options": {"queue": "celery"},
    },
    # ── 策略执行 ──
    "run-daily-strategy": {
        "task": "app.tasks.strategy_tasks.run_daily_strategy",
        "schedule": crontab(hour=16, minute=30),
        "options": {"queue": "celery"},
    },
    "send-evening-summary": {
        "task": "app.tasks.strategy_tasks.send_evening_summary",
        "schedule": crontab(hour=17, minute=0),
        "options": {"queue": "celery"},
    },
    # ── 盘前预警 ──
    "run-auction-alert": {
        "task": "app.tasks.strategy_tasks.run_auction_alert",
        "schedule": crontab(hour=9, minute=15),
        "options": {"queue": "celery"},
    },
    "run-weak-to-strong-alert": {
        "task": "app.tasks.strategy_tasks.run_weak_to_strong_alert",
        "schedule": crontab(hour=9, minute=25),
        "options": {"queue": "celery"},
    },
    "run-open-alert": {
        "task": "app.tasks.strategy_tasks.run_open_alert",
        "schedule": crontab(hour=9, minute=30),
        "options": {"queue": "celery"},
    },
}