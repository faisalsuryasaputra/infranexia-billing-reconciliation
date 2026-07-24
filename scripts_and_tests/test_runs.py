import docx
doc = docx.Document('templates/TIF4_BA-REKON_AULIANET_TEMPLATE.docx')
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
