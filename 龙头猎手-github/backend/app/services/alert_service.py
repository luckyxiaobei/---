"""预警服务 - 实时推送预警"""
from datetime import date, datetime, time
from typing import List, Dict, Optional, Callable
from app.database import SessionLocal
from app.models.strategy import StrategyResult
import logging
import json
import requests

logger = logging.getLogger(__name__)


class AlertService:
    """实时预警推送服务
    时间线:
    09:15 竞价预警
    09:25 弱转强预警
    09:30 开盘预警
    09:35 半路预警
    """

    def __init__(self):
        self.channels = []

    def send_wechat(self, title: str, content: str, webhook_url: str = "") -> bool:
        """企业微信机器人推送"""
        from app.config import settings
        url = webhook_url or settings.WECHAT_WEBHOOK_URL
        if not url:
            return False
        try:
            data = {
                "msgtype": "markdown",
                "markdown": {
                    "content": f"## {title}\n{content}"
                }
            }
            resp = requests.post(url, json=data, timeout=5)
            return resp.status_code == 200
        except Exception as e:
            logger.error(f"企业微信推送失败: {e}")
            return False

    def send_telegram(self, title: str, content: str) -> bool:
        """Telegram Bot推送"""
        from app.config import settings
        token = settings.TELEGRAM_BOT_TOKEN
        chat_id = settings.TELEGRAM_CHAT_ID
        if not token or not chat_id:
            return False
        try:
            text = f"*{title}*\n\n{content}"
            url = f"https://api.telegram.org/bot{token}/sendMessage"
            data = {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}
            resp = requests.post(url, json=data, timeout=5)
            return resp.status_code == 200
        except Exception as e:
            logger.error(f"Telegram推送失败: {e}")
            return False

    def send_dingtalk(self, title: str, content: str) -> bool:
        """钉钉机器人推送"""
        from app.config import settings
        url = settings.DINGTALK_WEBHOOK_URL
        if not url:
            return False
        try:
            data = {
                "msgtype": "markdown",
                "markdown": {
                    "title": title,
                    "text": f"# {title}\n{content}"
                }
            }
            resp = requests.post(url, json=data, timeout=5)
            return resp.status_code == 200
        except Exception as e:
            logger.error(f"钉钉推送失败: {e}")
            return False

    def broadcast(self, title: str, content: str):
        """全渠道推送"""
        results = {}
        results["wechat"] = self.send_wechat(title, content)
        results["telegram"] = self.send_telegram(title, content)
        results["dingtalk"] = self.send_dingtalk(title, content)
        return results

    def alert_auction(self, candidates: List[Dict]):
        """09:15 竞价预警"""
        title = "🔔 竞价预警"
        content = "竞价阶段重点关注:\n\n"
        for c in candidates[:5]:
            content += (
                f"- {c.get('name', '')}({c.get('code', '')})\n"
                f"  竞价金额: {c.get('auction_amount', 0):.0f}\n"
                f"  预期: {c.get('expected_level', 'C')}\n\n"
            )
        self.broadcast(title, content)

    def alert_weak_to_strong(self, candidates: List[Dict]):
        """09:25 弱转强预警"""
        title = "⚡ 弱转强预警"
        content = "竞价转强信号:\n\n"
        for c in candidates[:5]:
            content += (
                f"- {c.get('name', '')}({c.get('code', '')})\n"
                f"  评分: {c.get('score', 0)}\n"
                f"  高开: {c.get('open_pct', 0)}%\n\n"
            )
        self.broadcast(title, content)

    def alert_open(self, candidates: List[Dict]):
        """09:30 开盘预警"""
        title = "🚀 开盘预警"
        content = "开盘重点关注:\n\n"
        for c in candidates[:5]:
            content += (
                f"- {c.get('name', '')}({c.get('code', '')})\n"
                f"  评分: {c.get('score', 0)}\n"
                f"  题材: {c.get('concept', '')[:20]}\n\n"
            )
        self.broadcast(title, content)

    def alert_semi_road(self, candidates: List[Dict]):
        """09:35 半路预警"""
        title = "🏃 半路预警"
        content = "盘中发现信号:\n\n"
        for c in candidates[:3]:
            content += (
                f"- {c.get('name', '')}({c.get('code', '')})\n"
                f"  评分: {c.get('score', 0)}\n\n"
            )
        self.broadcast(title, content)

    def get_daily_summary(self, trade_date: Optional[date] = None) -> str:
        """生成每日盘面总结"""
        if trade_date is None:
            trade_date = date.today()

        db = SessionLocal()
        try:
            results = db.query(StrategyResult).filter(
                StrategyResult.date == trade_date,
                StrategyResult.strategy_type == "first_to_second",
            ).order_by(StrategyResult.rank).limit(10).all()
        finally:
            db.close()

        if not results:
            return "今日无选股结果"

        content = f"📊 {trade_date} 一进二选股结果\n\n"
        for r in results[:10]:
            content += (
                f"{r.rank}. {r.name}({r.code}) 评分:{r.score} 等级:{r.expected_level}\n"
                f"   {r.reason[:50]}...\n\n"
            )
        return content
