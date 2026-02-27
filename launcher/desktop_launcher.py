#!/usr/bin/env python3
"""
QuantPlatform 桌面启动器
同时启动所有服务并提供统一 Web 界面
"""

import subprocess
import sys
import time
import signal
import os
import threading
from pathlib import Path
from flask import Flask, render_template_string, jsonify
import webbrowser

# 项目路径
ROOT = Path(__file__).parent.parent
FACTORHUB = ROOT / "services" / "factorhub"
FUTURE_AGENT = ROOT / "services" / "future-agent"

# Flask 应用
app = Flask(__name__)

# 全局进程列表
processes = []

class ServiceManager:
    def __init__(self):
        self.services = {
            'factorhub': {
                'name': 'A股因子分析 (FactorHub)',
                'port': 8501,
                'url': 'http://localhost:8501',
                'status': 'stopped',
                'process': None,
                'color': '#FF8800'
            },
            'future-agent': {
                'name': '期货AI交易 (FutureAgent)',
                'port': 8502,
                'url': 'http://localhost:8502',
                'status': 'stopped',
                'process': None,
                'color': '#00D66F'
            }
        }
    
    def start_service(self, service_id):
        """启动单个服务"""
        service = self.services[service_id]
        if service['status'] == 'running':
            return True
        
        try:
            if service_id == 'factorhub':
                env = os.environ.copy()
                env["PYTHONPATH"] = str(FACTORHUB)
                process = subprocess.Popen(
                    [sys.executable, "-m", "streamlit", "run", "main.py",
                     "--server.port", "8501",
                     "--server.headless", "true",
                     "--server.enableCORS", "false"],
                    cwd=FACTORHUB,
                    env=env,
                    creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0
                )
            elif service_id == 'future-agent':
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
                    print(f"⚠️  未找到 FutureAgent 界面文件，跳过启动")
                    return False
                
                env = os.environ.copy()
                env["PYTHONPATH"] = str(FUTURE_AGENT)
                process = subprocess.Popen(
                    [sys.executable, "-m", "streamlit", "run", str(ui_file),
                     "--server.port", "8502",
                     "--server.headless", "true",
                     "--server.enableCORS", "false"],
                    cwd=FUTURE_AGENT,
                    env=env,
                    creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0
                )
            
            service['process'] = process
            service['status'] = 'running'
            processes.append((service['name'], process))
            return True
            
        except Exception as e:
            print(f"❌ 启动 {service['name']} 失败: {e}")
            service['status'] = 'error'
            return False
    
    def stop_service(self, service_id):
        """停止单个服务"""
        service = self.services[service_id]
        if service['process']:
            try:
                service['process'].terminate()
                service['process'].wait(timeout=5)
            except:
                service['process'].kill()
            service['process'] = None
        service['status'] = 'stopped'
    
    def get_status(self):
        """获取所有服务状态"""
        return {
            service_id: {
                'name': service['name'],
                'status': service['status'],
                'url': service['url'],
                'port': service['port'],
                'color': service['color']
            }
            for service_id, service in self.services.items()
        }

service_manager = ServiceManager()

@app.route('/')
def index():
    """主页面"""
    return render_template_string(INDEX_HTML)

@app.route('/api/status')
def status():
    """获取服务状态"""
    return jsonify(service_manager.get_status())

@app.route('/api/start/<service_id>')
def start_service(service_id):
    """启动服务"""
    if service_id in service_manager.services:
        success = service_manager.start_service(service_id)
        return jsonify({'success': success, 'status': service_manager.get_status()})
    return jsonify({'success': False, 'error': 'Unknown service'})

@app.route('/api/stop/<service_id>')
def stop_service(service_id):
    """停止服务"""
    if service_id in service_manager.services:
        service_manager.stop_service(service_id)
        return jsonify({'success': True, 'status': service_manager.get_status()})
    return jsonify({'success': False, 'error': 'Unknown service'})

