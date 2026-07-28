# domain/models.py
# Clean Architecture: Layer 1 - Domain Layer Models & Entities
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum


class MutationType(str, Enum):
    UPGRADE = "Upgrade"
    DOWNGRADE = "Downgrade"
    CABUT = "Cabut"
    BARU = "Baru"
    CEK_MANUAL_0 = "Cek Manual (Rp 0)"
    TETAP = ""


@dataclass
class OLOInfo:
    kontrak: str
    account: str
    aliases: List[str] = field(default_factory=list)


@dataclass
class OLOSummary:
    sheet: str
    record_existing: int = 0
    record_ao: int = 0
    upgrade: int = 0
    downgrade: int = 0
    deactivate: int = 0
    cell_otc_a: str = ""
    cell_mrc_a: str = ""
    cell_sub_a: str = ""
    cell_otc_b: str = ""
    cell_mrc_b: str = ""
    cell_sub_b: str = ""
    olo: str = ""
    dropped: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sheet": self.sheet,
            "record_existing": self.record_existing,
            "record_ao": self.record_ao,
            "upgrade": self.upgrade,
            "downgrade": self.downgrade,
            "deactivate": self.deactivate,
            "cell_otc_a": self.cell_otc_a,
            "cell_mrc_a": self.cell_mrc_a,
            "cell_sub_a": self.cell_sub_a,
            "cell_otc_b": self.cell_otc_b,
            "cell_mrc_b": self.cell_mrc_b,
            "cell_sub_b": self.cell_sub_b,
            "olo": self.olo,
            "dropped": self.dropped,
        }


@dataclass
class ReconciliationSummary:
    total_mentah: float = 0.0
    total_setelah_dedup: float = 0.0
    total_hasil: float = 0.0
    per_olo: List[OLOSummary] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_mentah": self.total_mentah,
            "total_setelah_dedup": self.total_setelah_dedup,
            "total_hasil": self.total_hasil,
            "per_olo": [item.to_dict() if hasattr(item, "to_dict") else item for item in self.per_olo],
        }
