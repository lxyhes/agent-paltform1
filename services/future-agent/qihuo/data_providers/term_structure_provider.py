from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd
import logging

logger = logging.getLogger(__name__)


class TermStructureProvider:
    """期限结构/展期 数据提供器：优先读取 MySQL 数据库，无则回空。

    数据库表：futures_term_structure
    """

    def __init__(self, database_dir: str = "qihuo/database/term_structure") -> None:
        # 初始化数据库连接
        from qihuo.database.manager import init_db, get_engine
        
        try:
            init_db()
            self.engine = get_engine()
        except Exception as e:
            logger.error(f"数据库初始化失败: {e}")
            self.engine = None

    def get_roll_by_date(self, var: str, start: str | None = None, end: str | None = None, try_online: bool = False) -> pd.DataFrame:
        """从数据库读取期限结构数据"""
        symbol = var.upper()
        
        if self.engine is None:
            return pd.DataFrame()
        
        try:
            sql = """
            SELECT date, symbol, contract, close, volume, open_interest, roll_yield
            FROM futures_term_structure 
            WHERE symbol = %(symbol)s 
            """
            params = {'symbol': symbol}
            
            if start:
                sql += " AND date >= %(start)s"
                params['start'] = start
            if end:
                sql += " AND date <= %(end)s"
                params['end'] = end
            
            sql += " ORDER BY date ASC, contract ASC"
            
            df = pd.read_sql(sql, self.engine, params=params)
            
            if not df.empty:
                if "date" in df.columns:
                    df["date"] = pd.to_datetime(df["date"], errors="coerce")
                logger.info(f"✅ [TermStructure] 从数据库读取 {symbol} 期限结构数据: {len(df)} 条")
            
            return df
        except Exception as e:
            logger.error(f"❌ [TermStructure] 从数据库读取失败: {e}")
            
        # 在线获取（可选）
        if try_online:
            try:
                import akshare as ak  # type: ignore
                df = ak.get_roll_yield_bar(type_method="date", var=var.upper(), start_day=start, end_day=end)
                if "date" in df.columns:
                    df["date"] = pd.to_datetime(df["date"], errors="coerce")
                # 保存到数据库
                self._save_to_db(var, df)
                return df
            except Exception:
                return pd.DataFrame()
        return pd.DataFrame()
    
    def _save_to_db(self, symbol: str, df: pd.DataFrame):
        """保存数据到 MySQL 数据库"""
        if self.engine is None or df.empty:
            return
        
        try:
            from qihuo.database.manager import get_session
            from sqlalchemy import text
            
            session = get_session()
            
            # 转换为标准格式并保存
            for _, row in df.iterrows():
                try:
                    session.execute(
                        text("""
                        INSERT IGNORE INTO futures_term_structure 
                        (date, symbol, contract, close, volume, open_interest, roll_yield)
                        VALUES 
                        (:date, :symbol, :contract, :close, :volume, :open_interest, :roll_yield)
                        """),
                        {
                            'date': pd.to_datetime(row.get('date')).date() if pd.notna(row.get('date')) else None,
                            'symbol': symbol.upper(),
                            'contract': str(row.get('contract')) if pd.notna(row.get('contract')) else None,
                            'close': float(row.get('close')) if pd.notna(row.get('close')) else None,
                            'volume': float(row.get('volume')) if pd.notna(row.get('volume')) else None,
                            'open_interest': float(row.get('open_interest')) if pd.notna(row.get('open_interest')) else None,
                            'roll_yield': float(row.get('roll_yield')) if pd.notna(row.get('roll_yield')) else None,
                        }
                    )
                except Exception as e:
                    logger.debug(f"插入期限结构数据失败: {e}")
                    continue
            
            session.commit()
            session.remove()
            logger.info(f"✅ [TermStructure] 保存 {symbol} 期限结构数据到数据库成功")
        except Exception as e:
            logger.error(f"❌ [TermStructure] 保存到数据库失败: {e}")
