# -*- coding: utf-8 -*-
import sys
import os
import time
import random
import pandas as pd
from datetime import datetime, timedelta, date
from sqlalchemy import text
from concurrent.futures import ThreadPoolExecutor, as_completed


# ==========================================
# 🔴 核心防闪退层
# ==========================================
def main_wrapper():
    try:
        os.environ["PYTHONIOENCODING"] = "utf-8"
        print("=" * 60)
        print("🚀 仓单数据更新 (最终完美修正版)")
        print("   策略: 修复日期对象错误 + 精确校准东方财富品种名称")
        print("=" * 60)
        real_main_logic()
    except Exception as e:
        print("\n" + "!" * 60)
        print("❌ 发生致命错误 (FATAL ERROR)")
        print(f"错误信息: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\n" + "=" * 60)
        print("🛑 程序运行结束")
        return


# ==========================================
# 🔵 真实业务逻辑
# ==========================================
def real_main_logic():
    import importlib.util
    import types
    from pathlib import Path
    import akshare as ak

    print(f"✅ 检测到 AkShare 版本: {ak.__version__}")

    # --- 1. 环境初始化 ---
    print("🛠️ 初始化项目环境...")
    current_file = Path(__file__).resolve()
    project_root = None
    candidate = current_file.parent
    for _ in range(5):
        if (candidate / "qihuo").exists():
            project_root = candidate
            break
        candidate = candidate.parent
    if not project_root: project_root = current_file.parents[1]

    print(f"✅ 项目根目录: {project_root}")
    if str(project_root) not in sys.path: sys.path.insert(0, str(project_root))

    # 加载 Manager
    db_pkg_path = project_root / "qihuo" / "database"
    manager_path = db_pkg_path / "manager.py"
    if not manager_path.exists(): raise FileNotFoundError(f"找不到数据库管理文件: {manager_path}")

    if 'qihuo' not in sys.modules:
        qihuo_pkg = types.ModuleType('qihuo')
        qihuo_pkg.__path__ = [str(project_root / "qihuo")]
        sys.modules['qihuo'] = qihuo_pkg
    if 'qihuo.database' not in sys.modules:
        db_pkg = types.ModuleType('qihuo.database')
        db_pkg.__path__ = [str(db_pkg_path)]
        sys.modules['qihuo.database'] = db_pkg

    spec = importlib.util.spec_from_file_location("qihuo.database.manager", manager_path)
    db_manager = importlib.util.module_from_spec(spec)
    sys.modules["qihuo.database.manager"] = db_manager
    spec.loader.exec_module(db_manager)
    print("✅ 数据库模块加载成功")

    # --- 2. 品种映射 (严格匹配东方财富接口要求) ---
    SYMBOL_MAP = {
        # 黑色
        "RB": "螺纹钢", "HC": "热卷", "I": "铁矿石", "J": "焦炭", "JM": "焦煤",
        "SS": "不锈钢", "SF": "硅铁", "SM": "锰硅",
        # "ZC": "动力煤", # 接口不支持

        # 有色 (修正: 镍/锡 去掉"沪"字)
        "CU": "沪铜", "AL": "沪铝", "ZN": "沪锌", "NI": "镍", "SN": "锡",
        "PB": "沪铅", "AO": "氧化铝",
        # "BC": "国际铜", # 接口不支持

        # 贵金属
        "AU": "沪金", "AG": "沪银",

        # 能化
        # "SC": "原油", # 接口不支持
        "FU": "燃油", "LU": "低硫燃料油", "BU": "沥青",
        "RU": "橡胶", "NR": "20号胶", "SP": "纸浆", "BR": "丁二烯橡胶",
        "L": "塑料", "PP": "聚丙烯", "V": "PVC", "EB": "苯乙烯",
        "EG": "乙二醇", "PG": "液化石油气", "TA": "PTA", "MA": "甲醇",
        "FG": "玻璃", "SA": "纯碱", "UR": "尿素", "PF": "短纤", "PX": "对二甲苯", "SH": "烧碱",

        # 农产品
        "M": "豆粕", "Y": "豆油", "A": "豆一", "B": "豆二", "P": "棕榈",  # 修正: 棕榈油 -> 棕榈
        "C": "玉米", "CS": "玉米淀粉", "JD": "鸡蛋", "LH": "生猪",
        "SR": "白糖", "CF": "郑棉", "CY": "棉纱", "OI": "菜油", "RM": "菜粕",
        "RS": "菜籽", "AP": "苹果", "CJ": "红枣", "PK": "花生",

        # 广期所
        "SI": "工业硅", "LC": "碳酸锂"
    }

    # --- 3. 数据获取与清洗 ---
    def _parse_num(val):
        if pd.isna(val) or str(val).strip() == "": return 0.0
        try:
            return float(str(val).replace(",", ""))
        except:
            return 0.0

    def fetch_and_save_symbol(symbol, name):
        """抓取单个品种的历史仓单数据并入库"""
        try:
            time.sleep(random.uniform(0.5, 1.5))

            # 调用东方财富接口
            try:
                df = ak.futures_inventory_em(symbol=name)
            except ValueError as ve:
                if "请输入正确的 symbol" in str(ve):
                    return f"⚠️ {symbol} ({name}): 接口不支持该名称"
                raise ve

            if df is None or df.empty:
                return f"⚠️ {symbol}: 无数据"

            # 清洗数据
            df.columns = [str(c).strip() for c in df.columns]

            col_date = next((c for c in df.columns if "日期" in c), None)
            col_val = next((c for c in df.columns if "库存" in c or "仓单" in c), None)

            if not col_date or not col_val:
                return f"❌ {symbol}: 列名不匹配 {df.columns.tolist()}"

            records = []
            for _, row in df.iterrows():
                d_val = row[col_date]

                # --- 日期格式修复核心逻辑 ---
                d_obj = None
                try:
                    # 统一转为 pandas Timestamp，再转 date
                    d_obj = pd.to_datetime(d_val).date()
                except:
                    continue  # 日期无效则跳过

                # 只保留最近 90 天的数据
                if d_obj < (date.today() - timedelta(days=90)):
                    continue

                d_str = d_obj.strftime("%Y-%m-%d")
                val = _parse_num(row[col_val])

                col_chg = next((c for c in df.columns if "增减" in c), None)
                chg = _parse_num(row[col_chg]) if col_chg else 0.0

                records.append({
                    "d": d_str,
                    "s": symbol,
                    "r": val,
                    "c": chg
                })

            if not records:
                return f"⚠️ {symbol}: 无近期数据"

            # 入库
            session = db_manager.db_session()
            try:
                stmt = text("""
                    INSERT INTO futures_receipt (date, symbol, receipt, receipt_chg)
                    VALUES (:d, :s, :r, :c)
                    ON DUPLICATE KEY UPDATE 
                    receipt=VALUES(receipt), 
                    receipt_chg=VALUES(receipt_chg)
                """)
                session.execute(stmt, records)
                session.commit()
                return f"✅ {symbol}: 更新 {len(records)} 条 (最新: {records[-1]['d']})"
            except Exception as e:
                session.rollback()
                return f"❌ {symbol}: 入库失败 {e}"
            finally:
                session.close()

        except Exception as e:
            return f"❌ {symbol}: 异常 {str(e)[:50]}..."

    # --- 4. 主流程 ---
    db_manager.init_db()

    print("\n📦 开始并发抓取各品种仓单数据...")

    tasks = []
    # 使用线程池并发
    with ThreadPoolExecutor(max_workers=4) as executor:
        for sym, name in SYMBOL_MAP.items():
            tasks.append(executor.submit(fetch_and_save_symbol, sym, name))

        for future in as_completed(tasks):
            print(future.result())

    print("\n✨ 所有任务执行完毕")


if __name__ == "__main__":
    main_wrapper()
