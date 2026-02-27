"""诊断库存分析的AI增强数据结构"""
import asyncio
from src.ui.components.streamlit_inventory_analysis_adapter import analyze_inventory_for_streamlit

async def diagnose():
    print("\n" + "="*60)
    print("库存分析AI增强数据结构诊断")
    print("="*60)

    result = await analyze_inventory_for_streamlit('AU', None)

    print(f"\n✅ Success: {result.get('success')}")
    print(f"✅ AI Analysis: {result.get('ai_analysis')}")
    print(f"✅ Analysis Mode: {result.get('analysis_mode')}")
    print(f"✅ Analysis Version: {result.get('analysis_version')}")

    print(f"\n📊 完整数据结构:")
    for key, value in result.items():
        if isinstance(value, str):
            print(f"\n{key}:")
            print(f"  类型: str")
            print(f"  长度: {len(value)} 字符")
            print(f"  内容(前200字符): {value[:200]}")
        elif isinstance(value, dict):
            print(f"\n{key}:")
            print(f"  类型: dict")
            print(f"  键数量: {len(value)}")
            print(f"  键列表: {list(value.keys())[:10]}")
        elif isinstance(value, list):
            print(f"\n{key}:")
            print(f"  类型: list")
            print(f"  元素数量: {len(value)}")
            if value and hasattr(value[0], '__class__'):
                print(f"  元素类型: {type(value[0]).__name__}")
        else:
            print(f"\n{key}:")
            print(f"  类型: {type(value).__name__}")
            print(f"  值: {value}")

    print("\n" + "="*60)
    print("诊断完成")
    print("="*60)

asyncio.run(diagnose())