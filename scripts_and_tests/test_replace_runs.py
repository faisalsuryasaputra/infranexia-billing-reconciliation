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

def replace_dates_in_doc(doc, period_label):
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
        
        regex_hari = re.compile(r'Pada hari ini .*?\(\d{2}-\d{2}-\d{4}\)', re.IGNORECASE)
        regex_periode = re.compile(r'PERIODE PENAGIHAN [A-Z]+ \d{4} USAGE [A-Z]+ \d{4}', re.IGNORECASE)
        
        def process_paragraphs(paragraphs):
            for p in paragraphs:
                full_text = p.text
                if regex_hari.search(full_text):
                    p.clear()
                    p.add_run("Pada hari ini ")
                    p.add_run(f"{day_name} ").bold = True
                    p.add_run("tanggal ")
                    p.add_run(f"{day_word} ").bold = True
                    p.add_run("bulan ")
                    p.add_run(f"{month_word} ").bold = True
                    p.add_run("tahun ")
                    p.add_run(f"{year_word} ").bold = True
                    p.add_run(f"({date_formatted}) ").bold = True
                    p.add_run("telah dilaksanakan penandatanganan Berita Acara Siap Rekonsiliasi antara pihak-pihak :")
                if regex_periode.search(full_text):
                    p.clear()
                    p.add_run(period_label).bold = True

        process_paragraphs(doc.paragraphs)
        for t in doc.tables:
            for row in t.rows:
                for cell in row.cells:
                    process_paragraphs(cell.paragraphs)

doc = docx.Document('templates/TIF4_BA-REKON_AULIANET_TEMPLATE.docx')
replace_dates_in_doc(doc, "PERIODE PENAGIHAN MEI 2026 USAGE APRIL 2026")

for p in doc.paragraphs:
    if "Pada hari ini" in p.text:
        print("Pada hari ini runs:")
        for r in p.runs:
            print(f"- '{r.text}' (bold={r.bold})")
for t in doc.tables:
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                if "PERIODE PENAGIHAN" in p.text:
                    print("PERIODE PENAGIHAN runs:")
                    for r in p.runs:
                        print(f"- '{r.text}' (bold={r.bold})")

doc.save('templates/TEST_OUTPUT.docx')
