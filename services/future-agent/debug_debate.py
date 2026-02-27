import sys
import os
import traceback

# 将项目根目录添加到 Python 路径
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

print(f"🔍 正在尝试导入 OptimizedTradingAgentsSystem...")
print(f"📂 搜索路径: {sys.path[0]}")

try:
    # 尝试导入目标模块
    from src.agents.期货TradingAgents系统_第三阶段完整版 import OptimizedTradingAgentsSystem

    print("\n✅ 导入成功！类 OptimizedTradingAgentsSystem 存在。")
    print("如果这里成功但主程序失败，可能是主程序的 sys.path 设置有细微差异。")

except ImportError as e:
    print(f"\n❌ 导入失败: {e}")
    print("\n可能的解决方案：")
    print(
        "1. 检查 src/agents/期货TradingAgents系统_第三阶段完整版.py 文件中是否真的定义了 'class OptimizedTradingAgentsSystem'")
    print("2. 如果类名是 'FuturesTradingAgentsSystem'，请修改界面文件中的导入名称。")

except Exception as e:
    print(f"\n❌ 模块内部发生错误: {type(e).__name__}: {e}")
    print("\n📜 完整错误堆栈 (这是导致问题的真正原因):")
    traceback.print_exc()

print("\n------------------------------------------------")
print("检查文件内容预览：")
try:
    file_path = os.path.join(current_dir, "src", "agents", "期货TradingAgents系统_第三阶段完整版.py")
    if os.path.exists(file_path):
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            if "class OptimizedTradingAgentsSystem" in content:
                print("✅ 文件中包含 'class OptimizedTradingAgentsSystem'")
            elif "class FuturesTradingAgentsSystem" in content:
                print("⚠️ 文件中包含 'class FuturesTradingAgentsSystem' (类名可能不匹配)")
            else:
                print("❌ 文件中未找到相关类定义")
    else:
        print(f"❌ 文件不存在: {file_path}")
except Exception as e:
    print(f"无法读取文件: {e}")