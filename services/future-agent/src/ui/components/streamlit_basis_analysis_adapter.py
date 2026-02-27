#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Streamlit基差分析适配器
将专业AI基差分析系统集成到Streamlit系统中
"""

import sys
import asyncio

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from datetime import datetime
from typing import Dict, Any, Optional
try:
    from src.agents.专业AI基差分析系统_四维度框架 import ProfessionalBasisAnalysisSystem
    _PRO_BASIS_AVAILABLE = True
    print("✅ 专业AI基差分析系统加载成功")
except Exception as e:
    print(f"⚠️ 未找到专业AI基差分析系统，将使用数据库模式: {e}")
    ProfessionalBasisAnalysisSystem = None
    _PRO_BASIS_AVAILABLE = False

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import sys
import os
import time

# ==========================================
# 核心路径修复 (复制到所有模块头部)
# ==========================================
try:
    # 尝试找到项目根目录（假设 src 是根目录下的文件夹）
    current_file = os.path.abspath(__file__)
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(current_file))))
    if os.path.exists(os.path.join(project_root, "config")):
        if project_root not in sys.path:
            sys.path.insert(0, project_root)
    # 兼容另一种结构
    elif os.path.exists(os.path.join(os.path.dirname(project_root), "config")):
        project_root = os.path.dirname(project_root)
        if project_root not in sys.path:
            sys.path.insert(0, project_root)
except:
    pass

try:
    from qihuo.data_providers.basis_provider import get_basis_provider
    import akshare as ak
except ImportError:
    pass

class StreamlitBasisAnalysisAdapter:
    """Streamlit基差分析适配器"""

    def __init__(self):
        self.basis_system = ProfessionalBasisAnalysisSystem() if _PRO_BASIS_AVAILABLE else None
        self.provider = None
        if self.basis_system is None:
            try:
                from qihuo.data_providers.unified_futures_provider import UnifiedFuturesProvider
                self.provider = UnifiedFuturesProvider()
            except Exception:
                self.provider = None

    async def analyze_variety_for_streamlit(self, variety: str, analysis_date: str = None,
                                            use_reasoner: bool = False) -> Dict[str, Any]:
        """
        为Streamlit系统提供基差分析

        Args:
            variety: 品种代码
            analysis_date: 分析日期
            use_reasoner: 是否使用深度推理模式

        Returns:
            符合Streamlit系统格式的分析结果
        """

        try:
            if self.basis_system is None:
                return self._analyze_from_mysql(variety, analysis_date)

            result = self.basis_system.analyze_variety_comprehensive(
                variety=variety,
                analysis_date=analysis_date,
                use_reasoner=use_reasoner,
            )

            if "error" in result:
                return {
                    "success": False,
                    "error": result["error"],
                    "analysis_mode": "basis_analysis",
                    "timestamp": datetime.now().isoformat()
                }

            # 转换为Streamlit系统兼容的格式
            streamlit_result = self._convert_to_streamlit_format(result)

            return streamlit_result

        except Exception as e:
            return {
                "success": False,
                "error": f"基差分析失败: {str(e)}",
                "analysis_mode": "basis_analysis",
                "timestamp": datetime.now().isoformat()
            }

    def _analyze_from_mysql(self, variety: str, analysis_date: str = None) -> Dict[str, Any]:
        if self.provider is None:
            return {
                "success": False,
                "error": "基差分析降级失败：数据库提供器不可用",
                "analysis_mode": "basis_analysis_fallback",
                "timestamp": datetime.now().isoformat(),
            }

        symbol = str(variety).strip().upper()
        end = analysis_date if analysis_date else datetime.now().strftime("%Y-%m-%d")
        start = (datetime.strptime(end, "%Y-%m-%d") - timedelta(days=365)).strftime("%Y-%m-%d")
        df = self.provider.get_basis_data(symbol, start, end)

        if df is None or df.empty:
            return {
                "success": False,
                "error": f"{symbol} 基差数据为空（futures_basis 表无记录）",
                "analysis_mode": "basis_analysis_fallback",
                "timestamp": datetime.now().isoformat(),
            }

        df = df.copy()
        df["date"] = pd.to_datetime(df["date"])
        latest = df.iloc[-1]
        dom_basis = float(latest.get("dom_basis") or 0)
        dom_basis_rate = float(latest.get("dom_basis_rate") or 0)
        near_basis = float(latest.get("near_basis") or 0)
        near_basis_rate = float(latest.get("near_basis_rate") or 0)

        def _label(b: float) -> str:
            if b > 0:
                return "升水"
            if b < 0:
                return "贴水"
            return "平水"

        analysis_text = (
            f"### 💰 {symbol} 基差分析（数据库降级版）\n"
            f"**数据截止**：{latest['date'].strftime('%Y-%m-%d')}\n\n"
            f"#### 1. 主力基差\n"
            f"- 主力基差：{dom_basis:,.0f}（{_label(dom_basis)}）\n"
            f"- 主力基差率：{dom_basis_rate:.2f}%\n\n"
            f"#### 2. 近月基差\n"
            f"- 近月基差：{near_basis:,.0f}（{_label(near_basis)}）\n"
            f"- 近月基差率：{near_basis_rate:.2f}%\n\n"
            f"#### 3. 交易含义\n"
            f"- 升水通常意味着现货偏强/交割品紧张；贴水常见于供给宽松或持仓成本主导。\n"
            f"- 建议与期限结构（contango/backwardation）和库存变化交叉验证。"
        )

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df["date"], y=df.get("dom_basis"), name="主力基差"))
        fig.add_trace(go.Scatter(x=df["date"], y=df.get("near_basis"), name="近月基差"))
        fig.update_layout(
            title=f"{symbol} 基差（dom/near）走势",
            template="plotly_white",
            hovermode="x unified",
            legend=dict(orientation="h", y=1.1),
            margin=dict(l=20, r=20, t=40, b=20),
        )

        # 构建基础分析结果
        result = {
            "success": True,
            "symbol": symbol,
            "analysis_date": end,
            "analysis_content": analysis_text,
            "charts": [fig],
            "result_data": {
                "dom_basis": dom_basis,
                "dom_basis_rate": dom_basis_rate,
                "near_basis": near_basis,
                "near_basis_rate": near_basis_rate,
                "latest_date": latest['date'].strftime('%Y-%m-%d')
            },
            "analysis_mode": "basis_analysis_fallback",
            "timestamp": datetime.now().isoformat(),
        }

        # 尝试使用DeepSeek AI增强分析结果
        print(f"🤖 [AI增强] 正在调用DeepSeek增强基差分析: {symbol}")
        ai_enhanced_result = self._enhance_with_deepseek(result, symbol)

        if ai_enhanced_result.get("success"):
            print(f"✅ [AI增强] {symbol} 基差AI分析完成")
            result["ai_analysis"] = ai_enhanced_result["enhanced_content"]
            result["ai_analysis_enhanced"] = True
            result["analysis_mode"] = "MySQL + AI增强"
        else:
            print(f"⚠️ [AI增强] 失败，使用原始分析结果")
            result["ai_analysis_enhanced"] = False
            result["analysis_mode"] = "MySQL本地计算"

        return result

    def _enhance_with_deepseek(self, original_result: dict, variety: str) -> dict:
        """使用DeepSeek AI增强基差分析结果 - 使用专业提示词"""
        try:
            from src.agents.期货TradingAgents系统_工具模块 import DeepSeekAPI

            api = DeepSeekAPI()

            # 提取关键数据
            result_data = original_result.get('result_data', {})

            # 使用AI提示词文档中的专业提示词（四维度分析框架）
            system_prompt = """
