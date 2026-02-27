# 文件路径: qihuo/scripts/build_technical_database.py
from __future__ import annotations
import argparse
import sys
import time
import pandas as pd
from datetime import datetime, date, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from sqlalchemy import text
import os

# 路径设置
current_script_path = os.path.abspath(__file__)
project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_script_path)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

try:
    import akshare as ak
    import qihuo.database.manager as db_manager
except ImportError as e:
    print(f"❌ 模块导入失败: {e}")
    sys.exit(1)

# 全品种列表 (建议放在统一配置中)
SYMBOLS = [
    "RB", "HC", "I", "J", "JM", "SS", "SF", "SM", "ZC",
    "CU", "AL", "ZN", "NI", "SN", "PB", "AO", "BC", "AU", "AG",
    "SC", "FU", "LU", "BU", "RU", "NR", "SP", "BR", "L", "PP", "V", "EB", "EG", "PG",
    "TA", "MA", "FG", "SA", "UR", "PF", "PX", "SH", "M", "Y", "A", "B", "P", "C", "CS", "JD", "LH",
    "SR", "CF", "CY", "OI", "RM", "RS", "AP", "CJ", "PK", "SI", "LC"
]

EM_PRODUCT_MAP = {}


def get_latest_date(symbol):
    """获取数据库中某品种最新日期"""
    session = db_manager.db_session()
    try:
        sql = text("SELECT MAX(`date`) FROM futures_technical WHERE `symbol` = :s")
        res = session.execute(sql, {"s": symbol}).scalar()
        if isinstance(res, str):
            res = datetime.strptime(res, "%Y-%m-%d").date()
        return res
    except Exception:
        return None
    finally:
        session.close()

def _ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False, min_periods=span).mean()

def _compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values("date", ascending=True).copy()
    close = df["close"].astype(float)
    high = df["high"].astype(float)
    low = df["low"].astype(float)
    volume = df["volume"].astype(float)

    df["ma5"] = close.rolling(5, min_periods=5).mean()
    df["ma10"] = close.rolling(10, min_periods=10).mean()
    df["ma20"] = close.rolling(20, min_periods=20).mean()
    df["ma60"] = close.rolling(60, min_periods=60).mean()

    ema12 = _ema(close, 12)
    ema26 = _ema(close, 26)
    macd = ema12 - ema26
    macd_signal = _ema(macd, 9)
    df["macd"] = macd
    df["macd_signal"] = macd_signal
    df["macd_hist"] = macd - macd_signal

    delta = close.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = (-delta.where(delta < 0, 0.0))
    avg_gain = gain.rolling(14, min_periods=14).mean()
    avg_loss = loss.rolling(14, min_periods=14).mean()
    rs = avg_gain / avg_loss.replace(0, pd.NA)
    df["rsi14"] = 100 - (100 / (1 + rs))

    prev_close = close.shift(1)
    tr = pd.concat([(high - low).abs(), (high - prev_close).abs(), (low - prev_close).abs()], axis=1).max(axis=1)
    df["atr14"] = tr.rolling(14, min_periods=14).mean()

    tp = (high + low + close) / 3.0
    sma_tp = tp.rolling(20, min_periods=20).mean()
    mad = (tp - sma_tp).abs().rolling(20, min_periods=20).mean()
    df["cci20"] = (tp - sma_tp) / (0.015 * mad.replace(0, pd.NA))

    obv = [0.0]
    for i in range(1, len(df)):
        if close.iat[i] > close.iat[i - 1]:
            obv.append(obv[-1] + volume.iat[i])
        elif close.iat[i] < close.iat[i - 1]:
            obv.append(obv[-1] - volume.iat[i])
        else:
            obv.append(obv[-1])
    df["obv"] = pd.Series(obv, index=df.index)

    return df


