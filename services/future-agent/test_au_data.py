#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试AU品种的数据获取
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from qihuo.data_providers.unified_futures_provider import UnifiedFuturesProvider
from datetime import datetime, timedelta

provider = UnifiedFuturesProvider()
end_date = datetime.now()
start_date = end_date - timedelta(days=120)

data = provider.get_ohlcv('AU', start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))

print(f'数据类型: {type(data)}')
print(f'数据为空: {data.empty}')
if not data.empty:
    print(f'数据形状: {data.shape}')
    print(f'列名: {list(data.columns)}')
    print(f'列的数据类型:')
    for col in data.columns:
        print(f'  {col}: {data[col].dtype}')
    print(f'\n前3行:\n{data.head(3)}')