你是专业的期货基差分析师，严格基于事实数据进行四维度分析，绝不编造信息。
"""

            user_prompt = f"""
你是中国期货市场顶级基差分析专家，拥有20年实战经验。请基于以下真实数据和理论框架进行专业分析。

重要分析原则:
1. 严禁编造任何数据、比率、成本参数
2. 所有结论必须基于提供的真实数据
3. 联网搜索的信息已标注引用编号，请在分析中使用
4. 不使用任何markdown符号（如 #、**、###等），采用纯文本格式
5. 分析报告要兼具专业性和可读性

分析标的: {variety}
分析时点: {datetime.now().strftime('%Y-%m-%d')}

【四维度分析框架】

维度一：连续基差分析
{result_data}

维度二：季节性规律分析
请基于历史数据分析季节性因素

维度三：库存-基差关系分析
请分析库存水平对基差的影响

维度四：空间基差分析
请分析不同区域的价格和基差关系

分析要求：
1. 基于四维度框架进行系统分析
2. 理论与实践相结合
3. 多维度交叉验证
4. 提供可操作的投资建议
5. 严格标注数据来源和引用

报告结构：
1. 基差现状与特征
2. 四维度深度分析
   - 连续基差维度
   - 季节性维度
   - 库存关系维度
   - 空间基差维度
