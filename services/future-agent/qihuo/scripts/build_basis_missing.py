# from __future__ import annotations
#
# import argparse
# import sys
# import time
# import random
# import warnings
# from pathlib import Path
# from typing import List, Dict
#
# import pandas as pd
#
#
# def _to_yyyymmdd(s: str) -> str:
#     return pd.to_datetime(s).strftime("%Y%m%d")
#
#
# def _normalize(df: pd.DataFrame) -> pd.DataFrame:
#     if df is None or df.empty:
#         return pd.DataFrame()
#
#     # 标准 ak.futures_spot_price_daily 字段直接映射
#     cols = [
#         "date",
#         "symbol",
#         "spot_price",
#         "near_contract",
#         "near_contract_price",
#         "dominant_contract",
#         "dominant_contract_price",
#         "near_basis",
#         "dom_basis",
#         "near_basis_rate",
#         "dom_basis_rate",
#     ]
#
#     # 容错：统一小写比对
#     lower_map: Dict[str, str] = {c.lower(): c for c in df.columns}
#     need = {c: lower_map.get(c.lower()) for c in cols}
#
#     # 必须字段
#     must = ["date", "symbol"]
#     for m in must:
#         if need.get(m) is None:
#             return pd.DataFrame()
#
#     out = pd.DataFrame()
#     out["date"] = pd.to_datetime(df[need["date"]], errors="coerce")
#     out["symbol"] = df[need["symbol"]].astype(str).str.upper()
#
#     def to_num(s):
#         return pd.to_numeric(
#             pd.Series(s)
#             .astype(str)
#             .str.replace("%", "", regex=False)
#             .str.replace(",", "", regex=False),
#             errors="coerce",
#         )
#
#     def fill_col(dst: str, src: str | None, numeric: bool = True, default=""):
#         if src is None:
#             out[dst] = pd.NA if numeric else default
#         else:
#             out[dst] = to_num(df[src]) if numeric else df[src]
#
#     fill_col("spot_price", need.get("spot_price"), numeric=True)
#     fill_col("near_contract", need.get("near_contract"), numeric=False, default="")
#     fill_col("near_contract_price", need.get("near_contract_price"), numeric=True)
#     fill_col("dominant_contract", need.get("dominant_contract"), numeric=False, default="")
#     fill_col("dominant_contract_price", need.get("dominant_contract_price"), numeric=True)
#     fill_col("near_basis", need.get("near_basis"), numeric=True)
#     fill_col("dom_basis", need.get("dom_basis"), numeric=True)
#     fill_col("near_basis_rate", need.get("near_basis_rate"), numeric=True)
#     fill_col("dom_basis_rate", need.get("dom_basis_rate"), numeric=True)
#
#     out = out.dropna(subset=["date"]).copy()
#
#     # 仅保留至少一个数值列非空的行
#     num_cols = [
#         "spot_price",
#         "near_contract_price",
#         "dominant_contract_price",
#         "near_basis",
#         "dom_basis",
#         "near_basis_rate",
#         "dom_basis_rate",
#     ]
#     if not out.empty:
#         non_empty_mask = (~pd.isna(out[num_cols])).any(axis=1)
#         out = out.loc[non_empty_mask].copy()
#
#     if out.empty:
#         return out
#
#     out["date"] = out["date"].dt.strftime("%Y-%m-%d")
#     out = out[
#         [
#             "date",
#             "symbol",
#             "spot_price",
#             "near_contract",
#             "near_contract_price",
#             "dominant_contract",
#             "dominant_contract_price",
#             "near_basis",
#             "dom_basis",
#             "near_basis_rate",
#             "dom_basis_rate",
#         ]
#     ].reset_index(drop=True)
#     return out
#
#
# def _is_valid_basis_csv(path: Path) -> bool:
#     try:
#         if not path.exists():
#             return False
#         d = pd.read_csv(path)
#         d.columns = [c.strip().lower() for c in d.columns]
#         need = {
#             "date",
#             "spot_price",
#             "near_contract",
#             "near_contract_price",
#             "dominant_contract",
#             "dominant_contract_price",
#             "near_basis",
#             "dom_basis",
#             "near_basis_rate",
#             "dom_basis_rate",
#         }
#         if not need.issubset(set(d.columns)):
#             return False
#         if d.empty:
#             return False
#         # 至少一行存在任一数值列非空
#         num_cols = [
#             "spot_price",
#             "near_contract_price",
#             "dominant_contract_price",
#             "near_basis",
#             "dom_basis",
#             "near_basis_rate",
#             "dom_basis_rate",
#         ]
#         return (~pd.isna(d[num_cols])).any(axis=1).any()
#     except Exception:
#         return False
#
#
# def _save_symbol(out_dir: Path, sym: str, df_sym: pd.DataFrame) -> None:
#     out_dir.mkdir(parents=True, exist_ok=True)
#     out_csv = out_dir / sym / "basis.csv"
#     (out_dir / sym).mkdir(parents=True, exist_ok=True)
#
#     keep = [
#         "date",
#         "spot_price",
#         "near_contract",
#         "near_contract_price",
#         "dominant_contract",
#         "dominant_contract_price",
#         "near_basis",
#         "dom_basis",
#         "near_basis_rate",
#         "dom_basis_rate",
#     ]
#
#     if out_csv.exists():
#         try:
#             old = pd.read_csv(out_csv)
#             old.columns = [c.strip().lower() for c in old.columns]
#         except Exception:
#             old = pd.DataFrame(columns=keep)
#         merged = pd.concat([old[old.columns.intersection(keep)], df_sym[keep]], ignore_index=True)
#     else:
#         merged = df_sym[keep]
#
#     num_cols = [
#         "spot_price",
#         "near_contract_price",
#         "dominant_contract_price",
#         "near_basis",
#         "dom_basis",
#         "near_basis_rate",
#         "dom_basis_rate",
#     ]
#     non_empty_mask = (~pd.isna(merged[num_cols])).any(axis=1)
#     merged = merged.loc[non_empty_mask].copy()
#
#     merged = merged.drop_duplicates(subset=["date"], keep="last").sort_values("date").reset_index(drop=True)
#     out_csv.write_text("")  # 防止编码冲突，先清空
#     merged.to_csv(out_csv, index=False, encoding="utf-8-sig")
#
#
# def _fetch_one(symbol: str, start: str, end: str, retries: int = 3, verbose: bool = True) -> pd.DataFrame:
#     import akshare as ak  # type: ignore
#     last_err: Exception | None = None
#     for _ in range(max(1, retries)):
#         try:
#             if verbose:
#                 print(f"[REQ] {symbol} {start}~{end}")
#             df = ak.futures_spot_price_daily(start_day=start, end_day=end, vars_list=[symbol])
#             return df
#         except Exception as e:
#             last_err = e
#             time.sleep(random.uniform(0.4, 0.9))
#     if verbose and last_err:
#         print(f"[FAIL] {symbol}: {last_err}")
#     return pd.DataFrame()
#
#
# def main() -> None:
#     warnings.filterwarnings("ignore", message=".*非交易日.*")
#
#     parser = argparse.ArgumentParser(description="仅补齐缺失/无效品种的基差数据")
#     parser.add_argument("--start", required=False, help="起始日期 YYYYMMDD，例如 20250615")
#     parser.add_argument("--end", required=False, help="结束日期 YYYYMMDD，例如 20250814")
#     parser.add_argument(
#         "--symbols",
#         required=False,
#         help="逗号分隔的品种列表，仅对这些品种进行补齐；缺省将自动扫描目录发现无效/缺失品种",
#     )
#     parser.add_argument("--lookback-days", type=int, default=183, help="若未给 start，则从 end 往前回溯的天数，默认半年(183)")
#     args = parser.parse_args()
#
#     # 根目录：qihuo/scripts → qihuo
#     qihuo_dir = Path(__file__).resolve().parents[1]
#     basis_root = qihuo_dir / "database" / "basis"
#     basis_root.mkdir(parents=True, exist_ok=True)
#
#     # 时间区间
#     if args.end:
#         end_day = _to_yyyymmdd(args.end)
#     else:
#         end_day = pd.Timestamp.today().strftime("%Y%m%d")
#
#     if args.start:
#         start_day = _to_yyyymmdd(args.start)
#     else:
#         start_day = (pd.to_datetime(end_day) - pd.Timedelta(days=int(args.lookback_days))).strftime("%Y%m%d")
#
#     # 确定目标品种集合
#     target_symbols: List[str] = []
#     if args.symbols:
#         target_symbols = [s.strip().upper() for s in args.symbols.split(",") if s.strip()]
#     else:
#         # 自动扫描：文件缺失或文件无效
#         existed_syms = [p.name for p in basis_root.iterdir() if p.is_dir()]
#         for sym in existed_syms:
#             if not _is_valid_basis_csv(basis_root / sym / "basis.csv"):
#                 target_symbols.append(sym)
#         # 额外纳入这次用户反馈失败的列表（若目录根本不存在）
#         reported_failed = ["J", "AO", "NR", "LU", "PL", "AP", "CJ", "RS", "PK", "B", "CS"]
#         for s in reported_failed:
#             if s not in existed_syms:
#                 target_symbols.append(s)
#         target_symbols = sorted(list(dict.fromkeys(target_symbols)))
#
#     if not target_symbols:
#         print("[INFO] 无需补齐，未发现缺失或无效文件")
#         return
#
#     print(f"[INFO] 补齐目标: {target_symbols}")
#     print(f"[INFO] 区间: {start_day} ~ {end_day}")
#
#     ok, fail = [], []
#     for sym in target_symbols:
#         raw = _fetch_one(sym, start_day, end_day, retries=3, verbose=True)
#         norm = _normalize(raw)
#         if norm is None or norm.empty:
#             fail.append(sym)
#             continue
#         # 仅保留该品种
#         norm = norm[(norm["symbol"].str.upper() == sym)].copy()
#         if norm.empty:
#             fail.append(sym)
#             continue
#         _save_symbol(basis_root, sym, norm.drop(columns=["symbol"]))
#         ok.append(sym)
#         time.sleep(random.uniform(0.3, 0.7))
#
#     print(f"[SUMMARY] 成功={len(ok)}, 失败={len(fail)}")
#     if fail:
#         print("[FAIL]", fail)
#
#
# if __name__ == "__main__":
#     main()

