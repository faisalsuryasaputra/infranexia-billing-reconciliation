# service/analytics_service.py
# Clean Architecture: Layer 2 - Application / Service Layer
import os
import re
import json
from domain.constants import get_olo_area

def cleanup_orphaned_history_json(static_folder: str):
    """
    Otomatis membersihkan file metadata .json di static/history jika file utama (.xlsx / .zip)
    sudah pernah terhapus oleh user sebelumnya.
    """
    try:
        history_dir = os.path.join(static_folder, 'history')
        if not os.path.exists(history_dir):
            return
            
        for fname in os.listdir(history_dir):
            if fname.startswith("Hasil_TIF4_") and fname.endswith(".json"):
                base_name = fname[:-5]
                xlsx_path = os.path.join(history_dir, f"{base_name}.xlsx")
                zip_path = os.path.join(history_dir, f"{base_name}.zip")
                
                if not os.path.exists(xlsx_path) and not os.path.exists(zip_path):
                    try:
                        os.remove(os.path.join(history_dir, fname))
                        print(f"[Cleanup] Otomatis menghapus file metadata orphan: {fname}")
                    except Exception as e:
                        print(f"Gagal menghapus orphan {fname}: {e}")
    except Exception as e:
        print(f"Error pada cleanup_orphaned_history_json: {e}")


def get_live_analytics_data(static_folder: str = None):
    """
    Mengagregasi seluruh arsip metadata JSON dari database
    untuk ditampilkan pada Dashboard Live Analytics TIF-4 secara real-time.
    """
    from infrastructure.models import HistoryReport
    from domain.constants import get_olo_area
    
    months_map = {"januari": 1, "februari": 2, "maret": 3, "april": 4, "mei": 5, "juni": 6, "juli": 7, "agustus": 8, "september": 9, "oktober": 10, "november": 11, "desember": 12}
    months_title = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
    periods = []

    reports = HistoryReport.query.filter(HistoryReport.file_type == 'xlsx', HistoryReport.summary_data != None).all()
    for r in reports:
        data = r.summary_data
        if not data: continue
        
        raw_label = r.period_label or r.filename.replace("Hasil_TIF4_", "").replace(".json", "").replace(".xlsx", "").replace("_", " ")
        m_num = 0
        y_num = 0
        found_month_name = None
        found_year_str = None
        
        # Check filename first (e.g. Hasil_TIF4_Februari_2026.xlsx -> Februari 2026)
        fn_clean = r.filename.replace(".xlsx", "").replace(".json", "").replace(".zip", "")
        fn_parts = re.sub(r'^(Hasil_TIF4_|TIF4_|Laporan_|BA_)', '', fn_clean, flags=re.IGNORECASE).replace("_", " ").split()
        for p in fn_parts:
            p_low = p.lower()
            if p_low in months_map:
                m_num = months_map[p_low]
                found_month_name = months_title[m_num - 1]
            elif p.isdigit() and len(p) == 4:
                y_num = int(p)
                found_year_str = p
                
        if not found_month_name and raw_label:
            if "USAGE" in raw_label.upper():
                u_parts = raw_label.upper().split("USAGE")[-1].strip().split()
                for up in u_parts:
                    up_low = up.lower()
                    if up_low in months_map:
                        m_num = months_map[up_low]
                        found_month_name = months_title[m_num - 1]
                    elif up.isdigit() and len(up) == 4:
                        y_num = int(up)
                        found_year_str = up
            else:
                parts = raw_label.lower().split()
                for p in parts:
                    if p in months_map and not found_month_name:
                        m_num = months_map[p]
                        found_month_name = months_title[m_num - 1]
                    elif p.isdigit() and len(p) == 4:
                        y_num = int(p)
                        found_year_str = p

        label = f"{found_month_name} {found_year_str}" if (found_month_name and found_year_str) else (found_month_name or raw_label)

        per_olo_items = data.get("per_olo", [])
        for o in per_olo_items:
            olo_identifier = o.get("olo") or o.get("sheet", "")
            raw_area = o.get("area")
            if not raw_area or raw_area == "-":
                raw_area = get_olo_area(olo_identifier)
            
            # Normalisasi label regional lama ke standar Kode Area Nasional
            if raw_area == "KALIMANTAN":
                o["area"] = "Area 4 Kalimantan"
            elif raw_area == "KTI":
                o["area"] = "Area 4 KTI"
            else:
                o["area"] = raw_area

        tot_ex = sum(o.get("record_existing", 0) for o in per_olo_items)
        tot_ao = sum(o.get("record_ao", 0) for o in per_olo_items)
        tot_up = sum(o.get("upgrade", 0) for o in per_olo_items)
        tot_dw = sum(o.get("downgrade", 0) for o in per_olo_items)
        tot_de = sum(o.get("deactivate", 0) for o in per_olo_items)
        tot_dr = sum(o.get("dropped", 0) for o in per_olo_items)

        periods.append({
            "id": r.id,
            "filename": r.filename,
            "period_label": label,
            "sort_key": [y_num, m_num],
            "total_mentah": data.get("total_mentah", 0),
            "total_hasil": data.get("total_hasil", 0),
            "total_setelah_dedup": data.get("total_setelah_dedup", 0),
            "total_existing": tot_ex,
            "total_ao": tot_ao,
            "total_upgrade": tot_up,
            "total_downgrade": tot_dw,
            "total_deactivate": tot_de,
            "total_dropped": tot_dr,
            "per_olo": per_olo_items
        })

    periods.sort(key=lambda x: x["sort_key"])

    latest_period = periods[-1] if periods else None
    prev_period = periods[-2] if len(periods) > 1 else None

    growth_pct = 0.0
    if latest_period and prev_period and prev_period["total_hasil"] > 0:
        growth_pct = round(((latest_period["total_hasil"] - prev_period["total_hasil"]) / prev_period["total_hasil"]) * 100, 2)

    return {
        "success": True,
        "periods": periods,
        "latest": latest_period,
        "previous": prev_period,
        "growth_pct": growth_pct
    }
