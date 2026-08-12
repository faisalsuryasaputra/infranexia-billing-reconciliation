import re
import os

files = [
    '/Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB GENERATE/templates/index.html'
]

replacements = [
    (r' \(Kosongkan / centang semua untuk menghasilkan seluruh OLO\)', ''),
    (r' \(Kalimantan / KTI\)', ''),
    (r' \(-\)', ''),
    (r' \(Kawasan Timur Indonesia\)', ''),
    (r' \(Opsional\)', ''),
    (r' \(Pihak II\)', ''),
    (r' \((<span id="olo-master-count">0</span>)\)', r' \1'),
    (r' \(BA Word \.docx\)', ''),
    (r' \(terpusat\)', ''),
    (r' \(Pejabat Telkom Infranexia\)', ''),
    (r' \(Pejabat Mitra OLO\)', ''),
    (r' \((<span id="ba-template-count">0</span>)\)', r' \1'),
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

print("Replacements 2 done.")
