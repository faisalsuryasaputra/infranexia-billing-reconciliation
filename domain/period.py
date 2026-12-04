"""
domain/period.py
Satu-satunya sumber logika periode tagihan (bulan usage → bulan penagihan, bulan N-1).

Sebelumnya logika ini diduplikasi di beberapa controller dan salah satunya memakai
indeks bulan yang bergeser (Desember → IndexError, November → tahun salah).
"""
import re
from dataclasses import dataclass
from typing import Optional

MONTHS_ID = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]
_MONTH_LOOKUP = {m.lower(): i + 1 for i, m in enumerate(MONTHS_ID)}
_PERIOD_RE = re.compile(
    r'(' + '|'.join(MONTHS_ID) + r')[\s_\-]+(\d{4})',
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Period:
    month: int  # 1..12
    year: int

    @property
    def month_name(self) -> str:
        return MONTHS_ID[self.month - 1]

    def shift(self, months: int) -> "Period":
        idx = self.year * 12 + (self.month - 1) + months
        return Period(month=idx % 12 + 1, year=idx // 12)

    @property
    def previous(self) -> "Period":
        return self.shift(-1)

    @property
    def billing(self) -> "Period":
        """Bulan penagihan = bulan usage + 1."""
        return self.shift(1)

    @property
    def slug(self) -> str:
        """Contoh: 'Januari_2026' (dipakai di nama file)."""
        return f"{self.month_name}_{self.year}"

    @property
    def billing_label(self) -> str:
        """Contoh: 'PERIODE PENAGIHAN FEBRUARI 2026 USAGE JANUARI 2026'."""
        b = self.billing
        return (
            f"PERIODE PENAGIHAN {b.month_name.upper()} {b.year} "
            f"USAGE {self.month_name.upper()} {self.year}"
        )


def parse_period(text: Optional[str]) -> Optional[Period]:
    """Cari pola '<Bulan> <Tahun>' (spasi/underscore/strip) pada teks atau nama file."""
    if not text:
        return None
    m = _PERIOD_RE.search(str(text))
    if not m:
        return None
    return Period(month=_MONTH_LOOKUP[m.group(1).lower()], year=int(m.group(2)))


def report_filename(period: Optional[Period]) -> str:
    return f"Hasil_TIF4_{period.slug}.xlsx" if period else "Hasil_TIF4_Olah.xlsx"
