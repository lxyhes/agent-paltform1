#!/usr/bin/env python3
"""
验证翻译文件
"""

import json
import os

locales_dir = 'public/locales/zh'
files = os.listdir(locales_dir)
json_files = [f for f in files if f.endswith('.json')]

print('翻译文件统计:')
print('=' * 50)
for f in sorted(json_files):
    try:
        with open(os.path.join(locales_dir, f), 'r', encoding='utf-8') as file:
            data = json.load(file)
            # 计算键的数量
            def count_keys(obj, prefix=''):
                count = 0
                if isinstance(obj, dict):
                    for key, value in obj.items():
                        count += 1
                        if isinstance(value, dict):
                            count += count_keys(value, prefix + key + '.')
                return count
            
            key_count = count_keys(data)
            print(f'✓ {f:30s} - {key_count} 个键')
    except Exception as e:
        print(f'✗ {f:30s} - 错误: {e}')

print('=' * 50)
print(f'总计: {len(json_files)} 个翻译文件')
