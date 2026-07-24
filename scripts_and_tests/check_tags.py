from docxtpl import DocxTemplate
doc = DocxTemplate("templates/TIF4_BA-REKON_AULIANET_TEMPLATE.docx")
tags = doc.get_undeclared_template_variables()
print("Found tags:", tags)
