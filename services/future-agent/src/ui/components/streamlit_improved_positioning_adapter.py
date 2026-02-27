#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Streamlit改进版持仓分析适配器
将独立持仓分析系统_Jupyter版.py集成到Streamlit系统中
支持四个完整策略：蜘蛛网、聪明钱、家人席位反向操作、持仓集中度
"""

import asyncio
import sys
from pathlib import Path
from typing import Dict, Any, Optional
import json
import concurrent.futures
from datetime import datetime
import importlib.util

# 添加项目根目录到路径
try:
    project_root = Path(__file__).parent
except NameError:
    project_root = Path.cwd()

if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# 导入改进版持仓分析系统
try:
    # 使用动态导入解决中文文件名问题
    spec = importlib.util.spec_from_file_location(
        "独立持仓分析系统_Jupyter版",
        str(Path(__file__).parent.parent.parent / "agents" / "独立持仓分析系统_Jupyter版.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    JupyterPositioningAnalyzer = module.JupyterPositioningAnalyzer
    SYMBOL_NAMES = module.SYMBOL_NAMES
    print("✅ 独立持仓分析系统导入成功（使用动态导入）")
except Exception as e:
    print(f"❌ 独立持仓分析系统导入失败: {e}")
    # 备用导入
    class JupyterPositioningAnalyzer:
        def __init__(self):
            try:
                from qihuo.data_providers.unified_futures_provider import UnifiedFuturesProvider
                self.provider = UnifiedFuturesProvider()
            except Exception:
                self.provider = None

        def analyze_symbol_sync(self, symbol, use_reasoner=False, days_back=14):
            if self.provider is None:
                return {"success": False, "error": "持仓数据提供器初始化失败"}

            import pandas as pd
            from datetime import datetime

            sym = str(symbol).strip().upper()
            df_long = self.provider.get_member_holds(sym, "", "多单持仓")
            df_short = self.provider.get_member_holds(sym, "", "空单持仓")

            if (df_long is None or df_long.empty) and (df_short is None or df_short.empty):
                return {"success": False, "error": f"{sym} 数据库无持仓席位数据"}

            latest_long = pd.to_datetime(df_long["date"]).max() if df_long is not None and not df_long.empty else None
            latest_short = pd.to_datetime(df_short["date"]).max() if df_short is not None and not df_short.empty else None
            latest_date = max([d for d in [latest_long, latest_short] if d is not None])

            long_latest = df_long[pd.to_datetime(df_long["date"]) == latest_date].copy() if df_long is not None and not df_long.empty else pd.DataFrame()
            short_latest = df_short[pd.to_datetime(df_short["date"]) == latest_date].copy() if df_short is not None and not df_short.empty else pd.DataFrame()

            def topn_metrics(df: pd.DataFrame, n: int = 20):
                if df.empty:
                    return 0.0, 0.0, 0.0
                df2 = df.sort_values("rank", ascending=True).head(n)
                total = float(df2["volume"].fillna(0).sum())
                chg = float(df2["change"].fillna(0).sum())
                if total <= 0:
                    hhi = 0.0
                else:
                    w = (df2["volume"].fillna(0) / total).astype(float)
                    hhi = float((w * w).sum())
                return total, chg, hhi

            long_total, long_chg, long_hhi = topn_metrics(long_latest, 20)
            short_total, short_chg, short_hhi = topn_metrics(short_latest, 20)
            net_pos = long_total - short_total
            net_chg = long_chg - short_chg
            long_short_ratio = (long_total / short_total) if short_total else 0.0

            if net_chg > 0 and net_pos > 0:
                bias = "偏多"
            elif net_chg < 0 and net_pos < 0:
                bias = "偏空"
            else:
                bias = "中性"

            analysis_text = (
                f"### 🎯 {sym} 持仓席位（数据库降级版）\n"
                f"**数据日期**：{latest_date.strftime('%Y-%m-%d')}\n\n"
                f"#### 1. Top20 汇总\n"
                f"- 多头Top20合计：{long_total:,.0f}（当日增减 {long_chg:+,.0f}）\n"
                f"- 空头Top20合计：{short_total:,.0f}（当日增减 {short_chg:+,.0f}）\n"
                f"- 净持仓（多-空）：{net_pos:,.0f}（净变化 {net_chg:+,.0f}）\n"
                f"- 多空比：{long_short_ratio:.2f}\n\n"
                f"#### 2. 集中度（HHI）\n"
                f"- 多头HHI：{long_hhi:.3f}\n"
                f"- 空头HHI：{short_hhi:.3f}\n\n"
                f"#### 3. 结论\n"
                f"当前席位结构判断：**{bias}**。建议结合基差与期限结构交叉验证。"
            )

            return {
                "success": True,
                "symbol": sym,
                "symbol_name": sym,
                "analysis_date": latest_date.strftime("%Y-%m-%d"),
                "model_used": "db_fallback",
                "data_points": int(len(long_latest) + len(short_latest)),
                "data_quality_score": 0.8 if (long_total or short_total) else 0.3,
                "ai_analysis": analysis_text,
                "position_data": {
                    "long_top20_total": long_total,
                    "short_top20_total": short_total,
                    "net_position": net_pos,
                    "long_short_ratio": long_short_ratio,
                    "long_top20_change": long_chg,
                    "short_top20_change": short_chg,
                    "net_change_top20": net_chg,
                },
                "spider_web_data": {
                    "dB": long_chg,
                    "dS": short_chg,
                    "signal_strength": abs(long_chg) + abs(short_chg),
                    "long_total_latest": long_total,
                    "short_total_latest": short_total,
                },
                "concentration_data": {
                    "long_concentration_hhi": long_hhi,
                    "short_concentration_hhi": short_hhi,
                    "avg_concentration": (long_hhi + short_hhi) / 2.0,
                },
                "raw_data": {
                    "latest_date": latest_date.strftime("%Y-%m-%d"),
                    "long_rows": int(len(long_latest)),
                    "short_rows": int(len(short_latest)),
                },
            }
    SYMBOL_NAMES = {}

class StreamlitImprovedPositioningAdapter:
    """Streamlit改进版持仓分析适配器"""
    
    def __init__(self):
        """初始化适配器"""
        try:
            self.analyzer = JupyterPositioningAnalyzer()
            self.initialized = True
            print("✅ 改进版持仓分析适配器初始化成功")
        except Exception as e:
            print(f"❌ 适配器初始化失败: {e}")
            self.analyzer = None
            self.initialized = False
    
    def analyze_positioning_for_streamlit(self, symbol: str, analysis_date: str = None, 
                                        use_reasoner: bool = False, days_back: int = 14) -> Dict[str, Any]:
        """
        为Streamlit系统提供改进版持仓分析
        
        Args:
            symbol: 品种代码
            analysis_date: 分析日期（暂时不使用，系统自动选择最新数据）
            use_reasoner: 是否使用reasoner模型
            days_back: 分析天数
            
        Returns:
            Dict: 分析结果，兼容Streamlit显示格式
        """
        if not self.initialized or self.analyzer is None:
            return {
                "success": False,
                "error": "持仓分析系统未正确初始化",
                "symbol": symbol,
                "symbol_name": SYMBOL_NAMES.get(symbol.upper(), symbol)
            }
        
        try:
            print(f"🔍 开始分析 {symbol}...")
            
            # 使用同步方法进行分析（避免Streamlit中的asyncio冲突）
            result = self.analyzer.analyze_symbol_sync(
                symbol=symbol.upper(),
                use_reasoner=use_reasoner,
                days_back=days_back
            )
            
            if result.get("success"):
                print(f"✅ {symbol} 分析成功")
                return self._format_for_streamlit(result)
            else:
                print(f"❌ {symbol} 分析失败: {result.get('error', '未知错误')}")
                return {
                    "success": False,
                    "error": result.get("error", "分析失败"),
                    "symbol": symbol,
                    "symbol_name": SYMBOL_NAMES.get(symbol.upper(), symbol)
                }
                
        except Exception as e:
            print(f"❌ 持仓分析异常: {e}")
            return {
                "success": False,
                "error": f"持仓分析过程中发生错误: {str(e)}",
                "symbol": symbol,
                "symbol_name": SYMBOL_NAMES.get(symbol.upper(), symbol)
            }
    
    def _format_for_streamlit(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """格式化结果以适配Streamlit显示"""
        
        # 基础信息
        formatted_result = {
            "success": True,
            "symbol": result.get("symbol", ""),
            "symbol_name": result.get("symbol_name", ""),
            "analysis_date": result.get("analysis_date", ""),
            "model_used": result.get("model_used", ""),
            "data_points": result.get("data_points", 0),
            "data_quality_score": result.get("data_quality_score", 0.0)
        }
        
        # AI分析结果
        if "ai_analysis" in result:
            formatted_result["ai_analysis"] = result["ai_analysis"]
        
        # 四个策略的详细数据
        supporting_data = {}
        
        # 1. 蜘蛛网策略数据
        if "spider_web_data" in result:
            spider_data = result["spider_web_data"]
            supporting_data["spider_web_analysis"] = {
                "strategy_name": "蜘蛛网策略",
                "dB": spider_data.get("dB", 0),
                "dS": spider_data.get("dS", 0),
                "signal_strength": spider_data.get("signal_strength", 0),
                "long_total": spider_data.get("long_total_latest", 0),
                "short_total": spider_data.get("short_total_latest", 0),
                "description": "基于前20名多空持仓变化分析聪明资金流向"
            }
        
        # 2. 聪明钱分析数据
        if "smart_money_data" in result:
            smart_data = result["smart_money_data"]
            supporting_data["smart_money_analysis"] = {
                "strategy_name": "聪明钱分析",
                "oi_volume_ratio": smart_data.get("oi_volume_ratio", 0),
                "position_efficiency": smart_data.get("position_efficiency", 0),
                "smart_money_score": smart_data.get("smart_money_score", 0),
                "normalized_score": smart_data.get("normalized_score", 0),
                "description": "通过持仓成交比和持仓效率识别知情资金"
            }
        
        # 3. 家人席位反向操作策略数据
        if "seat_behavior_data" in result:
            seat_data = result["seat_behavior_data"]
            supporting_data["retail_reverse_analysis"] = {
                "strategy_name": "家人席位反向操作策略",
                "retail_long_change": seat_data.get("retail_long_change", 0),
                "retail_short_change": seat_data.get("retail_short_change", 0),
                "retail_long_position": seat_data.get("retail_long_position", 0),
                "retail_short_position": seat_data.get("retail_short_position", 0),
                "retail_long_ratio": seat_data.get("retail_long_ratio", 0),
                "retail_short_ratio": seat_data.get("retail_short_ratio", 0),
                "reverse_signal": seat_data.get("reverse_signal", "未知"),
                "reverse_direction": seat_data.get("reverse_direction", "中性"),
                "signal_strength": seat_data.get("signal_strength", 0),
                "retail_seats_found": seat_data.get("retail_seats_found", 0),
                "retail_seat_details": seat_data.get("retail_seat_details", []),
                "description": "分析家人席位（东财、徽商、平安）行为，提供反向操作建议"
            }
        
        # 4. 持仓集中度分析数据
        if "concentration_data" in result:
            conc_data = result["concentration_data"]
            supporting_data["concentration_analysis"] = {
                "strategy_name": "持仓集中度分析",
                "long_concentration_hhi": conc_data.get("long_concentration_hhi", 0),
                "short_concentration_hhi": conc_data.get("short_concentration_hhi", 0),
                "top5_long_ratio": conc_data.get("top5_long_ratio", 0),
                "top5_short_ratio": conc_data.get("top5_short_ratio", 0),
                "top10_long_ratio": conc_data.get("top10_long_ratio", 0),
                "top10_short_ratio": conc_data.get("top10_short_ratio", 0),
                "concentration_risk": conc_data.get("concentration_risk", "未知"),
                "control_assessment": conc_data.get("control_assessment", "未知"),
                "avg_concentration": conc_data.get("avg_concentration", 0),
                "description": "使用HHI指数评估大户控盘程度和市场操纵风险"
            }
        
        # 5. 持仓统计数据
        if "position_data" in result:
            pos_data = result["position_data"]
            supporting_data["position_statistics"] = {
                "long_top20_total": pos_data.get("long_top20_total", 0),
                "short_top20_total": pos_data.get("short_top20_total", 0),
                "net_position": pos_data.get("net_position", 0),
                "long_short_ratio": pos_data.get("long_short_ratio", 0)
            }
        
        formatted_result["supporting_data"] = supporting_data
        
        # 尝试使用DeepSeek AI增强分析结果
        try:
            symbol_val = result.get("symbol", "")
            print(f"🤖 [AI增强] 正在调用DeepSeek增强持仓分析: {symbol_val}")
            ai_enhanced_result = self._enhance_with_deepseek(formatted_result, symbol_val)
            
            if ai_enhanced_result.get("success"):
                print(f"✅ [AI增强] {result.get('symbol', '')} 持仓AI分析完成")
                formatted_result["ai_analysis"] = ai_enhanced_result["enhanced_content"]
                formatted_result["analysis_mode"] = "MySQL + AI增强"
                formatted_result["analysis_version"] = "v5.0_deepseek_enhanced"
            else:
                print(f"⚠️ [AI增强] 失败，使用原始分析结果")
        except Exception as e:
            print(f"❌ [AI增强] 异常: {e}")
        
        # 市场情报
        if "market_intelligence" in result:
            formatted_result["citations"] = [
                {
                    "index": i+1,
                    "title": item.get("title", ""),
                    "source": item.get("source", ""),
                    "snippet": item.get("snippet", "")
                }
                for i, item in enumerate(result["market_intelligence"])
            ]
        
        # 原始数据（用于调试）
        if "raw_data" in result:
            formatted_result["raw_analysis_data"] = result["raw_data"]
        
        # 生成结构化分析摘要
        formatted_result["structured_analysis"] = self._generate_structured_summary(supporting_data)
        
        return formatted_result
    
    def _generate_structured_summary(self, supporting_data: Dict) -> Dict:
        """生成结构化分析摘要"""
        summary = {}
        
        # 蜘蛛网策略摘要
        if "spider_web_analysis" in supporting_data:
            spider = supporting_data["spider_web_analysis"]
            dB = spider.get("dB", 0)
            dS = spider.get("dS", 0)
            
            if dB > 0 and dS < 0:
                spider_signal = "看多"
            elif dB < 0 and dS > 0:
                spider_signal = "看空"
            else:
                spider_signal = "中性"
            
            summary["spider_web_summary"] = {
                "signal": spider_signal,
                "strength": abs(dB) + abs(dS),
                "confidence": min(abs(dB + dS) / 10000, 1.0)
            }
        
        # 聪明钱分析摘要
        if "smart_money_analysis" in supporting_data:
            smart = supporting_data["smart_money_analysis"]
            score = smart.get("normalized_score", 0)
            
            if score > 70:
                smart_signal = "强烈看好"
            elif score > 50:
                smart_signal = "温和看好"
            else:
                smart_signal = "中性"
            
            summary["smart_money_summary"] = {
                "signal": smart_signal,
                "score": score,
                "confidence": score / 100.0
            }
        
        # 家人席位反向操作摘要
        if "retail_reverse_analysis" in supporting_data:
            retail = supporting_data["retail_reverse_analysis"]
            direction = retail.get("reverse_direction", "中性")
            strength = retail.get("signal_strength", 0)
            
            summary["retail_reverse_summary"] = {
                "signal": direction,
                "strength": strength,
                "confidence": min(strength / 5000, 1.0),
                "seats_found": retail.get("retail_seats_found", 0)
            }
        
        # 持仓集中度摘要
        if "concentration_analysis" in supporting_data:
            conc = supporting_data["concentration_analysis"]
            risk = conc.get("concentration_risk", "未知")
            control = conc.get("control_assessment", "未知")
            
            summary["concentration_summary"] = {
                "risk_level": risk,
                "control_level": control,
                "avg_hhi": conc.get("avg_concentration", 0)
            }
        
        return summary
    
    def _enhance_with_deepseek(self, original_result: dict, symbol: str) -> dict:
        """使用DeepSeek AI增强持仓分析结果 - 使用专业提示词"""
        try:
            from src.agents.期货TradingAgents系统_工具模块 import DeepSeekAPI
            
            api = DeepSeekAPI()
            
            # 构建专业的持仓分析提示词
            supporting_data = original_result.get("supporting_data", {})
            position_stats = supporting_data.get("position_statistics", {})
            
            prompt = f"""你是一位资深的期货市场持仓分析专家。请基于以下持仓数据，提供专业、深入的分析报告。

