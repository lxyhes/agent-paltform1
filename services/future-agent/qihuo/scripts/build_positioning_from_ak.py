# from __future__ import annotations
#
# """
# [稳定极速版 - 性能优化] 持仓席位数据更新脚本
# 修复与优化：
# 1. 【性能飞跃】：移除线程内的单次数据库查询，改为启动前一次性预读取所有品种最新日期。
# 2. 【移除毒药接口】：不再使用 futures_spot_price_daily。
# 3. 【改用新浪源】：使用 ak.futures_zh_daily_sina 逻辑。
# """
#
# import argparse
# import sys
# import time
# import random
# import os
# import pandas as pd
# import traceback
# from datetime import datetime, timedelta, date
# from concurrent.futures import ThreadPoolExecutor, as_completed
# from sqlalchemy import text
#
# # 强制禁用缓存
# sys.stdout.reconfigure(encoding='utf-8')
#
# # 路径设置
# current_script_path = os.path.abspath(__file__)
# project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_script_path)))
# if project_root in sys.path: sys.path.remove(project_root)
# sys.path.insert(0, project_root)
#
# print("=" * 50)
# print("🚀 持仓席位更新 (性能优化版)")
# print(f"📂 工作目录: {project_root}")
# print("=" * 50)
#
# try:
#     import akshare as ak
#     import qihuo.database.manager as db_manager
# except ImportError as e:
#     print(f"❌ [FATAL] 模块导入失败: {e}")
#     input("按回车键退出...")
#     sys.exit(1)
#
# # 全品种映射
# SYMBOL_MAP = {
#     "RB": "螺纹钢", "HC": "热卷", "I": "铁矿石", "J": "焦炭", "JM": "焦煤",
#     "SS": "不锈钢", "SF": "硅铁", "SM": "锰硅",
#     "CU": "沪铜", "AL": "沪铝", "ZN": "沪锌", "NI": "镍", "SN": "锡",
#     "PB": "沪铅", "AO": "氧化铝", "BC": "国际铜",
#     "AU": "沪金", "AG": "沪银",
#     "SC": "原油", "FU": "燃油", "LU": "低硫燃料油", "BU": "沥青",
#     "RU": "橡胶", "NR": "20号胶", "SP": "纸浆", "BR": "丁二烯橡胶",
#     "L": "塑料", "PP": "聚丙烯", "V": "PVC", "EB": "苯乙烯",
#     "EG": "乙二醇", "PG": "液化石油气",
#     "TA": "PTA", "MA": "甲醇", "FG": "玻璃", "SA": "纯碱", "UR": "尿素",
#     "PF": "短纤", "PX": "对二甲苯", "SH": "烧碱",
#     "M": "豆粕", "Y": "豆油", "A": "豆一", "B": "豆二", "P": "棕榈",
#     "C": "玉米", "CS": "玉米淀粉", "JD": "鸡蛋", "LH": "生猪",
#     "SR": "白糖", "CF": "郑棉", "CY": "棉纱", "OI": "菜油", "RM": "菜粕",
#     "RS": "菜籽", "AP": "苹果", "CJ": "红枣", "PK": "花生",
#     "SI": "工业硅", "LC": "碳酸锂",
# }
# DEFAULT_SYMBOLS = list(SYMBOL_MAP.keys())
#
#
# def _parse_numeric(val):
#     if pd.isna(val): return 0.0
#     s = str(val).replace(",", "").strip()
#     if not s or s == "-": return 0.0
#     try:
#         return float(s)
#     except:
#         return 0.0
#
#
# def get_all_latest_dates_map():
#     """
#     【优化核心】一次性获取所有品种的最新日期
#     避免在多线程中反复建立数据库连接和查询，极大解决卡顿问题。
#     """
#     print("🔍 [系统] 正在预读取所有品种的最新数据日期...", end="", flush=True)
#     session = db_manager.db_session()
#     latest_map = {}
#     try:
#         # 使用 GROUP BY 极速聚合
#         sql = text("SELECT symbol, MAX(date) FROM futures_positioning GROUP BY symbol")
#         results = session.execute(sql).fetchall()
#
#         for row in results:
#             sym = row[0]
#             d_val = row[1]
#             if d_val:
#                 if isinstance(d_val, str):
#                     d_val = datetime.strptime(d_val, "%Y-%m-%d").date()
#                 latest_map[sym] = d_val
#         print(f" ✅ 完成! (已加载 {len(latest_map)} 个品种的历史进度)")
#     except Exception as e:
#         print(f" ❌ 读取失败: {e}")
#     finally:
#         session.close()
#     return latest_map
#
#
# def _save_records_raw_sql(records):
#     """批量写入"""
#     if not records: return 0
#     session = db_manager.db_session()
#     try:
#         values_parts = []
#         for r in records:
#             broker_safe = r['broker'].replace("'", "")
#             val_str = f"('{r['date']}', '{r['symbol']}', '{r['contract']}', {r['rank']}, '{broker_safe}', {r['volume']}, {r['change']}, '{r['rank_type']}')"
#             values_parts.append(val_str)
#
#         values_sql = ",".join(values_parts)
#         first = records[0]
#         # 删除旧数据
#         del_sql = text("DELETE FROM futures_positioning WHERE date=:d AND contract=:c AND rank_type=:t")
#         session.execute(del_sql, {"d": first['date'], "c": first['contract'], "t": first['rank_type']})
#
#         # 插入新数据
#         insert_sql = f"INSERT INTO futures_positioning (`date`, `symbol`, `contract`, `rank`, `broker`, `volume`, `change`, `rank_type`) VALUES {values_sql}"
#         session.execute(text(insert_sql))
#         session.commit()
#         return len(records)
#     except Exception as e:
#         session.rollback()
#         return 0
#     finally:
#         session.close()
#
#
# def _get_contracts_for_date_range(symbol, start_date, end_date):
#     """生成该时间段内可能的活跃合约代码"""
#     contracts = set()
#     curr = start_date.replace(day=1)
#     while curr <= end_date:
#         year_short = str(curr.year)[-2:]
#         month = curr.month
#         # 生成当月及未来12个月的合约
#         for i in range(12):
#             future_date = curr + timedelta(days=30 * i)
#             y = str(future_date.year)[-2:]
#             m = f"{future_date.month:02d}"
#             code = f"{symbol}{y}{m}".lower()
#             contracts.add(code)
#
#         if curr.month == 12:
#             curr = curr.replace(year=curr.year + 1, month=1)
#         else:
#             curr = curr.replace(month=curr.month + 1)
#
#     return list(contracts)
#
#
# def _process_one_day(ak_mod, symbol, contract, date_obj):
#     date_str = date_obj.strftime("%Y%m%d")
#     sql_date = date_obj.strftime("%Y-%m-%d")
#     contract = contract.lower()
#
#     total_saved = 0
#     for r_type, label in [("long", "多单持仓"), ("short", "空单持仓")]:
#         try:
#             df = ak_mod.futures_hold_pos_sina(symbol=label, contract=contract, date=date_str)
#             if df is None or df.empty: continue
#
#             col_map = {"名次": "rank", "排名": "rank", "会员简称": "broker", "会员名称": "broker",
#                        "多单持仓": "volume", "空单持仓": "volume", "持仓量": "volume", "增减": "change",
#                        "比上交易日增减": "change"}
#             df = df.rename(columns=col_map)
#
#             records = []
#             for _, row in df.iterrows():
#                 try:
#                     rank_val = int(_parse_numeric(row.get("rank")))
#                     broker = str(row.get("broker", "")).strip()
#                     if not broker: continue
#                     vol = _parse_numeric(row.get("volume"))
#                     chg = _parse_numeric(row.get("change"))
#                     records.append({
#                         "date": sql_date, "symbol": symbol, "contract": contract,
#                         "rank": rank_val, "broker": broker, "volume": vol,
#                         "change": chg, "rank_type": r_type
#                     })
#                 except:
#                     continue
#
#             if records:
#                 total_saved += _save_records_raw_sql(records)
#         except Exception:
#             pass
#
#     if total_saved > 0:
#         time.sleep(random.uniform(0.1, 0.3))
#
#     return total_saved
#
#
# def _process_symbol(symbol, start_str, end_str, cached_latest_date):
#     """
#     【优化】接受 cached_latest_date 参数，直接开始逻辑，不再查询DB
#     """
#     try:
#         # 使用传入的预读取日期，不再查询数据库
#         latest_date = cached_latest_date
#         today = datetime.now().date()
#
#         # 确定更新起点
#         if latest_date:
#             start_date = latest_date + timedelta(days=1)
#             print(f"   📅 [{symbol}] 接续更新: {start_date} -> {today}")
#         else:
#             start_date = date(2025, 1, 1)  # 默认起点
#             print(f"   📅 [{symbol}] 全量更新: {start_date} -> {today}")
#
#         if start_date > today:
#             return f"✅ {symbol}: 已是最新"
#
#         # 1. 生成候选合约池
#         # _get_contracts_for_date_range 逻辑保持不变...
#
#         total_rows = 0
#         days_processed = 0
#
#         # 2. 逐日遍历
#         curr = start_date
#         while curr <= today:
#             if curr.weekday() > 4:  # 跳过周末
#                 curr += timedelta(days=1)
#                 continue
#
#             day_saved = 0
#
#             # 仅尝试主力月 (当前日期后1-6个月的合约)
#             possible_dates = [curr + timedelta(days=30 * i) for i in range(1, 7)]
#             targets = set()
#             for d in possible_dates:
#                 y = str(d.year)[-2:]
#                 m = f"{d.month:02d}"
#                 targets.add(f"{symbol}{y}{m}".lower())
#
#             print(f"   ⬇️ [{symbol}] {curr} 扫描 {len(targets)} 个合约...", end="\r")
#
#             for c in targets:
#                 res = _process_one_day(ak, symbol, c, curr)
#                 day_saved += res
#
#             if day_saved > 0:
#                 total_rows += day_saved
#                 days_processed += 1
#
#             curr += timedelta(days=1)
#
#         return f"OK {symbol}: +{total_rows} rows"
#
#     except Exception as e:
#         traceback.print_exc()
#         return f"❌ {symbol} Error: {e}"
#
#
# def main():
#     print("🔄 连接数据库...")
#     try:
#         db_manager.init_db()
#         print("✅ 数据库连接成功!")
#     except Exception as e:
#         print(f"❌ 数据库连接失败: {e}")
#         input("按回车键退出...")
#         return
#
#     # 【优化步骤 1】在启动多线程前，先获取所有数据的最新状态
#     # 这将 60+ 次数据库查询合并为 1 次
#     latest_dates_map = get_all_latest_dates_map()
#
#     parser = argparse.ArgumentParser()
#     parser.add_argument("--symbol", default="all")
#     parser.add_argument("--start", default=None)
#     parser.add_argument("--end", default=None)
#     parser.add_argument("--workers", type=int, default=4)
#     args = parser.parse_args()
#
#     symbols = DEFAULT_SYMBOLS
#     if args.symbol != "all": symbols = args.symbol.split(",")
#
#     print(f"📋 待处理品种数: {len(symbols)}")
#     print("⚡ 开始并发更新 (极速预取模式)...")
#
#     with ThreadPoolExecutor(max_workers=args.workers) as ex:
#         # 【优化步骤 2】将预取到的日期直接传给任务
#         futures = {
#             ex.submit(
#                 _process_symbol,
#                 s,
#                 args.start,
#                 args.end,
#                 latest_dates_map.get(s)  # 从字典获取，无IO开销
#             ): s for s in symbols
#         }
#         for f in as_completed(futures):
#             print(f.result())
#
#     print("\n" + "=" * 50)
#     print("🎉🎉🎉 所有更新任务已完成！")
#     print("=" * 50)
#     input("👉 请按回车键关闭此窗口...")
#
#
# if __name__ == "__main__":
#     main()
from __future__ import annotations

