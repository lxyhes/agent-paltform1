import sys
import os
import yaml
from pathlib import Path
import pandas as pd
import numpy as np
from sqlalchemy.dialects.mysql import insert

# ==========================================
# 1. 路径与环境配置
# ==========================================
current_file = Path(__file__).resolve()
project_root = current_file.parents[2]
str_project_root = str(project_root)
if str_project_root in sys.path:
    sys.path.remove(str_project_root)
sys.path.insert(0, str_project_root)

DATA_ROOT = project_root / "data" / "database"


def get_database_url():
    """从配置文件读取数据库URL"""
    config_path = project_root / "config" / "core.yaml"
    if config_path.exists():
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                if 'database' in config and 'url' in config['database']:
                    return config['database']['url']
        except Exception as e:
            print(f"[WARN] Failed to load config: {e}")
    return None

# ==========================================
# 2. 导入数据库模块
# ==========================================
try:
    from qihuo.database.manager import init_db, get_engine, db_session
    from qihuo.database.models import (
        FuturesInventory, FuturesReceipt, FuturesPositioning,
        FuturesTermStructure, FuturesBasis, FuturesTechnical
    )
except ImportError as e:
    print(f"❌ 导入错误: {e}")
    sys.exit(1)


# ==========================================
# 3. 核心工具函数 (版本兼容修复)
# ==========================================
def clean_df(df):
    """
    清洗 DataFrame：
    1. 将所有 NaN 替换为 None (MySQL 才能识别为 NULL)
    2. 确保数据类型为 object，防止 pandas 自动把 None 变回 NaN
    """
    return df.astype(object).where(pd.notnull(df), None)


def bulk_upsert(model, data_list, batch_size=1000):
    """批量插入或更新 (自动兼容 SQLAlchemy 旧版本)"""
    if not data_list:
        return

    total = len(data_list)
    print(f"  -> 正在写入 {total} 条数据到 {model.__tablename__}...")

    try:
        # 获取当前引擎
        current_engine = get_engine()
        if current_engine is None:
            print(f"  ❌ 引擎未初始化,请先调用 init_db()")
            return

        with current_engine.connect() as conn:
            for i in range(0, total, batch_size):
                batch = data_list[i: i + batch_size]
                stmt = insert(model).values(batch)

                # --- [核心修复] 版本兼容性检测 ---
                update_vals = None
                if hasattr(stmt, 'excluded'):
                    # 新版 SQLAlchemy (1.4+)
                    update_vals = stmt.excluded
                elif hasattr(stmt, 'inserted'):
                    # 旧版 SQLAlchemy (1.3.x)
                    update_vals = stmt.inserted

                if update_vals is not None:
                    # 排除自动维护的字段
                    exclude_cols = ['id', 'created_at', 'updated_at']

                    # 构建更新字典：只更新传入数据中存在的字段
                    # 动态获取 batch 中第一条数据的 key 作为参考
                    batch_keys = batch[0].keys()

                    update_dict = {}
                    for key in batch_keys:
                        if key not in exclude_cols:
                            # 尝试从 update_vals (excluded/inserted) 中获取对应的列对象
                            if hasattr(update_vals, key):
                                update_dict[key] = getattr(update_vals, key)

                    if update_dict:
                        stmt = stmt.on_duplicate_key_update(update_dict)
                else:
                    print("  ⚠️ 警告: 无法检测到 upsert 属性，将执行普通插入(可能会报主键冲突)")

                # --- 执行 ---
                conn.execute(stmt)
                # 旧版本 SQLAlchemy 通常需要显式 commit 才能生效，即使是 connect() 上下文
                # 除非开启了 autocommit
                # 安全起见，这里显式 commit (如果是 Transaction 对象则忽略)
                if hasattr(conn, 'commit'):
                    conn.commit()

    except Exception as e:
        print(f"  ❌ 写入失败: {e}")
        if data_list:
            print(f"  [调试] 第一条数据样本: {data_list[0]}")


def check_dir(path_name):
    target = DATA_ROOT / path_name
    if not target.exists():
        return False
    return True


# ==========================================
# 4. 迁移逻辑函数
# ==========================================
def migrate_inventory():
    print(">>> 迁移库存数据 (Inventory)...")
    if not check_dir("inventory"): return

    data = []
    for p in (DATA_ROOT / "inventory").glob("*/inventory.csv"):
        try:
            symbol = p.parent.name.upper()
            df = pd.read_csv(p)
            df = clean_df(df)

            for _, row in df.iterrows():
                data.append({
                    "date": row['date'],
                    "symbol": symbol,
                    "inventory": row.get('value'),
                    "inventory_chg": row.get('change')
                })
        except Exception as e:
            print(f"  读取出错 {p.name}: {e}")

    bulk_upsert(FuturesInventory, data)


def migrate_receipt():
    print(">>> 迁移仓单数据 (Receipt)...")
    if not check_dir("receipt"): return

    data = []
    for p in (DATA_ROOT / "receipt").glob("*/receipt.csv"):
        try:
            symbol = p.parent.name.upper()
            df = pd.read_csv(p)
            df = clean_df(df)

            for _, row in df.iterrows():
                data.append({
                    "date": row['date'],
                    "symbol": symbol,
                    "receipt": row.get('receipt'),
                    "receipt_chg": row.get('change')
                })
        except Exception:
            continue
    bulk_upsert(FuturesReceipt, data)


