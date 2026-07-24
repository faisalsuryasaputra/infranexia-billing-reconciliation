import pandas as pd

history_path = 'static/history/Hasil_TIF4_Februari_2026.xlsx'
xl = pd.ExcelFile(history_path)
for sheet in xl.sheet_names:
    if "SUMMARY" in sheet.upper():
        continue
    df = pd.read_excel(xl, sheet_name=sheet, header=None)
    for _, row in df.iterrows():
        no_internet = str(row[7]).strip() if pd.notna(row[7]) else ""
        if no_internet and no_internet.upper() != "NO_INTERNET" and no_internet != "nan":
            if no_internet.endswith('.0'): no_internet = no_internet[:-2]
            print(f"NO_INT: {no_internet}, RAPEL(10): {row[10]}, SUB(12): {row[12]}")
            break
    break
