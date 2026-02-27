from __future__ import annotations
import pandas as pd
import akshare as ak
from datetime import datetime, timedelta
import logging
import os
from pathlib import Path
from functools import lru_cache

# 配置日志
logger = logging.getLogger(__name__)


class InventoryProvider:
    """
    [数据库版] 库存/仓单提供器
    策略：
    1. 优先从 MySQL 数据库读取。
    2. 只有当本地数据不是"最新"（今天或昨天）时，才尝试联网获取【当前最新一期】数据。
    3. 严禁执行"逐日历史回溯"（Backfill），防止卡死。
    """

    def __init__(self, database_dir: str = "qihuo/database/inventory") -> None:
        # 初始化数据库连接
        from qihuo.database.manager import init_db, get_engine
        from sqlalchemy import create_engine
        
        try:
            init_db()
            self.engine = get_engine()
        except Exception as e:
            logger.error(f"数据库初始化失败: {e}")
            self.engine = None

    def get_inventory_series(self, series: str, try_online: bool = True) -> pd.DataFrame:
        """
        获取库存时间序列数据
        :param series: 品种代码 (如 'AU', 'RB')
        :param try_online: 是否允许联网更新（仅限最新数据）
        :return: DataFrame (columns: date, inventory, ...)
        """
        symbol = series.upper()

        # 1. 从数据库读取数据
        local_df = self._load_from_db(symbol)

        # 2. 检查是否需要联网 (如果没有数据，或者数据不是最新的)
        need_update = False
        if local_df.empty:
            need_update = True
        elif try_online:
            # 检查最后一条日期
            if 'date' in local_df.columns:
                last_date_str = str(local_df['date'].iloc[-1])
                try:
                    last_date = pd.to_datetime(last_date_str).date()
                    # 如果最后一条数据比昨天还早，尝试更新
                    # (注意：期货库存通常下午或晚上更新，所以今天上午可能只有昨天的数据)
                    if last_date < datetime.now().date() - timedelta(days=1):
                        need_update = True
                    else:
                        logger.info(f"✅ [Inventory] {symbol} 本地数据已是最新 ({last_date})，跳过联网")
                except:
                    need_update = True

        # 3. 如果不需要更新，直接返回
        if not need_update or not try_online:
            return local_df

        # 4. 联网获取最新数据 (仅一次请求，不循环)
        logger.info(f"📡 [Inventory] 正在获取 {symbol} 最新库存数据...")
        new_data = self._fetch_latest_inventory(symbol)

        if not new_data.empty:
            # 合并数据
            combined_df = self._merge_data(local_df, new_data)
            # 保存更新到数据库
            self._save_to_db(symbol, combined_df)
            return combined_df
        else:
            logger.warning(f"⚠️ [Inventory] {symbol} 联网获取失败或无新数据，返回本地数据")
            return local_df

    def _load_from_db(self, symbol: str) -> pd.DataFrame:
        """从 MySQL 数据库读取库存数据"""
        if self.engine is None:
            return pd.DataFrame()
        
        try:
            # 优先查询库存表
            sql_inv = """
            SELECT date, inventory as value 
            FROM futures_inventory 
            WHERE symbol = %(symbol)s 
            ORDER BY date ASC
            """
            df = pd.read_sql(sql_inv, self.engine, params={'symbol': symbol})
            
            # 如果库存表为空，尝试查询仓单表
            if df.empty:
                sql_rec = """
                SELECT date, receipt as value 
                FROM futures_receipt 
                WHERE symbol = %(symbol)s 
                ORDER BY date ASC
                """
                df = pd.read_sql(sql_rec, self.engine, params={'symbol': symbol})
            
            if not df.empty:
                df['date'] = pd.to_datetime(df['date'])
                logger.info(f"✅ [Inventory] 从数据库读取 {symbol} 数据: {len(df)} 条")
            
            return df
        except Exception as e:
            logger.error(f"❌ [Inventory] 从数据库读取 {symbol} 失败: {e}")
            return pd.DataFrame()

    def _save_to_db(self, symbol: str, df: pd.DataFrame):
        """保存数据到 MySQL 数据库"""
        if self.engine is None or df.empty:
            return
        
        try:
            from qihuo.database.manager import get_session
            from qihuo.database.models import FuturesInventory
            from sqlalchemy import text
            
            session = get_session()
            
            # 转换为标准格式
            df_copy = df.copy()
            df_copy['date'] = pd.to_datetime(df_copy['date']).dt.date
            df_copy['symbol'] = symbol.upper()
            
            # 使用 INSERT IGNORE 避免重复
            for _, row in df_copy.iterrows():
                try:
                    session.execute(
                        text("""
                        INSERT IGNORE INTO futures_inventory (date, symbol, inventory)
                        VALUES (:date, :symbol, :inventory)
                        """),
                        {
                            'date': row['date'],
                            'symbol': row['symbol'],
                            'inventory': row.get('value', row.get('inventory', 0))
                        }
                    )
                except Exception as e:
                    logger.debug(f"插入数据失败: {e}")
                    continue
            
            session.commit()
            session.remove()
            logger.info(f"✅ [Inventory] 保存 {symbol} 数据到数据库成功")
        except Exception as e:
            logger.error(f"❌ [Inventory] 保存到数据库失败: {e}")

    def _fetch_latest_inventory(self, symbol: str) -> pd.DataFrame:
        """
        联网获取数据 - 针对不同品种的简化逻辑
        注意：Akshare 的接口经常变动，这里使用较通用的接口
        """
        try:
            # 简单映射 (示例，实际可能需要更完整的映射表)
            name_map = {
                "AU": "沪金", "AG": "沪银", "CU": "沪铜", "AL": "沪铝",
                "ZN": "沪锌", "PB": "沪铅", "NI": "沪镍", "SN": "沪锡",
                "RB": "螺纹", "HC": "热卷", "FU": "燃油", "BU": "沥青",
                "RU": "橡胶", "SP": "纸浆", "SC": "原油",
                "M": "豆粕", "Y": "豆油", "P": "棕榈", "C": "玉米",
                "I": "铁矿", "J": "焦炭", "JM": "焦煤",
                "CF": "郑棉", "SR": "白糖", "TA": "PTA", "MA": "甲醇",
                "FG": "玻璃", "SA": "纯碱"
            }

            cn_name = name_map.get(symbol, symbol)

            # 优先尝试 futures_inventory_em (返回的是历史序列，不仅仅是单日)
            # 这是一个非常高效的接口，一次返回所有历史，不需要 for 循环
            df = ak.futures_inventory_em(symbol=cn_name)

            if df is not None and not df.empty:
                # 清洗数据
                df.rename(columns={"日期": "date", "库存": "inventory"}, inplace=True)
                df['date'] = pd.to_datetime(df['date'])
                df['inventory'] = pd.to_numeric(df['inventory'], errors='coerce')
                df = df[['date', 'inventory']].dropna()
                logger.info(f"✅ [Inventory] 成功获取 {symbol}({cn_name}) 全量历史数据: {len(df)} 条")
                return df

        except Exception as e:
            logger.debug(f"尝试 EM 接口失败: {e}")

        return pd.DataFrame()

    def _merge_data(self, old_df: pd.DataFrame, new_df: pd.DataFrame) -> pd.DataFrame:
        if old_df.empty:
            return new_df.sort_values('date').drop_duplicates(subset=['date'], keep='last')

        if new_df.empty:
            return old_df

        # 合并并去重
        combined = pd.concat([old_df, new_df])
        combined['date'] = pd.to_datetime(combined['date'])
        combined = combined.sort_values('date').drop_duplicates(subset=['date'], keep='last')
        return combined
