from __future__ import annotations

from pathlib import Path
import pandas as pd
import logging

logger = logging.getLogger(__name__)


class ExecutionCostsProvider:
    """交易成本/约束提供器：从 MySQL 数据库读取

    数据库表：futures_commission (如不存在，使用默认配置)
    """

    def __init__(self, cache_dir: str = "qihuo/.data/cache") -> None:
        # 初始化数据库连接
        from qihuo.database.manager import init_db, get_engine
        
        try:
            init_db()
            self.engine = get_engine()
        except Exception as e:
            logger.error(f"数据库初始化失败: {e}")
            self.engine = None

    def get_costs(self, symbol: str) -> pd.DataFrame:
        """从数据库读取交易成本数据"""
        symbol = symbol.upper()
        
        if self.engine is None:
            # 返回默认值
            return self._get_default_costs(symbol)
        
        try:
            # 尝试从数据库读取
            sql = """
            SELECT symbol, exchange, margin_rate, fee_rate, fee_type, unit
            FROM futures_commission 
            WHERE symbol = %(symbol)s 
            """
            df = pd.read_sql(sql, self.engine, params={'symbol': symbol})
            
            if not df.empty:
                logger.info(f"✅ [ExecutionCosts] 从数据库读取 {symbol} 交易成本数据")
                return df
        except Exception as e:
            logger.debug(f"从数据库读取交易成本失败: {e}")
        
        # 返回默认值
        return self._get_default_costs(symbol)
    
    def _get_default_costs(self, symbol: str) -> pd.DataFrame:
        """返回默认交易成本配置"""
        # 默认配置
        defaults = {
            'RB': {'exchange': 'SHFE', 'margin_rate': 0.10, 'fee_rate': 0.0001, 'fee_type': '比例', 'unit': 10},
            'HC': {'exchange': 'SHFE', 'margin_rate': 0.10, 'fee_rate': 0.0001, 'fee_type': '比例', 'unit': 10},
            'I': {'exchange': 'DCE', 'margin_rate': 0.12, 'fee_rate': 0.0001, 'fee_type': '比例', 'unit': 100},
            'J': {'exchange': 'DCE', 'margin_rate': 0.15, 'fee_rate': 0.0001, 'fee_type': '比例', 'unit': 100},
            'JM': {'exchange': 'DCE', 'margin_rate': 0.15, 'fee_rate': 0.0001, 'fee_type': '比例', 'unit': 60},
            'CU': {'exchange': 'SHFE', 'margin_rate': 0.10, 'fee_rate': 0.00005, 'fee_type': '比例', 'unit': 5},
            'AL': {'exchange': 'SHFE', 'margin_rate': 0.10, 'fee_rate': 3.0, 'fee_type': '固定', 'unit': 5},
            'ZN': {'exchange': 'SHFE', 'margin_rate': 0.10, 'fee_rate': 3.0, 'fee_type': '固定', 'unit': 5},
            'NI': {'exchange': 'SHFE', 'margin_rate': 0.12, 'fee_rate': 3.0, 'fee_type': '固定', 'unit': 1},
            'AU': {'exchange': 'SHFE', 'margin_rate': 0.10, 'fee_rate': 10.0, 'fee_type': '固定', 'unit': 1000},
            'AG': {'exchange': 'SHFE', 'margin_rate': 0.12, 'fee_rate': 0.00005, 'fee_type': '比例', 'unit': 15},
            'SC': {'exchange': 'INE', 'margin_rate': 0.10, 'fee_rate': 20.0, 'fee_type': '固定', 'unit': 1000},
            'M': {'exchange': 'DCE', 'margin_rate': 0.08, 'fee_rate': 1.5, 'fee_type': '固定', 'unit': 10},
            'Y': {'exchange': 'DCE', 'margin_rate': 0.08, 'fee_rate': 2.5, 'fee_type': '固定', 'unit': 10},
            'P': {'exchange': 'DCE', 'margin_rate': 0.08, 'fee_rate': 2.5, 'fee_type': '固定', 'unit': 10},
            'C': {'exchange': 'DCE', 'margin_rate': 0.08, 'fee_rate': 1.2, 'fee_type': '固定', 'unit': 10},
            'CF': {'exchange': 'CZCE', 'margin_rate': 0.09, 'fee_rate': 4.3, 'fee_type': '固定', 'unit': 5},
            'SR': {'exchange': 'CZCE', 'margin_rate': 0.09, 'fee_rate': 3.0, 'fee_type': '固定', 'unit': 10},
            'TA': {'exchange': 'CZCE', 'margin_rate': 0.09, 'fee_rate': 3.0, 'fee_type': '固定', 'unit': 5},
            'MA': {'exchange': 'CZCE', 'margin_rate': 0.08, 'fee_rate': 2.0, 'fee_type': '固定', 'unit': 10},
            'FG': {'exchange': 'CZCE', 'margin_rate': 0.09, 'fee_rate': 6.0, 'fee_type': '固定', 'unit': 20},
            'SA': {'exchange': 'CZCE', 'margin_rate': 0.09, 'fee_rate': 3.5, 'fee_type': '固定', 'unit': 20},
        }
        
        default = defaults.get(symbol, {'exchange': 'UNKNOWN', 'margin_rate': 0.10, 'fee_rate': 0.0001, 'fee_type': '比例', 'unit': 10})
        
        df = pd.DataFrame([{
            'symbol': symbol,
            'exchange': default['exchange'],
            'margin_rate': default['margin_rate'],
            'fee_rate': default['fee_rate'],
            'fee_type': default['fee_type'],
            'unit': default['unit'],
        }])
        
        return df
