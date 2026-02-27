"""
页面渲染问题诊断脚本
"""
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

print("=" * 70)
print("期货分析系统 - 页面渲染诊断")
print("=" * 70)

# 1. 检查Python依赖
print("\n[1] 检查Python依赖")
try:
    import streamlit
    print(f"✅ Streamlit: {streamlit.__version__}")
except ImportError:
    print("❌ Streamlit: 未安装")

try:
    import plotly
    print(f"✅ Plotly: {plotly.__version__}")
except ImportError:
    print("❌ Plotly: 未安装")

try:
    import pandas
    print(f"✅ Pandas: {pandas.__version__}")
except ImportError:
    print("❌ Pandas: 未安装")

try:
    import sqlalchemy
    print(f"✅ SQLAlchemy: {sqlalchemy.__version__}")
except ImportError:
    print("❌ SQLAlchemy: 未安装")

# 2. 检查关键文件
print("\n[2] 检查关键文件存在性")
key_files = [
    "src/agents/期货TradingAgents系统_专业完整版界面.py",
    "src/agents/期货TradingAgents系统_基础架构.py",
    "src/agents/期货TradingAgents系统_配置文件.json",
    ".streamlit/config.toml",
]

for file_path in key_files:
    full_path = project_root / file_path
    if full_path.exists():
        print(f"✅ {file_path}")
    else:
        print(f"❌ {file_path} - 文件不存在")

# 3. 检查配置文件
print("\n[3] 检查配置文件")
config_file = project_root / "src/agents/期货TradingAgents系统_配置文件.json"
if config_file.exists():
    import json
    with open(config_file, 'r', encoding='utf-8') as f:
        config = json.load(f)
        print(f"✅ 配置文件加载成功")
        if 'api_settings' in config:
            print(f"   - API设置: {list(config['api_settings'].keys())}")
        if 'deepseek' in config.get('api_settings', {}):
            api_key = config['api_settings']['deepseek'].get('api_key', '')
            if api_key:
                print(f"   - DeepSeek API密钥: {'*' * (len(api_key) - 4)}{api_key[-4:]}")
            else:
                print(f"   ⚠️  DeepSeek API密钥未配置")
else:
    print("❌ 配置文件不存在")

# 4. 检查数据库连接
print("\n[4] 检查数据库连接")
try:
    from qihuo.database.manager import get_session, init_db
    init_db()
    session = get_session()
    if session:
        print("✅ MySQL数据库连接成功")

        # 检查表
        from sqlalchemy import text
        tables = session.execute(text("SHOW TABLES")).fetchall()
        print(f"   - 数据表数量: {len(tables)}")
        print(f"   - 数据表: {[t[0] for t in tables]}")
    else:
        print("❌ 数据库会话创建失败")
except Exception as e:
    print(f"❌ 数据库连接失败: {e}")

# 5. 检查库存数据
print("\n[5] 检查库存数据")
inventory_dir = project_root / "qihuo/database/inventory"
if inventory_dir.exists():
    symbols = [d.name for d in inventory_dir.iterdir() if d.is_dir()]
    print(f"✅ 库存数据目录存在")
    print(f"   - 品种数量: {len(symbols)}")
    print(f"   - 前10个品种: {symbols[:10]}")
else:
    print("❌ 库存数据目录不存在")

# 6. 检查UI导入
print("\n[6] 检查UI模块导入")
try:
    from src.agents.期货TradingAgents系统_专业完整版界面 import StreamlitIntegratedFuturesAnalysisApp
    print("✅ UI主界面模块导入成功")
except ImportError as e:
    print(f"❌ UI主界面模块导入失败: {e}")

try:
    from src.agents.期货TradingAgents系统_基础架构 import CompleteFuturesTradingExecution
    print("✅ 基础架构模块导入成功")
except ImportError as e:
    print(f"❌ 基础架构模块导入失败: {e}")

# 7. 检查Streamlit配置
print("\n[7] 检查Streamlit配置")
config_toml = project_root / ".streamlit/config.toml"
if config_toml.exists():
    with open(config_toml, 'r', encoding='utf-8') as f:
        print(f"✅ Streamlit配置文件内容:")
        print(f"   {f.read()}")
else:
    print("❌ Streamlit配置文件不存在")

# 8. 检查日志目录
print("\n[8] 检查日志目录")
logs_dir = project_root / "logs"
if logs_dir.exists():
    log_files = list(logs_dir.glob("*.log"))
    print(f"✅ 日志目录存在")
    print(f"   - 日志文件数量: {len(log_files)}")
    for log_file in log_files:
        size = log_file.stat().st_size
        print(f"   - {log_file.name}: {size} bytes")
else:
    print("❌ 日志目录不存在")

print("\n" + "=" * 70)
print("诊断完成！")
print("=" * 70)
print("\n建议:")
print("1. 如果有❌标记，请先修复对应问题")
print("2. 运行 'streamlit run src/agents/期货TradingAgents系统_专业完整版界面.py' 启动应用")
print("3. 查看终端输出和浏览器控制台是否有错误信息")
print("4. 如果仍然有问题，请提供具体的错误信息或截图")