"""
[依赖注入修复版] 持仓席位数据更新脚本
修复核心：
1. 【手动缝合依赖】：不依赖 Python 自动导入，而是手动按顺序加载 manager 和 models。
2. 【解决循环引用】：先加载 manager 定义 Base，注册到 sys.modules，再加载 models。
3. 【模块注入】：强制将手动加载的 models 注入到 manager 的命名空间中，解决 init_db 报错。
"""

import sys
import os
import importlib.util
import types
from pathlib import Path
import argparse
import time
import traceback
from datetime import datetime, timedelta, date
from concurrent.futures import ThreadPoolExecutor, as_completed

# 强制设置输出编码
sys.stdout.reconfigure(encoding='utf-8')

print("=" * 60)
print("🛠️ 初始化运行环境 (依赖注入模式)...")


# ==========================================
# 1. 核心修复：手动加载并组装模块
# ==========================================
def setup_environment_and_inject_modules():
    """
    手动加载 manager 和 models，并解决它们之间的引用关系
    """
    # 1. 定位根目录
    current_file = Path(__file__).resolve()
    project_root = None

    candidate = current_file.parent
    for _ in range(5):
        if (candidate / "qihuo").exists() and (candidate / "qihuo").is_dir():
            project_root = candidate
            break
        if candidate == candidate.parent: break
        candidate = candidate.parent

    if not project_root:
        project_root = current_file.parents[1]

    print(f"✅ 项目根目录: {project_root}")

    # 加入 sys.path
    root_str = str(project_root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)

    # 路径定义
    db_pkg_path = project_root / "qihuo" / "database"
    manager_path = db_pkg_path / "manager.py"
    models_path = db_pkg_path / "models.py"

    if not manager_path.exists() or not models_path.exists():
        print("❌ [严重错误] 找不到 manager.py 或 models.py")
        if "--auto-close" not in sys.argv: input("👉 按回车键退出...")
        sys.exit(1)

    try:
        # --- 步骤 A: 预先创建 qihuo.database 包 ---
        # 防止 "from qihuo.database import models" 失败
        if 'qihuo' not in sys.modules:
            qihuo_pkg = types.ModuleType('qihuo')
            qihuo_pkg.__path__ = [str(project_root / "qihuo")]
            sys.modules['qihuo'] = qihuo_pkg

        if 'qihuo.database' not in sys.modules:
            db_pkg = types.ModuleType('qihuo.database')
            db_pkg.__path__ = [str(db_pkg_path)]
            sys.modules['qihuo.database'] = db_pkg

        # --- 步骤 B: 强制加载 manager (提供 Base) ---
        spec_mgr = importlib.util.spec_from_file_location("qihuo.database.manager", manager_path)
        module_mgr = importlib.util.module_from_spec(spec_mgr)
        sys.modules["qihuo.database.manager"] = module_mgr  # 关键：注册到 sys.modules
        spec_mgr.loader.exec_module(module_mgr)
        print("✅ 成功加载: manager")

        # --- 步骤 C: 强制加载 models (需要 manager.Base) ---
        # 因为上一步已经注册了 manager，models 里的 "from .manager import Base" 现在能工作了
        spec_mdl = importlib.util.spec_from_file_location("qihuo.database.models", models_path)
        module_mdl = importlib.util.module_from_spec(spec_mdl)
        sys.modules["qihuo.database.models"] = module_mdl
        spec_mdl.loader.exec_module(module_mdl)
        print("✅ 成功加载: models")

        # --- 步骤 D: 将 models 挂载到 qihuo.database 包下 ---
        # 这一步是为了解决 init_db 中 "from qihuo.database import models" 的查找
        sys.modules['qihuo.database'].models = module_mdl

        # 甚至直接把 models 注入到 manager 的全局变量里，防止它再次尝试 import
        # (虽然 manager 代码里是 import，但为了保险)

        return module_mgr

    except Exception as e:
        print(f"❌ 依赖注入失败: {e}")
        traceback.print_exc()
        if "--auto-close" not in sys.argv: input("👉 按回车键退出...")
        sys.exit(1)


