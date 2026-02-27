#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查数据库中的期限结构数据
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from qihuo.database.manager import init_db, get_session

print("🔍 检查数据库中的期限结构数据")
print("=" * 80)

# 初始化数据库
try:
    init_db()
    print("✅ 数据库初始化成功")
except Exception as e:
    print(f"❌ 数据库初始化失败: {e}")
    sys.exit(1)

session = get_session()
if session is None:
    print("❌ 无法获取数据库会话")
    sys.exit(1)

try:
    from sqlalchemy import text
    
    # 查询futures_term_structure表中有哪些品种
    query = text("""
    SELECT DISTINCT symbol, COUNT(*) as count, MIN(date) as min_date, MAX(date) as max_date
    FROM futures_term_structure
    GROUP BY symbol
    ORDER BY symbol
    """)
    
    result = session.execute(query)
    rows = result.fetchall()
    
    print(f"\n数据库中的期限结构数据:")
    if rows:
        print(f"  {'品种':<10} {'记录数':<10} {'最早日期':<15} {'最新日期':<15}")
        print("  " + "-" * 60)
        for row in rows:
            symbol = row[0]
            count = row[1]
            min_date = str(row[2])
            max_date = str(row[3])
            print(f"  {symbol:<10} {count:<10} {min_date:<15} {max_date:<15}")
    else:
        print("  ❌ 数据库中没有期限结构数据")
    
    # 特别检查AU品种的数据
    query_au = text("""
    SELECT symbol, date, contract, close
    FROM futures_term_structure
    WHERE symbol = 'AU'
    ORDER BY date DESC, contract ASC
    LIMIT 10
    """)
    
    result_au = session.execute(query_au)
    rows_au = result_au.fetchall()
    
    print(f"\nAU品种的最近数据（前10条）:")
    if rows_au:
        print(f"  {'日期':<12} {'日期类型':<15} {'合约':<10} {'收盘价':<15}")
        print("  " + "-" * 60)
        for row in rows_au:
            symbol = row[0]
            date_val = row[1]
            date_type = type(date_val).__name__
            contract = str(row[2])
            close = float(row[3])
            print(f"  {str(date_val):<12} {date_type:<15} {contract:<10} {close:<15.2f}")
            
        # 测试查询2026-01-28
        print(f"\n测试查询2026-01-28:")
        query_test = text("""
        SELECT COUNT(*) as count
        FROM futures_term_structure
        WHERE symbol = 'AU' AND date = '2026-01-28'
        """)
        result_test = session.execute(query_test)
        count = result_test.fetchone()
        print(f"  AU品种2026-01-28的记录数: {count[0]}")
        
        # 测试查询2026-01-27
        print(f"\n测试查询2026-01-27:")
        query_test2 = text("""
        SELECT COUNT(*) as count
        FROM futures_term_structure
        WHERE symbol = 'AU' AND date = '2026-01-27'
        """)
        result_test2 = session.execute(query_test2)
        count2 = result_test2.fetchone()
        print(f"  AU品种2026-01-27的记录数: {count2[0]}")
    else:
        print("  ❌ AU品种没有数据")
    
    # 查询所有表的列表
    query_tables = text("SHOW TABLES")
    
    result_tables = session.execute(query_tables)
    tables = result_tables.fetchall()
    
    print(f"\n数据库中的所有表:")
    for table in tables:
        table_name = table[0]
        print(f"  - {table_name}")

except Exception as e:
    print(f"❌ 查询失败: {e}")
finally:
    session.remove()

print("\n🎉 检查完成！")