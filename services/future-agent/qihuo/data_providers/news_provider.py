from __future__ import annotations

from pathlib import Path
import pandas as pd
import logging

logger = logging.getLogger(__name__)


class NewsProvider:
    """新闻提供器：从 MySQL 数据库读取

    数据库表：futures_news (如不存在，返回空数据)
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

    def get_news(self, key: str) -> pd.DataFrame:
        """从数据库读取新闻数据"""
        symbol = key.upper()
        
        if self.engine is None:
            return pd.DataFrame(columns=['time', 'content', 'title', 'url', 'source'])
        
        try:
            # 尝试从数据库读取
            sql = """
            SELECT publish_time as time, title, content, url, source
            FROM futures_news 
            WHERE symbol = %(symbol)s 
            ORDER BY publish_time DESC
            """
            df = pd.read_sql(sql, self.engine, params={'symbol': symbol})
            
            if not df.empty:
                logger.info(f"✅ [News] 从数据库读取 {symbol} 新闻数据: {len(df)} 条")
                return df
        except Exception as e:
            logger.debug(f"从数据库读取新闻失败: {e}")
        
        # 返回空数据框
        return pd.DataFrame(columns=['time', 'content', 'title', 'url', 'source'])
