#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自测"开始分析"完整流程
模拟Streamlit界面的"开始分析"按钮功能
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import asyncio
from datetime import datetime

print("=" * 80)
print("🧪 自测完整分析流程")
print("=" * 80)

# 步骤1: 导入基础架构
print("\n📦 步骤1: 导入基础架构...")
try:
    from src.agents.期货TradingAgents系统_基础架构 import FuturesAnalysisIntegrator
    print("✅ 基础架构导入成功")
except Exception as e:
    print(f"❌ 基础架构导入失败: {e}")
    sys.exit(1)

# 步骤2: 初始化分析集成器
print("\n🚀 步骤2: 初始化分析集成器...")
try:
    integrator = FuturesAnalysisIntegrator(
        data_root_dir="mysql_mode",
        config={}
    )
    print("✅ 分析集成器初始化成功")
except Exception as e:
    print(f"❌ 分析集成器初始化失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 步骤3: 测试单个品种的分析
print("\n📊 步骤3: 开始分析 SN (沪锡)...")
commodity = "SN"
analysis_date = "2026-01-28"
selected_modules = ["inventory", "positioning", "term_structure", "technical", "basis", "news"]

print(f"   品种: {commodity}")
print(f"   日期: {analysis_date}")
print(f"   模块: {', '.join(selected_modules)}")

try:
    # 运行分析
    print("\n🔄 执行 collect_all_analyses...")
    analysis_state = asyncio.run(
        integrator.collect_all_analyses(commodity, analysis_date, selected_modules)
    )

    print("\n📋 分析状态汇总:")
    print("-" * 80)

    # 检查每个模块的结果
    module_map = {
        "inventory": analysis_state.inventory_analysis,
        "positioning": analysis_state.positioning_analysis,
        "term_structure": analysis_state.term_structure_analysis,
        "technical": analysis_state.technical_analysis,
        "basis": analysis_state.basis_analysis,
        "news": analysis_state.news_analysis
    }

    for module_name in selected_modules:
        result = module_map.get(module_name)
        if result:
            status = result.status.name
            print(f"   {module_name:20s}: {status}")

            if status == "FAILED":
                print(f"      ❌ 失败原因: {result.error_message}")
            elif status == "COMPLETED":
                print(f"      ✅ 成功")
                if hasattr(result, 'result_data') and result.result_data:
                    print(f"      📊 结果包含: {list(result.result_data.keys())[:5]}")
        else:
            print(f"   {module_name:20s}: 未执行")

    print("-" * 80)

    # 统计成功和失败
    success_count = sum(1 for m in selected_modules if module_map.get(m) and module_map[m].status.name == "COMPLETED")
    failed_count = sum(1 for m in selected_modules if module_map.get(m) and module_map[m].status.name == "FAILED")

    print(f"\n📊 统计:")
    print(f"   ✅ 成功: {success_count}/{len(selected_modules)}")
    print(f"   ❌ 失败: {failed_count}/{len(selected_modules)}")

    # 步骤4: 测试辩论风控决策
    print("\n🎭 步骤4: 执行辩论风控决策...")
    try:
        debate_result = asyncio.run(
            integrator.run_optimized_debate_risk_decision(
                analysis_state,
                debate_rounds=3
            )
        )

        if debate_result.get("success"):
            print("✅ 辩论风控决策成功")
            print(f"   决策: {debate_result.get('decision_section', {}).get('final_decision', '未知')}")
        else:
            print(f"❌ 辩论风控决策失败: {debate_result.get('error', '未知错误')}")
    except Exception as e:
        print(f"❌ 辩论风控决策执行异常: {e}")
        import traceback
        traceback.print_exc()

    # 最终结果
    print("\n" + "=" * 80)
    if success_count == len(selected_modules):
        print("✅ 所有分析模块执行成功！")
    elif success_count > 0:
        print(f"⚠️ 部分成功 ({success_count}/{len(selected_modules)})")
    else:
        print("❌ 所有分析模块执行失败")

    print("=" * 80)

except Exception as e:
    print(f"\n❌ 分析执行失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n🎉 自测完成！")