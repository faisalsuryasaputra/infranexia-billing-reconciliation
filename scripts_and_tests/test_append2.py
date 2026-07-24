from docxtpl import DocxTemplate
import shutil
import pandas as pd

shutil.copy("templates/TIF4_BA-REKON_AULIANET_TEMPLATE.docx", "test_out.docx")
doc = DocxTemplate("test_out.docx")
doc.render({})

doc.add_page_break()

# Test table
df = pd.DataFrame({'Col1': [1, 2], 'Col2': [3, 4]})
try:
    table = doc.add_table(rows=1, cols=len(df.columns))
    table.style = 'Table Grid'
    hdr_cells = table.rows[0].cells
    for i, col in enumerate(df.columns):
        hdr_cells[i].text = str(col)
    for _, row in df.iterrows():
        row_cells = table.add_row().cells
        for i, item in enumerate(row):
            row_cells[i].text = str(item)
    print("Direct add_table worked!")
except AttributeError:
    table = doc.docx.add_table(rows=1, cols=len(df.columns))
    table.style = 'Table Grid'
    hdr_cells = table.rows[0].cells
    for i, col in enumerate(df.columns):
        hdr_cells[i].text = str(col)
    for _, row in df.iterrows():
        row_cells = table.add_row().cells
        for i, item in enumerate(row):
            row_cells[i].text = str(item)
    print("doc.docx add_table worked!")

doc.save("test_out.docx")