## 分析对象
期货品种：{symbol}（{original_result.get('symbol_name', symbol)}）
分析日期：{original_result.get('analysis_date', '最新')}
数据质量：{original_result.get('data_quality_score', 0):.1%}

## 四大策略分析结果

### 1. 🕸️ 蜘蛛网策略分析
"""
            
            if "spider_web_analysis" in supporting_data:
                spider = supporting_data["spider_web_analysis"]
                dB = spider.get("dB", 0)
                dS = spider.get("dS", 0)
                prompt += f"""
- 多头Top20变化：{dB:+,.0f}
- 空头Top20变化：{dS:+,.0f}
- 信号强度：{spider.get('signal_strength', 0):,.0f}
- 多头总量：{spider.get('long_total', 0):,.0f}
- 空头总量：{spider.get('short_total', 0):,.0f}
"""
            else:
                prompt += "\n数据缺失"
            
            prompt += """
### 2. 🧠 聪明钱分析
"""
            
            if "smart_money_analysis" in supporting_data:
                smart = supporting_data["smart_money_analysis"]
                prompt += f"""
- 持仓成交比：{smart.get('oi_volume_ratio', 0):.3f}
- 持仓效率：{smart.get('position_efficiency', 0):.3f}
- 聪明钱得分：{smart.get('smart_money_score', 0):.1f}
- 标准化得分：{smart.get('normalized_score', 0):.1f}
"""
            else:
                prompt += "\n数据缺失"
            
            prompt += """
