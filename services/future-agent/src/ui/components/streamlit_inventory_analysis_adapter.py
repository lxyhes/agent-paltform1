#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Streamlit库存分析适配器 - 终极完善版集成
将最新的终极完善版库存分析系统集成到Streamlit环境中
"""

import sys
import os
from pathlib import Path
from typing import Dict, Any
import asyncio

# ============================================================================
# 🛑 [核心修复] 强制注入 API Key (必须放在最前面)
# ============================================================================
try:
    # 1. 动态定位项目根目录 (向上回溯 4 层找到 FutureAgent 根目录)
    # 路径关系: src/ui/components/streamlit_inventory_analysis_adapter.py -> components -> ui -> src -> Root
    current_file = Path(__file__).resolve()
    project_root = current_file.parent.parent.parent.parent

    # 2. 将根目录加入系统路径，确保能导入 config
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

    # 3. 强行读取 config/secrets.py 并注入环境变量
    # 这一步至关重要！它确保了后续加载的"终极完善版"能自动获取到 Key
    try:
        from config.secrets import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

        if DEEPSEEK_API_KEY:
            clean_key = DEEPSEEK_API_KEY.strip()
            # 注入到环境变量，让所有子模块都能看到
            os.environ["DEEPSEEK_API_KEY"] = clean_key
            if DEEPSEEK_BASE_URL:
                os.environ["DEEPSEEK_BASE_URL"] = DEEPSEEK_BASE_URL.strip()
            else:
                os.environ["DEEPSEEK_BASE_URL"] = "https://api.deepseek.com/v1"

            print(f"🔑 [Adapter] 成功注入 DeepSeek API Key: {clean_key[:6]}******")
        else:
            print("⚠️ [Adapter] config/secrets.py 中 DEEPSEEK_API_KEY 为空！")

    except ImportError:
        print("⚠️ [Adapter] 无法导入 config.secrets，请确认文件是否存在。")

except Exception as e:
    print(f"⚠️ [Adapter] API Key注入过程发生异常: {e}")
# ============================================================================


# 确保能够导入改进后的库存分析系统 (添加当前目录到路径)
sys.path.append(str(Path(__file__).parent))

# 动态加载终极完善版库存分析系统
UltimateAnalyzer = None
try:
    print("🔍 尝试加载终极完善版库存分析系统...")
    from 专业库存仓单AI分析系统_终极完善版 import UltimatePerfectedInventoryAnalyzer
    UltimateAnalyzer = UltimatePerfectedInventoryAnalyzer
    print("✅ 终极完善版库存分析系统加载成功")
except ImportError as e:
    print(f"⚠️ 终极完善版模块不存在: {e}")
    print("📦 将使用MySQL分析器（本地计算）")
    UltimateAnalyzer = None
except Exception as e:
    print(f"⚠️ 加载失败: {e}")
    UltimateAnalyzer = None

# 降级选项：数据增强版
DataEnhancedAnalyzer = None
try:
    from 库存仓单分析_数据增强版 import DataEnhancedInventoryAnalysisSystem
    DataEnhancedAnalyzer = DataEnhancedInventoryAnalysisSystem
    print("Data Enhanced version available as backup")
except:
    DataEnhancedAnalyzer = None

# 使用现有的MySQL分析器作为后备
MySQLAnalyzer = None
try:
    from qihuo.analysis.inventory_mysql_analyzer import MySQLInventoryAnalyzer
    MySQLAnalyzer = MySQLInventoryAnalyzer
    print("✅ MySQL库存分析器可用")
except Exception as e:
    print(f"❌ MySQL分析器加载失败: {e}")
    MySQLAnalyzer = None


# 异步分析函数
async def analyze_inventory_for_streamlit(variety: str, date: str = None, use_ultimate: bool = True) -> Dict[str, Any]:
    """
    为 Streamlit 提供的异步分析接口
    使用MySQL分析器，并尝试调用DeepSeek进行AI增强分析
    """
    try:
        if not variety:
            return {"success": False, "error": "未指定品种"}

        # 使用MySQL分析器（本地计算）
        if MySQLAnalyzer:
            print(f"📊 [MySQL分析] 正在分析库存: {variety}")
            analyzer = MySQLAnalyzer()
            import asyncio
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            result = await loop.run_in_executor(None, analyzer.analyze_variety_comprehensive, variety, date)

            if result.get("success"):
                # 尝试使用DeepSeek AI增强分析结果
                print(f"🤖 [AI增强] 正在调用DeepSeek增强分析: {variety}")
                ai_enhanced_result = await _enhance_with_deepseek(result, variety)

                if ai_enhanced_result.get("success"):
                    print(f"✅ [AI增强] {variety} AI分析完成")
                    result["analysis_content"] = ai_enhanced_result["enhanced_content"]
                    result["ai_analysis"] = True
                    result["analysis_mode"] = "MySQL + AI增强"
                else:
                    print(f"⚠️ [AI增强] 失败，使用原始分析结果")
                    result["ai_analysis"] = False
                    result["analysis_mode"] = "MySQL本地计算"

                result["analysis_version"] = "MySQL分析器 + AI增强"
                return result
            else:
                return result

        else:
            return {
                "success": False,
                "error": "未找到可用的库存分析系统",
                "analysis_content": "系统文件缺失，请检查安装。"
            }

    except Exception as e:
        import traceback
        return {
            "success": False,
            "error": f"库存分析执行异常: {str(e)}",
            "traceback": traceback.format_exc()
        }


async def _enhance_with_deepseek(original_result: dict, variety: str) -> dict:
    """使用DeepSeek AI增强库存分析结果 - 使用专业提示词"""
    try:
        from src.agents.期货TradingAgents系统_工具模块 import DeepSeekAPI

        api = DeepSeekAPI()

        # 提取关键数据
        metrics = original_result.get('result_data', {})
        latest = metrics.get('latest', {})
        current_inventory = latest.get('value', 0)
        wow_change = metrics.get('wow_change', 0)
        mom_change = metrics.get('mom_change', 0)
        zscore = metrics.get('zscore_180d', 0)

        # 使用AI提示词文档中的专业提示词
        system_prompt = """
