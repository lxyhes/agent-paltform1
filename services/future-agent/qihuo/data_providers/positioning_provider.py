from __future__ import annotations

from pathlib import Path
import pandas as pd
import logging

logger = logging.getLogger(__name__)


class PositioningProvider:
    """席位/拥挤度数据提供器：读取 MySQL 数据库。
    
    数据库表：futures_positioning
    """

    def __init__(self, database_dir: str = "qihuo/database/positioning") -> None:
        # 初始化数据库连接
        from qihuo.database.manager import init_db, get_engine
        
        try:
            init_db()
            self.engine = get_engine()
        except Exception as e:
            logger.error(f"数据库初始化失败: {e}")
            self.engine = None

    def get_positioning(self, symbol: str, start: str | None = None, end: str | None = None, try_online: bool = False) -> pd.DataFrame:
        """从数据库读取持仓数据"""
        symbol = symbol.upper()
        
        if self.engine is None:
            return pd.DataFrame()
        
        try:
            sql = """
            SELECT date, symbol, contract, rank, broker, volume, change, rank_type
            FROM futures_positioning 
            WHERE symbol = %(symbol)s 
            """
            params = {'symbol': symbol}
            
            if start:
                sql += " AND date >= %(start)s"
                params['start'] = start
            if end:
                sql += " AND date <= %(end)s"
                params['end'] = end
            
            sql += " ORDER BY date ASC, rank ASC"
            
            df = pd.read_sql(sql, self.engine, params=params)
            
            if not df.empty:
                if "date" in df.columns:
                    df["date"] = pd.to_datetime(df["date"], errors="coerce")
                logger.info(f"✅ [Positioning] 从数据库读取 {symbol} 持仓数据: {len(df)} 条")
            
            return df
        except Exception as e:
            logger.error(f"❌ [Positioning] 从数据库读取失败: {e}")
            return pd.DataFrame()
