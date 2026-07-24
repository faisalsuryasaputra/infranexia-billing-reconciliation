import pandas as pd
xl = pd.ExcelFile('static/history/Hasil_TIF4_Februari_2026.xlsx')
print(xl.sheet_names)
