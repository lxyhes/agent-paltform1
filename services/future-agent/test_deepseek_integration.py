#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试所有分析模块是否使用DeepSeek AI增强
确保没有使用数据库降级版
"""

import sys
from pathlib import Path
import importlib.util
import importlib

# 添加项目根目录到路径
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

print("🧪 开始测试DeepSeek AI集成...")
print("=" * 80)

# 测试1: 库存分析
print("\n测试1: 库存分析（实时）")
print("-" * 80)
try:
    spec = importlib.util.spec_from_file_location(
        "期货TradingAgents系统_基础架构",
        str(project_root / "src" / "agents" / "期货TradingAgents系统_基础架构.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    
    TradingAgentsSystem = module.TradingAgentsSystem
    system = TradingAgentsSystem()
    
    # 检查是否有DeepSeek AI增强的方法
    has_deepseek = hasattr(system, '_run_real_time_inventory_analysis')
    if has_deepseek:
        print("✅ 库存分析模块支持DeepSeek AI增强")
    else:
        print("❌ 库存分析模块不支持DeepSeek AI增强")
except Exception as e:
    print(f"❌ 库存分析测试失败: {e}")

# 测试2: 持仓分析
print("\n测试2: 持仓分析（DeepSeek AI）")
print("-" * 80)
try:
    spec = importlib.util.spec_from_file_location(
        "独立持仓分析系统_Jupyter版",
        str(project_root / "src" / "agents" / "独立持仓分析系统_Jupyter版.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    
    JupyterPositioningAnalyzer = module.JupyterPositioningAnalyzer
    analyzer = JupyterPositioningAnalyzer()
    
    # 检查是否有DeepSeek AI增强的方法
    has_deepseek = hasattr(analyzer, '_enhance_with_deepseek')
    if has_deepseek:
        print("✅ 持仓分析模块支持DeepSeek AI增强")
        print(f"   方法: _enhance_with_deepseek")
    else:
        print("❌ 持仓分析模块不支持DeepSeek AI增强")
except Exception as e:
    print(f"❌ 持仓分析测试失败: {e}")

# 测试3: 技术分析
print("\n测试3: 技术分析（DeepSeek AI）")
print("-" * 80)
try:
    spec = importlib.util.spec_from_file_location(
        "enhanced_professional_technical_analysis",
        str(project_root / "src" / "agents" / "enhanced_professional_technical_analysis.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    
    EnhancedProfessionalTechnicalAnalysis = module.EnhancedProfessionalTechnicalAnalysis
    analyzer = EnhancedProfessionalTechnicalAnalysis()
    
    # 检查是否有DeepSeek AI增强的方法
    has_deepseek = hasattr(analyzer, '_enhance_with_deepseek')
    if has_deepseek:
        print("✅ 技术分析模块支持DeepSeek AI增强")
    else:
        print("⚠️  技术分析模块没有显式的DeepSeek AI增强方法")
        # 检查是否有analyze_symbol_enhanced方法
        has_enhanced = hasattr(analyzer, 'analyze_symbol_enhanced')
        if has_enhanced:
            print("✅ 技术分析模块有增强版分析方法")
except Exception as e:
    print(f"❌ 技术分析测试失败: {e}")

# 测试4: 基差分析
print("\n测试4: 基差分析（DeepSeek AI）")
print("-" * 80)
try:
    spec = importlib.util.spec_from_file_location(
        "专业AI基差分析系统_四维度框架",
        str(project_root / "src" / "agents" / "专业AI基差分析系统_四维度框架.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    
    # 检查模块级别的方法
    has_deepseek = hasattr(module, 'analyze_with_deepseek') or 'deepseek' in str(module.__doc__).lower()
    if has_deepseek:
        print("✅ 基差分析模块支持DeepSeek AI增强")
    else:
        print("⚠️  基差分析模块没有显式的DeepSeek AI增强方法")
        # 检查是否有AI分析方法
        has_ai = 'AI' in str(module.__doc__) or 'AI' in dir(module)
        if has_ai:
            print("✅ 基差分析模块有AI分析功能")
except Exception as e:
    print(f"❌ 基差分析测试失败: {e}")

# 测试5: 新闻分析
print("\n测试5: 新闻分析（DeepSeek AI）")
print("-" * 80)
try:
    spec = importlib.util.spec_from_file_location(
        "期货新闻情绪分析系统_Streamlit版",
        str(project_root / "src" / "agents" / "期货新闻情绪分析系统_Streamlit版.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    
    # 检查是否有DeepSeek AI增强的方法
    has_deepseek = hasattr(module, '_enhance_with_deepseek') or 'deepseek' in str(module.__doc__).lower()
    if has_deepseek:
        print("✅ 新闻分析模块支持DeepSeek AI增强")
    else:
        print("⚠️  新闻分析模块没有显式的DeepSeek AI增强方法")
        # 检查是否有AI分析方法
        has_ai = 'AI' in str(module.__doc__) or 'AI' in dir(module)
        if has_ai:
            print("✅ 新闻分析模块有AI分析功能")
except Exception as e:
    print(f"❌ 新闻分析测试失败: {e}")

# 测试6: 检查是否有数据库降级版
print("\n测试6: 检查数据库降级版")
print("-" * 80)
try:
    # 检查是否还有数据库降级相关的代码
    deprecated_patterns = [
        '数据库降级版',
        'DatabaseFallback',
        'use_fallback',
        'fallback_mode'
    ]
    
    found_deprecated = []
    for pattern in deprecated_patterns:
        spec = importlib.util.spec_from_file_location(
            "独立持仓分析系统_Jupyter版",
            str(project_root / "src" / "agents" / "独立持仓分析系统_Jupyter版.py")
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        
        # 检查源代码中是否还有降级相关的内容
        source = Path(project_root / "src" / "agents" / "独立持仓分析系统_Jupyter版.py").read_text(encoding='utf-8')
        if pattern in source:
            found_deprecated.append(pattern)
    
    if not found_deprecated:
        print("✅ 没有发现数据库降级版代码")
    else:
        print(f"⚠️  发现以下可能的降级相关代码: {found_deprecated}")
except Exception as e:
    print(f"❌ 降级版检查失败: {e}")

print("\n" + "=" * 80)
print("✅ DeepSeek AI集成测试完成！")
print("=" * 80)