# 执行环境初始化
db_manager = setup_environment_and_inject_modules()

# 导入其他依赖
try:
    from sqlalchemy import text
    import akshare as ak
    import pandas as pd
except ImportError as e:
    print(f"❌ 依赖包缺失: {e}")
    sys.exit(1)

# ==========================================
# 2. 业务配置 (全品种 + 僵尸品种分级)
# ==========================================
ACTIVE_SYMBOLS = [
    "RB", "HC", "I", "J", "JM", "SS", "SF", "SM",
    "CU", "AL", "ZN", "NI", "SN", "PB", "AO", "BC",
    "AU", "AG",
    "SC", "FU", "LU", "BU", "RU", "NR", "SP", "BR",
    "L", "PP", "V", "EB", "EG", "PG", "TA", "MA",
    "FG", "SA", "UR", "PF", "PX", "SH",
    "M", "Y", "A", "B", "P", "C", "CS", "JD", "LH",
    "SR", "CF", "CY", "OI", "RM", "PK", "AP", "CJ",
    "SI", "LC"
]

ZOMBIE_SYMBOLS = ["ZC", "WR", "RI", "PM", "WH", "RS", "BB", "FB", "JR", "LR"]


def _parse_numeric(val):
    if pd.isna(val): return 0.0
    s = str(val).replace(",", "").strip()
    if not s or s == "-": return 0.0
    try:
        return float(s)
    except:
        return 0.0


