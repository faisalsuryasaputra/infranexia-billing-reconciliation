"""
tests/test_period.py
Logika periode tagihan (sebelumnya terduplikasi dan salah untuk November/Desember).
"""
import pytest

from domain.period import Period, parse_period, report_filename


@pytest.mark.parametrize("text,expected", [
    ("Data Mentah Januari 2026.xlsx", Period(1, 2026)),
    ("Hasil_TIF4_Desember_2025.xlsx", Period(12, 2025)),
    ("rekon NOVEMBER-2026", Period(11, 2026)),
    ("Paket_BA_Mei_2026.zip", Period(5, 2026)),
])
def test_parse_period(text, expected):
    assert parse_period(text) == expected


@pytest.mark.parametrize("text", [None, "", "data_mentah.xlsx", "Hasil_TIF4_Olah.xlsx"])
def test_parse_period_none(text):
    assert parse_period(text) is None


def test_previous_wraps_year():
    assert Period(1, 2026).previous == Period(12, 2025)


def test_billing_label_november_and_december():
    assert Period(11, 2026).billing_label == "PERIODE PENAGIHAN DESEMBER 2026 USAGE NOVEMBER 2026"
    assert Period(12, 2026).billing_label == "PERIODE PENAGIHAN JANUARI 2027 USAGE DESEMBER 2026"


def test_report_filename():
    assert report_filename(Period(2, 2026)) == "Hasil_TIF4_Februari_2026.xlsx"
    assert report_filename(None) == "Hasil_TIF4_Olah.xlsx"
