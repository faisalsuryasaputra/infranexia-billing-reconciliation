FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    FLASK_APP=app.py

WORKDIR /app

# LibreOffice (writer saja) + font untuk konversi Berita Acara DOCX → PDF.
# Driver DB memakai wheel biner (psycopg2-binary, PyMySQL) sehingga tidak perlu compiler.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libreoffice-writer-nogui \
        fonts-liberation \
        fonts-dejavu-core \
        curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
# pip/setuptools bawaan base image punya CVE yang sudah diketahui → upgrade dulu
RUN pip install --upgrade pip setuptools \
    && pip install -r requirements.txt

COPY . .

# Jalankan sebagai user non-root
RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /app/data /app/static/history \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD curl -fsS http://127.0.0.1:5000/api/health || exit 1

ENTRYPOINT ["/app/docker/entrypoint.sh"]
CMD ["gunicorn", "-c", "gunicorn.conf.py", "app:app"]
