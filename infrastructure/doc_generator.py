# infrastructure/doc_generator.py
# Clean Architecture: Layer 3 - Infrastructure (Word & PDF Report Generator)
import os
import re
import datetime as dt
import pandas as pd
from docxtpl import DocxTemplate

from domain.constants import get_olo_info
from .excel_reader import load_alamat_lookup
from .excel_writer import build_detail_row


def get_first_monday(period_string):
    """
    Menghitung tanggal hari Senin pertama dari suatu bulan penagihan.
    Biasanya digunakan pada Berita Acara sebagai tanggal resmi rekonsiliasi.
    
    Cara Kerja:
    1. Mengurai string bulan dan tahun (misal: 'April 2026').
    2. Mulai dari tanggal 1 bulan tersebut, maju satu hari hingga weekday() == 0 (Hari Senin).
    
    Parameter:
        period_string (str): Label periode bulan & tahun.
    
    Return:
        str: Tanggal terformat bahasa Indonesia (misal: '6 April 2026').
    """
    months = {
        "januari": 1, "februari": 2, "maret": 3, "april": 4,
        "mei": 5, "juni": 6, "juli": 7, "agustus": 8,
        "september": 9, "oktober": 10, "november": 11, "desember": 12
    }
    parts = period_string.strip().lower().split()
    try:
        if len(parts) >= 2:
            month = months.get(parts[0], 1)
            year = int(parts[1])
        else:
            month = dt.datetime.now().month
            year = dt.datetime.now().year

        d = dt.date(year, month, 1)
        while d.weekday() != 0:
            d += dt.timedelta(days=1)

        month_names = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
        return f"{d.day} {month_names[d.month - 1]} {d.year}"
    except Exception:
        return "1 Januari 2026"


