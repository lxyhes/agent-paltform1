#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试独立持仓分析系统导入
"""

import sys
from pathlib import Path
import importlib.util

# 添加项目根目录到路径
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

print("测试1: 动态导入独立持仓分析系统...")
try:
    import importlib
    spec = importlib.util.spec_from_file_location(
        "独立持仓分析系统_Jupyter版",
        str(Path(__file__).parent / "src" / "agents" / "独立持仓分析系统_Jupyter版.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    JupyterPositioningAnalyzer = module.JupyterPositioningAnalyzer
    print(f"✅ 导入成功！")
    print(f"   类: {JupyterPositioningAnalyzer}")
    print(f"   方法: {[m for m in dir(JupyterPositioningAnalyzer) if not m.startswith('_')]}")
except Exception as e:
    print(f"❌ 导入失败: {e}")

print("\n测试2: 测试 _enhance_with_deepseek 方法...")
try:
    import importlib
    spec = importlib.util.spec_from_file_location(
        "独立持仓分析系统_Jupyter版",
        str(Path(__file__).parent / "src" / "agents" / "独立持仓分析系统_Jupyter版.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    JupyterPositioningAnalyzer = module.JupyterPositioningAnalyzer
    analyzer = JupyterPositioningAnalyzer()

    if hasattr(analyzer, '_enhance_with_deepseek'):
        print("✅ _enhance_with_deepseek 方法存在")
    else:
        print("❌ _enhance_with_deepseek 方法不存在")
except Exception as e:
    print(f"❌ 测试失败: {e}")
