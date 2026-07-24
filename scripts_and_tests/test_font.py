import docx
doc = docx.Document('templates/TIF4_BA-REKON_AULIANET_TEMPLATE.docx')
for p in doc.paragraphs:
    if "Pada hari ini" in p.text:
        print("Font settings for runs in 'Pada hari ini':")
        for r in p.runs:
            print(f"- text: {r.text!r}")
            print(f"  font.name: {r.font.name}, font.size: {r.font.size}")
            
        print("Paragraph format:")
        print(f"- line_spacing: {p.paragraph_format.line_spacing}")
        print(f"- space_before: {p.paragraph_format.space_before}")
        print(f"- space_after: {p.paragraph_format.space_after}")
        print(f"- alignment: {p.paragraph_format.alignment}")
        print(f"- style: {p.style.name}")
        
        # Check style font settings
        print(f"Style font name: {p.style.font.name}, size: {p.style.font.size}")
