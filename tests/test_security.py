"""
tests/test_security.py
Unit tests for security utilities: XSS sanitization, magic bytes validation, and safe error responses.
"""

from infrastructure.security import sanitize_input, validate_file_type, safe_error_response

def test_sanitize_input_strips_html():
    # Test script injection
    dirty = "<script>alert('xss')</script>PT MEDIA AKSES"
    clean = sanitize_input(dirty)
    assert "<script>" not in clean
    assert "</script>" not in clean
    assert "PT MEDIA AKSES" in clean

def test_sanitize_input_strips_img_onerror():
    # Test img tag event handler
    dirty = '<img src=x onerror=alert("hacked")>AULIANET'
    clean = sanitize_input(dirty)
    assert "<img" not in clean
    assert "onerror" not in clean
    assert "AULIANET" in clean

def test_sanitize_input_handles_null_and_types():
    assert sanitize_input(None) == ""
    assert sanitize_input(12345) == "12345"
    assert sanitize_input("   BALIKPAPAN   ") == "BALIKPAPAN"

def test_validate_file_type_magic_bytes():
    # Valid ZIP/OOXML magic bytes ('PK\x03\x04')
    valid_ooxml_header = b'PK\x03\x04\x14\x00\x06\x00'
    assert validate_file_type(valid_ooxml_header, 'xlsx') is True
    assert validate_file_type(valid_ooxml_header, 'docx') is True
    assert validate_file_type(valid_ooxml_header, 'zip') is True

    # Invalid / spoofed file
    fake_exe = b'MZ\x90\x00\x03\x00\x00\x00'
    assert validate_file_type(fake_exe, 'xlsx') is False
    assert validate_file_type(fake_exe, 'docx') is False

    # Short / empty bytes
    assert validate_file_type(b'', 'xlsx') is False
    assert validate_file_type(b'P', 'docx') is False

def test_safe_error_response():
    internal_err = ValueError("SQL connection failed to db.internal.cloud:5432 with password secret123")
    safe_msg = safe_error_response(internal_err, default_message="Gagal memproses data.")
    assert "secret123" not in safe_msg
    assert "db.internal.cloud" not in safe_msg
    assert safe_msg == "Gagal memproses data."
