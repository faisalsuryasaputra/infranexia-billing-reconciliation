from docxtpl import DocxTemplate
import glob

for p in glob.glob("templates/*.docx"):
    doc = DocxTemplate(p)
    print(p, doc.get_undeclared_template_variables())