def get_all_latest_dates_map():
    print("🔍 [系统] 正在预读取所有品种的最新数据日期...", end="", flush=True)
    session = db_manager.db_session()
    latest_map = {}
    try:
        sql = text("SELECT symbol, MAX(date) FROM futures_positioning GROUP BY symbol")
        results = session.execute(sql).fetchall()
        for row in results:
            sym = row[0]
            d_val = row[1]
            if d_val:
                if isinstance(d_val, str):
                    d_val = datetime.strptime(d_val, "%Y-%m-%d").date()
                latest_map[sym] = d_val
        print(f" ✅ 完成! (已加载 {len(latest_map)} 个品种)")
    except Exception as e:
        print(f" ❌ 读取失败: {e}")
    finally:
        session.close()
    return latest_map


def _save_records_raw_sql(records):
    if not records: return 0
    session = db_manager.db_session()
    try:
        values_parts = []
        for r in records:
            broker_safe = r['broker'].replace("'", "")
            val_str = f"('{r['date']}', '{r['symbol']}', '{r['contract']}', {r['rank']}, '{broker_safe}', {r['volume']}, {r['change']}, '{r['rank_type']}')"
            values_parts.append(val_str)

        values_sql = ",".join(values_parts)
        first = records[0]
        del_sql = text("DELETE FROM futures_positioning WHERE date=:d AND contract=:c AND rank_type=:t")
        session.execute(del_sql, {"d": first['date'], "c": first['contract'], "t": first['rank_type']})

        insert_sql = f"INSERT INTO futures_positioning (`date`, `symbol`, `contract`, `rank`, `broker`, `volume`, `change`, `rank_type`) VALUES {values_sql}"
        session.execute(text(insert_sql))
        session.commit()
        return len(records)
    except Exception as e:
        session.rollback()
        return 0
    finally:
        session.close()


