from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd
import logging

logger = logging.getLogger(__name__)


class BasisProvider:
    """基差数据提供器：优先读取 MySQL 数据库，无则尝试在线获取。
    
    数据库表：futures_basis
    """

    def __init__(self, database_dir: str = "qihuo/database/basis") -> None:
        # 初始化数据库连接
        from qihuo.database.manager import init_db, get_engine
        
        try:
            init_db()
            self.engine = get_engine()
        except Exception as e:
            logger.error(f"数据库初始化失败: {e}")
            self.engine = None

    def get_spot_price_daily(self, symbol: str, start: Optional[str] = None, end: Optional[str] = None, try_online: bool = False) -> pd.DataFrame:
        """读取或获取基差日度数据。
        数据库表：futures_basis
        """
        symbol = symbol.upper()
        
        # 优先从数据库读取
        if self.engine is not None:
            try:
                sql = """
                SELECT * FROM futures_basis 
                WHERE symbol = %(symbol)s 
                """
                params = {'symbol': symbol}
                
                if start:
                    sql += " AND date >= %(start)s"
                    params['start'] = start
                if end:
                    sql += " AND date <= %(end)s"
                    params['end'] = end
                
                sql += " ORDER BY date ASC"
                
                df = pd.read_sql(sql, self.engine, params=params)
                
                if not df.empty:
                    if "date" in df.columns:
                        df["date"] = pd.to_datetime(df["date"], errors="coerce")
                    logger.info(f"✅ [Basis] 从数据库读取 {symbol} 基差数据: {len(df)} 条")
                    return df
            except Exception as e:
                logger.error(f"❌ [Basis] 从数据库读取失败: {e}")
        
        # 在线获取（可选）
        if try_online:
            try:
                import akshare as ak  # type: ignore

                # 规范日期
                s = start.replace('-', '') if start else None
                e = end.replace('-', '') if end else None

                def _fetch_chunk(sday: str, eday: str) -> pd.DataFrame:
                    d = ak.futures_spot_price_daily(start_day=sday, end_day=eday, vars_list=[symbol.upper()])
                    if "date" in d.columns:
                        d["date"] = pd.to_datetime(d["date"], errors="coerce")
                    return d

                out = None
                if s and e:
                    # 分段按月获取，提升稳定性
                    s_dt = pd.to_datetime(s)
                    e_dt = pd.to_datetime(e)
                    months = pd.date_range(s_dt.normalize().replace(day=1), e_dt.normalize().replace(day=1), freq='MS')
                    for i, m in enumerate(months):
                        sday = m.strftime('%Y%m%d')
                        if i + 1 < len(months):
                            eday_dt = (months[i+1] - pd.Timedelta(days=1))
                        else:
                            eday_dt = e_dt
                        eday = eday_dt.strftime('%Y%m%d')
                        try:
                            d = _fetch_chunk(sday, eday)
                            if out is None:
                                out = d
                            else:
                                out = pd.concat([out, d], ignore_index=True)
                        except Exception:
                            continue
                    if out is None:
                        out = pd.DataFrame()
                else:
                    # 直接一次性获取
                    out = _fetch_chunk(s or '20000101', e or pd.Timestamp.today().strftime('%Y%m%d'))

                # 若按月仍为空，回退更细粒度（14天步长）
                if out is None or len(out) == 0:
                    out = pd.DataFrame()
                    s_dt = pd.to_datetime(s or '20000101')
                    e_dt = pd.to_datetime(e or pd.Timestamp.today().strftime('%Y%m%d'))
                    cur = s_dt
                    while cur <= e_dt:
                        chunk_start = cur
                        chunk_end = min(cur + pd.Timedelta(days=13), e_dt)
                        try:
                            d = _fetch_chunk(chunk_start.strftime('%Y%m%d'), chunk_end.strftime('%Y%m%d'))
                            if d is not None and len(d) > 0:
                                out = pd.concat([out, d], ignore_index=True) if len(out) > 0 else d
                        except Exception:
                            pass
                        cur = chunk_end + pd.Timedelta(days=1)
                    if out is None or len(out) == 0:
                        return pd.DataFrame()

                # 去重与排序
                out = out.drop_duplicates().sort_values('date').reset_index(drop=True)

                # 保存到数据库
                self._save_to_db(symbol, out)
                return out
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
                        INSERT IGNORE INTO futures_basis 
                        (date, symbol, spot_price, near_contract, near_price, dom_contract, dom_price,
                         near_basis, dom_basis, near_basis_rate, dom_basis_rate)
                        VALUES 
                        (:date, :symbol, :spot_price, :near_contract, :near_price, :dom_contract, :dom_price,
                         :near_basis, :dom_basis, :near_basis_rate, :dom_basis_rate)
                        """),
                        {
                            'date': pd.to_datetime(row.get('date')).date() if pd.notna(row.get('date')) else None,
                            'symbol': symbol.upper(),
                            'spot_price': float(row.get('spot_price')) if pd.notna(row.get('spot_price')) else None,
                            'near_contract': str(row.get('near_contract')) if pd.notna(row.get('near_contract')) else None,
                            'near_price': float(row.get('near_price')) if pd.notna(row.get('near_price')) else None,
                            'dom_contract': str(row.get('dom_contract')) if pd.notna(row.get('dom_contract')) else None,
                            'dom_price': float(row.get('dom_price')) if pd.notna(row.get('dom_price')) else None,
                            'near_basis': float(row.get('near_basis')) if pd.notna(row.get('near_basis')) else None,
                            'dom_basis': float(row.get('dom_basis')) if pd.notna(row.get('dom_basis')) else None,
                            'near_basis_rate': float(row.get('near_basis_rate')) if pd.notna(row.get('near_basis_rate')) else None,
                            'dom_basis_rate': float(row.get('dom_basis_rate')) if pd.notna(row.get('dom_basis_rate')) else None,
                        }
                    )
                except Exception as e:
                    logger.debug(f"插入基差数据失败: {e}")
                    continue
            
            session.commit()
            session.remove()
            logger.info(f"✅ [Basis] 保存 {symbol} 基差数据到数据库成功")
        except Exception as e:
            logger.error(f"❌ [Basis] 保存到数据库失败: {e}")
