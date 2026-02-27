# -*- coding: utf-8 -*-
import sys
import os
import traceback
import time
import pandas as pd
from datetime import datetime, timedelta, date


# ==========================================
# Core Error Handling Layer
# ==========================================
def main_wrapper():
    try:
        os.environ["PYTHONIOENCODING"] = "utf-8"
        print("=" * 60)
        print("Term Structure Update Started (Smart Disaster Recovery)")
        print("   Function: Use high-speed API first, fallback to single contract scraping")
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
        return


# ==========================================
# 🔵 真实业务逻辑
# ==========================================
def real_main_logic():
    import importlib.util
    import types
    from pathlib import Path
    import re
    from sqlalchemy import text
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

    # --- 2. 配置 ---
    # 主流品种列表 (用于灾备模式)
    MAJOR_SYMBOLS = [
        # 黑色
        "RB", "HC", "I", "J", "JM", "ZC", "SF", "SM",
        # 有色
        "CU", "AL", "ZN", "NI", "SN", "PB", "AO", "BC",
        # 贵金属
        "AU", "AG",
        # 能化
        "SC", "FU", "LU", "BU", "RU", "NR", "SP", "L", "PP", "V", "EB", "EG", "TA", "MA", "FG", "SA", "UR",
        # 农产品
        "M", "Y", "A", "B", "P", "C", "CS", "JD", "LH", "SR", "CF", "OI", "RM", "PK", "AP", "CJ",
        # 广期所
        "SI", "LC"
    ]

    # --- 3. 工具函数 ---
    def _parse_num(val):
        if pd.isna(val) or str(val).strip() == "": return 0.0
        try:
            return float(str(val).replace(",", ""))
        except:
            return 0.0

    def normalize_data(df, exchange):
        """清洗极速接口数据"""
        if df is None or df.empty: return []
        df.columns = [str(c).strip().lower() for c in df.columns]
        records = []
        for _, row in df.iterrows():
            try:
                raw_symbol = str(row.get('symbol', '')).strip() or str(row.get('合约代码', '')).strip()
                if not raw_symbol or "计" in raw_symbol or "Total" in raw_symbol: continue
                match = re.match(r"([a-zA-Z]+)(\d+)", raw_symbol)
                if not match: continue

                sym_part = match.group(1).upper()
                num_part = match.group(2)

                if exchange == "CZCE" and len(num_part) == 3:
                    contract = f"{sym_part.lower()}2{num_part}"
                else:
                    contract = raw_symbol.lower()

                price = _parse_num(row.get('close')) or _parse_num(row.get('settle')) or _parse_num(row.get('收盘价'))
                if price <= 0: continue

                vol = _parse_num(row.get('volume')) or _parse_num(row.get('成交量'))
                oi = _parse_num(row.get('open_interest')) or _parse_num(row.get('持仓量'))

                records.append({"s": sym_part, "c": contract, "p": price, "v": vol, "oi": oi})
            except:
                continue
        return records

    # --- 4. 灾备模式：单合约抓取 ---
    def fetch_data_fallback(target_date):
        """
        当极速接口失败时，使用此函数。
        原理：遍历主流品种，构造活跃合约代码 (如 RB2601, RB2605)，抓取其K线，提取当天数据。
        """
        target_str = target_date.strftime("%Y-%m-%d")
        print(f"   ⚠️ 启动灾备模式 (逐个合约抓取 {target_str})...")

        fallback_records = []

        # 构造需要扫描的月份后缀 (当前年 + 下一年)
        # 重点关注: 01, 05, 09 (主力) + 02-04 (近月)
        curr_year_suffix = str(target_date.year)[-2:]  # 26
        next_year_suffix = str(target_date.year + 1)[-2:]  # 27

        # 优先扫描活跃月份
        active_months = ["01", "05", "09", "02", "03", "04", "06", "07", "08", "10", "11", "12"]

        suffixes = []
        for m in active_months: suffixes.append(f"{curr_year_suffix}{m}")
        # 加上下一年的前几个月
        for m in ["01", "02", "03", "04", "05"]: suffixes.append(f"{next_year_suffix}{m}")

        # 限制并发，防止新浪封IP
        # 使用简单的循环，展示进度
        total_syms = len(MAJOR_SYMBOLS)
        for idx, sym in enumerate(MAJOR_SYMBOLS):
            # 构造可能的合约列表
            contracts = [f"{sym}{sfx}" for sfx in suffixes]

            # 为了速度，我们只抓取该品种的"主力连续"来判断大概价格？不行，需要期限结构。
            # 直接抓取具体合约
            for contract in contracts:
                try:
                    # 获取该合约的历史日线
                    # adjust="" 表示不复权
                    df = ak.futures_zh_daily_sina(symbol=contract)
                    if df is None or df.empty: continue

                    # 筛选目标日期
                    # df['date'] 通常是 date 对象或 string
                    if 'date' in df.columns:
                        mask = df['date'].astype(str) == target_str
                        day_data = df[mask]

                        if not day_data.empty:
                            row = day_data.iloc[0]
                            price = _parse_num(row.get('close'))
                            if price > 0:
                                fallback_records.append({
                                    "s": sym, "c": contract.lower(), "p": price,
                                    "v": _parse_num(row.get('volume')),
                                    "oi": _parse_num(row.get('hold'))  # 新浪接口叫 hold
                                })
                except Exception:
                    pass

            # 简易进度条
            if (idx + 1) % 5 == 0:
                print(f"      ...已扫描 {idx + 1}/{total_syms} 个品种, 捕获 {len(fallback_records)} 条合约")

        return fallback_records

    # --- 5. 核心更新逻辑 ---
    def update_date(target_date):
        d_str = target_date.strftime("%Y%m%d")
        sql_date = target_date.strftime("%Y-%m-%d")
        print(f"🔄 正在获取 {sql_date} 数据...", end="", flush=True)

        all_data = []

        # 1. 尝试极速接口
        markets = ["SHFE", "DCE", "CZCE", "CFFEX", "GFEX"]
        try:
            for market in markets:
                try:
                    df = ak.get_futures_daily(start_date=d_str, end_date=d_str, market=market)
                    recs = normalize_data(df, market)
                    if recs: all_data.extend(recs)
                except:
                    pass
        except:
            pass

        # 2. 如果极速接口挂了 (返回0条)，且不是周末/节假日
        # 我们默认认为如果是工作日且数据为0，就是接口失效，启用灾备
        if not all_data:
            print(" [极速接口无响应]", end="")
            # 启动灾备
            fallback_recs = fetch_data_fallback(target_date)
            if fallback_recs:
                all_data.extend(fallback_recs)
            else:
                print(" -> [灾备也无数据 (确认为非交易日)]")
                return

        # 入库
        session = db_manager.db_session()
        try:
            final_list = []
            for r in all_data:
                r['d'] = sql_date
                final_list.append(r)

            import re
            def _contract_key(v: str) -> int:
                m = re.search(r"(\d+)", str(v))
                return int(m.group(1)) if m else 99999999

            near_price_by_symbol = {}
            for r in final_list:
                s = r.get("s")
                c = r.get("c")
                p = r.get("p")
                if s is None or c is None:
                    continue
                try:
                    p_val = float(p)
                except Exception:
                    continue
                if p_val <= 0:
                    continue
                if s not in near_price_by_symbol:
                    near_price_by_symbol[s] = (c, p_val)
                else:
                    if _contract_key(c) < _contract_key(near_price_by_symbol[s][0]):
                        near_price_by_symbol[s] = (c, p_val)

            for r in final_list:
                s = r.get("s")
                try:
                    base = near_price_by_symbol.get(s, (None, None))[1]
                    p_val = float(r.get("p"))
                    r["ry"] = ((p_val - base) / base) * 100 if base else None
                except Exception:
                    r["ry"] = None

            stmt = text("""
                INSERT INTO futures_term_structure 
                (date, symbol, contract, close, open_interest, volume, roll_yield)
                VALUES (:d, :s, :c, :p, :oi, :v, :ry)
                ON DUPLICATE KEY UPDATE 
                close=VALUES(close), 
                open_interest=VALUES(open_interest), 
                volume=VALUES(volume),
                roll_yield=VALUES(roll_yield)
            """)

            batch_size = 2000
            for i in range(0, len(final_list), batch_size):
                session.execute(stmt, final_list[i:i + batch_size])

            session.commit()
            print(f" ✅ 成功入库 {len(final_list)} 条")
        except Exception as e:
            session.rollback()
            print(f" ❌ 数据库写入错误: {e}")
        finally:
            session.close()

    # --- 6. 主流程 ---
    db_manager.init_db()

    session = db_manager.db_session()
    try:
        res = session.execute(text("SELECT MAX(date) FROM futures_term_structure")).scalar()
        latest = res if res else None
        if isinstance(latest, str):
            latest = datetime.strptime(latest, "%Y-%m-%d").date()
    finally:
        session.close()

    today = datetime.now().date()
    if latest:
        start_date = latest + timedelta(days=1)
    else:
        start_date = today - timedelta(days=30)

    if start_date > today:
        print("✅ 数据已是最新，无需更新")
    else:
        print(f"📅 补全区间: {start_date} -> {today}")
        curr = start_date
        while curr <= today:
            if curr.weekday() <= 4:  # 工作日
                update_date(curr)
                # 灾备模式比较耗时，无需额外 sleep，但极速模式需要
                time.sleep(0.5)
            curr += timedelta(days=1)

    print("\n✨ 所有任务执行完毕")


if __name__ == "__main__":
    main_wrapper()
