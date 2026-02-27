#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试专业版辩论风控决策流程
"""
import asyncio
import sys
from pathlib import Path

# 设置项目根目录
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))


async def test_professional_modules_import():
    """测试专业模块导入"""
    print("\n" + "="*60)
    print("测试1: 专业模块导入检查")
    print("="*60)

    modules = {
        "研究经理": "src.agents.期货TradingAgents系统_研究经理",
        "交易员": "src.agents.期货TradingAgents系统_交易员",
        "风控团队": "src.agents.期货TradingAgents系统_风险管理团队",
        "看涨研究员": "src.agents.期货TradingAgents系统_看涨研究员",
        "看跌研究员": "src.agents.期货TradingAgents系统_看跌研究员"
    }

    results = {}
    for name, module_path in modules.items():
        try:
            module = __import__(module_path, fromlist=[''])
            print(f"✅ {name}: 导入成功")
            results[name] = True
        except Exception as e:
            print(f"❌ {name}: 导入失败 - {e}")
            results[name] = False

    return all(results.values())


async def test_professional_debate_flow():
    """测试专业版辩论流程"""
    print("\n" + "="*60)
    print("测试2: 专业版辩论流程")
    print("="*60)

    try:
        from src.agents.期货TradingAgents系统_基础架构 import FuturesAnalysisIntegrator

        # 创建集成器
        integrator = FuturesAnalysisIntegrator()

        # 创建测试状态
        from src.agents.期货TradingAgents系统_基础架构 import FuturesAnalysisState, ModuleAnalysisResult, AnalysisStatus

        state = FuturesAnalysisState(
            commodity="AU",
            analysis_date="2026-01-28"
        )

        # 添加一些模拟的分析结果
        state.inventory_analysis = ModuleAnalysisResult(
            module_name="inventory",
            commodity="AU",
            analysis_date="2026-01-28",
            status=AnalysisStatus.COMPLETED,
            result_data={
                "trend": "库存下降",
                "analysis_content": "库存持续去化，供应偏紧"
            }
        )

        state.positioning_analysis = ModuleAnalysisResult(
            module_name="positioning",
            commodity="AU",
            analysis_date="2026-01-28",
            status=AnalysisStatus.COMPLETED,
            result_data={
                "bias": "偏多",
                "structured_analysis": {
                    "spider_web_summary": {"signal": "偏多"}
                }
            }
        )

        state.technical_analysis = ModuleAnalysisResult(
            module_name="technical",
            commodity="AU",
            analysis_date="2026-01-28",
            status=AnalysisStatus.COMPLETED,
            result_data={
                "trend": "上涨",
                "report": "技术面呈现上涨趋势"
            }
        )

        # 测试专业版辩论风控决策
        print("🔄 运行专业版辩论风控决策...")
        result = await integrator.run_professional_debate_risk_decision(state, debate_rounds=1)

        # 检查返回的数据结构
        print(f"\n✅ 返回结果:")
        print(f"  - success: {result.get('success')}")
        print(f"  - is_professional_version: {result.get('is_professional_version', False)}")

        # 检查专业版特有的字段
        if result.get('is_professional_version'):
            print(f"\n✅ 使用专业版本:")
            debate_result = result.get('debate_result', {})
            print(f"  - bullish_analysis: {'bullish_analysis' in debate_result}")
            print(f"  - bearish_analysis: {'bearish_analysis' in debate_result}")
            print(f"  - debate_rounds: {'debate_rounds' in debate_result}")
            print(f"  - consensus: {'consensus' in debate_result}")
            print(f"  - trading_decision: {'trading_decision' in result}")
            print(f"  - risk_assessment: {'risk_assessment' in result}")
            print(f"  - decision_section: {'decision_section' in result}")

            # 显示CIO决策
            decision_section = result.get('decision_section', {})
            if decision_section:
                print(f"\n📊 CIO决策:")
                print(f"  - final_decision: {decision_section.get('final_decision')}")
                print(f"  - position_size: {decision_section.get('position_size')}")
                print(f"  - confidence: {decision_section.get('confidence')}")
                print(f"  - cio_statement: {decision_section.get('cio_statement')[:100]}...")
        else:
            print(f"\n⚠️ 使用简化版本（专业模块不可用）")

        return result.get('success', False)

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_data_completeness():
    """测试数据完整性"""
    print("\n" + "="*60)
    print("测试3: 数据完整性检查")
    print("="*60)

    try:
        from src.agents.期货TradingAgents系统_基础架构 import FuturesAnalysisIntegrator

        integrator = FuturesAnalysisIntegrator()

        # 创建测试状态
        from src.agents.期货TradingAgents系统_基础架构 import FuturesAnalysisState, ModuleAnalysisResult, AnalysisStatus

        state = FuturesAnalysisState(
            commodity="AU",
            analysis_date="2026-01-28"
        )

        # 添加模拟数据
        state.inventory_analysis = ModuleAnalysisResult(
            module_name="inventory",
            commodity="AU",
            analysis_date="2026-01-28",
            status=AnalysisStatus.COMPLETED,
            result_data={"trend": "库存下降"}
        )

        state.positioning_analysis = ModuleAnalysisResult(
            module_name="positioning",
            commodity="AU",
            analysis_date="2026-01-28",
            status=AnalysisStatus.COMPLETED,
            result_data={"bias": "偏多"}
        )

        state.technical_analysis = ModuleAnalysisResult(
            module_name="technical",
            commodity="AU",
            analysis_date="2026-01-28",
            status=AnalysisStatus.COMPLETED,
            result_data={"trend": "上涨"}
        )

        state.basis_analysis = ModuleAnalysisResult(
            module_name="basis",
            commodity="AU",
            analysis_date="2026-01-28",
            status=AnalysisStatus.COMPLETED,
            result_data={"status": "现货升水"}
        )

        state.news_analysis = ModuleAnalysisResult(
            module_name="news",
            commodity="AU",
            analysis_date="2026-01-28",
            status=AnalysisStatus.COMPLETED,
            result_data={"sentiment": "积极"}
        )

        # 运行分析
        print("🔄 运行分析...")
        result = await integrator.run_professional_debate_risk_decision(state, debate_rounds=1)

        # 检查数据完整性
        required_fields = {
            "debate_result": ["success", "bullish_analysis", "bearish_analysis", "debate_rounds", "consensus"],
            "trading_decision": [],
            "risk_assessment": [],
            "decision_section": ["final_decision", "position_size", "confidence", "cio_statement"]
        }

        completeness = {}
        for section, fields in required_fields.items():
            section_data = result.get(section, {})
            if not section_data:
                completeness[section] = False
                print(f"❌ {section}: 数据缺失")
            else:
                if fields:
                    missing = [f for f in fields if f not in section_data]
                    if missing:
                        completeness[section] = False
                        print(f"❌ {section}: 缺少字段 {missing}")
                    else:
                        completeness[section] = True
                        print(f"✅ {section}: 数据完整")
                else:
                    # 只要存在就算完整
                    completeness[section] = True
                    print(f"✅ {section}: 数据存在")

        return all(completeness.values())

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """主测试函数"""
    print("\n" + "="*60)
    print("🧪 开始测试专业版辩论风控决策流程")
    print("="*60)

    results = {}

    # 测试1: 模块导入
    results["专业模块导入"] = await test_professional_modules_import()

    # 测试2: 专业流程
    results["专业版辩论流程"] = await test_professional_debate_flow()

    # 测试3: 数据完整性
    results["数据完整性"] = await test_data_completeness()

    # 汇总结果
    print("\n" + "="*60)
    print("📊 测试结果汇总")
    print("="*60)

    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {test_name}")

    all_passed = all(results.values())

    if all_passed:
        print("\n🎉 所有测试通过！专业版辩论风控决策流程正常工作！")
    else:
        print("\n⚠️ 部分测试失败，需要进一步检查")

    return all_passed


if __name__ == "__main__":
    # Windows上设置事件循环策略
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    success = asyncio.run(main())
    sys.exit(0 if success else 1)