"""工具函数"""
from datetime import date, datetime, time, timedelta

# A股交易时间段
MORNING_START = time(9, 30)
MORNING_END = time(11, 30)
AFTERNOON_START = time(13, 0)
AFTERNOON_END = time(15, 0)

# 竞价时间段
AUCTION_START = time(9, 15)
AUCTION_END = time(9, 25)


def is_trading_time() -> bool:
    """判断是否为交易时间"""
    now = datetime.now().time()
    if MORNING_START <= now <= MORNING_END:
        return True
    if AFTERNOON_START <= now <= AFTERNOON_END:
        return True
    return False


def is_auction_time() -> bool:
    """判断是否为竞价时间"""
    now = datetime.now().time()
    return AUCTION_START <= now <= AUCTION_END


def is_trade_date(d: date = None) -> bool:
    """判断是否为交易日"""
    if d is None:
        d = date.today()
    return d.weekday() < 5  # 周一至周五


def get_latest_trade_date(d: date = None) -> date:
    """获取最近的交易日"""
    if d is None:
        d = date.today()
    while not is_trade_date(d):
        d -= timedelta(days=1)
    return d


def format_money(amount: float) -> str:
    """格式化金额显示"""
    if amount >= 100_000_000:
        return f"{amount / 100_000_000:.2f}亿"
    elif amount >= 10_000:
        return f"{amount / 10_000:.2f}万"
    else:
        return f"{amount:.2f}"
