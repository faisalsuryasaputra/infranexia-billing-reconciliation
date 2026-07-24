import docx
import re
from datetime import datetime, timedelta

def number_to_words(n):
    units = ["", "Satu", "Dua", "Tiga", "Empat", "Lima", "Enam", "Tujuh", "Delapan", "Sembilan", "Sepuluh", "Sebelas"]
    if n < 12: return units[n]
    if n < 20: return units[n-10] + " Belas"
    if n < 100: return units[n//10] + " Puluh" + (" " + units[n%10] if n%10!=0 else "")
    if n < 200: return "Seratus" + (" " + number_to_words(n-100) if n!=100 else "")
    if n < 1000: return units[n//100] + " Ratus" + (" " + number_to_words(n%100) if n%100!=0 else "")
    if n < 2000: return "Seribu" + (" " + number_to_words(n-1000) if n!=1000 else "")
    if n < 1000000: return number_to_words(n//1000) + " Ribu" + (" " + number_to_words(n%1000) if n%1000!=0 else "")
    return str(n)

def replace_dates_in_doc(doc, target_date_str, period_label):
    # period_label: "PERIODE PENAGIHAN MARET 2026 USAGE FEBRUARI 2026"
    # target_date_str: string representation, e.g. from get_first_monday or parse period_label to get the first monday.
    
    # We will just parse the period_label to get billing month and year
    match = re.search(r'PENAGIHAN\s+([A-Z]+)\s+(\d{4})', period_label.upper())
    if not match: return
    
    months = {"JANUARI": 1, "FEBRUARI": 2, "MARET": 3, "APRIL": 4, "MEI": 5, "JUNI": 6, "JULI": 7, "AGUSTUS": 8, "SEPTEMBER": 9, "OKTOBER": 10, "NOVEMBER": 11, "DESEMBER": 12}
    month_names = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
    days = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
    
    bill_month_str = match.group(1)
    bill_year = int(match.group(2))
    
    if bill_month_str in months:
        m = months[bill_month_str]
        d = datetime(bill_year, m, 1)
        while d.weekday() != 0:
            d += timedelta(days=1)
            
        day_name = days[d.weekday()]
        day_word = number_to_words(d.day)
        month_word = month_names[d.month]
        year_word = number_to_words(d.year)
        date_formatted = d.strftime("%d-%m-%Y")
        
        new_text = f"Pada hari ini {day_name} tanggal {day_word} bulan {month_word} tahun {year_word} ({date_formatted})"
        
        regex_hari = re.compile(r'Pada hari ini .*?\(\d{2}-\d{2}-\d{4}\)', re.IGNORECASE)
        regex_periode = re.compile(r'PERIODE PENAGIHAN [A-Z]+ \d{4} USAGE [A-Z]+ \d{4}', re.IGNORECASE)
        
        def replace_in_paragraphs(paragraphs):
            for p in paragraphs:
                if regex_hari.search(p.text):
                    p.text = regex_hari.sub(new_text, p.text)
                if regex_periode.search(p.text):
                    p.text = regex_periode.sub(period_label, p.text)
                    
        replace_in_paragraphs(doc.paragraphs)
        for t in doc.tables:
            for row in t.rows:
                for cell in row.cells:
                    replace_in_paragraphs(cell.paragraphs)

doc = docx.Document('templates/TIF4_BA-REKON_AULIANET_TEMPLATE.docx')
replace_dates_in_doc(doc, "", "PERIODE PENAGIHAN MEI 2026 USAGE APRIL 2026")
print('\n'.join([p.text for p in doc.paragraphs][:10]))
print("---")
print('\n'.join(['\t'.join([cell.text.replace('\n', ' ') for cell in row.cells]) for t in doc.tables for row in t.rows]))
