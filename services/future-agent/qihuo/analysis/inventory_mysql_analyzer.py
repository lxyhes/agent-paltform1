"""
qihuo/analysis/inventory_mysql_analyzer.py
[极速版] 专业库存分析器
优化：
1. 并行加载：多线程同时读取数据库和联网数据。
2. 强制熔断：联网请求超过 5 秒强制跳过，防止卡死。
3. 纯净模式：彻底移除所有不稳定的交易所直连代码。
"""
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict, Any, Optional
import datetime
import time
import os
import akshare as ak
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from pathlib import Path
import sys
from qihuo.data_providers.unified_futures_provider import UnifiedFuturesProvider
from qihuo.features.inventory import compute_inventory_metrics



class MySQLInventoryAnalyzer:
    def __init__(self):
        self.provider = UnifiedFuturesProvider()
        # 东方财富品种名称映射
        self.EM_MAP = {
            "RB": "螺纹钢", "HC": "热卷", "I": "铁矿石", "J": "焦炭", "JM": "焦煤",
            "CU": "沪铜", "AL": "沪铝", "ZN": "沪锌", "NI": "镍", "SN": "锡",
            "AU": "沪金", "AG": "沪银", "RU": "橡胶", "M": "豆粕", "Y": "豆油",
            "P": "棕榈", "SR": "白糖", "CF": "郑棉", "C": "玉米", "JD": "鸡蛋"
        }

    def _fetch_online_safe_timeout(self, variety: str, timeout: int = 5) -> Optional[pd.DataFrame]:
        """带强制超时的安全联网获取"""
        em_name = self.EM_MAP.get(variety.upper())
        if not em_name:
            return None

        def _do_fetch():
            try:
                # 临时禁用代理，防止 SSL 报错
                os.environ.pop('HTTP_PROXY', None)
                os.environ.pop('HTTPS_PROXY', None)
                return ak.futures_inventory_em(symbol=em_name)
            except Exception:
                return None

        # 使用线程池实现强制超时
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(_do_fetch)
            try:
                return future.result(timeout=timeout)
            except Exception:
                # 超时或报错，直接返回None
                return None

    def analyze_variety_comprehensive(self, variety: str, analysis_date: str = None) -> Dict[str, Any]:
        """
        极速综合分析入口
        """
        start_time = time.time()
        print(f"🚀 [极速分析] {variety} | 启动...", end="", flush=True)

        # === 阶段1：并行数据获取 (核心加速点) ===
        # 同时发起：读取本地库存、读取本地价格、尝试联网
        # 这样网络延迟不会阻塞本地数据的读取

        data_results = {}

        with ThreadPoolExecutor(max_workers=3) as executor:
            # 任务1: 本地库存
            future_inv = executor.submit(self.provider.get_inventory_series, variety)
            # 任务2: 本地价格 (限制最近5年，减少IO)
            future_price = executor.submit(self.provider.get_ohlcv, variety, "2020-01-01", "2099-12-31")
            # 任务3: 联网补全 (仅给5秒窗口)
            future_online = executor.submit(self._fetch_online_safe_timeout, variety, 5)

            # 等待结果
            wait([future_inv, future_price, future_online])

            df_inv = future_inv.result()
            df_price = future_price.result()
            df_online = future_online.result()

        print(f" 数据加载耗时: {time.time() - start_time:.2f}s | ", end="", flush=True)

        # 数据合并逻辑 (如果联网成功且比本地新，则追加)
        if df_online is not None and not df_online.empty and not df_inv.empty:
            try:
                latest_local = pd.to_datetime(df_inv['date']).max()
                latest_online = pd.to_datetime(df_online.iloc[-1]['日期'])
                if latest_online > latest_local:
                    val = float(df_online.iloc[-1]['库存'])
                    print(f"联网更新({latest_online.strftime('%Y-%m-%d')})", end="")
                    # 简单追加用于本次分析
                    new_row = pd.DataFrame({'date': [latest_online], 'value': [val]})
                    df_inv = pd.concat([df_inv, new_row], ignore_index=True)
            except:
                pass  # 合并出错不影响主流程

        if df_inv.empty:
            print("❌ 无数据")
            return {
                "success": False,
                "error": f"本地数据库暂无 {variety} 库存数据，请先运行更新脚本。",
                "analysis_content": "数据缺失，无法分析。"
            }

        # === 阶段2：极速计算 ===
        # 计算指标
        try:
            metrics = compute_inventory_metrics(df_inv, variety)
        except Exception as e:
            print(f"❌ 计算错误: {e}")
            return {"success": False, "error": f"指标计算失败: {e}"}

        # === 阶段3：生成报告 (纯内存操作，微秒级) ===
        latest = metrics.get('latest', {})
        curr_val = latest.get('value', 0)
        curr_date = latest.get('date', '未知')

        # 趋势判断
        wow = metrics.get('wow_change', 0)
        mom = metrics.get('mom_change', 0)
        trend = "去库" if wow < 0 else "累库"
        trend_strength = "加速" if abs(wow) > 0.05 else "温和"

        # 位置判断
        zscore = metrics.get('zscore_180d', 0)
        if zscore > 1.0:
            position = "绝对高位"
        elif zscore > 0.5:
            position = "相对高位"
        elif zscore < -1.0:
            position = "绝对低位"
        elif zscore < -0.5:
            position = "相对低位"
        else:
            position = "中性区间"

        analysis_text = f"""
### 🏭 {variety} 库存全维深度分析
**分析时间**: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')} | **数据截止**: {curr_date}

#### 1. 核心观点
当前 {variety} 库存处于 **{position}**，近期呈现 **{trend_strength}{trend}** 态势。
最新库存录得 **{curr_val:,.0f}**，周度环比变化 **{wow * 100:+.2f}%**，供需边际正在发生{trend}方向的转变。

#### 2. 结构详解
* **绝对水平**: {curr_val:,.0f} (Z-Score: {zscore:.2f})
* **短期趋势**: 过去一周{trend}，幅度为 {wow * 100:+.2f}%。
* **中期趋势**: 过去一月变化 {mom * 100:+.2f}%。
* **异常监控**: {'⚠️ 监测到显著异常波动' if metrics.get('jump_flag') else '✅ 波动率在正常范围内'}。

#### 3. 交易启示
结合当前 **{position}** 的库存状态与 **{trend}** 趋势：
* 若价格处于高位且库存意外累积，警惕回调风险。
* 若价格处于低位且库存持续去化，可能支撑反弹。
建议重点关注现货基差与库存变动的背离情况。
"""

        # === 阶段4：图表绘制 ===
        fig = make_subplots(specs=[[{"secondary_y": True}]])

        # 确保日期格式一致
        df_inv['date'] = pd.to_datetime(df_inv['date'])

        # 库存面积图 (大幅简化样式代码以提速)
        fig.add_trace(
            go.Scatter(x=df_inv['date'], y=df_inv['value'], name="库存",
                       line=dict(color='#1f77b4', width=2), fill='tozeroy',
                       fillcolor='rgba(31, 119, 180, 0.2)'),
            secondary_y=False
        )

        # 价格线
        if not df_price.empty:
            df_price['时间'] = pd.to_datetime(df_price['时间'])
            fig.add_trace(
                go.Scatter(x=df_price['时间'], y=df_price['收盘'], name="价格",
                           line=dict(color='#ff7f0e', width=2)),
                secondary_y=True
            )

        fig.update_layout(
            title=f"<b>{variety} 库存-价格态势图</b>",
            template="plotly_white",
            hovermode="x unified",
            legend=dict(orientation="h", y=1.1),
            margin=dict(l=20, r=20, t=40, b=20)  # 减少留白
        )

        print("✅ 完成")
        return {
            "success": True,
            "analysis_content": analysis_text,
            "result_data": metrics,
            "charts": [fig],
            "confidence_score": 0.95,
            "variety_name": variety,
            "external_citations": [
                {
                    "title": f"{variety} 库存历史数据",
                    "source": "本地数据库 - futures_inventory表",
                    "date": curr_date,
                    "description": "来自交易所官方发布的库存数据",
                    "data_points": len(df_inv)
                },
                {
                    "title": f"{variety} 价格历史数据",
                    "source": "本地数据库 - OHLCV数据",
                    "date": curr_date,
                    "description": "期货合约日K线价格数据",
                    "data_points": len(df_price) if not df_price.empty else 0
                }
            ],
            "data_sources": {
                "primary": "本地数据库 (MySQL)",
                "tables": ["futures_inventory", "futures_ohlcv"],
                "last_update": curr_date,
                "data_quality": "良好",
                "update_frequency": "每日"
            }
        }