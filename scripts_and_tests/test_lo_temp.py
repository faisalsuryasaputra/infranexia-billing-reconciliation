import subprocess
import os
import tempfile
import shutil

template_name = "AULIANET"
docx_path = os.path.abspath("templates/TIF4_BA-REKON_AULIANET_TEMPLATE.docx")

with tempfile.TemporaryDirectory() as temp_dir:
    temp_docx = os.path.join(temp_dir, "test.docx")
    shutil.copy(docx_path, temp_docx)
    
    out_dir = temp_dir
    profile_dir = f"file:///tmp/LibreOffice_Profile_{template_name}"
    
    print("Testing LibreOffice on:", temp_docx)
    
    result = subprocess.run([
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        f"-env:UserInstallation={profile_dir}",
        "--headless",
        "--convert-to", "pdf",
        temp_docx,
        "--outdir", out_dir
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    print("Returncode:", result.returncode)
    print("Stdout:", result.stdout.decode('utf-8'))
    print("Stderr:", result.stderr.decode('utf-8'))
    
    temp_pdf = os.path.join(temp_dir, "test.pdf")
    print("PDF exists:", os.path.exists(temp_pdf))