### 3. 🏛️ 家人席位反向操作策略分析
"""
            
            if "retail_reverse_analysis" in supporting_data:
                retail = supporting_data["retail_reverse_analysis"]
                prompt += f"""
- 家人多头变化：{retail.get('retail_long_change', 0):,.0f}
- 家人空单变化：{retail.get('retail_short_change', 0):,.0f}
- 反向信号：{retail.get('reverse_signal', '未知')}
- 反向方向：{retail.get('reverse_direction', '中性')}
- 信号强度：{retail.get('signal_strength', 0):,.0f}
- 发现家人席位：{retail.get('retail_seats_found', 0)}个
"""
            else:
                prompt += "\n数据缺失"
            
            prompt += """
### 4. 📊 持仓集中度分析
"""
            
            if "concentration_analysis" in supporting_data:
                conc = supporting_data["concentration_analysis"]
                prompt += f"""
- 多头HHI指数：{conc.get('long_concentration_hhi', 0):.4f}
- 空头HHI指数：{conc.get('short_concentration_hhi', 0):.4f}
- 平均集中度：{conc.get('avg_concentration', 0):.4f}
- 集中度风险：{conc.get('concentration_risk', '未知')}
- 控盘评估：{conc.get('control_assessment', '未知')}
"""
            else:
                prompt += "\n数据缺失"
            
            prompt += f"""
