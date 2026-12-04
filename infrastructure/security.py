"""
infrastructure/security.py
Centralized security utilities for Infranexia.
Handles input sanitization, file validation, and audit logging.
"""

import re
import os
import logging

# Setup security audit logger
security_logger = logging.getLogger('infranexia.security')
security_logger.setLevel(logging.INFO)

# File handler for security events (lokasi bisa diatur lewat SECURITY_LOG_DIR)
_log_dir = os.environ.get('SECURITY_LOG_DIR') or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
if not security_logger.handlers:
    try:
        os.makedirs(_log_dir, exist_ok=True)
        _file_handler = logging.FileHandler(os.path.join(_log_dir, 'security_audit.log'), encoding='utf-8')
    except OSError:
        _file_handler = logging.StreamHandler()
    _file_handler.setFormatter(logging.Formatter(
        '%(asctime)s | %(levelname)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    ))
    security_logger.addHandler(_file_handler)


def sanitize_input(text):
    """
    Strip all HTML tags from user input to prevent XSS attacks.
    Returns cleaned plain text string.
    """
    if text is None:
        return ''
    text = str(text).strip()
    if not text:
        return ''
    # Remove HTML tags
    clean = re.sub(r'<[^>]+>', '', text)
    # Remove potentially dangerous characters for script injection
    clean = clean.replace('\x00', '')  # null bytes
    return clean.strip()


def sanitize_dict(data, fields=None):
    """
    Sanitize all string values in a dictionary.
    If fields is specified, only sanitize those keys.
    """
    if not isinstance(data, dict):
        return data
    result = {}
    for key, value in data.items():
        if fields and key not in fields:
            result[key] = value
        elif isinstance(value, str):
            result[key] = sanitize_input(value)
        else:
            result[key] = value
    return result


# Magic bytes for file type validation
MAGIC_BYTES = {
    'xlsx': b'PK',          # ZIP-based (OOXML) — starts with PK
    'docx': b'PK',          # ZIP-based (OOXML) — starts with PK
    'zip':  b'PK',          # ZIP archive
    'xls':  b'\xd0\xcf\x11\xe0',  # OLE2 Compound Document (legacy Excel)
    'pdf':  b'%PDF',        # PDF document
}


def validate_file_type(file_bytes, expected_type):
    """
    Validate file content by checking magic bytes.
    Returns True if the file content matches the expected type.
    """
    if not file_bytes or not expected_type:
        return False
    
    expected_type = expected_type.lower().strip('.')
    magic = MAGIC_BYTES.get(expected_type)
    
    if magic is None:
        return True  # Unknown type, allow by default
    
    return file_bytes[:len(magic)] == magic


def safe_filename(filename):
    """
    Sanitize a filename to prevent directory traversal and other attacks.
    Only allows alphanumeric, underscores, hyphens, and dots.
    """
    if not filename:
        return 'unnamed_file'
    
    # Get basename to prevent directory traversal
    filename = os.path.basename(str(filename))
    
    # Remove any non-safe characters
    safe = re.sub(r'[^\w\-.]', '_', filename)
    
    # Remove leading dots (hidden files)
    safe = safe.lstrip('.')
    
    if not safe:
        safe = 'unnamed_file'
    
    return safe


def log_security_event(event_type, detail, request=None):
    """
    Log a security-relevant event for audit trail.
    """
    ip = 'unknown'
    user_agent = 'unknown'
    
    if request:
        ip = request.remote_addr or 'unknown'
        user_agent = request.headers.get('User-Agent', 'unknown')[:100]
    
    msg = f"[{event_type}] IP={ip} | {detail} | UA={user_agent}"
    
    if event_type in ('LOGIN_FAILED', 'RATE_LIMIT', 'INVALID_FILE', 'CSRF_REJECT'):
        security_logger.warning(msg)
    else:
        security_logger.info(msg)


def safe_error_response(error, default_message="Terjadi kesalahan internal server"):
    """
    Create a safe error message that doesn't leak internal details to the user.
    Logs the full error server-side but returns a generic message.
    """
    import traceback
    security_logger.error(f"Internal error: {str(error)}\n{traceback.format_exc()}")
    return default_message
