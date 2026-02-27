#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试修复后的代码
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

print("🧪 开始测试修复...")
print("="*60)

# 测试1：导入基础架构
try:
    print("\n测试1: 导入期货TradingAgents系统基础架构...")
    from src.agents.期货TradingAgents系统_基础架构 import FuturesAnalysisIntegrator
    print("✅ 基础架构导入成功")
except Exception as e:
    print(f"❌ 基础架构导入失败: {e}")
    sys.exit(1)

# 测试2：导入技术分析
try:
    print("\n测试2: 导入增强版技术分析...")
    from src.agents.enhanced_professional_technical_analysis import EnhancedProfessionalTechnicalAnalysis
    print("✅ 技术分析导入成功")
    
    # 检查是否有 analyze_symbol_enhanced 方法
    if hasattr(EnhancedProfessionalTechnicalAnalysis, 'analyze_symbol_enhanced'):
        print("✅ analyze_symbol_enhanced 方法存在")
    else:
        print("❌ analyze_symbol_enhanced 方法不存在")
        sys.exit(1)
except Exception as e:
    print(f"❌ 技术分析导入失败: {e}")
    sys.exit(1)

# 测试3：导入基差分析
try:
    print("\n测试3: 导入专业AI基差分析系统...")
    from src.agents.专业AI基差分析系统_四维度框架 import ProfessionalBasisAnalysisSystem, DATA_ROOT
    print("✅ 基差分析导入成功")
    print(f"   DATA_ROOT: {DATA_ROOT}")
except Exception as e:
    print(f"❌ 基差分析导入失败: {e}")
    sys.exit(1)

# 测试4：导入持仓分析适配器
try:
    print("\n测试4: 导入持仓分析适配器...")
    from src.ui.components.streamlit_improved_positioning_adapter import StreamlitImprovedPositioningAdapter
    print("✅ 持仓分析适配器导入成功")
    
    # 检查是否有 _enhance_with_deepseek 方法
    if hasattr(StreamlitImprovedPositioningAdapter, '_enhance_with_deepseek'):
        print("✅ _enhance_with_deepseek 方法存在")
    else:
        print("❌ _enhance_with_deepseek 方法不存在")
        sys.exit(1)
except Exception as e:
    print(f"❌ 持仓分析适配器导入失败: {e}")
    sys.exit(1)

# 测试5：检查辩论风控决策方法
try:
    print("\n测试5: 检查辩论风控决策方法...")
    from src.agents.期货TradingAgents系统_基础架构 import FuturesAnalysisIntegrator
    if hasattr(FuturesAnalysisIntegrator, '_generate_debate_result'):
        print("✅ _generate_debate_result 方法存在")
    else:
        print("❌ _generate_debate_result 方法不存在")
        sys.exit(1)
except Exception as e:
    print(f"❌ 辩论风控决策检查失败: {e}")
    sys.exit(1)

print("\n" + "="*60)
print("✅ 所有测试通过！修复成功！")
print("="*60)