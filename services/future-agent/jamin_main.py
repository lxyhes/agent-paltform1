#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
期货分析系统启动脚本
"""

import subprocess
import os
import sys

# 1. 强制设置项目根目录 (最优先执行)
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 2. 预定义 init_db 为空函数 (防止 NameError)
def init_db_dummy():
    print("⚠️ [启动器] 数据库模块未加载，跳过初始化")

init_db = init_db_dummy

# 3. 强力清理旧环境变量
keys_to_clear = ["DEEPSEEK_API_KEY", "DEEPSEEK_BASE_URL"]
for key in keys_to_clear:
    if key in os.environ:
        del os.environ[key]

# 4. 尝试加载配置并注入环境
try:
    # 强制重新加载 secrets
    import importlib
    import config.secrets

    importlib.reload(config.secrets)

    from config.secrets import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

    # 注入到当前进程环境变量
    os.environ["DEEPSEEK_API_KEY"] = DEEPSEEK_API_KEY.strip()
    os.environ["DEEPSEEK_BASE_URL"] = DEEPSEEK_BASE_URL.strip()

    print(f"✅ 配置加载成功! Key前缀: {DEEPSEEK_API_KEY[:8]}...")
except ImportError as e:
    print(f"❌ 配置加载失败: {e}")
except Exception as e:
    print(f"❌ 配置错误: {e}")

# 5. 尝试导入真实的 init_db
try:
    from qihuo.database.manager import init_db

    print("✅ 成功导入数据库管理模块")
except ImportError as e:
    print(f"⚠️ 无法导入数据库模块: {e} (将使用虚拟初始化)")

def check_dependencies():
    """检查依赖库"""
    try:
        import streamlit
        import pandas
        import plotly
        import sqlalchemy
        import pymysql
        print("✅ 依赖库检查通过")
        return True
    except ImportError as e:
        print(f"❌ 缺少依赖库: {e}")
        print("正在安装依赖库...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
            return True
        except Exception as install_err:
            print(f"❌ 自动安装失败: {install_err}")
            return False

def initialize_system():
    """系统初始化"""
    print("🔄 正在初始化系统数据库连接...")
    try:
        # 这里会读取 config/core.yaml 中的配置
        init_db()
        print("✅ 数据库连接已就绪")
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
        # 不阻断启动，因为 Streamlit 子进程会再次尝试连接

def main():
    """主函数"""
    print("🚀 期货分析Streamlit系统启动器")
    print("=" * 50)

    # 检查依赖
    if not check_dependencies():
        return

    # 2. 初始化数据库 (可选，主要是为了测试连接，实际 Streamlit 进程会独立运行)
    initialize_system()

    # 启动系统
    print("🎯 启动系统...")
    target_file = os.path.join("src", "agents", "期货TradingAgents系统_专业完整版界面.py")
    if not os.path.exists(target_file):
        print(f"❌ 找不到目标文件: {target_file}")
        return

    try:
        # 使用 subprocess 启动 Streamlit
        # 注意: 这里的 sys.executable 确保使用当前虚拟环境的 python
        env = os.environ.copy()
        cmd = [sys.executable, "-m", "streamlit", "run", target_file]
        print(f"执行命令: {' '.join(cmd)}")
        subprocess.run(cmd, env=env)
    except KeyboardInterrupt:
        print("\n👋 系统已停止")
    except Exception as e:
        print(f"❌ 启动失败: {e}")

if __name__ == "__main__":
    main()
