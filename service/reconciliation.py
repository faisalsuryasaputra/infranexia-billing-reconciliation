# service/reconciliation.py
# ==============================================================================
# CLEAN ARCHITECTURE: LAYER 2 - SERVICE LAYER (CORE RECONCILIATION USE CASE)
# ==============================================================================
# File ini memuat alur bisnis utama (Core Use Case) rekonsiliasi data penagihan.
# Kini menggunakan logika Rolling Pipeline terintegrasi (Rule Engine, Proteksi).
# ==============================================================================

import os
import re
import zipfile
import pandas as pd
from datetime import datetime
from openpyxl import Workbook

from domain.constants import (
    TARGET_OLO_SHORT_NAMES, get_olo_area, get_olo_info, parse_national_area,
    KET_TETAP, KET_UPDATE, KET_OTC_DIABAIKAN,
    KET_INDIKASI_CABUT, KET_INDIKASI_HILANG, KET_PASANG_BARU,
)
from infrastructure.excel_reader import load_master_xlsx, load_raw
from infrastructure.rolling_writer import (
    build_rolling_olo_sheet,
    build_summary_tif4_sheet,
    build_churn_sheet,
    build_catatan_sheet,
)
from infrastructure.doc_generator import generate_all_olo_docs, BA_TEMPLATES_DIR

def _norm_noint(val) -> str:
    """Normalisasi NO_INTERNET: strip spasi, hapus trailing .0, jadikan string."""
    if val is None:
        return ""
    s = str(val).strip()
    if s.endswith(".0"):
        s = s[:-2]
    if s in ("nan", "None", "<NA>", ""):
        return ""
    return s


def _safe_num(val) -> float:
    try:
        return float(val) if val not in (None, "") else 0.0
    except (ValueError, TypeError):
        return 0.0


def _build_alamat_from_raw(row: pd.Series) -> str:
    """Rekonstruksi ALAMAT best-effort dari kolom data mentah."""
    parts = []
    for col in ("CUSTOMER NAME",):
        v = str(row.get(col, "")).strip()
        if v and v not in ("nan", "None"):
            parts.append(v)
    phone = str(row.get("PHONE", "")).strip()
    if phone and phone not in ("nan", "None"):
        parts.append(phone)
    lat = str(row.get("LATITUDE", "")).strip()
    lon = str(row.get("LONGITUDE", "")).strip()
    if lat and lon and lat not in ("nan", "None") and lon not in ("nan", "None"):
        parts.append(f"Tikor: {lat},{lon}")
    district = str(row.get("DISTRICT", "")).strip()
    if district and district not in ("nan", "None"):
        parts.append(district)
    bw = str(row.get("BW", "")).strip()
    if bw and bw not in ("nan", "None"):
        parts.append(f"{bw}M")
    host = str(row.get("HOST", "")).strip()
    if host and host not in ("nan", "None"):
        parts.append(f"ODP: {host}")
    return " | ".join(parts)


def _map_raw_row_to_record(raw_row: pd.Series, olo_short: str) -> dict:
    """Petakan kolom data mentah ke dict standar."""
    tgl_ps = raw_row.get("TANGGAL PS")
    if pd.notna(tgl_ps):
        try:
            tgl_ps = pd.to_datetime(tgl_ps).to_pydatetime()
        except Exception:
            tgl_ps = None
    else:
        tgl_ps = None

    bulan = ""
    if isinstance(tgl_ps, datetime):
        bulan = tgl_ps.strftime("%Y%m")

    no_internet = _norm_noint(raw_row.get("NO INTERNET", ""))
    sid = _norm_noint(raw_row.get("SID", ""))

    return {
        "OLO":              olo_short,
        "NO_ORDER":         str(raw_row.get("EXTERNAL ID", "")).strip(),
        "LAYANAN":          str(raw_row.get("PAKET", "")).strip(),
        "BW_MBPS":          None,
        "OTC":              _safe_num(raw_row.get("BIAYA AKTIVASI", 0)),
        "MRC":              _safe_num(raw_row.get("BIAYA BERLANGGANAN", 0)),
        "SID":              sid,
        "NO_INTERNET":      no_internet,
        "TANGGAL_AKTIVASI": tgl_ps,
        "TAGIHAN_OTC":      _safe_num(raw_row.get("BILL OTC", 0)),
        "RECURRING_RAPEL":  _safe_num(raw_row.get("BILL MRC/PRORATED", 0)),
        "ADD_ON":           0.0,
        "SUB_TOTAL":        _safe_num(raw_row.get("NILAI TAGIHAN", 0)),
        "LOKASI":           str(raw_row.get("DISTRICT", "")).strip(),
        "ALAMAT":           _build_alamat_from_raw(raw_row),
        "BULAN":            bulan,
        "KETERANGAN":       "",
        # metadata untuk rule engine (tidak masuk output final)
        "_nilai_tagihan":   _safe_num(raw_row.get("NILAI TAGIHAN", 0)),
        "_bill_otc":        _safe_num(raw_row.get("BILL OTC", 0)),
        "_raw_layanan":     str(raw_row.get("PAKET", "")).strip(),
        "_raw_mrc":         _safe_num(raw_row.get("BIAYA BERLANGGANAN", 0)),
    }


