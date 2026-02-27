"""
从MySQL数据库导出库存数据到本地CSV文件
"""
import pandas as pd
from pathlib import Path
from qihuo.database.manager import get_session, init_db


def export_inventory_to_csv(symbols=None, output_dir="qihuo/database/inventory"):
    """
    从MySQL导出库存数据到本地CSV

    Args:
        symbols: 品种代码列表，如 ['RB', 'CU', 'I']，None表示导出所有品种
        output_dir: 输出目录
    """
    # 初始化数据库连接
    init_db()
    session = get_session()

    if session is None:
        print("❌ 数据库连接失败")
        return

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    try:
        # 查询所有品种
        if symbols is None:
            from sqlalchemy import text
            sql = text("SELECT DISTINCT symbol FROM futures_inventory ORDER BY symbol")
            result = session.execute(sql).fetchall()
            symbols = [row[0] for row in result]

        print(f"📦 准备导出 {len(symbols)} 个品种的库存数据...")

        success_count = 0
        for symbol in symbols:
            symbol = symbol.upper()

            # 查询该品种的库存数据
            from sqlalchemy import text
            sql = text(f"""
                SELECT date, inventory, inventory_chg
                FROM futures_inventory
                WHERE UPPER(symbol) = '{symbol}'
                ORDER BY date ASC
            """)
            result = session.execute(sql).fetchall()

            if not result:
                print(f"⚠️  {symbol}: 无数据")
                continue

            # 转换为DataFrame
            df = pd.DataFrame(result, columns=['date', 'inventory', 'inventory_chg'])

            # 保存到CSV
            symbol_dir = output_path / symbol
            symbol_dir.mkdir(parents=True, exist_ok=True)
            csv_path = symbol_dir / "inventory.csv"

            df.to_csv(csv_path, index=False, encoding='utf-8-sig')
            print(f"✅ {symbol}: 已导出 {len(df)} 条数据到 {csv_path}")
            success_count += 1

        print(f"\n🎉 导出完成！成功: {success_count}/{len(symbols)}")

    except Exception as e:
        print(f"❌ 导出失败: {e}")
    finally:
        if session:
            session.remove()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="从MySQL导出库存数据到本地CSV")
    parser.add_argument("--symbols", help="品种代码，逗号分隔，如: RB,CU,I。不指定则导出所有品种")
    parser.add_argument("--output", default="qihuo/database/inventory", help="输出目录")

    args = parser.parse_args()

    symbols = None
    if args.symbols:
        symbols = [s.strip().upper() for s in args.symbols.split(",")]

    export_inventory_to_csv(symbols, args.output)