"""
Konfigurasi gunicorn.

Cache aplikasi (infrastructure/cache.py) dan rate limiter memakai memori proses, jadi
default-nya 1 worker dengan beberapa thread agar invalidasi cache & batas login konsisten.
Bila menaikkan GUNICORN_WORKERS > 1, set RATELIMIT_STORAGE_URI ke Redis.
"""
import os

bind = f"0.0.0.0:{os.environ.get('PORT', '5000')}"
workers = int(os.environ.get("GUNICORN_WORKERS", "1"))
threads = int(os.environ.get("GUNICORN_THREADS", "8"))
worker_class = "gthread"
# Rekonsiliasi + konversi PDF bisa lama untuk file besar
timeout = int(os.environ.get("GUNICORN_TIMEOUT", "300"))
graceful_timeout = 30
accesslog = "-"
errorlog = "-"
loglevel = os.environ.get("LOG_LEVEL", "info")
