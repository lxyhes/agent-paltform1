#!/usr/bin/env python3
"""
内存诊断工具
检查 Python 进程的内存使用情况
"""

import psutil
import sys

def get_python_processes():
    """获取所有 Python 进程"""
    python_processes = []
    for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'memory_info']):
        try:
            if 'python' in proc.info['name'].lower():
                python_processes.append({
                    'pid': proc.info['pid'],
                    'name': proc.info['name'],
                    'cmdline': ' '.join(proc.info['cmdline']) if proc.info['cmdline'] else '',
                    'memory_mb': proc.info['memory_info'].rss / 1024 / 1024,
                })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return python_processes

def get_system_memory():
    """获取系统内存信息"""
    mem = psutil.virtual_memory()
    return {
        'total_gb': mem.total / 1024 / 1024 / 1024,
        'available_gb': mem.available / 1024 / 1024 / 1024,
        'percent_used': mem.percent,
    }

def main():
    print("=" * 80)
    print("Python 内存诊断工具")
    print("=" * 80)
    
    # 系统内存
    sys_mem = get_system_memory()
    print(f"\n系统内存:")
    print(f"  总计: {sys_mem['total_gb']:.2f} GB")
    print(f"  可用: {sys_mem['available_gb']:.2f} GB")
    print(f"  使用率: {sys_mem['percent_used']}%")
    
    # Python 进程
    python_procs = get_python_processes()
    print(f"\nPython 进程 ({len(python_procs)} 个):")
    print("-" * 80)
    
    total_python_mem = 0
    for proc in sorted(python_procs, key=lambda x: x['memory_mb'], reverse=True):
        print(f"\nPID: {proc['pid']}")
        print(f"  内存: {proc['memory_mb']:.2f} MB")
        print(f"  命令: {proc['cmdline'][:100]}...")
        total_python_mem += proc['memory_mb']
    
    print("-" * 80)
    print(f"\nPython 进程总内存: {total_python_mem:.2f} MB ({total_python_mem/1024:.2f} GB)")
    
    # 建议
    print("\n" + "=" * 80)
    print("建议:")
    if sys_mem['percent_used'] > 90:
        print("  ⚠️  系统内存使用率过高，建议关闭一些程序")
    if total_python_mem > 1024:
        print("  ⚠️  Python 进程占用内存超过 1GB，建议优化")
    if len(python_procs) > 5:
        print(f"  ⚠️  运行了 {len(python_procs)} 个 Python 进程，建议减少并发")
    print("=" * 80)

if __name__ == "__main__":
    try:
        import psutil
    except ImportError:
        print("正在安装 psutil...")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "psutil"])
        import psutil
    
    main()
