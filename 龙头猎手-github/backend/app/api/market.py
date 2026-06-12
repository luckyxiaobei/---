"""市场分析API"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from datetime import date, datetime, timedelta
from typing import Optional, List, Dict, Any
from app.database import get_db
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/pulse")
def get_market_pulse(trade_date: Optional[str] = None, db: Session = Depends(get_db)):
    """市场情绪脉搏"""
    from app.models.concept import LimitUpPool

    if trade_date:
        d = date.fromisoformat(trade_date)
    else:
        d = date.today()

    limit_ups = db.query(LimitUpPool).filter(
        LimitUpPool.date == d, LimitUpPool.is_limit_up == 1
    ).count()

    board_counts = db.query(
        LimitUpPool.board_count, func.count(LimitUpPool.id)
    ).filter(
        LimitUpPool.date == d, LimitUpPool.is_limit_up == 1
    ).group_by(LimitUpPool.board_count).all()

    total_boards = sum(cnt for _, cnt in board_counts)
    multi_boards = sum(cnt for bc, cnt in board_counts if bc >= 2)

    open_board_count = db.query(LimitUpPool).filter(
        LimitUpPool.date == d, LimitUpPool.open_board_count > 0,
    ).count()
    open_board_rate = round(open_board_count / max(1, limit_ups) * 100, 2)

    # 多维情绪评分（满分100）
    # 1. 涨停数得分 (0-40): 按当天涨停数量评估
    limitup_score = min(40, limit_ups * 0.3)
    # 2. 连板率得分 (0-30): 连板股票占比越高越好
    multi_ratio = multi_boards / max(1, limit_ups) * 100
    multi_score = min(30, multi_ratio * 1.5)
    # 3. 炸板率扣分 (0-20): 炸板率越高越差
    open_penalty = max(0, 20 - open_board_rate * 0.3)
    # 4. 连板高度加分 (0-10): 最高板越高越好
    max_board = max([bc for bc, _ in board_counts] + [0])
    height_bonus = min(10, max_board * 2)

    emotion_score = round(min(100, limitup_score + multi_score + open_penalty + height_bonus), 1)

    if emotion_score >= 75:
        market_temp = "热"
    elif emotion_score >= 50:
        market_temp = "常温"
    elif emotion_score >= 30:
        market_temp = "冷"
    else:
        market_temp = "冰"

    return {
        "date": d.isoformat(),
        "limit_up_count": limit_ups,
        "limit_down_count": 0,
        "total_board_count": total_boards,
        "multi_board_count": multi_boards,
        "open_board_rate": open_board_rate,
        "multi_board_rate": round(multi_ratio, 1),
        "max_board_count": max_board,
        "emotion_score": emotion_score,
        "market_temp": market_temp,
    }


@router.get("/board-ladder")
def get_board_ladder(trade_date: Optional[str] = None, db: Session = Depends(get_db)):
    """连板梯队"""
    from app.models.concept import LimitUpPool
    from app.models.kline import DailyKline

    if trade_date:
        d = date.fromisoformat(trade_date)
    else:
        d = date.today()

    stocks = db.query(LimitUpPool).filter(
        LimitUpPool.date == d,
        LimitUpPool.is_limit_up == 1,
    ).order_by(desc(LimitUpPool.board_count), LimitUpPool.first_limit_time).all()

    ladder: Dict[int, List[Dict]] = {}
    for s in stocks:
        level = s.board_count or 1
        if level not in ladder:
            ladder[level] = []
        ladder[level].append({
            "code": s.code,
            "name": s.name,
            "board_count": level,
            "first_limit_time": s.first_limit_time or "",
            "seal_amount": s.seal_amount or 0,
            "open_board_count": s.open_board_count or 0,
            "limit_type": s.limit_type or "",
        })

    result = []
    for level in sorted(ladder.keys(), reverse=True):
        result.append({
            "level": level,
            "stocks": ladder[level],
        })

    return result


@router.get("/limit-up-list")
def get_limit_up_list(trade_date: Optional[str] = None, db: Session = Depends(get_db)):
    """涨停列表（含过滤信息）"""
    from app.models.concept import LimitUpPool
    from app.models.kline import DailyKline
    from app.models.stock import StockBasic
    from sqlalchemy import and_

    if trade_date:
        d = date.fromisoformat(trade_date)
    else:
        d = date.today()
    yesterday = d - timedelta(days=1)

    stocks = db.query(LimitUpPool).filter(
        LimitUpPool.date == d,
        LimitUpPool.is_limit_up == 1,
    ).order_by(desc(LimitUpPool.board_count), LimitUpPool.first_limit_time).all()

    # 获取今日成交量
    today_volumes = {
        r.code: r
        for r in db.query(DailyKline).filter(DailyKline.trade_date == d).all()
    }
    yesterday_volumes = {
        r.code: r
        for r in db.query(DailyKline).filter(DailyKline.trade_date == yesterday).all()
    }

    # 获取股票基础信息
    stocks_info = {
        r.code: r
        for r in db.query(StockBasic).all()
    }

    result = []
    for s in stocks:
        info = stocks_info.get(s.code)
        today_k = today_volumes.get(s.code)
        yest_k = yesterday_volumes.get(s.code)

        # 判断缩量（今日量 < 昨日量 * 0.7）
        volume_shrink = False
        shrink_reason = ""
        if today_k and yest_k:
            vol_ratio = (today_k.volume or 0) / max(1, (yest_k.volume or 0))
            if vol_ratio < 0.7:
                volume_shrink = True
                shrink_reason = f"缩量{vol_ratio:.0%}"

        # 获取概念信息
        concept = (info.concept or "") if info else ""
        concept_tags = [c.strip() for c in concept.split(",") if c.strip()]

        # 判断板块效应
        # 有概念标签但当前数据不全时暂时标记为 True
        has_full_concept = len(concept_tags) > 0
        has_sector = has_full_concept
        # 如果概念数据为空（尚未采集到），暂时不排除，后续数据完善后自动生效
        if not has_sector and db.query(StockBasic).filter(StockBasic.concept.isnot(None), StockBasic.concept != "").count() < 100:
            has_sector = True  # 数据不全时暂时放行

        result.append({
            "code": s.code,
            "name": s.name,
            "board_count": s.board_count or 1,
            "first_limit_time": s.first_limit_time or "",
            "seal_amount": s.seal_amount or 0,
            "open_board_count": s.open_board_count or 0,
            "limit_type": s.limit_type or "",
            "volume_shrink": volume_shrink,
            "shrink_reason": shrink_reason,
            "concept": concept,
            "concept_tags": concept_tags,
            "is_first_board": (s.board_count or 1) == 1,
            "has_sector_effect": has_sector,
        })

    return result


@router.get("/analysis")
def get_market_analysis(db: Session = Depends(get_db)):
    """市场阶段分析"""
    from app.models.concept import LimitUpPool

    d = date.today()

    ladder = get_board_ladder(d.isoformat(), db)

    max_level = max((item["level"] for item in ladder), default=0)
    total_limit = sum(len(item["stocks"]) for item in ladder)

    second_board = 0
    for item in ladder:
        if item["level"] == 2:
            second_board = len(item["stocks"])
        elif item["level"] == 1:
            pass

    top_stocks = []
    if ladder:
        top_level_items = ladder[0]
        for s in top_level_items["stocks"][:3]:
            top_stocks.append({
                "code": s["code"],
                "name": s["name"],
                "board_count": s["board_count"],
            })

    # 简单判断市场阶段
    if max_level >= 5:
        phase = "龙头主升"
        strategy = "聚焦最高标，等待分歧转一致的机会"
        analysis = f"市场最高板{max_level}板，存在明确龙头股，建议围绕龙头做补涨或持有"
    elif max_level >= 3:
        phase = "龙头试错"
        strategy = "关注3板以上个股，确认龙头地位后参与"
        analysis = f"市场最高板{max_level}板，连板高度在打开，关注能否走出新周期"
    elif second_board >= 5:
        phase = "一进二活跃"
        strategy = "一进二晋级率较高，重点参与一进二试错"
        analysis = f"今日{total_limit}只涨停，二板{second_board}只，一进二晋级率较高"
    else:
        phase = "混沌期"
        strategy = "降低仓位，等待新方向"
        analysis = f"市场缺乏明确方向，仅{total_limit}只涨停，建议防守为主"

    return {
        "date": d.isoformat(),
        "phase": phase,
        "max_level": max_level,
        "total_limit_up": total_limit,
        "top_stocks": top_stocks,
        "analysis": analysis,
        "strategy": strategy,
    }


@router.get("/temperature")
def get_market_temperature(db: Session = Depends(get_db)):
    """近期市场温度"""
    from app.models.concept import LimitUpPool

    dates = db.query(LimitUpPool.date).distinct().order_by(
        desc(LimitUpPool.date)
    ).limit(30).all()

    result = []
    for (d,) in dates:
        count = db.query(LimitUpPool).filter(
            LimitUpPool.date == d, LimitUpPool.is_limit_up == 1
        ).count()
        result.append({"date": d.isoformat(), "limit_up_count": count})

    return result