# HTML 模板
INDEX_HTML = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>QuantPlatform - 量化金融综合平台</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
            background: #000;
            color: #fff;
            overflow: hidden;
        }
        
        .header {
            background: #1a1a1a;
            padding: 20px;
            border-bottom: 1px solid #333;
            text-align: center;
        }
        
        .header h1 {
            color: #ff8800;
            font-size: 24px;
            margin-bottom: 8px;
        }
        
        .header p {
            color: #888;
            font-size: 14px;
        }
        
        .container {
            display: flex;
            height: calc(100vh - 120px);
        }
        
        .sidebar {
            width: 300px;
            background: #0f0f0f;
            border-right: 1px solid #333;
            padding: 20px;
            overflow-y: auto;
        }
        
        .main-content {
            flex: 1;
            position: relative;
        }
        
        .service-card {
            background: #1a1a1a;
            border: 1px solid #333;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 16px;
            transition: all 0.3s ease;
        }
        
        .service-card:hover {
            border-color: #555;
            transform: translateY(-2px);
        }
        
        .service-header {
            display: flex;
            align-items: center;
            margin-bottom: 12px;
        }
        
        .service-icon {
            width: 40px;
            height: 40px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin-right: 12px;
            font-size: 20px;
        }
        
        .service-info h3 {
            font-size: 16px;
            margin-bottom: 4px;
        }
        
        .service-info p {
            font-size: 12px;
            color: #888;
            line-height: 1.4;
        }
        
        .service-status {
            display: flex;
            align-items: center;
            margin: 12px 0;
            font-size: 12px;
        }
        
        .status-indicator {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            margin-right: 8px;
        }
        
        .status-running { background: #00d66f; }
        .status-stopped { background: #ff3b3b; }
        .status-error { background: #ff8800; }
        
        .service-actions {
            display: flex;
            gap: 8px;
        }
        
        .btn {
            padding: 8px 16px;
            border: none;
            border-radius: 4px;
            font-size: 12px;
            cursor: pointer;
            transition: all 0.2s ease;
            font-family: inherit;
        }
        
        .btn-primary {
            background: #00e5ff;
            color: #000;
        }
        
        .btn-primary:hover {
            background: #00c4d9;
        }
        
        .btn-secondary {
            background: #333;
            color: #fff;
        }
        
        .btn-secondary:hover {
            background: #444;
        }
        
        .btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        
        .iframe-container {
            width: 100%;
            height: 100%;
            position: relative;
        }
        
        .iframe-container iframe {
            width: 100%;
            height: 100%;
            border: none;
            background: #000;
        }
        
        .loading {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            text-align: center;
            color: #888;
        }
        
        .spinner {
            width: 40px;
            height: 40px;
            border: 3px solid #333;
            border-top: 3px solid #ff8800;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin: 0 auto 16px;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        .footer {
            background: #1a1a1a;
            padding: 16px;
            border-top: 1px solid #333;
            text-align: center;
            font-size: 12px;
            color: #666;
        }
        
        .platform-selector {
            margin-bottom: 20px;
        }
        
        .platform-tabs {
            display: flex;
            gap: 8px;
            margin-bottom: 16px;
        }
        
        .platform-tab {
            padding: 8px 16px;
            background: #1a1a1a;
            border: 1px solid #333;
            border-radius: 4px;
            color: #fff;
            cursor: pointer;
            font-size: 12px;
            transition: all 0.2s ease;
        }
        
        .platform-tab.active {
            background: #ff8800;
            border-color: #ff8800;
            color: #000;
        }
        
        .platform-tab:hover {
            border-color: #555;
        }
        
        .platform-content {
            height: calc(100vh - 300px);
            border: 1px solid #333;
            border-radius: 8px;
            overflow: hidden;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🎯 QuantPlatform</h1>
        <p>量化金融综合平台 - FactorHub × FutureAgent × FinceptTerminal</p>
    </div>
    
    <div class="container">
        <div class="sidebar">
            <div class="platform-selector">
                <div class="platform-tabs">
                    <button class="platform-tab active" onclick="switchPlatform('factorhub')">A股因子</button>
                    <button class="platform-tab" onclick="switchPlatform('future-agent')">期货AI</button>
                </div>
            </div>
            
            <div id="services-container">
                <!-- 服务状态将在这里动态加载 -->
            </div>
        </div>
        
        <div class="main-content">
            <div class="platform-content">
                <div id="platform-iframe">
                    <div class="loading">
                        <div class="spinner"></div>
                        <p>正在加载平台...</p>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <div class="footer">
        <p>QuantPlatform - 三合一量化金融分析平台 | 按 Ctrl+C 停止所有服务</p>
    </div>

    <script>
        let currentPlatform = 'factorhub';
        let services = {};
        
        // 切换平台
        function switchPlatform(platform) {
            currentPlatform = platform;
            
            // 更新标签样式
            document.querySelectorAll('.platform-tab').forEach(tab => {
                tab.classList.remove('active');
            });
            event.target.classList.add('active');
            
            // 加载对应平台的 iframe
            loadPlatform(platform);
        }
        
        // 加载平台
        function loadPlatform(platform) {
            const iframeContainer = document.getElementById('platform-iframe');
            const url = platform === 'factorhub' ? 'http://localhost:8501' : 'http://localhost:8502';
            
            iframeContainer.innerHTML = `
                <div class="loading">
                    <div class="spinner"></div>
                    <p>正在加载 ${platform === 'factorhub' ? 'FactorHub' : 'FutureAgent'}...</p>
                </div>
                <iframe src="${url}" onload="hideLoading()"></iframe>
            `;
        }
        
        // 隐藏加载动画
        function hideLoading() {
            setTimeout(() => {
                const loading = document.querySelector('.loading');
                if (loading) {
                    loading.style.display = 'none';
                }
            }, 1000);
        }
        
        // 更新服务状态
        function updateServices() {
            fetch('/api/status')
                .then(response => response.json())
                .then(data => {
                    services = data;
                    renderServices();
                })
                .catch(error => {
                    console.error('获取服务状态失败:', error);
                });
        }
        
        // 渲染服务
        function renderServices() {
            const container = document.getElementById('services-container');
            container.innerHTML = '';
            
            Object.entries(services).forEach(([id, service]) => {
                const serviceCard = document.createElement('div');
                serviceCard.className = 'service-card';
                serviceCard.innerHTML = `
                    <div class="service-header">
                        <div class="service-icon" style="background: ${service.color}20; color: ${service.color};">
                            ${id === 'factorhub' ? '📊' : '📈'}
                        </div>
                        <div class="service-info">
                            <h3>${service.name}</h3>
                            <p>${service.description || '量化分析平台'}</p>
                        </div>
                    </div>
                    <div class="service-status">
                        <div class="status-indicator status-${service.status}"></div>
                        <span>${service.status === 'running' ? '运行中' : service.status === 'stopped' ? '已停止' : '错误'}</span>
                        <span style="margin-left: auto; font-size: 10px; color: #666;">端口: ${service.port}</span>
                    </div>
                    <div class="service-actions">
                        ${service.status === 'stopped' 
                            ? `<button class="btn btn-primary" onclick="startService('${id}')">启动</button>`
                            : `<button class="btn btn-secondary" onclick="stopService('${id}')">停止</button>
                               <button class="btn btn-primary" onclick="window.open('${service.url}', '_blank')">打开</button>`
                        }
                    </div>
                `;
                container.appendChild(serviceCard);
            });
        }
        
        // 启动服务
        function startService(serviceId) {
            fetch(`/api/start/${serviceId}`)
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        updateServices();
                        if (serviceId === currentPlatform) {
                            loadPlatform(serviceId);
                        }
                    }
                })
                .catch(error => {
                    console.error('启动服务失败:', error);
                });
        }
        
        // 停止服务
        function stopService(serviceId) {
            fetch(`/api/stop/${serviceId}`)
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        updateServices();
                    }
                })
                .catch(error => {
                    console.error('停止服务失败:', error);
                });
        }
        
        // 初始化
        function init() {
            updateServices();
            loadPlatform(currentPlatform);
            
            // 定期更新状态
            setInterval(updateServices, 5000);
        }
        
        // 页面加载完成后初始化
        window.addEventListener('load', init);
    </script>
