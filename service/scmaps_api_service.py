# service/scmaps_api_service.py
# ==============================================================================
# CLEAN ARCHITECTURE: LAYER 2 - SERVICE LAYER (SC MAPS API INTEGRATION)
# ==============================================================================
# Modul ini bertugas menarik data live dari API Retail Orders SC MAPS:
# 1. Activations   : Data pasang baru / aktivasi resmi.
# 2. Modifications : Data modifikasi layanan (Upgrade / Downgrade).
# 3. Deactivations : Data deaktivasi / pencabutan resmi (Churn).
# ==============================================================================

import logging
import os
import time
import threading

import requests

logger = logging.getLogger(__name__)

# Konfigurasi dari environment (jangan simpan API key di source code)
BASE_URL = os.environ.get("SCMAPS_BASE_URL", "https://scmaps.myinfranexia.id/api/v1/orders").rstrip("/")
SCMAPS_ENABLED = os.environ.get("SCMAPS_ENABLED", "1").strip().lower() not in ("0", "false", "no", "off")
SCMAPS_VERIFY_SSL = os.environ.get("SCMAPS_VERIFY_SSL", "1").strip().lower() not in ("0", "false", "no", "off")
SCMAPS_TIMEOUT = float(os.environ.get("SCMAPS_TIMEOUT", "10"))
SCMAPS_CACHE_TTL = float(os.environ.get("SCMAPS_CACHE_TTL", "300"))

if not SCMAPS_VERIFY_SSL:
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

_cache_lock = threading.Lock()
_cache = {}  # endpoint -> (fetched_at, items)


def _api_key():
    return os.environ.get("SCMAPS_API_KEY", "").strip()


