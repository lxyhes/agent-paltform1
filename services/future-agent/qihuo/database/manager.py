import os
import re
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.ext.declarative import declarative_base
import pymysql

# 定义基类
Base = declarative_base()

# 全局变量
engine = None
db_session = None


def create_mysql_database_if_not_exists(db_url):
    """如果MySQL数据库不存在则创建"""
    try:
        # 从URL中提取数据库连接信息
        match = re.match(r'mysql\+pymysql://([^:]+):([^@]+)@([^:]+):(\d+)/(.+)', db_url)
        if match:
            username = match.group(1)
            password = match.group(2)
            host = match.group(3)
            port = match.group(4)
            database_name = match.group(5)

            # 连接到MySQL服务器(不指定数据库)
            conn = pymysql.connect(
                host=host,
                port=int(port),
                user=username,
                password=password,
                charset='utf8mb4'
            )
            cursor = conn.cursor()

            # 检查数据库是否存在
            cursor.execute(f"SHOW DATABASES LIKE '{database_name}'")
            result = cursor.fetchone()

            if not result:
                # 创建数据库
                cursor.execute(f"CREATE DATABASE `{database_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
                print(f"[Manager] Created database: {database_name}")
            else:
                print(f"[Manager] Database already exists: {database_name}")

            cursor.close()
            conn.close()
    except Exception as e:
        print(f"[Manager] Failed to create database: {e}")
        raise


def init_db(db_url=None):
    """
    初始化数据库连接
    :param db_url: 数据库连接字符串，例如 'mysql+pymysql://root:password@localhost:3306/db_name'
    """
    global engine, db_session

    # 1. 配置默认值 (如果未传入 URL)
    if not db_url:
        # 尝试从配置文件读取MySQL URL
        try:
            import yaml
            project_root = Path(__file__).parent.parent.parent
            config_path = project_root / "config" / "core.yaml"
            if config_path.exists():
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                    if 'database' in config and 'url' in config['database']:
                        db_url = config['database']['url']
                        print(f"[Manager] Loading MySQL URL from config")
        except Exception as e:
            print(f"[Manager] Failed to load config: {e}")

        # 如果还是没有URL,使用SQLite作为后备
        if not db_url:
            project_root = Path(__file__).parent.parent.parent
            sqlite_path = project_root / 'data' / 'database' / 'qihuo.db'
            db_url = f'sqlite:///{sqlite_path}'
            print(f"[Manager] Using SQLite database: {db_url}")
    else:
        print(f"[Manager] Initializing database connection: {db_url}")

    try:
        # 2. 对于MySQL,先检查并创建数据库
        if 'mysql' in db_url:
            create_mysql_database_if_not_exists(db_url)

        # 3. 配置连接参数
        connect_args = {}
        if 'mysql' in db_url:
            connect_args = {'charset': 'utf8mb4'}

        # 4. 创建引擎
        # pool_recycle=3600 防止 MySQL 连接超时断开
        # pool_pre_ping=True 每次连接前检查有效性
        engine = create_engine(
            db_url,
            echo=False,  # 设置为 True 可查看 SQL 语句
            pool_recycle=3600,
            pool_pre_ping=True,
            connect_args=connect_args
        )

        # 5. 创建线程安全的会话 (Scoped Session)
        # 这对于 Streamlit 多线程环境至关重要
        db_session = scoped_session(
            sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=engine
            )
        )

        # 6. 导入模型并建表 (确保 models.py 存在)
        # 注意：这里需要在函数内部导入，避免循环引用
        from qihuo.database import models

        # 将 query 属性绑定到 Base，方便查询
        Base.query = db_session.query_property()

        # 创建所有表结构
        Base.metadata.create_all(bind=engine)
        print("[Manager] Database connected successfully, tables confirmed")

    except Exception as e:
        print(f"[Manager] Database connection failed: {e}")
        raise e


def get_session():
    """获取当前的数据库会话"""
    if db_session is None:
        raise Exception("数据库未初始化，请先调用 init_db()")
    return db_session


def get_engine():
    """获取当前数据库引擎"""
    return engine

def get_latest_price_from_mysql(symbol):
    try:
        session = get_session()
        if session is None:
            print("Database session is None, attempting to initialize...")
            init_db()
            session = get_session()
            if session is None:
                print("Failed to initialize database session")
                return None
    except Exception as e:
        print(f"Failed to get database session: {e}")
        try:
            init_db()
            session = get_session()
        except Exception as e2:
            print(f"Failed to initialize database: {e2}")
            return None

    try:
        # 增加对 symbol 的清洗和大小写转换
        clean_symbol = str(symbol).strip().upper()
        # 兼容 daily_ohlcv 表
        sql = f"SELECT close FROM daily_ohlcv WHERE UPPER(symbol) = '{clean_symbol}' ORDER BY date DESC LIMIT 1"
        result = session.execute(sql).fetchone()
        if result:
            return float(result[0])
        return None
    except Exception as e:
        print(f"Database query failed: {e}")
        return None
    finally:
        if session:
            session.remove()