3. 综合研判与策略建议
4. 风险提示
"""

            # 调用DeepSeek API
            response = api.chat_completion(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,
                max_tokens=4000
            )

            # 检查响应格式
            if isinstance(response, dict):
                choices = response.get("choices", [])
                if choices and isinstance(choices[0], dict):
                    message = choices[0].get("message", {})
                    enhanced_content = message.get("content", "")
                else:
                    enhanced_content = str(response)
            elif isinstance(response, str):
                enhanced_content = response
            else:
                enhanced_content = str(response)

            if enhanced_content:
                return {
                    "success": True,
                    "enhanced_content": enhanced_content,
                    "api_response": response
                }
            else:
                return {
                    "success": False,
                    "error": "API返回内容为空"
                }

        except Exception as e:
            print(f"❌ AI增强失败: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def run_analysis(self, commodity_name, symbol, analysis_date):
        """执行基差分析"""
        st.markdown(f"### 📊 {commodity_name} ({symbol}) 基差分析")

        # 1. 获取数据
        with st.spinner(f"正在获取{commodity_name}基差数据..."):
            df = self._get_basis_data_safe(symbol, commodity_name)

        if df is None or df.empty:
            st.warning(f"⚠️ 未能获取到{commodity_name}的基差数据，可能是数据源暂时不可用。")
            return None

        # 2. 显示最新状态
        latest = df.iloc[-1]
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("现货价格", f"{latest['spot_price']:.0f}",
                      delta=f"{latest['spot_price'] - df.iloc[-2]['spot_price']:.0f}" if len(df) > 1 else None)
        with col2:
            st.metric("期货价格", f"{latest['futures_price']:.0f}",
                      delta=f"{latest['futures_price'] - df.iloc[-2]['futures_price']:.0f}" if len(df) > 1 else None)
        with col3:
            basis = latest['basis']
            basis_prev = df.iloc[-2]['basis'] if len(df) > 1 else basis
            st.metric("当前基差", f"{basis:.0f}",
                      delta=f"{basis - basis_prev:.0f}", delta_color="inverse")
        with col4:
            basis_rate = (latest['basis'] / latest['spot_price']) * 100 if latest['spot_price'] else 0
            st.metric("基差率", f"{basis_rate:.2f}%")

        # 3. 绘制图表
        self._plot_basis_chart(df, commodity_name)

        # 4. 生成分析结论
        analysis_text = self._generate_analysis_text(df, commodity_name)
        st.info(analysis_text)

        return {"data": df, "analysis": analysis_text}

    def _get_basis_data_safe(self, symbol, commodity_name):
        """安全获取基差数据（带重试限制优化）"""
        # 优先尝试本地/数据库
        if self.provider:
            try:
                df = self.provider.get_basis_data(symbol)
                if not df.empty:
                    return df
            except:
                pass

        # 联网获取 (akshare 生意社)
        st.caption("📡 正在尝试联网获取生意社数据...")

        # 【修改点】：限制重试次数为 3 次
        max_retries = 3

        # 尝试过去30天的数据
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365)

        data_list = []
        # 为了演示，只抓取最近的一些点，或者直接调用 akshare 的接口
        # 这里模拟 akshare 的 futures_spot_price_daily 逻辑

        try:
            # 尝试直接获取历史数据（如果支持）
            df = ak.futures_spot_price_daily(start_day=start_date.strftime("%Y%m%d"),
                                             end_day=end_date.strftime("%Y%m%d"),
                                             vars_list=[symbol])
            if df is not None and not df.empty:
                # 标准化列名
                df = df.rename(columns={"date": "date", "spot_price": "spot_price", "futures_price": "futures_price"})
                df['basis'] = df['spot_price'] - df['futures_price']
                return df
        except Exception as e:
            print(f"批量获取失败: {e}")

        # 如果批量失败，尝试逐日（限制次数）
        # 注意：这里简化逻辑，如果批量失败，通常逐日也会很慢，直接返回空或模拟数据
        # 避免 55 次循环
        return None

    def _plot_basis_chart(self, df, name):
        """绘制基差图"""
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df['date'], y=df['spot_price'], name="现货价格"))
        fig.add_trace(go.Scatter(x=df['date'], y=df['futures_price'], name="期货价格"))
        fig.add_trace(go.Bar(x=df['date'], y=df['basis'], name="基差", yaxis="y2", opacity=0.3))

        fig.update_layout(
            title=f"{name} 期现价格与基差走势",
            yaxis=dict(title="价格"),
            yaxis2=dict(title="基差", overlaying="y", side="right"),
            hovermode="x unified",
            legend=dict(orientation="h", y=1.1)
        )
        st.plotly_chart(fig, use_container_width=True)

    def _generate_analysis_text(self, df, name):
        """生成简单的基差分析文本"""
        latest = df.iloc[-1]
        basis = latest['basis']

        if basis > 0:
            status = "升水 (Back)"
            implication = "现货强于期货，通常利多期货价格修复。"
        else:
            status = "贴水 (Contango)"
            implication = "现货弱于期货，属于正常持仓成本状态。"

        return f"**基差状态分析**：\n当前{name}基差为 **{basis:.0f}**，处于 **{status}** 结构。\n{implication}"

    def _convert_to_streamlit_format(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """将专业基差分析结果转换为Streamlit系统格式"""

        # 提取关键信息
        variety = result.get("variety", "")
        variety_name = result.get("variety_name", "")
        analysis_date = result.get("analysis_date", "")
        ai_analysis = result.get("ai_comprehensive_analysis", "")

        # 提取核心指标
        continuous_analysis = result.get("continuous_basis_analysis", {})
        seasonal_analysis = result.get("seasonal_analysis", {})
        inventory_analysis = result.get("inventory_basis_analysis", {})

        # 构建Streamlit兼容的结果格式
        streamlit_result = {
            "success": True,
            "analysis_mode": "professional_four_dimension_basis",
            "analysis_version": "v2.0_professional",
            "model_used": result.get("analysis_mode", "deepseek-chat"),
            "search_enhanced": True,
            "timestamp": result.get("timestamp", datetime.now().isoformat()),

            # 基本信息
            "variety": variety,
            "variety_name": variety_name,
            "chinese_name": variety_name,
            "analysis_date": analysis_date,

            # AI分析内容
            "ai_analysis": ai_analysis,

            # 数据质量信息
            "data_quality": result.get("data_quality", {}),

            # 核心指标摘要
            "metrics": {
                "continuous_basis": continuous_analysis.get("current_continuous_basis"),
                "main_basis": continuous_analysis.get("current_main_basis"),
                "seasonal_deviation": seasonal_analysis.get("seasonal_deviation"),
                "inventory_level": inventory_analysis.get("inventory_level"),
                "region_classification": inventory_analysis.get("region_classification"),
                "data_quality_level": self._assess_overall_data_quality(result.get("data_quality", {}))
            },

            # 四维度分析结果
            "four_dimension_analysis": {
                "continuous_basis": continuous_analysis,
                "seasonal_analysis": seasonal_analysis,
                "inventory_analysis": inventory_analysis,
                "spatial_analysis": result.get("spatial_analysis", {}),
                "quality_analysis": result.get("quality_analysis", {})
            },

            # 专业图表 - 转换为主界面期望的格式
            "charts_html": None,  # 占位符，后续处理
            "professional_charts": result.get("professional_charts", {}),  # 保留原始字段以防需要

            # 外部引用
            "external_citations": result.get("external_citations", []),
            "reference_count": len(result.get("external_citations", [])),

            # 市场背景
            "market_context": result.get("market_context", {}),

            # 置信度评估
            "confidence_score": self._calculate_confidence_score(result)
        }

        # 在字典外部处理图表转换
        formatted_result = streamlit_result
        charts_dict = result.get("professional_charts", {})

        # 正确处理图表对象格式
        if charts_dict:
            if len(charts_dict) == 1:
                # 单个图表，直接使用图表对象
                chart_key = list(charts_dict.keys())[0]
                formatted_result["charts_html"] = charts_dict[chart_key]
                print(f"✅ 基差分析图表已转换: 单个图表 '{chart_key}'")
            else:
                # 多个图表，保持字典格式
                formatted_result["charts_html"] = charts_dict
                print(f"✅ 基差分析图表已转换: {len(charts_dict)}个图表")
        else:
            formatted_result["charts_html"] = None

        return streamlit_result

    def _assess_overall_data_quality(self, data_quality: Dict[str, str]) -> str:
        """评估整体数据质量"""
        if not data_quality:
            return "未知"

        available_count = sum(1 for status in data_quality.values() if status == "可用")
        total_count = len(data_quality)

        if total_count == 0:
            return "未知"

        quality_ratio = available_count / total_count

        if quality_ratio >= 0.8:
            return "优秀"
        elif quality_ratio >= 0.6:
            return "良好"
        elif quality_ratio >= 0.4:
            return "一般"
        else:
            return "较差"

    def _calculate_confidence_score(self, result: Dict[str, Any]) -> float:
        """计算分析置信度"""
        try:
            # 基于数据质量和分析完整性计算置信度
            data_quality = result.get("data_quality", {})
            available_count = sum(1 for status in data_quality.values() if status == "可用")
            total_count = len(data_quality) if data_quality else 1

            data_quality_score = available_count / total_count

            # 基于AI分析长度评估
            ai_analysis = result.get("ai_comprehensive_analysis", "")
            analysis_length_score = min(len(ai_analysis) / 3000, 1.0) if ai_analysis else 0.5

            # 基于外部引用数量评估
            citations_count = len(result.get("external_citations", []))
            citation_score = min(citations_count / 10, 1.0)

            # 综合评分
            confidence = (data_quality_score * 0.4 +
                          analysis_length_score * 0.4 +
                          citation_score * 0.2)

            return round(confidence, 2)

        except Exception:
            return 0.75  # 默认置信度

# 异步包装函数，供Streamlit系统调用
async def analyze_basis_for_streamlit(variety: str, analysis_date: str = None,
                                      use_reasoner: bool = False) -> Dict[str, Any]:
    """
    异步基差分析函数，供Streamlit系统调用

    Args:
        variety: 品种代码
        analysis_date: 分析日期
        use_reasoner: 是否使用深度推理模式

    Returns:
        Streamlit系统兼容的分析结果
    """
    adapter = StreamlitBasisAnalysisAdapter()
    return await adapter.analyze_variety_for_streamlit(variety, analysis_date, use_reasoner)

# 同步版本（如果需要）
def analyze_basis_for_streamlit_sync(variety: str, analysis_date: str = None,
                                     use_reasoner: bool = False) -> Dict[str, Any]:
    """
    同步基差分析函数
    """
    adapter = StreamlitBasisAnalysisAdapter()
    # 在同步环境中运行异步函数
    return asyncio.run(adapter.analyze_variety_for_streamlit(variety, analysis_date, use_reasoner))

if __name__ == "__main__":
    # 测试适配器
    print("🧪 测试Streamlit基差分析适配器...")

    # 测试同步版本
    result = analyze_basis_for_streamlit_sync("JD", use_reasoner=False)

    if result.get("success"):
        print("✅ 适配器测试成功")
        print(f"📊 品种: {result.get('variety_name')}")
        print(f"🎯 置信度: {result.get('confidence_score')}")
        print(f"📈 数据质量: {result.get('metrics', {}).get('data_quality_level')}")
    else:
        print(f"❌ 适配器测试失败: {result.get('error')}")