def replace_dates_in_doc(doc, period_label):
    """
    Mengganti tag/placeholder tanggal dan nominal dalam dokumen Word (python-docx / docxtpl)
    serta merender teks terbilang (huruf) untuk bulan dan tahun secara otomatis.
    """
    def number_to_words(n):
        units = ["", "Satu", "Dua", "Tiga", "Empat", "Lima", "Enam", "Tujuh", "Delapan", "Sembilan", "Sepuluh", "Sebelas"]
        if n < 12: return units[n]
        if n < 20: return units[n - 10] + " Belas"
        if n < 100: return units[n // 10] + " Puluh" + (" " + units[n % 10] if n % 10 != 0 else "")
        if n < 200: return "Seratus" + (" " + number_to_words(n - 100) if n != 100 else "")
        if n < 1000: return units[n // 100] + " Ratus" + (" " + number_to_words(n % 100) if n % 100 != 0 else "")
        if n < 2000: return "Seribu" + (" " + number_to_words(n - 1000) if n != 1000 else "")
        if n < 1000000: return number_to_words(n // 1000) + " Ribu" + (" " + number_to_words(n % 1000) if n % 1000 != 0 else "")
        return str(n)

    match = re.search(r"PENAGIHAN\s+([A-Z]+)\s+(\d{4})", period_label.upper())
    if not match: return

    months = {"JANUARI": 1, "FEBRUARI": 2, "MARET": 3, "APRIL": 4, "MEI": 5, "JUNI": 6, "JULI": 7, "AGUSTUS": 8, "SEPTEMBER": 9, "OKTOBER": 10, "NOVEMBER": 11, "DESEMBER": 12}
    month_names = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
    days = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]

    bill_month_str = match.group(1)
    bill_year = int(match.group(2))

    if bill_month_str in months:
        m = months[bill_month_str]
        d = dt.datetime(bill_year, m, 1)
        while d.weekday() != 0:
            d += dt.timedelta(days=1)

        day_name = days[d.weekday()]
        day_word = number_to_words(d.day)
        month_word = month_names[d.month]
        year_word = number_to_words(d.year)
        date_formatted = d.strftime("%d-%m-%Y")

        regex_hari = re.compile(r"Pada hari ini .*?\(\d{2}-\d{2}-\d{4}\)", re.IGNORECASE)
        regex_periode = re.compile(r"PERIODE PENAGIHAN [A-Z]+ \d{4} USAGE [A-Z]+ \d{4}", re.IGNORECASE)

        def process_paragraphs(paragraphs):
            for p in paragraphs:
                full_text = p.text
                if regex_hari.search(full_text):
                    orig_name = p.runs[0].font.name if p.runs else None
                    orig_size = p.runs[0].font.size if p.runs else None
                    p.clear()

                    def add_run(text, bold=False):
                        r = p.add_run(text)
                        r.bold = bold
                        if orig_name: r.font.name = orig_name
                        if orig_size: r.font.size = orig_size

                    add_run("Pada hari ini ")
                    add_run(f"{day_name} ", True)
                    add_run("tanggal ")
                    add_run(f"{day_word} ", True)
                    add_run("bulan ")
                    add_run(f"{month_word} ", True)
                    add_run("tahun ")
                    add_run(f"{year_word} ", True)
                    add_run(f"({date_formatted}) ", True)
                    add_run("telah dilaksanakan penandatanganan Berita Acara Siap Rekonsiliasi antara pihak-pihak :")
                if regex_periode.search(full_text):
                    orig_name = p.runs[0].font.name if p.runs else None
                    orig_size = p.runs[0].font.size if p.runs else None
                    p.clear()
                    r = p.add_run(period_label)
                    r.bold = True
                    if orig_name: r.font.name = orig_name
                    if orig_size: r.font.size = orig_size
                elif "PERIODE PENAGIHAN" in full_text.upper() and "USAGE" in full_text.upper():
                    p.clear()
                    r = p.add_run(period_label)
                    r.bold = True
                    if orig_name: r.font.name = orig_name
                    if orig_size: r.font.size = orig_size

        for p in doc.paragraphs:
            process_paragraphs([p])
        for t in doc.tables:
            for row in t.rows:
                for cell in row.cells:
                    process_paragraphs(cell.paragraphs)


def convert_docx_to_pdf(docx_path, out_dir):
    """
    Mengonversi dokumen Word (.docx) menjadi berkas PDF berkualitas tinggi
    menggunakan aplikasi LibreOffice secara headless (tanpa GUI via command line).
    
    Cara Kerja (Junior Programmer Note):
    - Menggunakan profil user sementara di /tmp/ agar LibreOffice dapat dijalankan pararel
      tanpa konflik lock file profil pengguna macOS.
    
    Parameter:
        docx_path (str): Path file Word.
        out_dir (str): Path folder output PDF.
    
    Return:
        Optional[str]: Path file PDF jika berhasil, atau None jika gagal.
    """
    import subprocess
    import uuid
    import shutil
    pdf_path = docx_path.replace(".docx", ".pdf")
    try:
        unique_id = str(uuid.uuid4())
        profile_path = f"/tmp/LibreOffice_Profile_{unique_id}"
        profile_dir = f"file://{profile_path}"
        subprocess.run([
            "/Applications/LibreOffice.app/Contents/MacOS/soffice",
            f"-env:UserInstallation={profile_dir}",
            "--headless",
            "--convert-to", "pdf",
            docx_path,
            "--outdir", out_dir
        ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            shutil.rmtree(profile_path, ignore_errors=True)
        except Exception:
            pass
        if os.path.exists(pdf_path):
            return pdf_path
    except Exception as e:
        print(f"PDF conversion failed: {e}")
    return None


def load_pihak1_config():
    """Membaca konfigurasi Pejabat Pihak 1 (Telkom) dari data/pihak1_config.json."""
    import json
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    config_path = os.path.join(root_dir, "data", "pihak1_config.json")
    defaults = {
        "nama": "Affandhi Arief",
        "jabatan": "Manager Sales Support & Commercial Kalimantan",
        "perusahaan": "PT TELKOM INFRASTRUKTUR INDONESIA",
        "alamat": "Jl. MT Haryono No.169 Balikpapan"
    }
    if os.path.exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {**defaults, **data}
        except Exception:
            pass
    return defaults


def generate_all_olo_docs(df, period_label, output_dir, templates_dir, alamat_lookup_file=None):
    """
    Generator utama Berita Acara (BA) untuk seluruh OLO yang ada dalam DataFrame.
    """
    alamat_map = load_alamat_lookup(alamat_lookup_file)
    generated_files = []

    if "OLO" not in df.columns:
        return generated_files

    pihak1 = load_pihak1_config()
    master_template_path = os.path.join(templates_dir, "MASTER_BA_TEMPLATE.docx")

    for olo, df_olo in df.groupby("OLO", sort=True):
        df_a = df_olo[df_olo.get("TIPE LAYANAN", "") == "Layanan Existing"]
        df_b = df_olo[df_olo.get("TIPE LAYANAN", "") == "Layanan Baru"]
        df_c = pd.DataFrame(columns=df_olo.columns)

        olo_info = get_olo_info(str(olo))
        if olo_info:
            aliases = olo_info.get("aliases", [])
            template_name = aliases[-1] if aliases else str(olo).upper().replace(" ", "")
            template_path = os.path.join(templates_dir, f"TIF4_BA-REKON_{template_name}_TEMPLATE.docx")
            
            if not os.path.exists(template_path) and aliases:
                for alias in reversed(aliases):
                    cand = os.path.join(templates_dir, f"TIF4_BA-REKON_{alias}_TEMPLATE.docx")
                    if os.path.exists(cand):
                        template_path = cand
                        template_name = alias
                        break

            # Fallback ke MASTER_BA_TEMPLATE.docx jika template spesifik OLO tidak ada
            if not os.path.exists(template_path) and os.path.exists(master_template_path):
                template_path = master_template_path

            if os.path.exists(template_path):
                doc = DocxTemplate(template_path)
                
                parts = period_label.split()
                date_input = period_label
                if len(parts) >= 6:
                    date_input = f"{parts[2]} {parts[3]}"
                
                tanggal_senin_pertama = get_first_monday(date_input)

                # Context dinamis untuk Master Template
                kontrak_no = olo_info.get("kontrak", "000/KTI/2026")
                cust_account = olo_info.get("account", "-")
                pihak2_nama = olo_info.get("pihak2_nama", "Direktur")
                pihak2_jabatan = olo_info.get("pihak2_jabatan", "Direktur")
                
                p2_pt = olo_info.get("pihak2_perusahaan", "")
                if not p2_pt:
                    raw_name = str(olo).strip()
                    p2_pt = raw_name if raw_name.upper().startswith("PT") else f"PT {raw_name}"
                
                pihak2_alamat = olo_info.get("pihak2_alamat", "Jl. Poros Utama Kalimantan")

                context = {
                    "TANGGAL_SENIN_PERTAMA": tanggal_senin_pertama,
                    "NOMOR_KONTRAK": kontrak_no,
                    "CUSTOMER_ACCOUNT": cust_account,
                    "PERIODE_TAGIHAN": period_label.upper(),
                    "PIHAK1_NAMA": pihak1.get("nama", "Affandhi Arief"),
                    "PIHAK1_JABATAN": pihak1.get("jabatan", "Manager Sales Support & Commercial Kalimantan"),
                    "PIHAK1_PERUSAHAAN": pihak1.get("perusahaan", "PT TELKOM INFRASTRUKTUR INDONESIA"),
                    "PIHAK1_ALAMAT": pihak1.get("alamat", "Jl. MT Haryono No.169 Balikpapan"),
                    "PIHAK2_NAMA": pihak2_nama,
                    "PIHAK2_JABATAN": pihak2_jabatan,
                    "PIHAK2_PERUSAHAAN": p2_pt,
                    "PIHAK2_ALAMAT": pihak2_alamat,
                    "HARI": "Senin",
                    "TANGGAL_TEKS": "Empat",
                    "BULAN_TEKS": "Mei",
                    "TAHUN_TEKS": "Dua Ribu Dua Puluh Enam",
                    "TANGGAL_ANGKA": "04-05-2026"
                }

                doc.render(context)
                replace_dates_in_doc(doc, period_label)

                from .word_helper import append_excel_layout_to_docx
                append_excel_layout_to_docx(doc, df_a, df_b, df_c, alamat_map, build_detail_row)

                yyyymm = ""
                try:
                    months_map = {"JANUARI": "01", "FEBRUARI": "02", "MARET": "03", "APRIL": "04", "MEI": "05", "JUNI": "06", "JULI": "07", "AGUSTUS": "08", "SEPTEMBER": "09", "OKTOBER": "10", "NOVEMBER": "11", "DESEMBER": "12"}
                    match = re.search(r"USAGE\s+([A-Z]+)\s+(\d{4})", period_label.upper())
                    if match:
                        m_str = match.group(1)
                        y_str = match.group(2)
                        if m_str in months_map:
                            yyyymm = f"_{y_str}{months_map[m_str]}"
                except Exception:
                    pass

                olo_clean_name = str(olo).upper().replace(" ", "")
                docx_filename = f"TIF4_BA-REKON_{olo_clean_name}{yyyymm}.docx"
                docx_path = os.path.join(output_dir, docx_filename)
                doc.save(docx_path)
                generated_files.append(docx_path)

                try:
                    pdf_path = convert_docx_to_pdf(docx_path, output_dir)
                    if pdf_path and os.path.exists(pdf_path):
                        generated_files.append(pdf_path)
                except Exception as e:
                    print(f"Failed to convert PDF for {olo_clean_name}: {e}")

    return generated_files