class SCMapsAPIService:
    """
    Service client untuk mengonsumsi API Retail Orders dari SC MAPS Infranexia.
    Hasil tiap endpoint di-cache SCMAPS_CACHE_TTL detik (default 5 menit) sehingga satu proses
    rekonsiliasi hanya memanggil API sekali per endpoint, dan kegagalan juga di-cache singkat
    agar upload tidak tertahan berulang kali oleh timeout.
    """

    @staticmethod
    def is_configured() -> bool:
        return SCMAPS_ENABLED and bool(_api_key())

    @staticmethod
    def _parse_api_response(resp) -> list:
        """Helper untuk me-extract array 'data' dari response JSON API."""
        if resp.status_code == 200:
            res_json = resp.json()
            if isinstance(res_json, dict):
                return res_json.get("data", [])
            elif isinstance(res_json, list):
                return res_json
        return []

    @staticmethod
    def _fetch(endpoint: str) -> list:
        if not SCMapsAPIService.is_configured():
            return []
        now = time.monotonic()
        with _cache_lock:
            hit = _cache.get(endpoint)
            if hit and now - hit[0] < SCMAPS_CACHE_TTL:
                return hit[1]
        items = []
        try:
            resp = requests.get(
                f"{BASE_URL}/{endpoint}",
                params={"api_key": _api_key()},
                timeout=SCMAPS_TIMEOUT,
                verify=SCMAPS_VERIFY_SSL,
            )
            items = SCMapsAPIService._parse_api_response(resp)
            if not items:
                logger.warning("[SCMAPS API] %s kosong atau status %s", endpoint, resp.status_code)
        except (requests.RequestException, ValueError) as e:
            logger.error("[SCMAPS API] Gagal mengambil %s: %s", endpoint, e)
        with _cache_lock:
            _cache[endpoint] = (time.monotonic(), items)
        return items

    @staticmethod
    def clear_cache():
        with _cache_lock:
            _cache.clear()

    @staticmethod
    def fetch_activations() -> list:
        """Daftar order aktivasi (Pasang Baru)."""
        return SCMapsAPIService._fetch("activations")

    @staticmethod
    def fetch_modifications() -> list:
        """Daftar order modifikasi (Upgrade/Downgrade)."""
        return SCMapsAPIService._fetch("modifications")

    @staticmethod
    def fetch_deactivations() -> list:
        """Daftar order deaktivasi (Cabut/Churn)."""
        return SCMapsAPIService._fetch("deactivations")


    @staticmethod
    def get_api_baseline_maps() -> dict:
        """
        Menarik dan mengorganisir seluruh data dari 3 API menjadi dictionary terstruktur:
        Return:
            {
                "activations": dict[internet_id -> record],
                "modifications": dict[internet_id -> record],
                "deactivations": dict[internet_id -> record],
                "stats": {
                    "total_activations": int,
                    "total_modifications": int,
                    "total_deactivations": int,
                    "is_connected": bool
                }
            }
        """
        activations_raw = SCMapsAPIService.fetch_activations()
        modifications_raw = SCMapsAPIService.fetch_modifications()
        deactivations_raw = SCMapsAPIService.fetch_deactivations()

        activations_map = {}
        for rec in activations_raw:
            inet_id = str(rec.get("internet_id") or "").strip()
            if inet_id and inet_id.endswith(".0"):
                inet_id = inet_id[:-2]
            if inet_id:
                activations_map[inet_id] = rec

        modifications_map = {}
        for rec in modifications_raw:
            inet_id = str(rec.get("internet_id") or "").strip()
            if inet_id and inet_id.endswith(".0"):
                inet_id = inet_id[:-2]
            if inet_id:
                modifications_map[inet_id] = rec

        deactivations_map = {}
        for rec in deactivations_raw:
            inet_id = str(rec.get("internet_id") or "").strip()
            if inet_id and inet_id.endswith(".0"):
                inet_id = inet_id[:-2]
            if inet_id:
                deactivations_map[inet_id] = rec

        is_connected = bool(activations_raw or modifications_raw or deactivations_raw)
        configured = SCMapsAPIService.is_configured()

        return {
            "activations": activations_map,
            "modifications": modifications_map,
            "deactivations": deactivations_map,
            "stats": {
                "total_activations": len(activations_map),
                "total_modifications": len(modifications_map),
                "total_deactivations": len(deactivations_map),
                "is_connected": is_connected,
                "is_configured": configured
            }
        }

    @staticmethod
    def build_master_from_retail_orders() -> dict:
        """
        Membangun Master Data Baseline lengkap langsung dari API Retail Orders SC MAPS:
        - Mengintegrasikan seluruh order Aktivasi (Pasang Baru resmi)
        - Menerapkan pembaruan dari Modifikasi (Upgrade / Downgrade paket & bandwidth)
        - Menandai data Deaktivasi (Cabut / Churn)
        
        Return:
            dict[olo_short -> dict[no_internet -> record_dict]]
        """
        from domain.constants import get_olo_info

        activations_raw = SCMapsAPIService.fetch_activations()
        modifications_raw = SCMapsAPIService.fetch_modifications()
        deactivations_raw = SCMapsAPIService.fetch_deactivations()

        deact_inets = set()
        for d in deactivations_raw:
            inet = str(d.get("internet_id") or "").strip()
            if inet.endswith(".0"):
                inet = inet[:-2]
            if inet:
                deact_inets.add(inet)

        master_pool = {}

        # 1. Base dari Aktivasi Resmi SC MAPS
        for act in activations_raw:
            inet = str(act.get("internet_id") or "").strip()
            if inet.endswith(".0"):
                inet = inet[:-2]
            if not inet:
                continue

            olo_raw = str(act.get("olo") or "").strip()
            olo_info = get_olo_info(olo_raw)
            olo_short = str(olo_info.get("name", olo_raw)).upper().strip()

            # Parse bandwidth Mbps (download_speed dalam kbps / 1024)
            bw = None
            ds = act.get("download_speed")
            if ds:
                try:
                    bw = int(ds) // 1024
                except Exception:
                    bw = None

            tgl = act.get("tgl_milestone") or act.get("tanggal")
            is_deact = inet in deact_inets
            ket = "Tabel A - Indikasi Cabut (Sistem 0)" if is_deact else "Tabel A - Tetap"

            rec = {
                "NO_ORDER": act.get("external_id", ""),
                "LAYANAN": act.get("layanan", "BITSTREAM"),
                "BW_MBPS": bw,
                "OTC": 0.0,
                "MRC": 0.0,
                "SID": str(act.get("service_id") or ""),
                "NO_INTERNET": inet,
                "TANGGAL_AKTIVASI": tgl,
                "TAGIHAN_OTC": 0.0,
                "RECURRING_RAPEL": 0.0,
                "ADD_ON": 0.0,
                "SUB_TOTAL": 0.0,
                "LOKASI": act.get("district") or act.get("city") or "",
                "ALAMAT": act.get("street") or "",
                "BULAN": "",
                "KETERANGAN": ket,
                "_source": "SC_MAPS_RETAIL_ORDERS"
            }

            if olo_short not in master_pool:
                master_pool[olo_short] = {}
            master_pool[olo_short][inet] = rec

        # 2. Update dari Modifikasi Resmi SC MAPS
        for mod in modifications_raw:
            inet = str(mod.get("internet_id") or "").strip()
            if inet.endswith(".0"):
                inet = inet[:-2]
            if not inet:
                continue

            olo_raw = str(mod.get("olo") or "").strip()
            olo_info = get_olo_info(olo_raw)
            olo_short = str(olo_info.get("name", olo_raw)).upper().strip()

            bw = None
            ds = mod.get("download_speed")
            if ds:
                try:
                    bw = int(ds) // 1024
                except Exception:
                    bw = None

            if olo_short in master_pool and inet in master_pool[olo_short]:
                if bw:
                    master_pool[olo_short][inet]["BW_MBPS"] = bw
                if mod.get("layanan"):
                    master_pool[olo_short][inet]["LAYANAN"] = mod.get("layanan")
                if mod.get("external_id"):
                    master_pool[olo_short][inet]["NO_ORDER"] = mod.get("external_id")
                master_pool[olo_short][inet]["KETERANGAN"] = "Tabel A - Update (Upgrade/Downgrade)"
            else:
                rec = {
                    "NO_ORDER": mod.get("external_id", ""),
                    "LAYANAN": mod.get("layanan", "BITSTREAM"),
                    "BW_MBPS": bw,
                    "OTC": 0.0,
                    "MRC": 0.0,
                    "SID": str(mod.get("service_id") or ""),
                    "NO_INTERNET": inet,
                    "TANGGAL_AKTIVASI": mod.get("tgl_milestone") or mod.get("tanggal"),
                    "TAGIHAN_OTC": 0.0,
                    "RECURRING_RAPEL": 0.0,
                    "ADD_ON": 0.0,
                    "SUB_TOTAL": 0.0,
                    "LOKASI": mod.get("district") or mod.get("city") or "",
                    "ALAMAT": mod.get("street") or "",
                    "BULAN": "",
                    "KETERANGAN": "Tabel A - Update (Upgrade/Downgrade)",
                    "_source": "SC_MAPS_RETAIL_ORDERS"
                }
                if olo_short not in master_pool:
                    master_pool[olo_short] = {}
                master_pool[olo_short][inet] = rec

        return master_pool
