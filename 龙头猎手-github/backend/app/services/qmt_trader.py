"""QMT实盘交易模块
连接miniQMT/xtquant接口, 实现自动下单、成交确认、风控检查、止损
"""
from datetime import date, datetime, time
from typing import List, Dict, Optional, Tuple
from app.config import settings
from app.database import SessionLocal
from app.models.strategy import TradeRecord, StrategyResult
import logging
import time as time_module

logger = logging.getLogger(__name__)


class QMTTrader:
    """QMT实盘交易接口
    通过xtquant实现:
    - 自动下单 (买入/卖出)
    - 成交确认
    - 风控检查
    - 止损
    """

    def __init__(self):
        self.account_id = settings.QMT_ACCOUNT_ID
        self.xtrader = None
        self.account = None
        self.position_cache = {}  # code -> volume
        self.is_connected = False

    def connect(self) -> bool:
        """连接miniQMT"""
        try:
            from xtquant import xtdata
            from xtquant.xttrader import XtQuantTrader
            from xtquant.xttype import StockAccount

            # 初始化交易接口
            self.xtrader = XtQuantTrader(
                settings.XTOKEN_PATH,
                session_id=int(time_module.time())
            )

            # 启动
            self.xtrader.start()

            # 连接
            self.account = StockAccount(self.account_id)
            self.xtrader.connect()

            self.is_connected = True
            logger.info("QMT连接成功")
            return True

        except ImportError:
            logger.warning("xtquant未安装, 无法连接QMT")
            return False
        except Exception as e:
            logger.error(f"QMT连接失败: {e}")
            return False

    def disconnect(self):
        """断开QMT连接"""
        if self.xtrader and self.is_connected:
            try:
                self.xtrader.stop()
                self.is_connected = False
                logger.info("QMT连接已断开")
            except Exception as e:
                logger.error(f"QMT断开失败: {e}")

    def get_positions(self) -> List[Dict]:
        """获取当前持仓"""
        if not self.is_connected:
            logger.warning("QMT未连接")
            return []

        try:
            positions = self.xtrader.get_stock_positions(self.account)
            result = []
            for pos in positions:
                item = {
                    "code": pos.stock_code,
                    "name": pos.stock_name,
                    "volume": pos.volume,
                    "available_volume": pos.can_use_volume,
                    "cost_price": pos.open_price,
                    "current_price": pos.market_value / max(1, pos.volume),
                    "market_value": pos.market_value,
                    "profit_pct": (pos.market_value / max(1, pos.open_price * pos.volume) - 1) * 100,
                }
                result.append(item)
                self.position_cache[pos.stock_code] = pos.volume
            return result
        except Exception as e:
            logger.error(f"获取持仓失败: {e}")
            return []

    def get_balance(self) -> Dict:
        """获取账户资金"""
        if not self.is_connected:
            return {"total_asset": 0, "available": 0, "frozen": 0}

        try:
            assets = self.xtrader.get_asset_info(self.account)
            return {
                "total_asset": assets.total_asset,
                "available": assets.available_asset,
                "frozen": assets.frozen_asset,
                "market_value": assets.market_value,
            }
        except Exception as e:
            logger.error(f"获取资金失败: {e}")
            return {"total_asset": 0, "available": 0, "frozen": 0}

    def place_order(
        self,
        code: str,
        price: float,
        volume: int,
        order_type: str = "buy",
        price_type: str = "limit",
    ) -> Optional[str]:
        """下单
        Args:
            code: 股票代码 (如 "000001.SZ")
            price: 价格
            volume: 数量(股)
            order_type: "buy" / "sell"
            price_type: "limit" / "market"
        Returns:
            order_id: 订单ID, 失败返回None
        """
        if not self.is_connected:
            logger.warning("QMT未连接, 无法下单")
            return None

        try:
            from xtquant.xttype import StockOrder

            order = StockOrder()
            order.account_id = self.account_id
            order.stock_code = code
            order.price = price
            order.order_volume = volume

            if order_type == "buy":
                order.order_type = 23  # 买入
            else:
                order.order_type = 24  # 卖出

            if price_type == "market":
                order.price_type = 5  # 市价
            else:
                order.price_type = 4  # 限价

            # 下单
            result = self.xtrader.order_stock(order)
            if result and result.order_id:
                logger.info(f"下单成功: {order_type} {code} {volume}股 @ {price}")
                self._save_trade_record(code, order_type, price, volume, result.order_id)
                return result.order_id
            else:
                logger.error(f"下单失败: {order_type} {code}")
                return None

        except Exception as e:
            logger.error(f"下单异常: {e}")
            return None

    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        if not self.is_connected:
            return False
        try:
            self.xtrader.cancel_order(order_id)
            logger.info(f"撤单成功: {order_id}")
            return True
        except Exception as e:
            logger.error(f"撤单失败: {e}")
            return False

    def get_orders(self) -> List[Dict]:
        """获取当日委托"""
        if not self.is_connected:
            return []
        try:
            orders = self.xtrader.get_all_orders(self.account)
            return [
                {
                    "order_id": o.order_id,
                    "code": o.stock_code,
                    "price": o.price,
                    "volume": o.order_volume,
                    "traded_volume": o.traded_volume,
                    "status": o.order_status,
                    "type": "buy" if o.order_type == 23 else "sell",
                }
                for o in orders
            ]
        except Exception as e:
            logger.error(f"获取委托失败: {e}")
            return []

    def check_risk_control(self, code: str, price: float, volume: int) -> Tuple[bool, str]:
        """风控检查"""
        # 1. 检查是否在交易时间
        now = datetime.now().time()
        if not (time(9, 30) <= now <= time(11, 30) or time(13, 0) <= now <= time(15, 0)):
            return False, "非交易时间"

        # 2. 检查仓位上限
        positions = self.get_positions()
        current_count = len(positions)
        if current_count >= 5:  # 最多持有5只
            return False, f"持仓数量已达上限({current_count})"

        # 3. 检查单只股票仓位
        balance = self.get_balance()
        order_value = price * volume
        max_position_value = balance["total_asset"] * settings.MAX_POSITION_SIZE
        if order_value > max_position_value:
            return False, f"下单金额{order_value:.2f}超过仓位上限{max_position_value:.2f}"

        # 4. 检查可用资金
        if order_value > balance["available"]:
            return False, f"可用资金不足: 需要{order_value:.2f}, 可用{balance['available']:.2f}"

        return True, "通过"

    def auto_stop_loss(self) -> List[Dict]:
        """自动止损检查"""
        if not self.is_connected:
            return []

        stop_loss_records = []
        try:
            # 获取实时行情
            from xtquant import xtdata
            codes = list(self.position_cache.keys())
            if not codes:
                return []

            ticks = xtdata.get_full_tick(codes)
            for code, tick_data in ticks.items():
                last_price = tick_data.get("lastPrice", 0)
                position = self.position_cache.get(code, 0)

                if position > 0 and last_price > 0:
                    # 获取持仓成本
                    cost_price = self._get_cost_price(code)
                    if cost_price > 0:
                        loss_pct = (last_price - cost_price) / cost_price
                        if loss_pct <= -settings.STOP_LOSS_PCT:  # 触发止损
                            volume = position
                            order_id = self.place_order(
                                code=code,
                                price=last_price,
                                volume=volume,
                                order_type="sell",
                                price_type="market",
                            )
                            stop_loss_records.append({
                                "code": code,
                                "loss_pct": round(loss_pct * 100, 2),
                                "volume": volume,
                                "order_id": order_id,
                                "reason": f"触发止损: {loss_pct*100:.1f}%",
                            })
                            logger.warning(f"止损触发: {code} 亏损{loss_pct*100:.1f}%")

        except Exception as e:
            logger.error(f"止损检查失败: {e}")

        return stop_loss_records

    def auto_take_profit(self) -> List[Dict]:
        """自动止盈检查"""
        if not self.is_connected:
            return []

        profit_records = []
        try:
            from xtquant import xtdata
            codes = list(self.position_cache.keys())
            if not codes:
                return []

            ticks = xtdata.get_full_tick(codes)
            for code, tick_data in ticks.items():
                last_price = tick_data.get("lastPrice", 0)
                position = self.position_cache.get(code, 0)

                if position > 0 and last_price > 0:
                    cost_price = self._get_cost_price(code)
                    if cost_price > 0:
                        profit_pct = (last_price - cost_price) / cost_price
                        if profit_pct >= settings.TAKE_PROFIT_PCT:  # 触发止盈
                            volume = position
                            order_id = self.place_order(
                                code=code,
                                price=last_price,
                                volume=volume,
                                order_type="sell",
                                price_type="market",
                            )
                            profit_records.append({
                                "code": code,
                                "profit_pct": round(profit_pct * 100, 2),
                                "volume": volume,
                                "order_id": order_id,
                                "reason": f"触发止盈: {profit_pct*100:.1f}%",
                            })
                            logger.info(f"止盈触发: {code} 盈利{profit_pct*100:.1f}%")

        except Exception as e:
            logger.error(f"止盈检查失败: {e}")

        return profit_records

    def execute_strategy(self, strategy_results: List[Dict]) -> List[Dict]:
        """执行策略: 根据选股结果自动下单"""
        if not strategy_results:
            return []

        executed = []
        for r in strategy_results:
            code = r.get("code", "")
            price = r.get("price", 0)
            score = r.get("score", 0)

            if score < 70:  # 只有A级以上才自动买入
                continue

            # 计算买入量
            balance = self.get_balance()
            position_value = balance["available"] * settings.MAX_POSITION_SIZE
            volume = int(position_value / max(1, price) / 100) * 100

            if volume >= 100:
                # 风控检查
                passed, reason = self.check_risk_control(code, price, volume)
                if not passed:
                    logger.warning(f"风控未通过 [{code}]: {reason}")
                    continue

                order_id = self.place_order(code, price, volume, "buy")
                executed.append({
                    "code": code,
                    "volume": volume,
                    "price": price,
                    "order_id": order_id,
                    "status": "submitted" if order_id else "failed",
                })

        return executed

    def _get_cost_price(self, code: str) -> float:
        """获取持仓成本"""
        try:
            positions = self.xtrader.get_stock_positions(self.account)
            for pos in positions:
                if pos.stock_code == code:
                    return pos.open_price
        except:
            pass
        return 0

    def _save_trade_record(self, code: str, trade_type: str, price: float, volume: int, order_id: str):
        """保存交易记录"""
        db = SessionLocal()
        try:
            record = TradeRecord(
                code=code,
                name="",
                trade_type=trade_type,
                trade_date=date.today(),
                trade_time=datetime.now().strftime("%H:%M:%S"),
                price=price,
                volume=volume,
                amount=price * volume,
                status="pending",
                order_id=order_id,
                is_simulation=0,
            )
            db.add(record)
            db.commit()
        except Exception as e:
            db.rollback()
            logger.error(f"保存交易记录失败: {e}")
        finally:
            db.close()
