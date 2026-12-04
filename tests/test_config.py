"""tests/test_config.py — normalisasi DATABASE_URL."""
import pytest

from app import normalize_db_url


@pytest.mark.parametrize("raw,expected", [
    ("postgres://u:p@h:5432/db", "postgresql+psycopg2://u:p@h:5432/db"),
    ("postgresql://u:p@h/db", "postgresql+psycopg2://u:p@h/db"),
    ('"postgresql://u:p@h/db"', "postgresql+psycopg2://u:p@h/db"),
    ("postgresql+psycopg2://u:p@h/db", "postgresql+psycopg2://u:p@h/db"),
    ("mysql+pymysql://u:p@db:3306/x", "mysql+pymysql://u:p@db:3306/x"),
])
def test_normalize_db_url(raw, expected):
    assert normalize_db_url(raw) == expected
