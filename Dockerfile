FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies:
# - build-essential & pkg-config for compiling C extensions (calamine, cryptography)
# - libpq-dev for PostgreSQL (Supabase Cloud)
# - default-libmysqlclient-dev for MySQL
# - libreoffice & fonts for headless Word to PDF conversion
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    pkg-config \
    libpq-dev \
    default-libmysqlclient-dev \
    libreoffice \
    libreoffice-writer \
    fonts-liberation \
    fonts-dejavu-core \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first to leverage Docker layer caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY . .

# Expose port
EXPOSE 5000

# Set environment variables
ENV FLASK_APP=app.py
ENV FLASK_ENV=production
ENV PYTHONUNBUFFERED=1

# Default Gunicorn entrypoint with multi-workers
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "3", "--timeout", "180", "app:app"]

