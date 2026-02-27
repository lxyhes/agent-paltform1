"""诊断AI分析内容的实际数据结构"""
import asyncio
from src.ui.components.streamlit_inventory_analysis_adapter import analyze_inventory_for_streamlit
from src.ui.components.streamlit_enhanced_technical_adapter import StreamlitEnhancedTechnicalAdapter
from src.ui.components.streamlit_ultimate_term_structure_adapter import StreamlitUltimateTermStructureAdapter
from src.ui.components.streamlit_basis_analysis_adapter import StreamlitBasisAnalysisAdapter
from src.ui.components.streamlit_improved_news_adapter import StreamlitImprovedNewsAdapter

async def diagnose_inventory():
    print("\n" + "="*60)
    print("1. 库存分析数据结构")
    print("="*60)
    result = await analyze_inventory_for_streamlit('AU', None)
    print(f"\n✅ Success: {result.get('success')}")
    print(f"✅ AI Analysis: {result.get('ai_analysis')}")
    print(f"✅ Analysis Mode: {result.get('analysis_mode')}")
    print(f"\n📊 数据字段:")
    for key in result.keys():
        value = result[key]
        if isinstance(value, str):
            print(f"  - {key}: {len(value)} 字符 (前100字符: {value[:100]})")
        elif isinstance(value, dict):
            print(f"  - {key}: dict with {len(value)} keys")
        elif isinstance(value, list):
            print(f"  - {key}: list with {len(value)} items")
        else:
            print(f"  - {key}: {type(value).__name__}")

def diagnose_technical():
    print("\n" + "="*60)
    print("2. 技术分析数据结构")
    print("="*60)
    adapter = StreamlitEnhancedTechnicalAdapter()
    result = adapter.analyze_variety('AU', None)
    print(f"\n✅ Success: {result.get('success')}")
    print(f"✅ AI Analysis: {result.get('ai_analysis')}")
    print(f"✅ Analysis Mode: {result.get('analysis_mode')}")
    print(f"\n📊 数据字段:")
    for key in result.keys():
        value = result[key]
        if isinstance(value, str):
            print(f"  - {key}: {len(value)} 字符 (前100字符: {value[:100]})")
        elif isinstance(value, dict):
            print(f"  - {key}: dict with {len(value)} keys")
        elif isinstance(value, list):
            print(f"  - {key}: list with {len(value)} items")
        else:
            print(f"  - {key}: {type(value).__name__}")

def diagnose_basis():
    print("\n" + "="*60)
    print("3. 基差分析数据结构")
    print("="*60)
    adapter = StreamlitBasisAnalysisAdapter()
    result = asyncio.run(adapter.analyze_variety_for_streamlit('AU', None))
    print(f"\n✅ Success: {result.get('success')}")
    print(f"✅ AI Analysis: {result.get('ai_analysis')}")
    print(f"✅ Analysis Mode: {result.get('analysis_mode')}")
    print(f"\n📊 数据字段:")
    for key in result.keys():
        value = result[key]
        if isinstance(value, str):
            print(f"  - {key}: {len(value)} 字符 (前100字符: {value[:100]})")
        elif isinstance(value, dict):
            print(f"  - {key}: dict with {len(value)} keys")
        elif isinstance(value, list):
            print(f"  - {key}: list with {len(value)} items")
        else:
            print(f"  - {key}: {type(value).__name__}")

def diagnose_news():
    print("\n" + "="*60)
    print("4. 新闻分析数据结构")
    print("="*60)
    adapter = StreamlitImprovedNewsAdapter()
    result = adapter.analyze_news_for_streamlit('螺纹钢', None, 3)
    print(f"\n✅ Success: {result.get('success')}")
    print(f"✅ AI Analysis: {result.get('ai_analysis')}")
    print(f"✅ Analysis Version: {result.get('analysis_version')}")
    print(f"\n📊 数据字段:")
    for key in result.keys():
        value = result[key]
        if isinstance(value, str):
            print(f"  - {key}: {len(value)} 字符 (前100字符: {value[:100]})")
        elif isinstance(value, dict):
            print(f"  - {key}: dict with {len(value)} keys")
        elif isinstance(value, list):
            print(f"  - {key}: list with {len(value)} items")
        else:
            print(f"  - {key}: {type(value).__name__}")

async def main():
    print("\n" + "🔍"*30)
    print("AI分析内容数据结构诊断")
    print("🔍"*30)

    await diagnose_inventory()
    diagnose_technical()
    diagnose_basis()
    diagnose_news()

    print("\n" + "="*60)
    print("诊断完成")
    print("="*60)

asyncio.run(main())