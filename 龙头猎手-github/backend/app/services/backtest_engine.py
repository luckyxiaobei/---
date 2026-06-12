"""回测引擎 - 策略历史验证"""
from datetime import date, timedelta
from typing import List, Dict, Optional, Tuple
from sqlalchemy import and_, func
from app.database import SessionLocal
from app.models.kline import DailyKline
from app.models.strategy import StrategyResult, BacktestResult, TradeRecord
from app.services.first_to_second import FirstToSecondEngine
import logging
import numpy as np
from collections import defaultdict

logger = logging.getLogger(__name__)


class BacktestEngine:
    """回测引擎
    支持年度回测 (2020-2026)
    统计: 胜率、盈亏比、最大回撤、收益率、夏普比率
    """

    def __init__(self, initial_capital: float = 100000):
        self.initial_capital = initial_capital
        self.capital = initial_capital
        self.positions = {}  # code -> {buy_price, volume, date}
        self.trades = []
        self.daily_values = []
        self.strategy_engine = FirstToSecondEngine()

    def run_backtest(
        self,
        start_date: date,
        end_date: date,
        max_position_size: float = 0.2,
        stop_loss: float = -0.05,
        take_profit: float = 0.08,
    ) -> Dict:
        """运行完整回测"""
        logger.info(f"=== 开始回测: {start_date} -> {end_date} ===")

        self.capital = self.initial_capital
        self.positions = {}
        self.trades = []
        self.daily_values = []

        current = start_date
        while current <= end_date:
            if current.weekday() < 5:  # 交易日
                self._run_day(current, max_position_size, stop_loss, take_profit)

            # 记录每日净值
            self.daily_values.append({
                "date": current.isoformat(),
                "capital": round(self.capital + self._get_position_value(current), 2),
            })
            current += timedelta(days=1)

        return self._calculate_results(start_date, end_date)

    def _run_day(self, trade_date: date, max_pos: float, stop_loss: float, take_profit: float):
        """运行一天的回测"""
        # 1. 检查现有持仓是否需要卖出
        self._check_stops(trade_date, stop_loss, take_profit)

        # 2. 如果还有资金, 执行买入
        if self.capital > self.initial_capital * 0.1:
            candidates = self._get_candidates(trade_date)
            if candidates:
                self._execute_buy(candidates, trade_date, max_pos)

    def _check_stops(self, trade_date: date, stop_loss_pct: float, take_profit_pct: float):
        """检查止盈止损"""
        db = SessionLocal()
        try:
            for code, pos in list(self.positions.items()):
                kline = db.query(DailyKline).filter(
                    DailyKline.code == code,
                    DailyKline.trade_date == trade_date,
                ).first()
                if kline:
                    profit_pct = (kline.close - pos["buy_price"]) / pos["buy_price"]
                    if profit_pct <= stop_loss_pct or profit_pct >= take_profit_pct:
                        self._sell(code, kline.close, trade_date, profit_pct)
        finally:
            db.close()

    def _sell(self, code: str, price: float, date: date, profit_pct: float):
        """卖出"""
        pos = self.positions.pop(code)
        sell_amount = pos["volume"] * price
        self.capital += sell_amount
        self.trades.append({
            "code": code,
            "buy_date": pos["date"].isoformat() if hasattr(pos["date"], 'isoformat') else str(pos["date"]),
            "sell_date": date.isoformat() if hasattr(date, 'isoformat') else str(date),
            "buy_price": pos["buy_price"],
            "sell_price": price,
            "volume": pos["volume"],
            "profit_pct": round(profit_pct * 100, 2),
            "profit": round(sell_amount - pos["volume"] * pos["buy_price"], 2),
        })

    def _get_candidates(self, trade_date: date) -> List[Dict]:
        """获取当日买入候选"""
        try:
            candidates = self.strategy_engine.run_strategy(trade_date)
            return candidates[:3]  # 最多买入3只
        except Exception as e:
            logger.error(f"回测获取候选失败 {trade_date}: {e}")
            return []

    def _execute_buy(self, candidates: List[Dict], trade_date: date, max_pos: float):
        """执行买入"""
        for c in candidates:
            if self.capital <= 0:
                break
            if c["code"] in self.positions:
                continue

            position_value = self.capital * max_pos
            max_price = c.get("close", 10)
            volume = int(position_value / max_price / 100) * 100  # 整手

            if volume >= 100:
                cost = volume * max_price
                self.capital -= cost
                self.positions[c["code"]] = {
                    "buy_price": max_price,
                    "volume": volume,
                    "date": trade_date,
                    "code": c["code"],
                }

    def _get_position_value(self, trade_date: date) -> float:
        """计算持仓市值"""
        total = 0.0
        db = SessionLocal()
        try:
            for code, pos in self.positions.items():
                kline = db.query(DailyKline).filter(
                    DailyKline.code == code,
                    DailyKline.trade_date == trade_date,
                ).first()
                if kline:
                    total += pos["volume"] * kline.close
                else:
                    total += pos["volume"] * pos["buy_price"]
        finally:
            db.close()
        return total

    def _calculate_results(self, start_date: date, end_date: date) -> Dict:
        """计算回测统计结果"""
        if not self.trades and not self.daily_values:
            return {"error": "无交易记录"}

        # 胜率
        winning_trades = [t for t in self.trades if t["profit"] > 0]
        win_rate = len(winning_trades) / max(1, len(self.trades)) * 100

        # 盈亏比
        avg_win = np.mean([t["profit"] for t in winning_trades]) if winning_trades else 0
        losing_trades = [t for t in self.trades if t["profit"] <= 0]
        avg_loss = abs(np.mean([t["profit"] for t in losing_trades])) if losing_trades else 1
        profit_factor = avg_win / max(1, avg_loss)

        # 总收益率
        final_value = self.daily_values[-1]["capital"] if self.daily_values else self.initial_capital
        total_return = (final_value - self.initial_capital) / self.initial_capital * 100

        # 最大回撤
        max_drawdown = self._calc_max_drawdown()

        # 年化收益率
        days = (end_date - start_date).days
        years = max(1, days / 365)
        annual_return = ((1 + total_return / 100) ** (1 / years) - 1) * 100

        # 夏普比率
        sharpe = self._calc_sharpe_ratio()

        result = {
            "strategy_name": "一进二龙头策略",
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "total_trades": len(self.trades),
            "win_rate": round(win_rate, 2),
            "profit_factor": round(profit_factor, 2),
            "total_return": round(total_return, 2),
            "annual_return": round(annual_return, 2),
            "max_drawdown": round(max_drawdown, 2),
            "sharpe_ratio": round(sharpe, 2),
            "final_capital": round(final_value, 2),
            "trade_details": self.trades,
            "daily_values": self.daily_values,
        }

        # 保存结果
        self._save_result(result, start_date, end_date)
        return result

    def _calc_max_drawdown(self) -> float:
        """计算最大回撤"""
        if not self.daily_values:
            return 0
        values = [v["capital"] for v in self.daily_values]
        peak = values[0]
        max_dd = 0
        for v in values:
            if v > peak:
                peak = v
            dd = (peak - v) / peak * 100
            max_dd = max(max_dd, dd)
        return max_dd

    def _calc_sharpe_ratio(self, risk_free_rate: float = 0.02) -> float:
        """计算夏普比率"""
        if len(self.daily_values) < 2:
            return 0
        returns = []
        for i in range(1, len(self.daily_values)):
            r = (self.daily_values[i]["capital"] - self.daily_values[i - 1]["capital"]) / \
                max(1, self.daily_values[i - 1]["capital"])
            returns.append(r)
        if not returns or np.std(returns) == 0:
            return 0
        excess_returns = np.mean(returns) - risk_free_rate / 252
        return excess_returns / np.std(returns) * np.sqrt(252)

    def _save_result(self, result: Dict, start_date: date, end_date: date):
        """保存回测结果"""
        db = SessionLocal()
        try:
            br = BacktestResult(
                strategy_name=result["strategy_name"],
                start_date=start_date,
                end_date=end_date,
                total_trades=result["total_trades"],
                win_rate=result["win_rate"],
                profit_factor=result["profit_factor"],
                total_return=result["total_return"],
                annual_return=result["annual_return"],
                max_drawdown=result["max_drawdown"],
                sharpe_ratio=result["sharpe_ratio"],
                detail=result,
            )
            db.add(br)
            db.commit()
        except Exception as e:
            db.rollback()
            logger.error(f"回测结果入库失败: {e}")
        finally:
            db.close()
