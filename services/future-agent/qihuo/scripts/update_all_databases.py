#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量更新所有期货数据数据库脚本
依次执行各个数据模块的更新
"""

import subprocess
import sys
import os
from pathlib import Path
from datetime import datetime

# 修复Windows控制台编码问题
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 获取项目根目录
current_script_path = Path(__file__).resolve()
project_root = current_script_path.parent.parent.parent

# 定义要执行的脚本列表(按顺序执行)
SCRIPTS = [
    ("库存数据", "qihuo/scripts/build_inventory_database.py"),
    ("仓单数据", "qihuo/scripts/build_receipt_database.py"),
    ("持仓席位", "qihuo/scripts/build_positioning_from_ak.py"),
    ("期限结构", "qihuo/scripts/build_term_structure_database.py"),
    ("基差分析", "qihuo/scripts/build_basis_missing.py"),
    ("技术分析", "qihuo/scripts/build_technical_database.py"),
]

def run_script(script_name: str, module_name: str) -> dict:
    """执行单个脚本"""
    script_path = project_root / script_name
    if not script_path.exists():
        return {
            "success": False,
            "module": module_name,
            "error": f"脚本不存在: {script_name}",
            "start_time": datetime.now().isoformat(),
            "end_time": datetime.now().isoformat()
        }

    start_time = datetime.now()
    print(f"\n{'='*60}")
    print(f"🚀 开始执行: {module_name}")
    print(f"脚本路径: {script_name}")
    print(f"开始时间: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")

    try:
        # Windows下可能遇到GBK编码的输出，使用bytes读取再解码
        result = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=str(project_root),
            capture_output=True
        )

        # 手动解码输出，处理编码错误
        def decode_output(data):
            try:
                return data.decode('utf-8')
            except UnicodeDecodeError:
                try:
                    return data.decode('gbk')
                except UnicodeDecodeError:
                    # 如果都失败，使用replace策略
                    return data.decode('utf-8', errors='replace')

        stdout_text = decode_output(result.stdout)
        stderr_text = decode_output(result.stderr)

        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        if result.returncode == 0:
            print(f"✅ {module_name} 执行成功")
            print(f"耗时: {duration:.2f}秒")
            return {
                "success": True,
                "module": module_name,
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "duration": duration,
                "stdout": stdout_text[-500:] if len(stdout_text) > 500 else stdout_text
            }
        else:
            print(f"❌ {module_name} 执行失败")
            print(f"错误输出:\n{stderr_text}")
            return {
                "success": False,
                "module": module_name,
                "error": stderr_text,
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "duration": duration
            }
    except Exception as e:
        end_time = datetime.now()
        print(f"❌ 执行异常: {e}")
        return {
            "success": False,
            "module": module_name,
            "error": str(e),
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat()
        }

def main():
    print("\n" + "="*60)
    print("🔄 批量更新所有期货数据数据库")
    print("="*60)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"项目根目录: {project_root}")
    print(f"待更新模块数量: {len(SCRIPTS)}")

    results = []
    total_start = datetime.now()

    for module_name, script_name in SCRIPTS:
        result = run_script(script_name, module_name)
        results.append(result)

    total_end = datetime.now()
    total_duration = (total_end - total_start).total_seconds()

    print("\n" + "="*60)
    print("📊 执行结果汇总")
    print("="*60)
    print(f"总耗时: {total_duration:.2f}秒 ({total_duration/60:.2f}分钟)")
    print(f"完成时间: {total_end.strftime('%Y-%m-%d %H:%M:%S')}")

    success_count = 0
    fail_count = 0

    for result in results:
        status = "✅ 成功" if result["success"] else "❌ 失败"
        module = result["module"]
        duration = result.get("duration", 0)
        print(f"{status} - {module:12s} ({duration:6.2f}秒)")

        if result["success"]:
            success_count += 1
        else:
            fail_count += 1
            if "error" in result:
                print(f"         错误: {result['error']}")

    print("\n" + "="*60)
    print(f"统计: 成功 {success_count}/{len(SCRIPTS)}, 失败 {fail_count}/{len(SCRIPTS)}")
    print("="*60)

    if fail_count == 0:
        print("\n🎉 所有脚本执行成功！")
        return 0
    else:
        print("\n⚠️ 部分脚本执行失败，请检查日志")
        return 1

if __name__ == "__main__":
    sys.exit(main())