</body>
</html>
'''

def signal_handler(sig, frame):
    """处理 Ctrl+C 信号"""
    print("\n\n🛑 正在停止所有服务...")
    for name, p in processes:
        print(f"  停止 {name}...")
        try:
            p.terminate()
            p.wait(timeout=5)
        except:
            p.kill()
    print("✅ 所有服务已停止")
    sys.exit(0)

def main():
    print("=" * 60)
    print("🎯 QuantPlatform 桌面启动器")
    print("=" * 60)
    print()
    
    # 注册信号处理
    signal.signal(signal.SIGINT, signal_handler)
    
    # 启动服务
    print("🚀 启动服务...")
    service_manager.start_service('factorhub')
    time.sleep(3)
    service_manager.start_service('future-agent')
    time.sleep(3)
    
    # 启动 Flask 服务器
    print("🚀 启动统一界面...")
    print()
    print("=" * 60)
    print("✅ QuantPlatform 已启动!")
    print("=" * 60)
    print("🌐 统一界面: http://localhost:5000")
    print("📊 FactorHub: http://localhost:8501")
    print("📈 FutureAgent: http://localhost:8502")
    print("=" * 60)
    print("按 Ctrl+C 停止所有服务")
    print()
    
    # 自动打开浏览器
    def open_browser():
        time.sleep(2)
        webbrowser.open('http://localhost:5000')
    
    threading.Thread(target=open_browser, daemon=True).start()
    
    # 运行 Flask 应用
    app.run(host='0.0.0.0', port=5000, debug=False)

if __name__ == "__main__":
    main()
