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
import requests
import urllib3

# Nonaktifkan peringatan SSL insecure jika menggunakan self-signed cert
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

logger = logging.getLogger(__name__)

SCMAPS_API_KEY = "admin_sc_tif_2026"
BASE_URL = "https://scmaps.myinfranexia.id/api/v1/orders"

class SCMapsAPIService:
    """
    Service client untuk mengonsumsi API Retail Orders dari SC MAPS Infranexia.
    """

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
    def fetch_activations(api_key=SCMAPS_API_KEY) -> list:
        """
        Mengambil daftar order aktivasi (Pasang Baru) dari API SC MAPS.
        """
        url = f"{BASE_URL}/activations?api_key={api_key}"
        headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}
        try:
            resp = requests.get(url, headers=headers, timeout=15, verify=False)
            items = SCMapsAPIService._parse_api_response(resp)
            if items:
                return items
            logger.warning(f"[SCMAPS API] Activations empty or status code: {resp.status_code}")
        except Exception as e:
            logger.error(f"[SCMAPS API] Gagal mengambil data Activations: {e}")
        return []

    @staticmethod
    def fetch_modifications(api_key=SCMAPS_API_KEY) -> list:
        """
        Mengambil daftar order modifikasi (Upgrade/Downgrade) dari API SC MAPS.
        """
        url = f"{BASE_URL}/modifications?api_key={api_key}"
        headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}
        try:
            resp = requests.get(url, headers=headers, timeout=15, verify=False)
            items = SCMapsAPIService._parse_api_response(resp)
            if items:
                return items
            logger.warning(f"[SCMAPS API] Modifications empty or status code: {resp.status_code}")
        except Exception as e:
            logger.error(f"[SCMAPS API] Gagal mengambil data Modifications: {e}")
        return []

    @staticmethod
    def fetch_deactivations(api_key=SCMAPS_API_KEY) -> list:
        """
        Mengambil daftar order deaktivasi (Cabut/Churn) dari API SC MAPS.
        """
        url = f"{BASE_URL}/deactivations?api_key={api_key}"
        headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}
        try:
            resp = requests.get(url, headers=headers, timeout=15, verify=False)
            items = SCMapsAPIService._parse_api_response(resp)
            if items:
                return items
            logger.warning(f"[SCMAPS API] Deactivations empty or status code: {resp.status_code}")
        except Exception as e:
            logger.error(f"[SCMAPS API] Gagal mengambil data Deactivations: {e}")
        return []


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

        return {
            "activations": activations_map,
            "modifications": modifications_map,
            "deactivations": deactivations_map,
            "stats": {
                "total_activations": len(activations_map),
                "total_modifications": len(modifications_map),
                "total_deactivations": len(deactivations_map),
                "is_connected": is_connected
            }
        }