# ─────────────────────────────────────────────────────────
#  MAIN SERVICE CLASS
# ─────────────────────────────────────────────────────────

class ReconciliationService:
    """
    Service pipeline rekonsiliasi billing TIF-4 dengan Rule Engine (eks Rolling Pipeline).
    """

    @staticmethod
    def load_master(master_path: str) -> dict:
        """
        Baca file Master (format TIF-4 per-OLO sheet) dan normalisasi seluruh NO_INTERNET.
        Return: dict[olo_short → dict[no_internet → row_dict]]
        """
        raw = load_master_xlsx(master_path)
        normalized = {}
        for short, pool in raw.items():
            norm_pool = {}
            for key, val in pool.items():
                nk = _norm_noint(key)
                if nk:
                    norm_pool[nk] = val
            if norm_pool:
                normalized[short.upper()] = norm_pool
        return normalized

    # ----------------------------------------------------------
    #  STEP 2: Load & Filter Raw
    # ----------------------------------------------------------
    @staticmethod
    def load_and_filter_raw(raw_path: str) -> dict:
        """
        Baca file mentah, filter 10 OLO target, dedup NO_INTERNET (simpan TANGGAL PS terbaru).
        Return: dict[olo_short → pd.DataFrame] (1 row per NO_INTERNET)
        """
        df = load_raw(raw_path)
        if df.empty or "OLO" not in df.columns:
            return {}

        # Normalisasi NO INTERNET
        if "NO INTERNET" in df.columns:
            df["_no_int_norm"] = df["NO INTERNET"].astype(str).apply(_norm_noint)
        else:
            df["_no_int_norm"] = ""

        # Parse tanggal PS untuk sorting dedup
        df["_tgl_ps_dt"] = pd.to_datetime(df.get("TANGGAL PS", pd.NaT), errors="coerce")

        result = {}
        for olo_short in TARGET_OLO_SHORT_NAMES:
            mask = df["OLO"].astype(str).str.upper().str.strip() == olo_short.upper()
            df_olo = df[mask].copy()
            if df_olo.empty:
                result[olo_short] = pd.DataFrame()
                continue

            # Dedup: simpan baris TANGGAL PS terbaru per NO_INTERNET
            df_olo = df_olo.sort_values("_tgl_ps_dt", ascending=False)
            df_olo = df_olo.drop_duplicates(subset=["_no_int_norm"], keep="first")
            df_olo = df_olo.set_index("_no_int_norm", drop=False)
            result[olo_short] = df_olo

        return result

    # ----------------------------------------------------------
    #  STEP 3: Rule Engine
    # ----------------------------------------------------------
    @staticmethod
    def run_rule_engine(master_pool: dict, raw_pool: dict, use_api_crosscheck: bool = True) -> dict:
        """
        Jalankan rule engine untuk semua OLO dengan cross-checking data SC MAPS API.

        Return:
            dict: {
                olo_short: {
                    "existing":  [list of row_dict],   # Tabel A
                    "baru":      [list of row_dict],   # Tabel B
                    "churn":     [list of row_dict],   # Pelanggan Cabut (Rule D)
                    "stats":     dict                  # ringkasan per kategori
                }
            }
        """
        api_data = {}
        if use_api_crosscheck:
            try:
                from service.scmaps_api_service import SCMapsAPIService
                api_data = SCMapsAPIService.get_api_baseline_maps()
            except Exception as e:
                print(f"[RECONCILIATION] Warning: Gagal fetch API crosscheck: {e}")

        api_act = api_data.get("activations", {})
        api_mod = api_data.get("modifications", {})
        api_deact = api_data.get("deactivations", {})

        result = {}

        for olo_short in sorted(set(master_pool.keys()) | set(raw_pool.keys())):
            master = dict(master_pool.get(olo_short, {}))   # shallow copy agar bisa di-mutate
            raw_df = raw_pool.get(olo_short, pd.DataFrame())

            existing_rows = []
            baru_rows     = []
            churn_rows    = []
            stats = {
                "tetap": 0, "update": 0, "otc_diabaikan": 0,
                "indikasi_cabut": 0, "indikasi_hilang": 0,
                "pasang_baru": 0, "churn_eksekusi": 0,
                "upgrade": 0, "downgrade": 0,
                "api_deact_alert": 0,
            }

            raw_keys = set()
            if not raw_df.empty and "_no_int_norm" in raw_df.columns:
                raw_keys = set(raw_df.index.tolist())

            # ── RULE D: Eksekusi Churn (PERTAMA, sebelum kategorisasi lain) ─────
            churn_candidates = [
                nk for nk, mrow in master.items()
                if str(mrow.get("KETERANGAN", "")).strip() == KET_INDIKASI_CABUT or nk in api_deact
            ]
            for nk in churn_candidates:
                if nk not in master:
                    continue
                mrow = master.pop(nk)
                churn_entry = {**mrow, "OLO": olo_short, "KETERANGAN_CHURN": "Eksekusi Churn dari bulan lalu"}
                
                if nk in api_deact:
                    ext_id = api_deact[nk].get("external_id", "")
                    churn_entry["KETERANGAN_CHURN"] = f"Deaktivasi Resmi SC MAPS API ({ext_id})" if ext_id else "Deaktivasi Resmi SC MAPS API"

                # Cek apakah mentah bulan ini masih ada tagihan > 0
                if nk in raw_keys:
                    try:
                        rrow = raw_df.loc[nk]
                        nilai = _safe_num(rrow.get("NILAI TAGIHAN", 0))
                        if nilai > 0:
                            churn_entry["PERHATIAN"] = (
                                f"PERHATIAN: MASIH ADA DI DATA MENTAH dengan tagihan Rp {nilai:,.0f}. "
                                "Tetap di-churn sesuai Rule D / Deaktivasi API. Mohon CEK MANUAL."
                            )
                    except Exception:
                        pass
                churn_rows.append(churn_entry)
                stats["churn_eksekusi"] += 1

            # ── Kategorisasi Utama ─────────────────────────────────────────────
            all_keys = set(master.keys()) | raw_keys

            for nk in all_keys:
                in_master = nk in master
                in_raw    = nk in raw_keys

                # Ambil data raw
                raw_row = None
                raw_nilai = 0.0
                raw_bill_otc = 0.0
                raw_mrc = 0.0
                raw_bill_prorate = 0.0
                if in_raw:
                    try:
                        raw_row_pd = raw_df.loc[nk]
                        raw_nilai        = _safe_num(raw_row_pd.get("NILAI TAGIHAN", 0))
                        raw_bill_otc     = _safe_num(raw_row_pd.get("BILL OTC", 0))
                        raw_bill_prorate = _safe_num(raw_row_pd.get("BILL MRC/PRORATED", 0))
                        raw_mrc          = _safe_num(raw_row_pd.get("BIAYA BERLANGGANAN", 0))
                        raw_row = _map_raw_row_to_record(raw_row_pd, olo_short)
                    except Exception:
                        in_raw = False

                # ── TABEL B — Pasang Baru (Add Order / AO) ────────────────────
                if not in_master and in_raw:
                    rec = dict(raw_row)
                    rec["TAGIHAN_OTC"]     = raw_bill_otc
                    # Pada bulan pasang baru, gunakan nilai tagihan prorata jika tersedia, fallback ke MRC
                    rec["RECURRING_RAPEL"] = raw_bill_prorate if raw_bill_prorate > 0 else raw_mrc
                    rec["SUB_TOTAL"]       = rec["TAGIHAN_OTC"] + rec["RECURRING_RAPEL"]
                    
                    ket_suffix = ""
                    if nk in api_act:
                        act_order = api_act[nk].get("external_id", "")
                        ket_suffix = f" (Validated via SC MAPS API: {act_order})" if act_order else " (Validated via SC MAPS API)"
                    
                    rec["KETERANGAN"]      = KET_PASANG_BARU + ket_suffix
                    baru_rows.append(rec)
                    stats["pasang_baru"] += 1
                    continue

                # ── TABEL A — Existing ─────────────────────────────────────────
                if in_master and in_raw and raw_nilai > 0:
                    mrow = master[nk]
                    master_layanan = str(mrow.get("LAYANAN", "")).strip()
                    master_mrc     = _safe_num(mrow.get("MRC", 0))
                    raw_layanan    = str(raw_row.get("_raw_layanan", "")).strip()
                    was_new_last_month = (str(mrow.get("SECTION", "")).upper() == "B") or (KET_PASANG_BARU in str(mrow.get("KETERANGAN", "")))

                    # Tentukan status Tetap vs Update
                    if raw_layanan == master_layanan and abs(raw_mrc - master_mrc) < 1:
                        base_ket = KET_TETAP
                        stats["tetap"] += 1
                    else:
                        base_ket = KET_UPDATE
                        stats["update"] += 1
                        if raw_mrc > master_mrc:
                            stats["upgrade"] += 1
                        elif raw_mrc < master_mrc:
                            stats["downgrade"] += 1

                    rec = dict(raw_row)

                    # Cross-check Modifications API
                    api_mod_tag = ""
                    if nk in api_mod:
                        mod_order = api_mod[nk].get("external_id", "")
                        api_mod_tag = f" [Modifikasi API: {mod_order}]" if mod_order else " [Modifikasi API]"

                    # Cross-check Deactivations API Alert
                    if nk in api_deact:
                        ext_id = api_deact[nk].get("external_id", "")
                        rec["PERHATIAN"] = f"PERHATIAN: MASIH DITAGIH (Rp {raw_nilai:,.0f}) tetapi status DEAKTIVASI di SC MAPS API ({ext_id})"
                        stats["api_deact_alert"] += 1

                    # Logika Tagihan Existing (termasuk yang bulan lalu adalah Pasang Baru):
                    # 1. TAGIHAN_OTC di-nolkan (0.0) karena OTC hanya ditagih di bulan aktivasi awal
                    # 2. RECURRING_RAPEL menjadi tarif flat bulanan penuh (raw_mrc), bukan harga prorate bulan lalu
                    # 3. SUB_TOTAL menjadi sama dengan raw_mrc flat
                    rec["TAGIHAN_OTC"]     = 0.0
                    rec["RECURRING_RAPEL"] = raw_mrc
                    rec["SUB_TOTAL"]       = raw_mrc

                    if raw_bill_otc > 0 and not was_new_last_month:
                        rec["KETERANGAN"] = base_ket + KET_OTC_DIABAIKAN + api_mod_tag
                        stats["otc_diabaikan"] += 1
                    else:
                        rec["KETERANGAN"] = base_ket + api_mod_tag

                    # Bersihkan metadata internal
                    for k in ["_nilai_tagihan","_bill_otc","_raw_layanan","_raw_mrc"]:
                        rec.pop(k, None)
                    existing_rows.append(rec)
                    continue

                # ── Proteksi Harga 0 ──────────────────────────────────────────
                if in_master and in_raw and raw_nilai == 0:
                    mrow = master[nk]
                    rec = dict(mrow)
                    rec["TAGIHAN_OTC"]     = 0.0
                    master_mrc             = _safe_num(mrow.get("MRC", 0))
                    rec["RECURRING_RAPEL"] = master_mrc
                    rec["SUB_TOTAL"]       = master_mrc
                    rec["KETERANGAN"]      = KET_INDIKASI_CABUT
                    rec.setdefault("OLO", olo_short)
                    existing_rows.append(rec)
                    stats["indikasi_cabut"] += 1
                    continue

                # ── Proteksi Data Hilang ───────────────────────────────────────
                if in_master and not in_raw:
                    mrow = master[nk]
                    rec = dict(mrow)
                    rec["TAGIHAN_OTC"]     = 0.0
                    master_mrc             = _safe_num(mrow.get("MRC", 0))
                    rec["RECURRING_RAPEL"] = master_mrc
                    rec["SUB_TOTAL"]       = master_mrc
                    rec["KETERANGAN"]      = KET_INDIKASI_HILANG
                    rec.setdefault("OLO", olo_short)
                    existing_rows.append(rec)
                    stats["indikasi_hilang"] += 1
                    continue

            result[olo_short] = {
                "existing": existing_rows,
                "baru":     baru_rows,
                "churn":    churn_rows,
                "stats":    stats,
            }

        return result


    @staticmethod
    def parse_adjustment_data(adjustment_data=None, adjustment_file=None) -> dict:
        """
        Mem-parsing baris data adjustment dari payload JSON atau file Excel yang diunggah,
        lalu mengelompokkannya per-OLO (short name).
        
        Return:
            dict: { olo_short: [list of row_dict] }
        """
        result = {}
        rows_to_process = []

        if adjustment_data:
            if isinstance(adjustment_data, str):
                try:
                    import json
                    adjustment_data = json.loads(adjustment_data)
                except Exception as e:
                    print(f"[ADJUSTMENT] Error parsing JSON adjustment_data: {e}")
                    adjustment_data = []
            if isinstance(adjustment_data, list):
                rows_to_process.extend(adjustment_data)

        if adjustment_file and os.path.exists(adjustment_file):
            try:
                import pandas as pd
                df_adj = pd.read_excel(adjustment_file)
                # Normalisasi nama kolom ke UPPERCASE
                df_adj.columns = [str(c).strip().upper().replace(" ", "_") for c in df_adj.columns]
                for _, r in df_adj.iterrows():
                    rows_to_process.append(r.to_dict())
            except Exception as e:
                print(f"[ADJUSTMENT] Error reading adjustment Excel file: {e}")

        for item in rows_to_process:
            if not isinstance(item, dict):
                continue
            raw_olo = str(item.get("OLO", item.get("MITRA_OLO", item.get("NAMA_OLO", "")))).strip()
            if not raw_olo:
                continue

            # Normalisasi nama OLO ke Short Name
            info = get_olo_info(raw_olo)
            olo_short = info["aliases"][0] if (info and info.get("aliases")) else raw_olo.upper().replace("PT ", "").replace("PT.", "").strip()

            def _n(v, default=0.0):
                try:
                    val = float(v)
                    return val if val == val else default # Check NaN
                except:
                    return default

            otc = _n(item.get("OTC", 0))
            mrc = _n(item.get("MRC", 0))
            tagihan_otc = _n(item.get("TAGIHAN_OTC", item.get("BILL_OTC", 0)))
            tagihan_mrc = _n(item.get("TAGIHAN_MRC", item.get("RECURRING_RAPEL", item.get("BILL_MRC", mrc))))
            add_on = _n(item.get("ADD_ON", 0))
            sub_total = _n(item.get("SUB_TOTAL", 0))
            if sub_total == 0:
                sub_total = tagihan_otc + tagihan_mrc + add_on

            tgl = item.get("TANGGAL_AKTIVASI")
            bulan = str(item.get("BULAN", "")).strip()

            rec = {
                "NO_ORDER": str(item.get("NO_ORDER", "")).strip(),
                "LAYANAN": str(item.get("LAYANAN", "Bitstream Standard")).strip(),
                "BW_MBPS": item.get("BW_MBPS", item.get("BANDWIDTH", 50)),
                "OTC": otc,
                "MRC": mrc,
                "SID": str(item.get("SID", "")).strip(),
                "NO_INTERNET": str(item.get("NO_INTERNET", item.get("NOMOR_INTERNET", ""))).strip(),
                "TANGGAL_AKTIVASI": tgl,
                "TAGIHAN_OTC": tagihan_otc,
                "RECURRING_RAPEL": tagihan_mrc,
                "ADD_ON": add_on,
                "SUB_TOTAL": sub_total,
                "LOKASI": str(item.get("LOKASI", "")).strip(),
                "ALAMAT": str(item.get("ALAMAT", "")).strip(),
                "BULAN": bulan or "Adjustment",
                "KETERANGAN": str(item.get("KETERANGAN", "Tabel C - Rapel/Adjustment")).strip(),
                "OLO": olo_short
            }

            if olo_short not in result:
                result[olo_short] = []
            result[olo_short].append(rec)

        return result

    # ----------------------------------------------------------
    #  STEP 4: Write Output Excel
    # ----------------------------------------------------------

    @staticmethod
    def process_reconciliation(raw_path, out_path, history_path=None, period_label="", alamat_lookup_file=None, templates_dir=None, generate_ba=True, adjustment_data=None, adjustment_file=None):
        if templates_dir is None:
            templates_dir = BA_TEMPLATES_DIR

        # 1. Master Pool dari SC MAPS Retail Orders API (Primary Master Baseline)
        api_master = {}
        try:
            from service.scmaps_api_service import SCMapsAPIService
            api_master = SCMapsAPIService.build_master_from_retail_orders()
        except Exception as e:
            print(f"[RECONCILIATION] Info: Gagal build master dari Retail Orders API: {e}")

        # 2. Master Pool dari History Excel (Rolling Month N-1 jika ada)
        excel_master = {}
        if history_path and os.path.exists(history_path):
            excel_master = ReconciliationService.load_master(history_path)
        else:
            default_template = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "history", "TIF_4 Januari 2026 - Template.xlsx")
            if os.path.exists(default_template):
                excel_master = ReconciliationService.load_master(default_template)

        # 3. Gabungkan: Retail Orders API sebagai MASTER UTAMA
        master_pool = {}
        for olo, pool in excel_master.items():
            master_pool[olo] = dict(pool)
            
        for olo, pool in api_master.items():
            if olo not in master_pool:
                master_pool[olo] = {}
            for inet, rec in pool.items():
                if inet in master_pool[olo]:
                    if rec.get("BW_MBPS"): master_pool[olo][inet]["BW_MBPS"] = rec["BW_MBPS"]
                    if rec.get("NO_ORDER"): master_pool[olo][inet]["NO_ORDER"] = rec["NO_ORDER"]
                    if rec.get("LAYANAN"): master_pool[olo][inet]["LAYANAN"] = rec["LAYANAN"]
                    if rec.get("ALAMAT"): master_pool[olo][inet]["ALAMAT"] = rec["ALAMAT"]
                    if rec.get("LOKASI"): master_pool[olo][inet]["LOKASI"] = rec["LOKASI"]
                    if rec.get("KETERANGAN"): master_pool[olo][inet]["KETERANGAN"] = rec["KETERANGAN"]
                    master_pool[olo][inet]["_source"] = "SC_MAPS_RETAIL_ORDERS"
                else:
                    master_pool[olo][inet] = rec

        if isinstance(raw_path, list):
            raw_pool = {}
            for p in raw_path:
                rp = ReconciliationService.load_and_filter_raw(p)
                for k, v in rp.items():
                    if k not in raw_pool:
                        raw_pool[k] = v
                    else:
                        import pandas as pd
                        raw_pool[k] = pd.concat([raw_pool[k], v]).drop_duplicates(subset=["_no_int_norm"], keep="first")
        else:
            raw_pool = ReconciliationService.load_and_filter_raw(raw_path)

        engine_result = ReconciliationService.run_rule_engine(master_pool, raw_pool)

        # Injeksi Data Adjustment (Tabel C)
        adj_map = ReconciliationService.parse_adjustment_data(adjustment_data=adjustment_data, adjustment_file=adjustment_file)
        for adj_olo, adj_rows in adj_map.items():
            if adj_olo in engine_result:
                engine_result[adj_olo]["adjustment"] = adj_rows
            else:
                engine_result[adj_olo] = {
                    "existing": [],
                    "baru": [],
                    "adjustment": adj_rows,
                    "churn": [],
                    "stats": {"tetap": 0, "update": 0, "pasang_baru": 0, "churn_eksekusi": 0, "indikasi_cabut": 0, "indikasi_hilang": 0}
                }

        out_dir = os.path.dirname(out_path)
        wb = Workbook()
        wb.remove(wb.active)

        summary_rows  = []
        all_churn_rows = []
        files_to_zip = []
        total_hasil = 0

        for olo_short in sorted(engine_result.keys()):
            olo_data = engine_result.get(olo_short, {})
            existing   = olo_data.get("existing", [])
            baru       = olo_data.get("baru", [])
            adjustment = olo_data.get("adjustment", [])
            churn      = olo_data.get("churn", [])
            stats      = olo_data.get("stats", {})

            sub_a = sum(_safe_num(r.get("SUB_TOTAL", 0)) for r in existing)
            sub_b = sum(_safe_num(r.get("SUB_TOTAL", 0)) for r in baru)
            sub_c = sum(_safe_num(r.get("SUB_TOTAL", 0)) for r in adjustment)
            total_hasil += sub_a + sub_b + sub_c

            info = build_rolling_olo_sheet(wb, olo_short, existing, baru, period_label, adjustment_rows=adjustment)
            info["olo"] = str(olo_short)
            
            # Deteksi Area Nasional Otomatis dari JMS / No Internet / Master
            detected_area = "-"
            for r_cand in (existing + baru + adjustment):
                cand_area = parse_national_area(r_cand.get("NO_ORDER"), r_cand.get("NO_INTERNET"), olo_short)
                if cand_area and cand_area != "-":
                    detected_area = cand_area
                    break
            if detected_area == "-":
                detected_area = get_olo_area(str(olo_short))

            info["area"] = detected_area
            info["subtotal_a"] = float(sub_a)
            info["subtotal_b"] = float(sub_b)
            info["subtotal_c"] = float(sub_c)
            info["total_tagihan"] = float(sub_a + sub_b + sub_c)
            info["total_billing"] = float(sub_a + sub_b + sub_c)
            info["churn_eksekusi"] = stats.get("churn_eksekusi", len(churn))
            info["deactivate_asli"] = stats.get("churn_eksekusi", len(churn))
            info["indikasi_hilang"] = stats.get("indikasi_hilang", 0) + stats.get("indikasi_cabut", 0)
            info["dropped"] = stats.get("indikasi_cabut", 0) + stats.get("indikasi_hilang", 0) + stats.get("churn_eksekusi", 0)
            info["record_ao"] = info.get("record_baru", 0)
            info["record_existing"] = info.get("record_existing", 0)
            info["record_adjustment"] = info.get("record_adjustment", len(adjustment))
            info["upgrade"] = stats.get("upgrade", 0)
            info["downgrade"] = stats.get("downgrade", 0)
            info["deactivate"] = info["dropped"]
            
            summary_rows.append(info)
            
            for c in churn:
                c_copy = dict(c)
                c_copy["OLO"] = olo_short
                all_churn_rows.append(c_copy)
                
            if generate_ba and get_olo_area(str(olo_short)) == "KALIMANTAN":
                import pandas as pd
                df_a = pd.DataFrame(existing)
                df_b = pd.DataFrame(baru)
                df_c = pd.DataFrame(adjustment)
                dfs_to_concat = []
                if not df_a.empty:
                    df_a["TIPE LAYANAN"] = "Layanan Existing"
                    dfs_to_concat.append(df_a)
                if not df_b.empty:
                    df_b["TIPE LAYANAN"] = "Layanan Baru"
                    dfs_to_concat.append(df_b)
                if not df_c.empty:
                    df_c["TIPE LAYANAN"] = "Rapel Adjustment"
                    dfs_to_concat.append(df_c)
                df_olo = pd.concat(dfs_to_concat, ignore_index=True) if dfs_to_concat else pd.DataFrame()
                
                if not df_olo.empty:
                    docs = generate_all_olo_docs(df_olo, period_label, out_dir, templates_dir, alamat_lookup_file)
                    files_to_zip.extend(docs)

        build_summary_tif4_sheet(wb, summary_rows, period_label)
        build_churn_sheet(wb, all_churn_rows)
        build_catatan_sheet(wb, period_label=period_label)
        
        if not generate_ba and out_path.endswith(".xlsx"):
            wb.save(out_path)
        else:
            excel_filename = "Hasil_TIF4_Olah.xlsx"
            temp_xlsx = os.path.join(out_dir, excel_filename)
            wb.save(temp_xlsx)
            files_to_zip.append(temp_xlsx)

            zip_out_path = out_path if out_path.endswith(".zip") else out_path.replace(".xlsx", ".zip")
            with zipfile.ZipFile(zip_out_path, "w") as zf:
                for fpath in files_to_zip:
                    if os.path.exists(fpath):
                        zf.write(fpath, os.path.basename(fpath))

            for fpath in files_to_zip:
                try: os.remove(fpath)
                except: pass

        return {
            "total_mentah": float(total_hasil),
            "total_setelah_dedup": float(total_hasil),
            "total_hasil": float(total_hasil),
            "per_olo": summary_rows,
        }


    @staticmethod
    def generate_ba_for_report(excel_path, selected_olos=None, period_label="", alamat_lookup_file=None, templates_dir=None, out_dir=None, output_basename=None):
        """
        Use case khusus Tahap 2: Pembuatan dokumen Berita Acara (BA) secara mandiri dari file Excel/ZIP existing.
        
        Cara Kerja (Junior Programmer Workflow):
        1. Mengecek apakah input berupa file .zip. Jika ya, ekstrak terlebih dahulu untuk mengambil file .xlsx hasil rekonsiliasi.
        2. Membaca daftar worksheet dalam file Excel.
        3. Memfilter agar BA hanya dihasilkan untuk OLO yang dipilih oleh user (selected_olos).
        4. Memanggil generate_all_olo_docs() untuk mencetak file .docx dan .pdf.
        5. Mengemas seluruh file BA yang dihasilkan ke dalam arsip ZIP ("BA_TIF4_Selected.zip").
        6. Membersihkan file sementara dan mengembalikan path file ZIP.
        
        Parameter:
            excel_path (str): Path ke file hasil rekonsiliasi (.xlsx atau .zip).
            selected_olos (Optional[List[str]]): Daftar OLO spesifik yang ingin dibuatkan BA.
            period_label (str): Label periode penagihan.
            alamat_lookup_file (Optional[str]): Path file referensi alamat.
            templates_dir (Optional[str]): Path folder template.
            out_dir (Optional[str]): Path output direktori.
            output_basename (Optional[str]): Nama dasar sumber (mis. 'Hasil_TIF4_Januari_2026')
                untuk penamaan ZIP; default diambil dari nama excel_path.
        
        Return:
            str: Path lengkap menuju arsip ZIP yang berisi dokumen BA.
        """
        import tempfile, shutil
        import openpyxl
        from domain.constants import load_dynamic_olo_list, get_olo_info

        # Siapkan folder default template dan direktori output
        if templates_dir is None:
            templates_dir = BA_TEMPLATES_DIR
        if out_dir is None:
            out_dir = os.path.dirname(excel_path) or "/tmp"

        if isinstance(excel_path, (list, tuple)):
            if not excel_path:
                raise ValueError("Daftar file Excel kosong.")
            excel_path = excel_path[0]

        target_xlsx = excel_path
        tmp_extract_dir = None

        # Jika file sumber berupa .zip, ambil hanya berkas .xlsx pertama (tanpa extractall
        # agar entri berbahaya seperti '../x' di dalam ZIP tidak ditulis ke luar folder temp)
        if str(excel_path).lower().endswith(".zip") and zipfile.is_zipfile(excel_path):
            tmp_extract_dir = tempfile.mkdtemp()
            with zipfile.ZipFile(excel_path, "r") as zf:
                member = next(
                    (n for n in zf.namelist()
                     if n.lower().endswith(".xlsx") and not os.path.basename(n).startswith("~$")),
                    None,
                )
                if member is None:
                    shutil.rmtree(tmp_extract_dir, ignore_errors=True)
                    raise ValueError("Arsip ZIP tidak berisi file Excel hasil rekonsiliasi.")
                target_xlsx = os.path.join(tmp_extract_dir, os.path.basename(member))
                with zf.open(member) as src, open(target_xlsx, "wb") as dst:
                    shutil.copyfileobj(src, dst)

        # Buka workbook SEKALI (sebelumnya dibuka ulang untuk setiap OLO)
        wb_open = openpyxl.load_workbook(target_xlsx, data_only=True, read_only=False)
        sheet_names = wb_open.sheetnames

        # Tentukan daftar mitra yang diproses (semua OLO yang dipilih, baik Kalimantan maupun KTI)
        if not selected_olos:
            target_olos = [o["name"].upper().strip() for o in load_dynamic_olo_list()]
        else:
            target_olos = [o.upper().strip() for o in selected_olos]

        docs_generated = []
        for olo in target_olos:
            matching_sheet = None
            info = get_olo_info(olo)
            aliases = [a.upper().strip() for a in info.get("aliases", [])]
            olo_name_upper = olo.upper().strip()
            
            # Cari nama worksheet Excel yang cocok dengan OLO (bisa berupa nama asli atau alias)
            for sname in sheet_names:
                sname_upper = sname.upper().strip()
                sname_clean = sname_upper.replace("TIF-4 ", "").strip()
                
                if (sname_upper == olo_name_upper or 
                    sname_clean == olo_name_upper or 
                    olo_name_upper in sname_upper or 
                    sname_clean in olo_name_upper or
                    any(alias == sname_clean or alias in sname_clean or sname_clean in alias for alias in aliases)):
                    matching_sheet = sname
                    break
            
            if matching_sheet:
                try:
                    ws_open = wb_open[matching_sheet]
                    
                    rows = []
                    current_section = 'Layanan Existing'
                    headers = ['NO', 'NO_ORDER', 'LAYANAN', 'BW_MBPS', 'OTC', 'MRC', 'SID', 'NO_INTERNET', 'TANGGAL_AKTIVASI', 'TAGIHAN_OTC', 'RECURRING_RAPEL', 'ADD_ON', 'SUB_TOTAL', 'LOKASI', 'ALAMAT', 'BULAN', 'KETERANGAN']

                    for r in range(1, ws_open.max_row + 1):
                        val_a = ws_open.cell(r, 1).value
                        val_b = ws_open.cell(r, 2).value
                        
                        if val_a:
                            val_a_str = str(val_a).strip().upper()
                            if val_a_str.startswith('A.') and ('LAYANAN' in val_a_str or 'EXISTING' in val_a_str):
                                current_section = 'Layanan Existing'
                                continue
                            elif val_a_str.startswith('B.') and ('PENAMBAHAN' in val_a_str or 'LAYANAN' in val_a_str or 'BARU' in val_a_str):
                                current_section = 'Layanan Baru'
                                continue
                                
                        if val_b:
                            val_b_str = str(val_b).strip()
                            if val_b_str.upper() in ['NO_ORDER', 'NO ORDER', 'JUMAH', 'JUMLAH', 'TOTAL', 'SUBTOTAL', 'SUB_TOTAL']:
                                continue
                            if 'TOTAL' in val_b_str.upper() or 'SUBTOTAL' in val_b_str.upper() or 'JUMLAH' in val_b_str.upper():
                                continue
                                
                        # Pastikan kolom NO adalah angka
                        try:
                            int(float(str(val_a)))
                        except Exception:
                            continue
                            
                        if not val_b and not ws_open.cell(r, 7).value:
                            continue
                            
                        row_dict = {}
                        for idx, h in enumerate(headers):
                            row_dict[h] = ws_open.cell(r, idx + 1).value
                        row_dict['TIPE LAYANAN'] = current_section
                        row_dict['OLO'] = olo
                        rows.append(row_dict)
                    
                    df_olo = pd.DataFrame(rows)
                    if not df_olo.empty:
                        # Cetak dokumen Word & PDF Berita Acara
                        docs = generate_all_olo_docs(df_olo, period_label, out_dir, templates_dir, alamat_lookup_file)
                        docs_generated.extend(docs)
                except Exception as e:
                    print(f"Gagal generate doc untuk OLO {olo}: {e}")

        wb_open.close()

        # Kemas seluruh dokumen yang terbuat ke dalam ZIP (Excel Hasil Olah + Word + PDF)
        base_name = output_basename or os.path.splitext(os.path.basename(excel_path))[0]
        if base_name and base_name not in ["BA_TIF4_Selected", "Hasil_TIF4_Olah"]:
            clean_name = re.sub(r"^(Hasil_TIF4_|Hasil_Rekon_TIF4_|Paket_BA_)+", "", base_name)
            clean_name = re.sub(r"[^A-Za-z0-9_\-]+", "_", clean_name).strip("_") or "TIF4"
            zip_filename = f"Paket_BA_{clean_name}.zip"
        else:
            zip_filename = "BA_TIF4_Selected.zip"

        zip_out_path = os.path.join(out_dir, zip_filename)
        with zipfile.ZipFile(zip_out_path, "w") as zf:
            # 1. Masukkan file Excel Hasil Olah ke dalam ZIP
            if target_xlsx and os.path.exists(target_xlsx):
                excel_arcname = os.path.basename(target_xlsx)
                if base_name and base_name not in ["BA_TIF4_Selected", "Hasil_TIF4_Olah"] and base_name.startswith("Hasil_"):
                    excel_arcname = f"{base_name}.xlsx"
                elif excel_arcname.startswith(("ba_input", "raw_")):
                    excel_arcname = "Hasil_TIF4_Olah.xlsx"
                zf.write(target_xlsx, excel_arcname)

            # 2. Masukkan seluruh dokumen Word (.docx) & PDF (.pdf)
            for fpath in docs_generated:
                if os.path.exists(fpath):
                    zf.write(fpath, os.path.basename(fpath))

        # Bersihkan file .docx dan .pdf lepasan setelah di-ZIP
        for fpath in docs_generated:
            try:
                os.remove(fpath)
            except Exception:
                pass
        # Hapus direktori sementara ekstraksi jika ada
        if tmp_extract_dir and os.path.exists(tmp_extract_dir):
            shutil.rmtree(tmp_extract_dir, ignore_errors=True)

        return zip_out_path


