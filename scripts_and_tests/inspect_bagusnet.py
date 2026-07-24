import pandas as pd

def inspect_sheet(file_path):
    print(f"\n--- Memeriksa {file_path} ---")
    try:
        xl = pd.ExcelFile(file_path)
        # Find sheet containing 'bagusnet' case insensitive
        bagusnet_sheet = next((s for s in xl.sheet_names if 'BAGUSNET' in s.upper()), None)
        
        if not bagusnet_sheet:
            print("Sheet bagusnet tidak ditemukan.")
            return
            
        print(f"Sheet ditemukan: {bagusnet_sheet}")
        df = pd.read_excel(xl, sheet_name=bagusnet_sheet, header=None)
        
        # Read the sheet and summarize Layanan Existing & Layanan Baru
        current_section = None
        for i, row in df.iterrows():
            val = str(row[0]).strip()
            if val.startswith('A. Layanan Existing'):
                current_section = 'A'
            elif val.startswith('B. Penambahan SSL Baru'):
                current_section = 'B'
            elif val.startswith('C. Rapel'):
                current_section = 'C'
            
            # If it's a data row (has NO_INTERNET in col 7 (H))
            if current_section in ['A', 'B'] and pd.notna(row[7]) and str(row[7]).strip() not in ['NO_INTERNET', 'nan', '']:
                no_int = str(row[7]).strip()
                if no_int.endswith('.0'): no_int = no_int[:-2]
                subtotal = row[12]
                otc = row[9]
                rapel = row[10]
                status = "Cabut (0)" if subtotal == 0 else "Normal"
                print(f"[{current_section}] NO_INT: {no_int}, SUB_TOTAL: {subtotal}, STATUS: {status}")
                
    except Exception as e:
        print(f"Error: {e}")

inspect_sheet('static/history/Hasil_TIF4_Januari_2026.xlsx')
inspect_sheet('static/history/Hasil_TIF4_Februari_2026.xlsx')
