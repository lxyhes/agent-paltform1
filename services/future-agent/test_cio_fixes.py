#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试CIO决策和持仓分析修复
"""
import asyncio
import sys
from pathlib import Path

# 设置项目根目录
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

async def test_cio_decision_structure():
    """测试CIO决策数据结构"""
    print("\n" + "="*60)
    print("测试1: CIO决策数据结构")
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
            result_data={"test": "data"}
        )

        # 测试辩论风控决策
        print("🔄 运行辩论风控决策...")
        result = await integrator.run_optimized_debate_risk_decision(state, debate_rounds=1)

        # 检查返回的数据结构
        print(f"\n✅ 返回结果结构:")
        print(f"  - success: {result.get('success')}")
        print(f"  - debate_result: {type(result.get('debate_result'))}")
        print(f"  - risk_assessment: {type(result.get('risk_assessment'))}")
        print(f"  - trading_decision: {type(result.get('trading_decision'))}")
        print(f"  - decision_section: {type(result.get('decision_section'))}")  # 关键检查

        # 验证decision_section是否存在
        if 'decision_section' in result:
            print(f"\n✅ PASS: decision_section 字段存在")
            decision_section = result['decision_section']
            if decision_section:
                print(f"  decision_section 内容: {list(decision_section.keys()) if isinstance(decision_section, dict) else type(decision_section)}")
        else:
            print(f"\n❌ FAIL: decision_section 字段不存在")
            print(f"  可用字段: {list(result.keys())}")

        # 验证没有executive_decision字段（已废弃）
        if 'executive_decision' in result:
            print(f"\n⚠️ WARNING: 仍然存在废弃的 executive_decision 字段")
        else:
            print(f"\n✅ PASS: 废弃的 executive_decision 字段已移除")

        return result.get('success', False)

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_positioning_symbol_fix():
    """测试持仓分析symbol变量修复"""
    print("\n" + "="*60)
    print("测试2: 持仓分析symbol变量修复")
    print("="*60)

    try:
        from src.ui.components.streamlit_improved_positioning_adapter import StreamlitImprovedPositioningAdapter

        # 创建适配器
        adapter = StreamlitImprovedPositioningAdapter()

        # 模拟一个分析结果
        mock_result = {
            "success": True,
            "symbol": "AU",
            "symbol_name": "黄金",
            "analysis_date": "2026-01-28",
            "model_used": "deepseek-chat",
            "data_points": 100,
            "data_quality_score": 0.85
        }

        # 测试_format_for_streamlit方法
        print("🔄 测试 _format_for_streamlit 方法...")
        try:
            formatted = adapter._format_for_streamlit(mock_result)
            print(f"\n✅ PASS: _format_for_streamlit 执行成功")
            print(f"  返回数据: {list(formatted.keys())}")
            return True
        except NameError as e:
            if "symbol" in str(e):
                print(f"\n❌ FAIL: symbol变量未定义错误")
                print(f"  错误信息: {e}")
                return False
            else:
                raise
        except Exception as e:
            print(f"\n❌ FAIL: 其他错误: {e}")
            import traceback
            traceback.print_exc()
            return False

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_import_fixes():
    """测试所有模块导入是否正常"""
    print("\n" + "="*60)
    print("测试3: 模块导入检查")
    print("="*60)

    modules = {
        "库存分析": "src.ui.components.streamlit_inventory_analysis_adapter",
        "持仓分析": "src.ui.components.streamlit_improved_positioning_adapter",
        "技术分析": "src.ui.components.streamlit_enhanced_technical_adapter",
        "基差分析": "src.ui.components.streamlit_basis_analysis_adapter",
        "期限结构": "src.ui.components.streamlit_ultimate_term_structure_adapter",
        "新闻分析": "src.ui.components.streamlit_improved_news_adapter"
    }

    all_ok = True
    for name, module_path in modules.items():
        try:
            __import__(module_path)
            print(f"✅ {name}: 导入成功")
        except Exception as e:
            print(f"❌ {name}: 导入失败 - {e}")
            all_ok = False

    return all_ok


async def main():
    """主测试函数"""
    print("\n" + "="*60)
    print("🧪 开始测试修复")
    print("="*60)

    results = {}

    # 测试1: CIO决策数据结构
    results["CIO决策数据结构"] = await test_cio_decision_structure()

    # 测试2: 持仓分析symbol变量
    results["持仓分析symbol变量"] = await test_positioning_symbol_fix()

    # 测试3: 模块导入
    results["模块导入"] = await test_import_fixes()

    # 汇总结果
    print("\n" + "="*60)
    print("📊 测试结果汇总")
    print("="*60)

    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {test_name}")

    all_passed = all(results.values())

    if all_passed:
        print("\n🎉 所有测试通过！修复成功！")
    else:
        print("\n⚠️ 部分测试失败，需要进一步检查")

    return all_passed


if __name__ == "__main__":
    # Windows上设置事件循环策略
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    success = asyncio.run(main())
    sys.exit(0 if success else 1)