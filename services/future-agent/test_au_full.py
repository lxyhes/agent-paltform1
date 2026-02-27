#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试AU品种的完整分析流程（所有6个模块）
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
print("🧪 测试AU品种完整分析流程（所有6个模块）")
print("=" * 80)

# 导入基础架构
from src.agents.期货TradingAgents系统_基础架构 import FuturesAnalysisIntegrator

# 初始化分析集成器
integrator = FuturesAnalysisIntegrator(
    data_root_dir="mysql_mode",
    config={}
)

# 测试AU品种
commodity = "AU"
analysis_date = "2026-01-28"
selected_modules = ["inventory", "positioning", "term_structure", "technical", "basis", "news"]

print(f"\n📊 测试品种: {commodity}")
print(f"   日期: {analysis_date}")
print(f"   模块: {', '.join(selected_modules)}")

try:
    # 运行分析
    print("\n🔄 执行 collect_all_analyses...")
    analysis_state = asyncio.run(
        integrator.collect_all_analyses(commodity, analysis_date, selected_modules)
    )

    # 统计结果
    completed = 0
    failed = 0
    failed_reasons = []

    print(f"\n📋 分析状态汇总:")
    print("-" * 80)

    if analysis_state.inventory_analysis:
        status = analysis_state.inventory_analysis.status.name
        if status == "COMPLETED":
            completed += 1
            print(f"   ✅ inventory (库存分析): {status}")
        else:
            failed += 1
            print(f"   ❌ inventory (库存分析): {status}")
            failed_reasons.append(f"inventory: {analysis_state.inventory_analysis.error_message}")

    if analysis_state.positioning_analysis:
        status = analysis_state.positioning_analysis.status.name
        if status == "COMPLETED":
            completed += 1
            print(f"   ✅ positioning (持仓分析): {status}")
        else:
            failed += 1
            print(f"   ❌ positioning (持仓分析): {status}")
            failed_reasons.append(f"positioning: {analysis_state.positioning_analysis.error_message}")

    if analysis_state.term_structure_analysis:
        status = analysis_state.term_structure_analysis.status.name
        if status == "COMPLETED":
            completed += 1
            print(f"   ✅ term_structure (期限结构): {status}")
        else:
            failed += 1
            print(f"   ❌ term_structure (期限结构): {status}")
            failed_reasons.append(f"term_structure: {analysis_state.term_structure_analysis.error_message}")

    if analysis_state.technical_analysis:
        status = analysis_state.technical_analysis.status.name
        if status == "COMPLETED":
            completed += 1
            print(f"   ✅ technical (技术分析): {status}")
        else:
            failed += 1
            print(f"   ❌ technical (技术分析): {status}")
            failed_reasons.append(f"technical: {analysis_state.technical_analysis.error_message}")

    if analysis_state.basis_analysis:
        status = analysis_state.basis_analysis.status.name
        if status == "COMPLETED":
            completed += 1
            print(f"   ✅ basis (基差分析): {status}")
        else:
            failed += 1
            print(f"   ❌ basis (基差分析): {status}")
            failed_reasons.append(f"basis: {analysis_state.basis_analysis.error_message}")

    if analysis_state.news_analysis:
        status = analysis_state.news_analysis.status.name
        if status == "COMPLETED":
            completed += 1
            print(f"   ✅ news (新闻分析): {status}")
        else:
            failed += 1
            print(f"   ❌ news (新闻分析): {status}")
            failed_reasons.append(f"news: {analysis_state.news_analysis.error_message}")

    print("-" * 80)
    print(f"\n📊 统计:")
    print(f"   ✅ 成功: {completed}/6")
    print(f"   ❌ 失败: {failed}/6")

    if failed > 0:
        print(f"\n❌ 失败原因:")
        for reason in failed_reasons:
            print(f"   - {reason}")

    # 执行辩论风控决策
    if completed >= 4:
        print(f"\n🎭 执行辩论风控决策...")
        try:
            debate_result = asyncio.run(
                integrator.run_optimized_debate_risk_decision(
                    analysis_state,
                    debate_rounds=3
                )
            )
            print(f"   ✅ 辩论风控决策成功")
            print(f"   决策: {debate_result.get('decision_section', {}).get('final_decision', '未知')}")
        except Exception as e:
            print(f"   ❌ 辩论风控决策失败: {e}")

    print(f"\n{'='*80}")
    if completed >= 4:
        print(f"✅ 自测完成！大部分模块成功（{completed}/6）")
    else:
        print(f"⚠️  自测完成，但成功率较低（{completed}/6）")
    print(f"{'='*80}")

except Exception as e:
    print(f"\n❌ 分析执行失败: {e}")
    import traceback
    traceback.print_exc()

print("\n🎉 测试完成！")