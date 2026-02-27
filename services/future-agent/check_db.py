from qihuo.database.manager import init_db, get_engine
import pandas as pd

init_db()

engine = get_engine()
if engine is None:
    print("Engine is None!")
    exit(1)

tables = ['futures_inventory', 'futures_positioning', 'futures_term_structure', 'futures_technical', 'futures_basis', 'futures_receipt']

for t in tables:
    try:
        cnt = pd.read_sql(f"SELECT COUNT(*) as cnt FROM {t}", engine).iloc[0]['cnt']
        print(f'{t}: {cnt} records')
    except Exception as e:
        print(f'{t}: Error - {e}')