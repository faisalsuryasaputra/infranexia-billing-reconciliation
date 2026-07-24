from docxtpl import DocxTemplate
from docx.shared import Mm
import shutil
shutil.copy("templates/TIF4_BA-REKON_AULIANET_TEMPLATE.docx", "test_out.docx")
doc = DocxTemplate("test_out.docx")
doc.render({})
try:
    doc.add_page_break()
    doc.add_picture("static/images/logo.png", width=Mm(170))
    print("Direct methods worked!")
except AttributeError:
    try:
        doc.docx.add_page_break()
        doc.docx.add_picture("static/images/logo.png", width=Mm(170))
        print("doc.docx methods worked!")
    except Exception as e:
        print("Error:", e)
doc.save("test_out.docx")