def migrate_basis():
    print(">>> 迁移基差数据 (Basis)...")
    if not check_dir("basis"): return

    data = []
    for p in (DATA_ROOT / "basis").glob("*/basis_data.csv"):
        try:
            symbol = p.parent.name.upper()
            df = pd.read_csv(p)
            df = clean_df(df)

            for _, row in df.iterrows():
                data.append({
                    "date": row['date'],
                    "symbol": symbol,
                    "spot_price": row.get('spot_price'),
                    "near_contract": row.get('near_contract'),
                    "near_price": row.get('near_contract_price'),
                    "dom_contract": row.get('dominant_contract'),
                    "dom_price": row.get('dominant_contract_price'),
                    "near_basis": row.get('near_basis'),
                    "dom_basis": row.get('dom_basis'),
                    "near_basis_rate": row.get('near_basis_rate'),
                    "dom_basis_rate": row.get('dom_basis_rate'),
                })
        except Exception:
            continue
    bulk_upsert(FuturesBasis, data)


def migrate_term_structure():
    print(">>> 迁移期限结构数据 (Term Structure)...")
    if not check_dir("term_structure"): return

    data = []
    for p in (DATA_ROOT / "term_structure").glob("*/term_structure.csv"):
        try:
            generic_symbol = p.parent.name.upper()
            df = pd.read_csv(p)
            df = clean_df(df)

            for _, row in df.iterrows():
                date_val = str(row['date']).replace('-', '') if row['date'] else None

                data.append({
                    "date": date_val,
                    "symbol": generic_symbol,
                    "contract": row['symbol'],
                    "close": row.get('close'),
                    "volume": row.get('volume'),
                    "open_interest": row.get('open_interest'),
                    "roll_yield": row.get('roll_yield')
                })
        except Exception:
            continue
    bulk_upsert(FuturesTermStructure, data)


def migrate_positioning():
    print(">>> 迁移持仓席位数据 (Positioning)...")
    if not check_dir("positioning"): return

    data = []
    target_dir = DATA_ROOT / "positioning"
    for folder in target_dir.iterdir():
        if not folder.is_dir(): continue

        symbol = folder.name.upper()

        # 多头
        long_f = folder / "long_position_ranking.csv"
        if long_f.exists():
            try:
                df = pd.read_csv(long_f)
                df = clean_df(df)
                for _, row in df.iterrows():
                    data.append({
                        "date": row['date'], "symbol": symbol, "contract": row.get('contract'),
                        "rank": row['排名'], "broker": row['会员简称'], "volume": row['持仓量'],
                        "change": row['比上交易增减'], "rank_type": "long"
                    })
            except Exception:
                pass

        # 空头
        short_f = folder / "short_position_ranking.csv"
        if short_f.exists():
            try:
                df = pd.read_csv(short_f)
                df = clean_df(df)
                for _, row in df.iterrows():
                    data.append({
                        "date": row['date'], "symbol": symbol, "contract": row.get('contract'),
                        "rank": row['排名'], "broker": row['会员简称'], "volume": row['持仓量'],
                        "change": row['比上交易增减'], "rank_type": "short"
                    })
            except Exception:
                pass

        if len(data) > 5000:
            bulk_upsert(FuturesPositioning, data)
            data = []

    if data:
        bulk_upsert(FuturesPositioning, data)


def migrate_technical():
    print(">>> 迁移技术指标数据 (Technical)...")
    if not check_dir("technical_analysis"): return

    data = []
    for p in (DATA_ROOT / "technical_analysis").glob("*/main_indicators.csv"):
        try:
            symbol = p.parent.name.upper()
            df = pd.read_csv(p)
            df = clean_df(df)

            col_map = {
                "时间": "date", "开盘": "open", "最高": "high", "最低": "low", "收盘": "close",
                "成交量": "volume", "持仓量": "open_interest", "MA5": "ma5", "MA10": "ma10",
                "MA20": "ma20", "MA60": "ma60", "MACD": "macd", "MACD_SIGNAL": "macd_signal",
                "MACD_HIST": "macd_hist", "RSI14": "rsi14", "ATR14": "atr14", "CCI20": "cci20",
                "OBV": "obv"
            }

            for _, row in df.iterrows():
                item = {"symbol": symbol}
                for csv_col, db_col in col_map.items():
                    if csv_col in row:
                        item[db_col] = row[csv_col]
                data.append(item)
        except Exception:
            continue

    bulk_upsert(FuturesTechnical, data)


# ==========================================
# 5. 主入口
# ==========================================
if __name__ == "__main__":
    print("\n========== 开始迁移 ==========")
    print("初始化数据库表结构...")

    db_url = get_database_url()
    if db_url:
        print(f"[INFO] 使用MySQL数据库: {db_url}")
        init_db(db_url)
    else:
        print("[WARN] 未找到MySQL配置,使用SQLite数据库")
        init_db()

    try:
        migrate_inventory()
        migrate_receipt()
        migrate_basis()
        migrate_term_structure()
        migrate_technical()
        migrate_positioning()
        print("\n✅✅✅ 所有数据迁移任务完成！")
    except Exception as e:
        print(f"\n❌ 发生未捕获的错误: {e}")