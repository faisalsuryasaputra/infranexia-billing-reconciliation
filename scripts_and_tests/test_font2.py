import docx
doc = docx.Document('templates/TIF4_BA-REKON_AULIANET_TEMPLATE.docx')
for t in doc.tables:
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                if "PERIODE PENAGIHAN" in p.text:
                    print("Font settings for runs in 'PERIODE PENAGIHAN':")
                    for r in p.runs:
                        print(f"- text: {r.text!r}")
                        print(f"  font.name: {r.font.name}, font.size: {r.font.size}")
