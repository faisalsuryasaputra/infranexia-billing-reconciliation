import pandas as pd
from kode import load_raw
df = load_raw('static/history/TIF_4 Januari 2026 - Template.xlsx')
print(df.columns.tolist())