### 5. 持仓统计数据
- 多头Top20合计：{position_stats.get('long_top20_total', 0):,.0f}
- 空头Top20合计：{position_stats.get('short_top20_total', 0):,.0f}
- 净持仓（多-空）：{position_stats.get('net_position', 0):,.0f}
- 多空比：{position_stats.get('long_short_ratio', 0):.2f}

## 分析要求
请基于以上持仓数据，提供专业的分析报告，包含以下内容：

1. **资金流向判断**：综合蜘蛛网和聪明钱策略，判断主力资金流向
2. **家人席位行为解读**：分析家人席位（东财、徽商、平安）的增减仓意图
3. **集中度风险评估**：评估当前持仓集中度水平及潜在操纵风险
4. **交易策略建议**：基于四大策略的综合判断，提供明确的做多/做空/观望建议
5. **风险提示**：指出需要注意的风险点和关键监测指标

## 输出格式
请使用以下结构输出，保持专业性：

```
# {symbol}持仓席位分析报告

## 1. 资金流向分析
[详细分析]

## 2. 家人席位行为解读
[详细分析，包含具体席位和变动]

## 3. 持仓集中度评估
[详细评估]

## 4. 综合研判与策略建议
[明确的交易建议，包含目标位和止损位]

## 5. 风险提示
[具体的风险点]
```

