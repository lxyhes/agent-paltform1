"""
价格数据获取器模块

提供期货价格相关功能，包括：
- get_commodity_current_price: 获取商品当前价格
- futures_price_provider: 价格区间提供器
"""

from typing import Dict, Optional
from datetime import datetime, timedelta
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from qihuo.data_providers.unified_futures_provider import UnifiedFuturesProvider


class FuturesPriceProvider:
    """期货价格区间提供器"""

    def __init__(self):
        self.provider = UnifiedFuturesProvider()

    def __getattr__(self, name):
        """捕获对不存在属性的访问，返回安全的默认值"""
        if name in ('get_support_resistance_levels', 'get_support_resistance'):
            print(f"⚠️ [价格数据获取器] 方法 '{name}' 不可用，返回空结果")
            return lambda symbol, days=30: {
                "support_levels": [],
                "resistance_levels": [],
                "current_price": 0,
                "overall_high": 0,
                "overall_low": 0
            }
        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")

    def get_price_range(self, symbol: str, days: int = 30) -> Dict[str, float]:
        """
        获取指定商品在最近N天的价格区间

        Args:
            symbol: 商品代码 (如 'RB', 'AU')
            days: 天数

        Returns:
            包含 low, high, avg 的字典
        """
        try:
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')

            # 从数据库获取K线数据
            df = self.provider.get_ohlcv(
                symbol=symbol.upper(),
                start=start_date,
                end=end_date,
                freq='1d'
            )

            if df.empty:
                return {"low": 0, "high": 0, "avg": 0}

            # 计算价格区间
            low = df['最低'].min()
            high = df['最高'].max()
            avg = df['收盘'].mean()

            return {
                "low": float(low),
                "high": float(high),
                "avg": float(avg)
            }
        except Exception as e:
            print(f"❌ [价格数据获取器] 获取价格区间失败: {e}")
            return {"low": 0, "high": 0, "avg": 0}

    def get_support_resistance_levels(self, symbol: str, days: int = 30) -> Dict[str, list]:
        """
        获取支撑和阻力位

        Args:
            symbol: 商品代码 (如 'RB', 'AU')
            days: 天数

        Returns:
            包含支撑位(support_levels)和阻力位(resistance_levels)的字典
        """
        try:
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')

            # 从数据库获取K线数据
            df = self.provider.get_ohlcv(
                symbol=symbol.upper(),
                start=start_date,
                end=end_date,
                freq='1d'
            )

            if df.empty:
                return {"support_levels": [], "resistance_levels": []}

            # 计算支撑和阻力位
            # 使用斐波那契回撤和历史高低点
            high_prices = df['最高'].tolist()
            low_prices = df['最低'].tolist()
            close_prices = df['收盘'].tolist()

            overall_high = max(high_prices)
            overall_low = min(low_prices)
            latest_close = close_prices[-1]

            # 斐波那契回撤位
            diff = overall_high - overall_low
            fib_levels = [0.236, 0.382, 0.5, 0.618, 0.786]

            support_levels = [round(overall_high - diff * level, 2) for level in fib_levels]
            resistance_levels = [round(overall_low + diff * level, 2) for level in fib_levels]

            # 过滤掉不合理的水平
            support_levels = [s for s in support_levels if s < latest_close]
            resistance_levels = [r for r in resistance_levels if r > latest_close]

            return {
                "support_levels": support_levels,
                "resistance_levels": resistance_levels,
                "current_price": latest_close,
                "overall_high": overall_high,
                "overall_low": overall_low
            }
        except Exception as e:
            print(f"❌ [价格数据获取器] 获取支撑阻力位失败: {e}")
            return {"support_levels": [], "resistance_levels": []}


def get_commodity_current_price(symbol: str) -> float:
    """
    获取商品当前价格（最新收盘价）

    Args:
        symbol: 商品代码 (如 'RB', 'AU')

    Returns:
        当前价格，如果获取失败返回0
    """
    try:
        provider = UnifiedFuturesProvider()
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=5)).strftime('%Y-%m-%d')

        # 从数据库获取最近5天的K线数据
        df = provider.get_ohlcv(
            symbol=symbol.upper(),
            start=start_date,
            end=end_date,
            freq='1d'
        )

        if df.empty:
            return 0.0

        # 返回最新的收盘价
        latest_price = df['收盘'].iloc[-1]
        return float(latest_price)
    except Exception as e:
        print(f"❌ [价格数据获取器] 获取当前价格失败: {e}")
        return 0.0


# 创建全局实例
futures_price_provider = FuturesPriceProvider()
