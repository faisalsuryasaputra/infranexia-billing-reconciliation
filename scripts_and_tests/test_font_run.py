import docx
from kode import replace_dates_in_doc

doc = docx.Document('templates/TIF4_BA-REKON_AULIANET_TEMPLATE.docx')
replace_dates_in_doc(doc, "PERIODE PENAGIHAN JUNI 2026 USAGE MEI 2026")

for p in doc.paragraphs:
    if "Pada hari ini" in p.text:
        print("Font settings for runs in 'Pada hari ini':")
        for r in p.runs:
            print(f"- text: {r.text!r}")
            print(f"  font.name: {r.font.name}, font.size: {r.font.size}")