请开始分析：
"""
            
            # 调用DeepSeek API
            messages = [
                {"role": "system", "content": "你是一位专业的期货市场分析师，擅长通过持仓数据解读市场情绪和资金流向。"},
                {"role": "user", "content": prompt}
            ]

            # 使用chat_completion方法（正确的方法名）
            response = api.chat_completion(messages, max_tokens=2000, temperature=0.7)

            # chat_completion直接返回文本字符串
            if response:
                enhanced_content = response

                return {
                    "success": True,
                    "enhanced_content": enhanced_content,
                    "model_used": "deepseek-chat",
                    "prompt_tokens": len(prompt),
                    "enhancement_type": "持仓分析AI增强"
                }
            else:
                return {
                    "success": False,
                    "error": "DeepSeek API返回空响应"
                }
                
        except Exception as e:
            print(f"❌ DeepSeek AI增强失败: {e}")
            return {
                "success": False,
                "error": str(e)
            }

# 创建全局适配器实例
_improved_adapter = None

def get_improved_positioning_adapter():
    """获取改进版持仓分析适配器实例"""
    global _improved_adapter
    if _improved_adapter is None:
        _improved_adapter = StreamlitImprovedPositioningAdapter()
    return _improved_adapter

def analyze_improved_positioning_for_streamlit(symbol: str, analysis_date: str = None, 
                                             use_reasoner: bool = False, days_back: int = 14) -> Dict[str, Any]:
    """
    Streamlit系统调用的改进版持仓分析接口
    
    Args:
        symbol: 品种代码
        analysis_date: 分析日期
        use_reasoner: 是否使用reasoner模型
        days_back: 分析天数
        
    Returns:
        Dict: 格式化的分析结果
    """
    adapter = get_improved_positioning_adapter()
    return adapter.analyze_positioning_for_streamlit(symbol, analysis_date, use_reasoner, days_back)

# 测试函数
if __name__ == "__main__":
    print("🧪 测试Streamlit改进版持仓分析适配器")
    print("=" * 60)
    
    # 测试分析
    test_symbol = "RB"
    print(f"📊 测试分析品种: {test_symbol}")
    
    result = analyze_improved_positioning_for_streamlit(test_symbol, use_reasoner=False, days_back=14)
    
    if result.get("success"):
        print("✅ 测试成功!")
        print(f"📈 品种: {result['symbol_name']}({result['symbol']})")
        print(f"📅 分析日期: {result['analysis_date']}")
        print(f"🤖 使用模型: {result['model_used']}")
        print(f"📊 数据点数: {result['data_points']}")
        print(f"🎯 数据质量: {result['data_quality_score']:.1%}")
        
        # 检查四个策略数据
        supporting_data = result.get("supporting_data", {})
        print(f"\n📊 四个策略数据检查:")
        
        strategies = [
            ("spider_web_analysis", "🕸️ 蜘蛛网策略"),
            ("smart_money_analysis", "🧠 聪明钱分析"),
            ("retail_reverse_analysis", "🏛️ 家人席位反向操作"),
            ("concentration_analysis", "📊 持仓集中度分析")
        ]
        
        for key, name in strategies:
            if key in supporting_data:
                print(f"✅ {name}: 数据完整")
                if key == "retail_reverse_analysis":
                    retail_data = supporting_data[key]
                    print(f"   反向信号: {retail_data.get('reverse_direction', '未知')}")
                    print(f"   发现席位: {retail_data.get('retail_seats_found', 0)}个")
            else:
                print(f"❌ {name}: 数据缺失")
        
        if "ai_analysis" in result:
            ai_length = len(result['ai_analysis'])
            print(f"\n🤖 AI分析: {ai_length} 字符")
            if ai_length > 0:
                print("✅ AI分析包含具体席位数据")
        
        if "citations" in result:
            print(f"🔗 外部引用: {len(result['citations'])} 条")
            
    else:
        print(f"❌ 测试失败: {result.get('error', '未知错误')}")
    
    print("\n🎉 测试完成!")
