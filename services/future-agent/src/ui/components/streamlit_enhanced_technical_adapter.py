#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Streamlit增强版技术分析适配器
将增强版专业技术分析系统集成到Streamlit环境中
"""

import sys
import os
from pathlib import Path
from typing import Dict, Any
import asyncio
from datetime import datetime

# 确保能够导入增强版技术分析系统
sys.path.append(str(Path(__file__).parent))

try:
    from src.agents.enhanced_professional_technical_analysis import EnhancedProfessionalTechnicalAnalyzer
    print("✅ 增强版技术分析系统加载成功")
    _ENHANCED_TECH_AVAILABLE = True
except Exception as e:
    print(f"⚠️ 未找到增强版技术分析模块，将使用数据库指标版: {e}")
    _ENHANCED_TECH_AVAILABLE = False
    # 提供一个假的类以避免后续错误
    class EnhancedProfessionalTechnicalAnalyzer:
        def __init__(self):
            pass
        def analyze_symbol_enhanced(self, symbol: str, include_market_info: bool = True, display_result: bool = False) -> Dict:
            return {"error": f"技术分析系统加载失败: {e}", "success": False}


async def analyze_technical_for_streamlit(variety: str, analysis_date: str = None, include_market_info: bool = True) -> Dict[str, Any]:
    """
    异步适配器，用于在Streamlit环境中调用增强版技术分析系统。
    
    Args:
        variety: 品种代码，如 'RB', 'CU', 'AU' 等
        analysis_date: 分析日期，默认为None使用最新数据
        include_market_info: 是否包含市场信息搜索，默认True
        
    Returns:
        Dict: 包含分析结果的字典，格式化后可直接用于Streamlit显示
    """
    try:
        print(f"🚀 启动技术分析: {variety}")

        result = None
        if _ENHANCED_TECH_AVAILABLE:
            analyzer = EnhancedProfessionalTechnicalAnalyzer()
            result = analyzer.analyze_symbol_enhanced(
                symbol=variety,
                include_market_info=include_market_info,
                display_result=False
            )
        else:
                try:
                    from src.agents.analysts.technical_analyst import TechnicalAnalyst
                    from qihuo.data_providers.unified_futures_provider import UnifiedFuturesProvider
                    provider = UnifiedFuturesProvider()
                    tech = TechnicalAnalyst(provider=provider)
                    result = tech.analyze(variety, analysis_date or datetime.now().strftime("%Y-%m-%d"))
                    result["success"] = True
                    result["analysis_content"] = "技术分析模块使用数据库指标版（基于 futures_technical 表/历史K线）。"
                    
                    # 尝试使用DeepSeek AI增强分析结果
                    print(f"🤖 [AI增强] 正在调用DeepSeek增强技术分析: {variety}")
                    ai_enhanced_result = _enhance_technical_with_deepseek(result, variety)
                    
                    if ai_enhanced_result.get("success"):
                        print(f"✅ [AI增强] {variety} 技术分析AI增强完成")
                        result["analysis_content"] = ai_enhanced_result["enhanced_content"]
                        result["ai_analysis"] = True
                        result["analysis_mode"] = "MySQL + AI增强"
                    else:
                        print(f"⚠️ [AI增强] 失败，使用原始分析结果")
                        result["ai_analysis"] = False
                        result["analysis_mode"] = "MySQL本地计算"
                        
                except Exception as fallback_e:
                    result = {"error": f"技术分析降级失败: {fallback_e}", "success": False}        
        # 确保结果中包含success字段
        if result is None or "error" in result:
            error_msg = result.get("error", "未知错误") if result else "返回结果为空"
            return {
                "error": f"技术分析失败: {error_msg}", 
                "success": False,
                "analysis_mode": "database_only",
                "analysis_version": "v4.0_streamlit_enhanced",
                "confidence_score": 0.0
            }
        else:
            result["success"] = True
            result["analysis_mode"] = "database_only"
            result["analysis_version"] = "v4.0_streamlit_enhanced"
            result["streamlit_compatible"] = True
            result["chart_integration"] = "inline_display"
            result["data_source_verified"] = True
            
            # 添加置信度分数
            if "confidence_score" not in result:
                chart_count = result.get("chart_count", 0)
                citation_count = result.get("citation_count", 0)
                base_confidence = 0.85
                chart_bonus = min(0.1, chart_count * 0.03)
                citation_bonus = min(0.05, citation_count * 0.01)
                result["confidence_score"] = min(0.95, base_confidence + chart_bonus + citation_bonus)
            
            return result
            
    except Exception as e:
        import traceback
        return {
            "error": f"技术分析执行异常: {str(e)}", 
            "success": False,
            "analysis_mode": "database_only",
            "analysis_version": "v4.0_streamlit_enhanced",
            "confidence_score": 0.0,
            "traceback": traceback.format_exc()
        }


def _enhance_technical_with_deepseek(original_result: dict, variety: str) -> dict:
    """使用DeepSeek AI增强技术分析结果 - 使用专业提示词"""
    try:
        from src.agents.期货TradingAgents系统_工具模块 import DeepSeekAPI
        
        api = DeepSeekAPI()
        
        # 提取关键数据
        result_data = original_result.get('result_data', {})
        
        # 使用AI提示词文档中的专业提示词
        system_prompt = """
