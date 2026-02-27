#!/usr/bin/env python3
"""
QuantPlatform 统一启动器
同时启动 FinceptTerminal + FactorHub + FutureAgent
"""

import subprocess
import sys
import time
import signal
import os
import socket
from pathlib import Path

# 项目路径
ROOT = Path(__file__).parent.parent
FINCEPT = ROOT / "fincept-terminal-desktop"
FACTORHUB = ROOT / "services" / "factorhub"
FUTURE_AGENT = ROOT / "services" / "future-agent"

# 全局进程列表
processes = []

def check_port(port):
    """检查端口是否被占用"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            result = s.connect_ex(('localhost', port))
            return result == 0
    except:
        return False

def kill_port_process(port):
    """杀死占用指定端口的进程"""
    if sys.platform == "win32":
        try:
            # Windows: 使用 netstat 和 taskkill
            result = subprocess.run(
                ['netstat', '-ano'],
                capture_output=True,
                text=True
            )
            for line in result.stdout.split('\n'):
                if f':{port}' in line and 'LISTENING' in line:
                    parts = line.split()
                    if len(parts) >= 5:
                        pid = int(parts[-1])
                        try:
                            subprocess.run(['taskkill', '/F', '/PID', str(pid)], 
                                         capture_output=True)
                            print(f"  已停止占用端口 {port} 的进程 (PID: {pid})")
                            time.sleep(1)
                        except:
                            pass
        except:
            pass

def signal_handler(sig, frame):
    """处理 Ctrl+C 信号"""
    print("\n\nStopping all services...")
    for name, p in processes:
        print(f"  Stopping {name}...")
        try:
            p.terminate()
            p.wait(timeout=5)
        except:
            p.kill()
    print("All services stopped")
    sys.exit(0)

# 注册信号处理
signal.signal(signal.SIGINT, signal_handler)

def start_factorhub():
    """启动 FactorHub Streamlit 服务 (端口 8501)"""
    port = 8501
    
    # 检查端口是否被占用
    if check_port(port):
        print(f"  Port {port} is in use, killing existing process...")
        kill_port_process(port)
        time.sleep(2)
    
    print(f"Starting FactorHub service (port {port})...")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(FACTORHUB)
    # 直接运行 ui/app.py，避免 main.py 中的重复启动问题
    return subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "ui/app.py",
         "--server.port", str(port),
         "--server.headless", "true",
         "--server.enableCORS", "false"],
        cwd=FACTORHUB,
        env=env,
        creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0
    )

def start_future_agent():
    """启动 FutureAgent Streamlit 服务 (端口 8502)"""
    port = 8502
    
    # 检查端口是否被占用
    if check_port(port):
        print(f"  Port {port} is in use, killing existing process...")
        kill_port_process(port)
        time.sleep(2)
    
    print(f"Starting FutureAgent service (port {port})...")
    
    # 找到主界面文件
    ui_file = FUTURE_AGENT / "src" / "agents" / "期货TradingAgents系统_专业完整版界面.py"
    if not ui_file.exists():
        # 尝试查找其他界面文件
        agents_dir = FUTURE_AGENT / "src" / "agents"
        for f in agents_dir.glob("*.py"):
            if "界面" in f.name or "完整版" in f.name:
                ui_file = f
                break
    
    if not ui_file.exists():
        print(f"  Warning: FutureAgent UI file not found, skipping")
        return None
    
    env = os.environ.copy()
    env["PYTHONPATH"] = str(FUTURE_AGENT)
    return subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", str(ui_file),
         "--server.port", str(port),
         "--server.headless", "true",
         "--server.enableCORS", "false"],
        cwd=FUTURE_AGENT,
        env=env,
        creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0
    )

def start_fincept_terminal():
    """启动 FinceptTerminal (Tauri桌面应用)"""
    print("Starting FinceptTerminal...")
    
    # 检查是否有 bun
    try:
        subprocess.run(["bun", "--version"], capture_output=True, check=True)
        cmd = ["bun", "run", "tauri", "dev"]
    except:
        # 尝试使用 npm
        try:
            subprocess.run(["npm", "--version"], capture_output=True, check=True)
            cmd = ["npm", "run", "tauri", "dev"]
        except:
            print("  Warning: bun or npm not found")
            print(f"  Please manually start FinceptTerminal:")
            print(f"    cd {FINCEPT}")
            print("    bun run tauri dev  or  npm run tauri dev")
            return None
    
    return subprocess.Popen(
        cmd,
        cwd=FINCEPT,
        creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0
    )

def main():
    print("=" * 60)
    print("QuantPlatform Unified Launcher")
    print("=" * 60)
    print()
    
    # 1. 启动 FactorHub (8501)
    p = start_factorhub()
    if p:
        processes.append(("FactorHub", p))
        time.sleep(3)
    
    # 2. 启动 FutureAgent (8502)
    p = start_future_agent()
    if p:
        processes.append(("FutureAgent", p))
        time.sleep(3)
    
    # 3. 启动 FinceptTerminal
    p = start_fincept_terminal()
    if p:
        processes.append(("FinceptTerminal", p))
    
    print()
    print("=" * 60)
    print("All services started!")
    print("=" * 60)
    print("FactorHub:     http://localhost:8501")
    print("FutureAgent:   http://localhost:8502")
    print("FinceptTerminal: Desktop window")
    print("=" * 60)
    print("Press Ctrl+C to stop all services")
    print()
    
    # 等待所有进程
    try:
        for name, p in processes:
            p.wait()
    except KeyboardInterrupt:
        signal_handler(None, None)

if __name__ == "__main__":
    main()