"""
infrastructure/pdf.py
Konversi DOCX → PDF via LibreOffice headless.

Sebelumnya path soffice di-hardcode ke instalasi macOS sehingga konversi PDF selalu
gagal di Docker/Linux walaupun LibreOffice sudah terpasang di image.
"""
import logging
import os
import shutil
import subprocess
import tempfile
from typing import Optional

log = logging.getLogger(__name__)

_MAC_SOFFICE = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
CONVERT_TIMEOUT_SECONDS = int(os.environ.get("PDF_CONVERT_TIMEOUT", "120"))


def find_soffice() -> Optional[str]:
    """Lokasi executable LibreOffice: env SOFFICE_PATH, PATH, lalu lokasi default macOS."""
    candidates = [
        os.environ.get("SOFFICE_PATH"),
        shutil.which("soffice"),
        shutil.which("libreoffice"),
        _MAC_SOFFICE,
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    return None


def convert_docx_to_pdf(docx_path: str, out_dir: str) -> Optional[str]:
    """Return path PDF bila berhasil, None bila LibreOffice tidak ada / gagal / timeout."""
    soffice = find_soffice()
    if not soffice:
        log.warning("LibreOffice tidak ditemukan; PDF untuk %s dilewati.", os.path.basename(docx_path))
        return None

    pdf_path = os.path.join(out_dir, os.path.splitext(os.path.basename(docx_path))[0] + ".pdf")
    # Profil terpisah per konversi agar bisa jalan paralel tanpa konflik lock profil
    profile_dir = tempfile.mkdtemp(prefix="lo_profile_")
    try:
        subprocess.run(
            [
                soffice,
                f"-env:UserInstallation=file://{profile_dir}",
                "--headless", "--convert-to", "pdf",
                "--outdir", out_dir,
                docx_path,
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=CONVERT_TIMEOUT_SECONDS,
        )
    except (subprocess.SubprocessError, OSError) as e:
        log.error("Konversi PDF gagal untuk %s: %s", os.path.basename(docx_path), e)
        return None
    finally:
        shutil.rmtree(profile_dir, ignore_errors=True)

    return pdf_path if os.path.exists(pdf_path) else None
