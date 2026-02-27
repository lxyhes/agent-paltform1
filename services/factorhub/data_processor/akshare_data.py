"""
AKShare数据获取模块 (数据库优化 & 兼容版)
通过AKShare库获取A股市场的股票数据、指数数据及股票池信息，
并持久化存储至MySQL数据库，支持增量下载与本地获取。
"""
import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from sqlalchemy import create_engine, text
import time

# 导入工具模块
from utils.logger import logger
from utils.config import DEFAULT_CONFIG, SQLALCHEMY_DATABASE_URI
from utils.helpers import (
    normalize_stock_code,
    validate_stock_code
)


class AKShareDataProvider:
    """AKShare数据提供者
    封装AKShare库的接口，提供基于MySQL的股票数据获取、增量同步及查询功能。
    """

    def __init__(self):
        self.logger = logger
        # 初始化数据库引擎
        try:
            self.engine = create_engine(SQLALCHEMY_DATABASE_URI)
            self._init_db()
        except Exception as e:
            self.logger.error(f"数据库连接失败，请检查config.py中的配置: {str(e)}")
            raise

    def _init_db(self):
        """初始化数据库表结构"""
        try:
            with self.engine.connect() as conn:
                # 创建日线数据表（如果不存在）
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS stock_daily (
                        date DATE,
                        symbol VARCHAR(20),
                        open FLOAT,
                        high FLOAT,
                        low FLOAT,
                        close FLOAT,
                        volume FLOAT,
                        amount FLOAT,
                        pct_change FLOAT,
                        turnover FLOAT,
                        PRIMARY KEY (date, symbol),
                        INDEX idx_symbol_date (symbol, date)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """))
                conn.commit()
                self.logger.info("数据库表结构校验/初始化完成")
        except Exception as e:
            self.logger.error(f"初始化数据库表失败: {str(e)}")

    # ================= 优化功能 1: 状态检查 =================
    def check_local_status(self, symbols: List[str]) -> Dict:
        """
        检查指定股票池在本地数据库中的存储状态
        返回: {
            'total': 股票总数,
            'has_data': 有数据的股票数,
            'min_date': 最早日期,
            'max_date': 最新日期,
            'missing_symbols': 缺失的股票代码列表
        }
        """
        if not symbols:
            return {'total': 0, 'status': 'No Symbols'}

        # 将列表转换为SQL适用的字符串 (e.g. "'000001','000002'")
        symbols_str = ",".join([f"'{s}'" for s in symbols])

        query = text(f"""
            SELECT 
                COUNT(DISTINCT symbol) as count, 
                MIN(date) as min_date, 
                MAX(date) as max_date 
            FROM stock_daily 
            WHERE symbol IN ({symbols_str})
        """)

        try:
            with self.engine.connect() as conn:
                result = conn.execute(query).fetchone()
                # 找出哪些股票完全没有数据
                existing_query = text(f"SELECT DISTINCT symbol FROM stock_daily WHERE symbol IN ({symbols_str})")
                existing_symbols = pd.read_sql(existing_query, conn)['symbol'].tolist()
                missing = list(set(symbols) - set(existing_symbols))

                return {
                    'total': len(symbols),
                    'has_data': result[0] if result[0] else 0,
                    'min_date': result[1].strftime('%Y-%m-%d') if result[1] else 'N/A',
                    'max_date': result[2].strftime('%Y-%m-%d') if result[2] else 'N/A',
                    'missing_count': len(missing),
                    'db_latest_date': result[2] if result[2] else None  # 返回 datetime 对象用于比较
                }
        except Exception as e:
            self.logger.error(f"检查数据库状态失败: {e}")
            return {}

    # ================= 优化功能 2: 高速读取 =================
    def fast_load_local_data(self, symbols: List[str], start_date: str, end_date: str) -> pd.DataFrame:
        """
        从本地数据库高速批量读取数据 (单次查询代替循环)
        """
        if not symbols:
            return pd.DataFrame()

        self.logger.info(f"正在从本地数据库加载 {len(symbols)} 只股票数据...")

        # 批量查询优化
        query = text(f"""
            SELECT date, symbol, open, high, low, close, volume, amount, pct_change, turnover
            FROM stock_daily 
            WHERE date BETWEEN :start AND :end 
            AND symbol IN :symbols
            ORDER BY date, symbol
        """)

        try:
            # pandas read_sql 支持 list 传参 (依赖 sqlalchemy bind)
            df = pd.read_sql(query, self.engine, params={
                "start": start_date,
                "end": end_date,
                "symbols": symbols
            })

            if not df.empty:
                df['date'] = pd.to_datetime(df['date'])

            return df
        except Exception as e:
            # 如果 sqlalchemy 版本不支持直接传 list，回退到字符串拼接
            self.logger.warning(f"批量读取参数传递失败，尝试拼接SQL: {e}")
            try:
                symbols_str = ",".join([f"'{s}'" for s in symbols])
                fallback_query = text(f"""
                    SELECT * FROM stock_daily 
                    WHERE date BETWEEN '{start_date}' AND '{end_date}' 
                    AND symbol IN ({symbols_str})
                """)
                df = pd.read_sql(fallback_query, self.engine)
                if not df.empty:
                    df['date'] = pd.to_datetime(df['date'])
                return df
            except Exception as e2:
                self.logger.error(f"本地批量读取最终失败: {e2}")
                return pd.DataFrame()

    # ================= 优化功能 3: 批量更新 =================
    def batch_sync_data(self, symbols: List[str], progress_callback=None) -> int:
        """
        批量同步数据：仅对需要更新的股票调用 AKShare
        """
        updated_count = 0
        total = len(symbols)

        for i, symbol in enumerate(symbols):
            try:
                # 调用原有的单只股票同步逻辑
                success = self.sync_stock_data(symbol)
                if success:
                    updated_count += 1

                if progress_callback:
                    progress_callback((i + 1) / total, f"正在检查/更新: {symbol}")

                # 避免触发接口风控
                time.sleep(0.05)

            except Exception as e:
                self.logger.error(f"更新 {symbol} 失败: {e}")

        return updated_count

    def get_latest_date_in_db(self, symbol: str) -> Optional[str]:
        """获取数据库中某只股票的最新日期记录"""
        query = text("SELECT MAX(date) FROM stock_daily WHERE symbol = :symbol")
        try:
            with self.engine.connect() as conn:
                result = conn.execute(query, {"symbol": symbol}).scalar()
                return result.strftime('%Y-%m-%d') if result else None
        except Exception as e:
            self.logger.error(f"查询 {symbol} 最新日期失败: {str(e)}")
            return None

    def sync_stock_data(self, symbol: str, adjust: str = "qfq") -> bool:
        """增量同步数据：检查本地数据库，仅下载缺失的最新数据"""
        symbol = normalize_stock_code(symbol)
        last_date_str = self.get_latest_date_in_db(symbol)

        # 确定下载起始日期
        if last_date_str:
            # 库中有数据，从下一天开始下载
            start_date = (datetime.strptime(last_date_str, '%Y-%m-%d') + timedelta(days=1)).strftime('%Y%m%d')
        else:
            # 库中无数据，使用默认起始日期
            start_date = DEFAULT_CONFIG["data"]["default_start_date"].replace('-', '')

        end_date = datetime.now().strftime('%Y%m%d')

        # 如果起始日期已经超过今天，说明无需更新
        if start_date > end_date:
            return True

        try:
            #self.logger.info(f"正在从 AKShare 获取 {symbol} 增量数据: {start_date} -> {end_date}")
            df = ak.stock_zh_a_hist(
                symbol=symbol,
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust=adjust
            )

            if df is None or df.empty:
                return True

            # 字段名映射与清洗
            df = df.rename(columns={
                '日期': 'date', '开盘': 'open', '收盘': 'close',
                '最高': 'high', '最低': 'low', '成交量': 'volume',
                '成交额': 'amount', '涨跌幅': 'pct_change', '换手率': 'turnover'
            })
            df['date'] = pd.to_datetime(df['date'])
            df['symbol'] = symbol

            # 选定入库列
            cols = ['date', 'symbol', 'open', 'high', 'low', 'close', 'volume', 'amount', 'pct_change', 'turnover']
            df_to_save = df[[c for c in cols if c in df.columns]]

            # 写入数据库
            df_to_save.to_sql('stock_daily', self.engine, if_exists='append', index=False)
            self.logger.info(f"成功同步 {symbol} {len(df_to_save)} 条新记录到数据库")
            return True

        except Exception as e:
            self.logger.error(f"同步股票 {symbol} 失败: {str(e)}")
            return False

    def get_daily_data(self, symbol: str, start_date: str, end_date: str, adjust: str = "qfq") -> pd.DataFrame:
        """获取日线数据：先执行增量同步，再从本地MySQL读取"""
        # 1. 尝试同步最新数据
        self.sync_stock_data(symbol, adjust)

        # 2. 从数据库读取请求的范围
        query = text("""
            SELECT * FROM stock_daily 
            WHERE symbol = :symbol AND date BETWEEN :start AND :end 
            ORDER BY date ASC
        """)
        try:
            df = pd.read_sql(query, self.engine, params={
                "symbol": normalize_stock_code(symbol),
                "start": start_date,
                "end": end_date
            })
            if not df.empty:
                df['date'] = pd.to_datetime(df['date'])
            return df
        except Exception as e:
            self.logger.error(f"从数据库读取 {symbol} 失败: {str(e)}")
            return pd.DataFrame()

    def get_multiple_stocks_data(self, symbols: List[str], start_date: str, end_date: str, adjust: str = "qfq",
                                 progress_callback=None) -> pd.DataFrame:
        """批量获取多只股票数据 (修正参数匹配问题)"""
        all_data = []
        total = len(symbols)

        for i, symbol in enumerate(symbols):
            try:
                df = self.get_daily_data(symbol, start_date, end_date, adjust)
                if not df.empty:
                    all_data.append(df)

                # 调用进度回调（用于 UI 显示进度条）
                if progress_callback:
                    progress = (i + 1) / total
                    progress_callback(progress, f"已处理 {symbol}")

                # 保护性延迟，防止请求过快
                time.sleep(0.05)
            except Exception as e:
                self.logger.error(f"批量获取 {symbol} 失败: {e}")
                continue

        if all_data:
            return pd.concat(all_data, ignore_index=True)
        return pd.DataFrame()

    def get_index_data(self, index_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        """获取指数数据"""
        try:
            df = ak.stock_zh_index_daily(symbol=index_code)
            if df is None or df.empty:
                return pd.DataFrame()

            df['date'] = pd.to_datetime(df.index)
            df = df[(df['date'] >= start_date) & (df['date'] <= end_date)]
            df = df.rename(columns={
                '开盘': 'open', '收盘': 'close', '最高': 'high',
                '最低': 'low', '成交量': 'volume', '成交额': 'amount'
            })
            df['symbol'] = index_code
            return df.reset_index(drop=True)
        except Exception as e:
            self.logger.error(f"获取指数 {index_code} 失败: {str(e)}")
            return pd.DataFrame()

    def get_stock_pool(self, pool_name: str = "hs300") -> List[str]:
        """获取股票池成分股列表"""
        try:
            if pool_name == "hs300":
                df = ak.index_stock_cons(symbol="000300")
                return df['品种代码'].tolist()
            elif pool_name == "zz500":
                df = ak.index_stock_cons(symbol="000905")
                return df['品种代码'].tolist()
            elif pool_name == "cyb":
                df = ak.index_stock_cons(symbol="399006")
                return df['品种代码'].tolist()
            elif pool_name == "all":
                stock_list = self.get_stock_list("all")
                return stock_list['symbol'].tolist()
            else:
                self.logger.error(f"不支持的股票池: {pool_name}")
                return []
        except Exception as e:
            self.logger.error(f"获取股票池 {pool_name} 失败: {str(e)}")
            return []

    def get_stock_list(self, market: str = "all") -> pd.DataFrame:
        """获取全市场股票列表"""
        try:
            all_stocks = ak.stock_info_a_code_name()
            if market == "SH":
                stock_list = all_stocks[all_stocks['code'].str.startswith('6')]
            elif market == "SZ":
                stock_list = all_stocks[all_stocks['code'].str.startswith(('0', '3'))]
            else:
                stock_list = all_stocks

            stock_list = stock_list.copy()
            stock_list['code'] = stock_list['code'].apply(normalize_stock_code)
            return stock_list.rename(columns={'code': 'symbol', 'name': 'name'})
        except Exception as e:
            self.logger.error(f"获取股票列表失败: {str(e)}")
            return pd.DataFrame()

    def get_trading_dates(self, start_date: str, end_date: str) -> List[str]:
        """获取交易日历"""
        try:
            dates = ak.tool_trade_date_hist_sina()
            dates['trade_date'] = pd.to_datetime(dates['trade_date'])
            mask = (dates['trade_date'] >= start_date) & (dates['trade_date'] <= end_date)
            return dates.loc[mask, 'trade_date'].dt.strftime('%Y-%m-%d').tolist()
        except Exception as e:
            self.logger.error(f"获取交易日历失败: {str(e)}")
            return []

    def get_cache_info(self) -> Dict:
        """获取数据库存储统计信息，替代原有的文件缓存信息"""
        try:
            with self.engine.connect() as conn:
                # 查询表中的总记录数
                count_query = text("SELECT COUNT(*) FROM stock_daily")
                total_records = conn.execute(count_query).scalar()

                # 查询占用的空间大小 (仅适用于 MySQL)
                size_query = text("""
                    SELECT data_length + index_length 
                    FROM information_schema.TABLES 
                    WHERE table_name = 'stock_daily'
                """)
                total_bytes = conn.execute(size_query).scalar() or 0

            return {
                "total_files": "N/A (Database Mode)",
                "total_records": total_records,
                "total_size_mb": round(total_bytes / (1024 * 1024), 2),
                "db_status": "Connected (MySQL)"
            }
        except Exception:
            return {"db_status": "Error", "total_records": 0}