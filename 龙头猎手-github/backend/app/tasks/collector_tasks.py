"""Celery任务 - 数据采集"""
from datetime import date, datetime
from app.celery_app import celery_app
from app.collectors.daily_collector import DailyCollector
from app.collectors.minute_collector import MinuteCollector
from app.collectors.limit_up_collector import LimitUpCollector
from app.collectors.concept_collector import ConceptCollector
import logging

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3)
def collect_daily_kline(self):
    """日线采集任务 - 每天16:00执行"""
    try:
        collector = DailyCollector()
        records = collector.collect()
        collector.save_to_db(records)
        return {"status": "success", "count": len(records)}
    except Exception as e:
        logger.error(f"日线采集任务失败: {e}")
        self.retry(countdown=300)
        return {"status": "failed", "error": str(e)}


@celery_app.task(bind=True)
def collect_minute_kline(self):
    """分钟线采集任务 - 每分钟执行"""
    try:
        collector = MinuteCollector()
        records = collector.collect()
        collector.save_to_db(records)
        return {"status": "success", "count": len(records)}
    except Exception as e:
        logger.error(f"分钟线采集任务失败: {e}")
        return {"status": "failed", "error": str(e)}


@celery_app.task(bind=True)
def collect_limit_up(self):
    """涨停数据采集 - 每分钟执行（盘中）"""
    try:
        collector = LimitUpCollector()
        records = collector.collect()
        collector.save_to_db(records)
        return {"status": "success", "count": len(records)}
    except Exception as e:
        logger.error(f"涨停采集任务失败: {e}")
        return {"status": "failed", "error": str(e)}


@celery_app.task(bind=True)
def collect_concepts(self):
    """题材数据采集"""
    try:
        collector = ConceptCollector()
        collector.update_stock_concepts()
        return {"status": "success"}
    except Exception as e:
        logger.error(f"题材采集任务失败: {e}")
        return {"status": "failed", "error": str(e)}
