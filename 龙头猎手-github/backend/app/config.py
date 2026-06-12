"""应用配置 - 支持环境变量覆盖"""
from pydantic_settings import BaseSettings
from typing import Optional, List
import os


class Settings(BaseSettings):
    # 应用
    APP_NAME: str = "一进二龙头猎手"
    APP_VERSION: str = "1.0.0"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_DEBUG: bool = False
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8000"]

    # 数据库
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "dragon_hunter"
    POSTGRES_USER: str = "dragon"
    POSTGRES_PASSWORD: str = "dragon_hunter_2026"
    DATABASE_URL: str = ""

    @property
    def db_url(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # 异步数据库URL
    @property
    def async_db_url(self) -> str:
        return self.db_url.replace("postgresql://", "postgresql+asyncpg://")

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    REDIS_URL: str = ""

    @property
    def redis_url(self) -> str:
        if self.REDIS_URL:
            return self.REDIS_URL
        return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/0"

    # RabbitMQ
    RABBITMQ_HOST: str = "localhost"
    RABBITMQ_PORT: int = 5672
    RABBITMQ_USER: str = "dragon"
    RABBITMQ_PASS: str = "dragon_hunter_2026"
    RABBITMQ_URL: str = ""

    @property
    def rabbitmq_url(self) -> str:
        if self.RABBITMQ_URL:
            return self.RABBITMQ_URL
        return (
            f"amqp://{self.RABBITMQ_USER}:{self.RABBITMQ_PASS}"
            f"@{self.RABBITMQ_HOST}:{self.RABBITMQ_PORT}/"
        )

    # Tushare
    TUSHARE_TOKEN: Optional[str] = None

    # xtquant / QMT
    XTOKEN_PATH: Optional[str] = None
    QMT_ACCOUNT_ID: Optional[str] = None

    # 推送
    WECHAT_WEBHOOK_URL: Optional[str] = None
    TELEGRAM_BOT_TOKEN: Optional[str] = None
    TELEGRAM_CHAT_ID: Optional[str] = None
    DINGTALK_WEBHOOK_URL: Optional[str] = None
    EMAIL_SMTP_HOST: Optional[str] = None
    EMAIL_SMTP_PORT: int = 465
    EMAIL_USER: Optional[str] = None
    EMAIL_PASS: Optional[str] = None
    EMAIL_TO: Optional[str] = None

    # 策略
    INITIAL_CAPITAL: float = 100000.0
    MAX_POSITION_SIZE: float = 0.2
    STOP_LOSS_PCT: float = 0.05
    TAKE_PROFIT_PCT: float = 0.08

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
