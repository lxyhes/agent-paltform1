#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
直接测试技术分析模块
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import pandas as pd
import logging

logging.basicConfig(level=logging.INFO)

print("🧪 直接测试技术分析模块")
print("=" * 80)

# 导入
from src.agents.enhanced_professional_technical_analysis import EnhancedProfessionalTechnicalAnalysis
from qihuo.data_providers.unified_futures_provider import UnifiedFuturesProvider
from datetime import datetime, timedelta

# 获取数据
provider = UnifiedFuturesProvider()
end_date = datetime.now()
start_date = end_date - timedelta(days=120)
price_data = provider.get_ohlcv('AU', start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))

print(f"\n1. 原始数据:")
print(f"   类型: {type(price_data)}")
print(f"   形状: {price_data.shape}")
print(f"   为空: {price_data.empty}")
print(f"   列名: {list(price_data.columns)}")

# 转换列名
column_mapping = {
    '时间': 'date',
    '开盘': 'open',
    '最高': 'high',
    '最低': 'low',
    '收盘': 'close',
    '成交量': 'volume',
    '持仓量': 'open_interest'
}
price_data = price_data.rename(columns=column_mapping)

print(f"\n2. 转换后数据:")
print(f"   列名: {list(price_data.columns)}")
print(f"   收盘价类型: {type(price_data['close'])}")
print(f"   收盘价形状: {price_data['close'].shape}")

# 创建分析器
analyzer = EnhancedProfessionalTechnicalAnalysis()

# 测试 _calculate_indicators
print(f"\n3. 测试 _calculate_indicators...")
try:
    indicators = analyzer._calculate_indicators(price_data)
    print(f"   ✅ 成功")
    print(f"   指标: {list(indicators.keys())}")
except Exception as e:
    print(f"   ❌ 失败: {e}")
    import traceback
    traceback.print_exc()

# 测试 analyze_symbol_enhanced
print(f"\n4. 测试 analyze_symbol_enhanced...")
try:
    result = analyzer.analyze_symbol_enhanced('AU')
    print(f"   ✅ 成功")
    print(f"   Success: {result.get('success')}")
    if result.get('success'):
        print(f"   结果包含: {list(result.keys())}")
    else:
        print(f"   错误: {result.get('error')}")
except Exception as e:
    print(f"   ❌ 失败: {e}")
    import traceback
    traceback.print_exc()

print("\n🎉 测试完成！")