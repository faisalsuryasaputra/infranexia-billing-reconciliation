import re
import os

files = [
    '/Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB GENERATE/templates/index.html',
    '/Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB GENERATE/static/js/main.js'
]

replacements = [
    (r' \(Latest\)', ''),
    (r' \(Active\)', ''),
    (r' \(IDR\)', ''),
    (r' \(OLO\)', ''),
    (r' \(Mendukung Multi-File Upload per OLO\)', ''),
    (r' \(DOCX & PDF\)', ''),
    (r' \(Existing\)', ''),
    (r' \(Baru\)', ''),
    (r' \(Duplikat\)', ''),
    (r' \(ZIP\)', ''),
    (r' \(\.xlsx\)', ''),
    (r' \(\.DOCX & \.PDF\)', ''),
    (r' \(\.docx\)', ''),
    (r' \(\.zip\)', ''),
    (r' \(A - Z\)', ''),
    (r' \(Terbesar\)', ''),
    (r' \(Agregat\)', ''),
    (r' \(Terkini\)', '')
]

for file_path in files:
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    for old, new in replacements:
        content = re.sub(old, new, content)
        
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)

print("Replacements done.")
