import pandas as pd
from sqlalchemy import create_engine
import logging

# 数据库配置
DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "Hw1685168",  # 请确认您的密码
    "database": "factor_hub",  # 图片所示数据库名
    "charset": "utf8"
}

# 创建数据库引擎
DB_URL = f"mysql+pymysql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}?charset={DB_CONFIG['charset']}"
engine = create_engine(DB_URL)


def get_data_from_db(table_name: str, symbol: str = None, date_col: str = 'date') -> pd.DataFrame:
    """
    通用数据库读取函数
    :param table_name: 表名 (如 'futures_inventory', 'futures_basis' 等)
    :param symbol: 品种代码 (如 'RB', 'SN')
    :return: DataFrame
    """
    try:
        query = f"SELECT * FROM {table_name}"
        if symbol:
            # 假设表中有 symbol 或 variety 字段
            query += f" WHERE symbol = '{symbol}' OR variety = '{symbol}'"

        df = pd.read_sql(query, engine)

        # 统一日期格式
        if date_col in df.columns:
            df[date_col] = pd.to_datetime(df[date_col])
            df = df.sort_values(date_col)

        return df
    except Exception as e:
        logging.error(f"数据库读取失败 [{table_name}]: {e}")
        return pd.DataFrame()