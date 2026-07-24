import subprocess
import os

template_name = "AULIANET"
docx_path = os.path.abspath("templates/TIF4_BA-REKON_AULIANET_TEMPLATE.docx")
out_dir = os.path.dirname(docx_path)
profile_dir = f"file:///tmp/LibreOffice_Profile_{template_name}"

result = subprocess.run([
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    f"-env:UserInstallation={profile_dir}",
    "--headless",
    "--convert-to", "pdf",
    docx_path,
    "--outdir", out_dir
], stdout=subprocess.PIPE, stderr=subprocess.PIPE)

print("Returncode:", result.returncode)
print("Stdout:", result.stdout.decode('utf-8'))
print("Stderr:", result.stderr.decode('utf-8'))