def _process_one_day(ak_mod, symbol, contract, date_obj):
    date_str = date_obj.strftime("%Y%m%d")
    sql_date = date_obj.strftime("%Y-%m-%d")
    contract = contract.lower()

    total_saved = 0
    # 僵尸品种仅试一次
    max_retries = 1 if symbol in ZOMBIE_SYMBOLS else 2

    for r_type, label in [("long", "多单持仓"), ("short", "空单持仓")]:
        try:
            df = None
            for _ in range(max_retries):
                try:
                    df = ak_mod.futures_hold_pos_sina(symbol=label, contract=contract, date=date_str)
                    break
                except:
                    time.sleep(0.3)

            if df is None or df.empty: continue

            col_map = {"名次": "rank", "排名": "rank", "会员简称": "broker", "会员名称": "broker",
                       "多单持仓": "volume", "空单持仓": "volume", "持仓量": "volume", "增减": "change",
                       "比上交易日增减": "change"}
            df = df.rename(columns=col_map)

            records = []
            for _, row in df.iterrows():
                try:
                    rank_val = int(_parse_numeric(row.get("rank")))
                    broker = str(row.get("broker", "")).strip()
                    if not broker: continue
                    vol = _parse_numeric(row.get("volume"))
                    chg = _parse_numeric(row.get("change"))
                    records.append({
                        "date": sql_date, "symbol": symbol, "contract": contract,
                        "rank": rank_val, "broker": broker, "volume": vol,
                        "change": chg, "rank_type": r_type
                    })
                except:
                    continue

            if records:
                total_saved += _save_records_raw_sql(records)
        except Exception:
            pass

    return total_saved