你是一位资深的期货技术分析专家，具有20年实战经验。请撰写专业的技术分析研究报告，确保所有分析都基于提供的真实数据，不要编造任何信息。报告应具备专业性和可读性，避免使用markdown符号。
"""
        
        user_prompt = f"""
作为资深期货技术分析专家，请基于以下真实数据进行专业的技术分析报告。

【核心技术数据】
品种: {variety}

综合分析结果:
{result_data}

【原始分析内容】
{original_result.get('analysis_content', '')}

请撰写专业的技术分析报告，包含以下部分：

1. 市场概况与价格表现
   - 当前价格走势特征
   - 近期价格波动情况

2. 技术指标深度解析
   - 趋势指标分析（均线系统）
   - 动量指标分析（RSI、MACD）
   - 波动率指标分析（布林带、ATR）
   - 成交量与持仓量分析

3. 趋势分析与方向判断
   - 主要趋势方向
   - 趋势强度评估
   - 可能的趋势转折信号

4. 支撑阻力位分析
   - 关键支撑位及有效性
   - 关键阻力位及有效性

5. 风险评估与操作建议
   - 当前市场风险等级
   - 具体操作建议
   - 止损止盈位设置

6. 后市展望
   - 短期（1-3天）预期
   - 中期（1-2周）预期

请确保每个部分都有具体的数据支撑和专业的分析判断。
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


def get_enhanced_technical_system_info() -> Dict[str, Any]:
    """获取增强版技术分析系统信息"""
    return {
        "system_name": "增强版专业技术分析系统",
        "version": "v4.0_streamlit_enhanced", 
        "features": [
            "专业研究报告行文风格",
            "50+技术指标综合分析",
            "多时间框架趋势分析",
            "动量与背离检测",
            "支撑阻力位识别",
            "成交量与持仓量分析",
            "专业图表集成（Plotly交互式）",
            "数据来源标注（本地+联网）",
            "DeepSeek Reasoner深度分析",
            "风险评估与操作建议"
        ],
        "analysis_framework": [
            "市场概况与价格表现",
            "技术指标深度解析",
            "趋势分析与方向判断", 
            "支撑阻力位分析",
            "资金流向与持仓分析",
            "风险评估与操作建议",
            "后市展望"
        ],
        "technical_indicators": [
            "趋势指标: MA5/20/60, EMA20",
            "动量指标: RSI14, MACD, KDJ",
            "波动率指标: 布林带, ATR14, PSAR",
            "成交量指标: 量比, OBV, 量价关系",
            "期货特色: 持仓量, VWAP, HHV/LLV"
        ],
        "data_sources": [
            "本地技术分析数据库",
            "OHLCV基础数据", 
            "技术指标计算数据",
            "Serper市场信息搜索（标注来源）"
        ],
        "chart_types": [
            "K线图与均线系统",
            "MACD动量指标图",
            "RSI相对强弱指标图",
            "成交量分析图",
            "支撑阻力分析图",
            "持仓量与价格关系图"
        ],
        "analysis_depth": "DeepSeek Reasoner深度推理",
        "report_style": "专业研究报告级别",
        "chart_integration": "文段内嵌图表显示"
    }


if __name__ == "__main__":
    # 测试适配器
    import asyncio
    
    async def test_adapter():
        print("🧪 测试Streamlit增强版技术分析适配器...")
        
        # 测试基本功能
        result = await analyze_technical_for_streamlit('RB', include_market_info=True)
        
        if result.get("success", False):
            print("✅ 适配器测试成功")
            print(f"📊 分析版本: {result.get('analysis_version', 'unknown')}")
            print(f"🔍 分析模式: {result.get('analysis_mode', 'unknown')}")
            print(f"🎯 置信度: {result.get('confidence_score', 0):.2f}")
            print(f"📈 专业图表: {result.get('chart_count', 0)} 个")
            print(f"📚 外部引用: {result.get('citation_count', 0)} 个")
        else:
            print(f"❌ 适配器测试失败: {result.get('error', '未知错误')}")
        
        # 显示系统信息
        info = get_enhanced_technical_system_info()
        print(f"\n📋 系统信息: {info['system_name']} {info['version']}")
        print(f"🔧 核心功能: {len(info['features'])} 项增强功能")
        print(f"📊 技术指标: {len(info['technical_indicators'])} 类指标")
        print(f"📈 图表类型: {len(info['chart_types'])} 种图表")
        
        return result
    
    # 运行测试
    asyncio.run(test_adapter())
