#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查数据库中有哪些品种的技术数据
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from qihuo.data_providers.unified_futures_provider import UnifiedFuturesProvider

provider = UnifiedFuturesProvider()

# 查询数据库中有哪些品种
sql = "SELECT DISTINCT symbol FROM futures_technical ORDER BY symbol LIMIT 50"
symbols_df = provider._query_df(sql)

print("数据库中的品种:")
print(symbols_df)
print(f"\n总共 {len(symbols_df)} 个品种")