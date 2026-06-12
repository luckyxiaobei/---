"""Celery任务 - 策略执行"""
from datetime import date
from app.celery_app import celery_app
from app.services.scoring import ScoringService
from app.services.alert_service import AlertService
import logging

logger = logging.getLogger(__name__)


@celery_app.task(bind=True)
def run_daily_strategy(self):
    """每日收盘后运行策略 - 16:30执行"""
    try:
        service = ScoringService()
        results = service.run_all()
        return {"status": "success", "results": results}
    except Exception as e:
        logger.error(f"策略任务失败: {e}")
        return {"status": "failed", "error": str(e)}


@celery_app.task(bind=True)
def send_evening_summary(self):
    """晚间推送选股总结 - 17:00"""
    try:
        service = AlertService()
        summary = service.get_daily_summary()
        service.broadcast("📊 每日选股总结", summary)
        return {"status": "sent"}
    except Exception as e:
        logger.error(f"推送任务失败: {e}")
        return {"status": "failed", "error": str(e)}


@celery_app.task(bind=True)
def run_auction_alert(self):
    """09:15 竞价预警"""
    try:
        service = AlertService()
        # 获取竞价数据并推送
        service.alert_auction([])
        return {"status": "success"}
    except Exception as e:
        return {"status": "failed", "error": str(e)}


@celery_app.task(bind=True)
def run_weak_to_strong_alert(self):
    """09:25 弱转强预警"""
    try:
        from app.services.weak_to_strong import WeakToStrongModel
        model = WeakToStrongModel()
        results = model.run_analysis()
        service = AlertService()
        service.alert_weak_to_strong(results)
        return {"status": "success"}
    except Exception as e:
        return {"status": "failed", "error": str(e)}


@celery_app.task(bind=True)
def run_open_alert(self):
    """09:30 开盘预警"""
    try:
        service = AlertService()
        from app.models.strategy import StrategyResult
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            results = db.query(StrategyResult).filter(
                StrategyResult.date == date.today(),
                StrategyResult.strategy_type == "first_to_second",
            ).order_by(StrategyResult.score.desc()).limit(10).all()
            service.alert_open([
                {"name": r.name, "code": r.code, "score": r.score,
                 "expected_level": r.expected_level, "concept": r.reason[:20]}
                for r in results
            ])
        finally:
            db.close()
        return {"status": "success"}
    except Exception as e:
        return {"status": "failed", "error": str(e)}
