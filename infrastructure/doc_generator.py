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


def number_to_words(n):
    """
    Mengonversi angka menjadi teks terbilang dalam bahasa Indonesia.
    """
    units = ["", "Satu", "Dua", "Tiga", "Empat", "Lima", "Enam", "Tujuh", "Delapan", "Sembilan", "Sepuluh", "Sebelas"]
    if n < 12: return units[n]
    if n < 20: return units[n - 10] + " Belas"
    if n < 100: return units[n // 10] + " Puluh" + (" " + units[n % 10] if n % 10 != 0 else "")
    if n < 200: return "Seratus" + (" " + number_to_words(n - 100) if n != 100 else "")
    if n < 1000: return units[n // 100] + " Ratus" + (" " + number_to_words(n % 100) if n % 100 != 0 else "")
    if n < 2000: return "Seribu" + (" " + number_to_words(n - 1000) if n != 1000 else "")
    if n < 1000000: return number_to_words(n // 1000) + " Ribu" + (" " + number_to_words(n % 1000) if n % 1000 != 0 else "")
    return str(n)


def get_first_monday_info(period_label):
    """
    Mengekstrak bulan dan tahun penagihan dari label periode, lalu menghitung
    tanggal hari Senin pertama beserta representasi terbilang kata bahasa Indonesia.
    """
    months = {
        "JANUARI": 1, "FEBRUARI": 2, "MARET": 3, "APRIL": 4,
        "MEI": 5, "JUNI": 6, "JULI": 7, "AGUSTUS": 8,
        "SEPTEMBER": 9, "OKTOBER": 10, "NOVEMBER": 11, "DESEMBER": 12
    }
    month_names = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
    days = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]

    match = re.search(r"PENAGIHAN\s+([A-Z]+)\s+(\d{4})", period_label.upper())
    if match:
        bill_month_str = match.group(1)
        bill_year = int(match.group(2))
    else:
        match_any = re.search(r"([A-Za-z]+)\s+(\d{4})", period_label)
        if match_any and match_any.group(1).upper() in months:
            bill_month_str = match_any.group(1).upper()
            bill_year = int(match_any.group(2))
        else:
            now = dt.datetime.now()
            bill_month_str = list(months.keys())[now.month - 1]
            bill_year = now.year

    m = months.get(bill_month_str, 1)
    d = dt.datetime(bill_year, m, 1)
    while d.weekday() != 0:
        d += dt.timedelta(days=1)

    return {
        "HARI": days[d.weekday()],
        "TANGGAL_TEKS": number_to_words(d.day),
        "BULAN_TEKS": month_names[d.month],
        "TAHUN_TEKS": number_to_words(d.year),
        "TANGGAL_ANGKA": d.strftime("%d-%m-%Y"),
        "TANGGAL_SENIN_PERTAMA": f"{d.day} {month_names[d.month]} {d.year}",
        "date_obj": d
    }


def get_first_monday(period_string):
    """
    Menghitung tanggal hari Senin pertama dari suatu bulan penagihan.
    """
    info = get_first_monday_info(period_string)
    return info["TANGGAL_SENIN_PERTAMA"]


def replace_dates_in_doc(doc, period_label):
    """
    Mengganti tag/placeholder tanggal dan nominal dalam dokumen Word (python-docx / docxtpl)
    serta merender teks terbilang (huruf) untuk bulan dan tahun secara otomatis.
    """
    date_info = get_first_monday_info(period_label)
    day_name = date_info["HARI"]
    day_word = date_info["TANGGAL_TEKS"]
    month_word = date_info["BULAN_TEKS"]
    year_word = date_info["TAHUN_TEKS"]
    date_formatted = date_info["TANGGAL_ANGKA"]

    regex_hari = re.compile(r"Pada hari ini .*?\(\d{2}-\d{2}-\d{4}\)", re.IGNORECASE)
    regex_periode = re.compile(r"PERIODE PENAGIHAN [A-Z]+ \d{4} USAGE [A-Z]+ \d{4}", re.IGNORECASE)

    def process_paragraphs(paragraphs):
        for p in paragraphs:
            full_text = p.text
            if regex_hari.search(full_text):
                orig_name = p.runs[0].font.name if p.runs else None
                orig_size = p.runs[0].font.size if p.runs else None
                p.clear()

                def add_run(text, bold=False, italic=False):
                    r = p.add_run(text)
                    r.bold = bold
                    r.italic = italic
                    if orig_name: r.font.name = orig_name
                    if orig_size: r.font.size = orig_size

                add_run("Pada hari ini ")
                add_run(f"{day_name} ", bold=True, italic=True)
                add_run("tanggal ")
                add_run(f"{day_word} ", bold=True, italic=True)
                add_run("bulan ")
                add_run(f"{month_word} ", bold=True, italic=True)
                add_run("tahun ")
                add_run(f"{year_word} ", bold=True, italic=True)
                add_run(f"({date_formatted}) ", bold=True, italic=False)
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
    """Membaca konfigurasi Pejabat Pihak 1 (Telkom) dari Database SQLite."""
    defaults = {
        "nama": "Affandhi Arief",
        "jabatan": "Manager Sales Support & Commercial Kalimantan",
        "perusahaan": "PT TELKOM INFRASTRUKTUR INDONESIA",
        "alamat": "Jl. MT Haryono No.169 Balikpapan"
    }
    try:
        from infrastructure.models import Pihak1Config
        config = Pihak1Config.query.first()
        if config:
            return config.to_dict()
    except Exception as e:
        print(f"Error loading Pihak1Config from DB: {e}")
    return defaults


def generate_all_olo_docs(df, period_label, output_dir, templates_dir, alamat_lookup_file=None):
    """
    Generator utama Berita Acara (BA) untuk seluruh OLO yang ada dalam DataFrame.
    """
    os.makedirs(output_dir, exist_ok=True)
    alamat_map = load_alamat_lookup(alamat_lookup_file)
    generated_files = []

    if "OLO" not in df.columns:
        return generated_files

    pihak1 = load_pihak1_config()
    master_template_path = os.path.join(templates_dir, "MASTER_BA_TEMPLATE.docx")

    for olo, df_olo in df.groupby("OLO", sort=True):
        df_a = df_olo[df_olo.get("TIPE LAYANAN", "") == "Layanan Existing"]
        df_b = df_olo[df_olo.get("TIPE LAYANAN", "") == "Layanan Baru"]
        df_c = df_olo[df_olo.get("TIPE LAYANAN", "") == "Rapel Adjustment"]
        if df_c.empty:
            df_c = pd.DataFrame(columns=df_olo.columns)

        olo_info = get_olo_info(str(olo)) or {}
        aliases = olo_info.get("aliases", [])
        clean_olo = re.sub(r'[^A-Z0-9_]', '', str(olo).upper().replace(" ", "_"))
        template_name = aliases[-1] if aliases else clean_olo
        template_path = os.path.join(templates_dir, f"TIF4_BA-REKON_{template_name}_TEMPLATE.docx")

        # 1. Resolve template from Database (BaTemplate) or Disk
        tpl_record = None
        try:
            from infrastructure.models import BaTemplate
            check_keys = [template_name, clean_olo] + (aliases if aliases else [])
            for k in check_keys:
                clean_k = re.sub(r'[^A-Z0-9_]', '', str(k).upper().replace(" ", "_"))
                tpl_record = BaTemplate.query.filter(
                    (BaTemplate.olo_alias == clean_k) | (BaTemplate.filename.ilike(f"%{clean_k}%"))
                ).first()
                if tpl_record and tpl_record.file_content:
                    break
            
            if not tpl_record:
                tpl_record = BaTemplate.query.filter_by(is_master=True).first()
        except Exception as e_db:
            tpl_record = None

        doc = None
        if tpl_record and tpl_record.file_content:
            try:
                import io
                doc = DocxTemplate(io.BytesIO(tpl_record.file_content))
            except Exception as e_mem:
                print(f"[WARN] Gagal membuka template dari database binary: {e_mem}")
                doc = None

        if not doc:
            # Fallback to disk file if DB template is not available
            if not os.path.exists(template_path) and aliases:
                for alias in reversed(aliases):
                    clean_alias = re.sub(r'[^A-Z0-9_]', '', str(alias).upper().replace(" ", "_"))
                    cand = os.path.join(templates_dir, f"TIF4_BA-REKON_{clean_alias}_TEMPLATE.docx")
                    if os.path.exists(cand):
                        template_path = cand
                        break

            if not os.path.exists(template_path) and os.path.exists(master_template_path):
                template_path = master_template_path

            if os.path.exists(template_path):
                try:
                    doc = DocxTemplate(template_path)
                except Exception as e_tpl:
                    print(f"[WARN] Gagal membaca template kustom {template_path}: {e_tpl}. Mencoba master template fallback...")
                    if template_path != master_template_path and os.path.exists(master_template_path):
                        try:
                            doc = DocxTemplate(master_template_path)
                        except Exception:
                            continue
                    else:
                        continue

        if doc:
            
            date_info = get_first_monday_info(period_label)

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
                "TANGGAL_SENIN_PERTAMA": date_info["TANGGAL_SENIN_PERTAMA"],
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
                "HARI": date_info["HARI"],
                "TANGGAL_TEKS": date_info["TANGGAL_TEKS"],
                "BULAN_TEKS": date_info["BULAN_TEKS"],
                "TAHUN_TEKS": date_info["TAHUN_TEKS"],
                "TANGGAL_ANGKA": date_info["TANGGAL_ANGKA"]
            }

            try:
                doc.render(context)
                replace_dates_in_doc(doc, period_label)
            except Exception as e_rnd:
                print(f"[WARN] Error rendering template {template_path}: {e_rnd}. Mencoba master template fallback...")
                if template_path != master_template_path and os.path.exists(master_template_path):
                    try:
                        doc = DocxTemplate(master_template_path)
                        doc.render(context)
                        replace_dates_in_doc(doc, period_label)
                    except Exception as e_mrnd:
                        print(f"[ERROR] Gagal render master template: {e_mrnd}")
                        continue
                else:
                    continue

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
