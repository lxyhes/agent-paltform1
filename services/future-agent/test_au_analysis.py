#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试AU品种的完整分析流程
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
print("🧪 测试AU品种完整分析流程")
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
selected_modules = ["technical"]

print(f"\n📊 测试品种: {commodity}")
print(f"   日期: {analysis_date}")
print(f"   模块: {', '.join(selected_modules)}")

try:
    # 运行分析
    print("\n🔄 执行 collect_all_analyses...")
    analysis_state = asyncio.run(
        integrator.collect_all_analyses(commodity, analysis_date, selected_modules)
    )

    # 检查技术分析结果
    if analysis_state.technical_analysis:
        result = analysis_state.technical_analysis
        status = result.status.name
        print(f"\n📊 技术分析状态: {status}")

        if status == "FAILED":
            print(f"   ❌ 失败原因: {result.error_message}")
        elif status == "COMPLETED":
            print(f"   ✅ 成功")
            if hasattr(result, 'result_data') and result.result_data:
                print(f"   📊 结果包含: {list(result.result_data.keys())}")
    else:
        print("\n⚠️ 技术分析未执行")

except Exception as e:
    print(f"\n❌ 分析执行失败: {e}")
    import traceback
    traceback.print_exc()

print("\n🎉 测试完成！")