# -*- coding: utf-8 -*-
import sys
import os
import time
import random
import traceback
import pandas as pd
from datetime import datetime, timedelta, date
from sqlalchemy import text


# ==========================================
# Core Error Handling Layer
# ==========================================
def main_wrapper():
    try:
        os.environ["PYTHONIOENCODING"] = "utf-8"
        print("=" * 60)
        print("Basis Data Update Started (Anti-blocking Smart Version)")
        print("   Strategy: Stop on error + Random delay (2-4s)")
        print("=" * 60)
        real_main_logic()
    except Exception as e:
        print("\n" + "!" * 60)
        print("FATAL ERROR occurred")
        print(f"Error: {e}")
        print("!" * 60)
        traceback.print_exc()
    finally:
        print("\n" + "=" * 60)
        print("Program ended")
        input("Press Enter to exit...")


# ==========================================
# 🔵 真实业务逻辑
# ==========================================
def real_main_logic():
    import importlib.util
    import types
    from pathlib import Path
    import argparse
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
    if not manager_path.exists(): raise FileNotFoundError(f"找不到文件: {manager_path}")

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

    # --- 2. 配置 ---
    # 活跃品种列表
    SYMBOLS = [
        "RB", "HC", "I", "J", "JM", "ZC", "SF", "SM",
        "CU", "AL", "ZN", "NI", "SN", "PB", "AO", "BC",
        "AU", "AG",
        "SC", "FU", "LU", "BU", "RU", "NR", "SP",
        "L", "PP", "V", "EB", "EG", "TA", "MA", "FG", "SA", "UR",
        "M", "Y", "A", "B", "P", "C", "CS", "JD", "LH", "SR", "CF", "OI", "RM", "PK", "AP", "CJ",
        "SI", "LC"
    ]

    # --- 3. 工具函数 ---
    def _parse_num(val):
        if pd.isna(val) or str(val).strip() == "": return 0.0
        try:
            return float(str(val).replace(",", "").replace("%", ""))
        except:
            return 0.0

    def clean_basis_data(df, symbol):
        """清洗基差数据"""
        if df is None or df.empty: return []

        # 统一列名
        df.columns = [str(c).strip().lower() for c in df.columns]

        # 映射
        col_date = next((c for c in df.columns if "date" in c or "日期" in c), None)
        col_spot = next((c for c in df.columns if "spot" in c or "现货" in c), None)
        col_near_p = next((c for c in df.columns if "near_price" in c or "近月" in c and "价" in c), None)
        col_dom_p = next((c for c in df.columns if "dom" in c and "price" in c or "主力" in c and "价" in c), None)

        records = []
        for _, row in df.iterrows():
            try:
                d_val = row.get(col_date)
                if not d_val: continue

                # 处理日期
                if isinstance(d_val, (pd.Timestamp, datetime, date)):
                    d_str = d_val.strftime("%Y-%m-%d")
                else:
                    d_str = str(d_val)

                spot = _parse_num(row.get(col_spot))

                # 如果连现货价格都没有，这行数据没意义
                if spot <= 0: continue

                records.append({
                    "d": d_str,
                    "s": symbol,
                    "sp": spot,
                    "np": _parse_num(row.get(col_near_p)),
                    "dp": _parse_num(row.get(col_dom_p)),
                    # 下面这些字段如果接口没给，可以在SQL里计算或者留空
                    "nc": str(row.get('near_contract', '')),
                    "dc": str(row.get('dom_contract', '')),
                    "nb": _parse_num(row.get('near_basis')),
                    "db": _parse_num(row.get('dom_basis'))
                })
            except:
                continue
        return records

    # --- 4. 核心更新逻辑 ---
    def update_basis_for_symbol(symbol, start_date, end_date):
        # AkShare 的 futures_spot_price_daily 需要 YYYYMMDD
        s_str = start_date.strftime("%Y%m%d")
        e_str = end_date.strftime("%Y%m%d")

        print(f"🔄 [{symbol}] 获取 ({s_str}-{e_str}) ... ", end="", flush=True)

        try:
            # 关键：增加随机延迟，防止封IP
            delay = random.uniform(2.0, 4.0)
            time.sleep(delay)

            # 调用接口
            # 注意：vars_list 参数必须是列表
            df = ak.futures_spot_price_daily(start_day=s_str, end_day=e_str, vars_list=[symbol])

            recs = clean_basis_data(df, symbol)

            if not recs:
                print("❌ 空数据 (可能是该时间段无报价)")
                return

            # 入库
            session = db_manager.db_session()
            try:
                stmt = text("""
                    INSERT INTO futures_basis 
                    (date, symbol, spot_price, near_price, dom_price, near_contract, dom_contract, near_basis, dom_basis)
                    VALUES (:d, :s, :sp, :np, :dp, :nc, :dc, :nb, :db)
                    ON DUPLICATE KEY UPDATE 
                    spot_price=VALUES(spot_price),
                    dom_price=VALUES(dom_price),
                    dom_basis=VALUES(dom_basis)
                """)
                session.execute(stmt, recs)
                session.commit()
                print(f"✅ 更新 {len(recs)} 条")
            except Exception as e:
                session.rollback()
                print(f"❌ 入库失败: {e}")
            finally:
                session.close()

        except ValueError as e:
            # 专门捕获 "No tables found"
            if "No tables found" in str(e):
                print("⚠️ 源无数据 (No tables found) -> 跳过")
            else:
                print(f"❌ 数据错误: {e}")
        except Exception as e:
            print(f"❌ 网络/未知错误: {e}")

    # --- 5. 主流程 ---
    db_manager.init_db()

    # 确定更新范围
    # 策略：每个品种单独检查最新日期
    session = db_manager.db_session()
    today = datetime.now().date()

    # 默认回溯 30 天 (不要太久，否则生意社容易封)
    default_start = today - timedelta(days=30)

    print(f"📅 目标结束日期: {today}")

    for symbol in SYMBOLS:
        try:
            # 查该品种最新日期
            res = session.execute(text("SELECT MAX(date) FROM futures_basis WHERE symbol=:s"), {"s": symbol}).scalar()
            if res:
                if isinstance(res, str): res = datetime.strptime(res, "%Y-%m-%d").date()
                start_date = res + timedelta(days=1)
            else:
                start_date = default_start

            if start_date > today:
                continue  # 已最新

            # 执行更新
            update_basis_for_symbol(symbol, start_date, today)

        except Exception as e:
            print(f"❌ 处理 {symbol} 时出错: {e}")

    session.close()
    print("\n✨ 所有任务执行完毕")


if __name__ == "__main__":
    main_wrapper()