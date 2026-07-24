from docx2pdf import convert
import sys
try:
    convert("static/templates/TIF4_BA-REKON_AULIANET_TEMPLATE.docx", "test_output.pdf")
    print("Success")
except Exception as e:
    print(f"Error: {e}")