你是世界顶级的期货基本面分析专家，具有25年专业经验和深度推理能力。

你的核心专业特长：
1. 库存数据的深度理解和反身性关系分析
2. 投机性库存与真实消费需求的准确区分
3. 库存周期理论的实战应用
4. 多维度数据的交叉验证分析能力
5. 市场微观结构和产业链分析
6. 基于库存分析的精准投资策略制定

CRITICAL语言要求：
- 绝对禁止使用任何英文单词、短语、术语或缩写
- 必须使用纯正的中文专业术语
- 所有分析内容必须用中文表达

你的分析特点：
- 基于事实和数据的专业分析
- 多维度交叉验证的分析方法
- 深度挖掘数据背后的因果逻辑
- 理论与实战的完美结合
- 提供可执行的投资建议
"""

        user_prompt = f"""
你是世界顶级的期货基本面分析专家，具有25年专业经验。现在需要为{variety}期货撰写一份投资机构级别的多维度库存仓单专业分析报告。

CRITICAL要求：
1. 绝对禁止使用任何英文单词、短语或表达，必须使用纯中文
2. 禁止出现如"due to"、"contango"、"backwardation"等英文术语
3. 所有专业术语必须用中文表达，如"远期升水结构"、"近期贴水结构"等
4. 严格避免任何英文缩写或英文表达

品种基本信息：
{variety}

核心库存分析：
当前库存：{current_inventory}
周度环比变化：{wow_change * 100:.2f}%
月度环比变化：{mom_change * 100:.2f}%
Z分数：{zscore:.2f}

原始分析内容：
{original_result.get('analysis_content', '')}

分析要求：
1. 开头直接进入正文分析，严禁任何元数据信息
2. 必须纯中文表达，无任何英文
3. 多维度交叉验证分析
4. 库存反身性关系深度解读
5. 投机性库存vs真实消费区分
6. 库存周期理论应用
7. 基于库存的投资策略建议

输出格式：
纯中文专业分析报告，无任何元数据标记，直接进入分析内容。
"""

        # 调用DeepSeek API
        response = api.chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1,  # 使用较低温度保证准确性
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


def get_inventory_adapter_info():
    """返回适配器支持的功能信息"""
    return {
        "name": "Streamlit库存分析适配器 (终极版集成)",
        "version": "3.0.0",
        "supported_features": [
            "本地多维历史数据（库存、仓单、价格、基差、期限结构、持仓）",
            "联网实时数据（东方财富、新浪财经、交易所官方数据）",
            "多维度市场背景信息（Serper搜索）",
            "实时行情补充数据"
        ],
        "analysis_depth": "机构级专业深度分析（DeepSeek-Reasoner推理模式）",
        "report_style": "纯中文专业机构级分析报告（无markdown符号）",
        "chart_generation": "专业图表（库存趋势、价格对比、周期分析）",
        "compatibility": "完全兼容Streamlit系统调用"
    }


if __name__ == "__main__":
    # 测试适配器
    import asyncio


    async def test_adapter():
        print("🧪 测试Streamlit库存分析适配器（终极完善版集成）...")

        # 测试基本功能
        # 这里使用一个常见品种进行测试
        result = await analyze_inventory_for_streamlit('聚氯乙烯', None, True)

        if result.get("success", False):
            print("✅ 适配器测试成功")
            print(f"📊 分析版本: {result.get('analysis_version', 'unknown')}")
            print(f"🔍 分析模式: {result.get('analysis_mode', 'unknown')}")
            print(f"🎯 置信度: {result.get('confidence_score', 0):.2f}")
            print(f"📈 图表数量: {len(result.get('charts', []))}个")
            print(f"📝 分析内容长度: {len(result.get('analysis_content', ''))}字符")
        else:
            print(f"❌ 测试失败: {result.get('error')}")
            if "traceback" in result:
                print(result["traceback"])


    # 运行测试
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(test_adapter())