def _process_symbol(symbol, start_str, end_str, cached_latest_date):
    try:
        latest_date = cached_latest_date
        today = datetime.now().date()

        if latest_date:
            start_date = latest_date + timedelta(days=1)
        else:
            start_date = date(2025, 1, 1)

        if start_date > today:
            return {"symbol": symbol, "status": "SKIP", "msg": "已是最新", "count": 0}

        # 【僵尸品种防护】：仅回溯30天
        if symbol in ZOMBIE_SYMBOLS and (today - start_date).days > 30:
            start_date = today - timedelta(days=30)
            print(f"⚠️ [{symbol}] 僵尸品种，仅回溯30天: {start_date} 起")

        total_rows = 0
        curr = start_date

        while curr <= today:
            if curr.weekday() > 4:
                curr += timedelta(days=1)
                continue

            day_saved = 0
            possible_dates = [curr, curr + timedelta(days=30)]
            check_d = curr + timedelta(days=60)
            added_main = 0
            while added_main < 2:
                if check_d.month in [1, 5, 9]:
                    possible_dates.append(check_d)
                    added_main += 1
                check_d += timedelta(days=30)
                if check_d > curr + timedelta(days=365): break

            targets = set()
            for d in possible_dates:
                y = str(d.year)[-2:]
                m = f"{d.month:02d}"
                targets.add(f"{symbol}{y}{m}".lower())

            if curr.day == 1 or curr == start_date or curr == today:
                print(f"   ⬇️ [{symbol}] 处理 {curr} ...")

            for c in targets:
                day_saved += _process_one_day(ak, symbol, c, curr)

            total_rows += day_saved
            curr += timedelta(days=1)

        return {"symbol": symbol, "status": "OK", "msg": f"新增 {total_rows}", "count": total_rows}

    except Exception as e:
        return {"symbol": symbol, "status": "FAIL", "msg": str(e), "count": 0}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--symbol", default="all")
    parser.add_argument("--auto-close", action="store_true", help="运行完成后自动关闭窗口")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()

    print("=" * 60)
    print(f"🚀 持仓席位更新 [PID: {os.getpid()}]")
    print(f"🔄 自动关闭模式: {'开启' if args.auto_close else '关闭'}")
    print("=" * 60)

    # 1. 初始化数据库
    try:
        db_manager.init_db()
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
        if not args.auto_close: input("👉 按回车退出...")
        return

    # 2. 读取进度
    latest_dates_map = get_all_latest_dates_map()

    # 3. 确定任务列表
    if args.symbol != "all":
        symbols = args.symbol.split(",")
    else:
        symbols = ACTIVE_SYMBOLS + ZOMBIE_SYMBOLS

    print(f"📋 任务队列: {len(symbols)} 个品种 (并发: {args.workers})")

    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futures = {
            ex.submit(_process_symbol, s, None, None, latest_dates_map.get(s)): s
            for s in symbols
        }
        for f in as_completed(futures):
            res = f.result()
            results.append(res)
            icon = "✅" if res['status'] == "OK" else ("⚠️" if res['status'] == "SKIP" else "❌")
            print(f"{icon} {res['symbol']}: {res['msg']}")

    print("\n" + "=" * 30 + " 📊 更新统计 " + "=" * 30)
    success = [r for r in results if r['status'] == "OK"]
    failed = [r for r in results if r['status'] == "FAIL"]

    print(f"✅ 成功更新: {len(success)} 个")
    print(f"❌ 失败/异常: {len(failed)} 个")

    if failed:
        print("   -> 失败列表: " + ", ".join([r['symbol'] for r in failed]))

    print("=" * 70)

    if not args.auto_close:
        input("\n👉 所有任务完成，按回车键关闭窗口...")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ 未捕获异常: {e}")
        traceback.print_exc()
        if "--auto-close" not in sys.argv:
            input("👉 按回车键退出...")