def update_symbol(symbol):
    try:
        em_base = EM_PRODUCT_MAP.get(symbol.upper())
        if not em_base:
            return f"SKIP {symbol}: 无法匹配东方财富品种名称"

        latest = get_latest_date(symbol)
        start_date = "20100101"
        if latest:
            # 如果是今天，跳过
            if latest >= datetime.now().date():
                return f"SKIP {symbol}: 已是最新 ({latest})"
            # 从最新日期的下一天开始
            start_date = (latest + timedelta(days=1)).strftime("%Y%m%d")

        end_date = datetime.now().strftime("%Y%m%d")

        if start_date > end_date:
            return f"SKIP {symbol}"

        df = ak.futures_hist_em(symbol=f"{em_base}主连", period="daily", start_date=start_date, end_date=end_date)

        if df is None or df.empty:
            return f"SKIP {symbol}: 无新数据"

        # 数据清洗
        df.rename(columns={
            "时间": "date",
            "开盘": "open",
            "最高": "high",
            "最低": "low",
            "收盘": "close",
            "成交量": "volume",
            "持仓量": "open_interest",
        }, inplace=True)

        # 确保数值类型
        cols = ["open", "high", "low", "close", "volume", "open_interest"]
        for c in cols:
            if c not in df.columns:
                df[c] = pd.NA
            df[c] = pd.to_numeric(df[c], errors="coerce")

        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.dropna(subset=["date", "open", "high", "low", "close"])

        df = _compute_indicators(df)

        # 写入数据库
        session = db_manager.db_session()
        try:
            sql = text("""
                INSERT INTO futures_technical
                (`date`, `symbol`, `open`, `high`, `low`, `close`, `volume`, `open_interest`,
                 `ma5`, `ma10`, `ma20`, `ma60`, `macd`, `macd_signal`, `macd_hist`,
                 `rsi14`, `atr14`, `cci20`, `obv`)
                VALUES
                (:date, :symbol, :open, :high, :low, :close, :volume, :open_interest,
                 :ma5, :ma10, :ma20, :ma60, :macd, :macd_signal, :macd_hist,
                 :rsi14, :atr14, :cci20, :obv)
                ON DUPLICATE KEY UPDATE
                    `open`=VALUES(`open`),
                    `high`=VALUES(`high`),
                    `low`=VALUES(`low`),
                    `close`=VALUES(`close`),
                    `volume`=VALUES(`volume`),
                    `open_interest`=VALUES(`open_interest`),
                    `ma5`=VALUES(`ma5`),
                    `ma10`=VALUES(`ma10`),
                    `ma20`=VALUES(`ma20`),
                    `ma60`=VALUES(`ma60`),
                    `macd`=VALUES(`macd`),
                    `macd_signal`=VALUES(`macd_signal`),
                    `macd_hist`=VALUES(`macd_hist`),
                    `rsi14`=VALUES(`rsi14`),
                    `atr14`=VALUES(`atr14`),
                    `cci20`=VALUES(`cci20`),
                    `obv`=VALUES(`obv`)
            """)

            records = []
            for row in df.itertuples(index=False):
                records.append({
                    "date": row.date.strftime("%Y-%m-%d"),
                    "symbol": symbol,
                    "open": float(row.open) if pd.notna(row.open) else None,
                    "high": float(row.high) if pd.notna(row.high) else None,
                    "low": float(row.low) if pd.notna(row.low) else None,
                    "close": float(row.close) if pd.notna(row.close) else None,
                    "volume": float(row.volume) if pd.notna(row.volume) else None,
                    "open_interest": float(row.open_interest) if pd.notna(row.open_interest) else None,
                    "ma5": float(row.ma5) if pd.notna(row.ma5) else None,
                    "ma10": float(row.ma10) if pd.notna(row.ma10) else None,
                    "ma20": float(row.ma20) if pd.notna(row.ma20) else None,
                    "ma60": float(row.ma60) if pd.notna(row.ma60) else None,
                    "macd": float(row.macd) if pd.notna(row.macd) else None,
                    "macd_signal": float(row.macd_signal) if pd.notna(row.macd_signal) else None,
                    "macd_hist": float(row.macd_hist) if pd.notna(row.macd_hist) else None,
                    "rsi14": float(row.rsi14) if pd.notna(row.rsi14) else None,
                    "atr14": float(row.atr14) if pd.notna(row.atr14) else None,
                    "cci20": float(row.cci20) if pd.notna(row.cci20) else None,
                    "obv": float(row.obv) if pd.notna(row.obv) else None,
                })

            if records:
                session.execute(sql, records)
            session.commit()
            return f"OK {symbol}: 更新 {len(records)} 条 [{start_date}-{end_date}]"
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    except Exception as e:
        return f"FAIL {symbol}: {str(e)}"


def main():
    print("🚀 开始更新 OHLCV 技术分析数据...")
    db_manager.init_db()

    global EM_PRODUCT_MAP
    EM_PRODUCT_MAP = {}
    try:
        import re
        table = ak.futures_hist_table_em()
        if table is not None and not table.empty:
            for _, r in table.iterrows():
                code = str(r.get("合约代码", "")).strip()
                name = str(r.get("合约中文代码", "")).strip()
                m = re.match(r"([a-zA-Z]+)", code)
                if not m:
                    continue
                prod = m.group(1).upper()
                base = re.sub(r"\d+", "", name)
                base = base.strip()
                if prod and base and prod not in EM_PRODUCT_MAP:
                    EM_PRODUCT_MAP[prod] = base
    except Exception as e:
        print(f"⚠️ 获取东方财富品种映射失败: {e}")

    with ThreadPoolExecutor(max_workers=4) as ex:
        futures = {ex.submit(update_symbol, s): s for s in SYMBOLS}
        for f in as_completed(futures):
            print(f.result())


if __name__ == "__main__":
    main()
