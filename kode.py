# kode.py
# Clean Architecture: Facade / Backward Compatibility Wrapper
# Mempertahankan kompatibilitas dengan script atau import lama dengan mengalihkan ke lapisan baru.
from domain.constants import (
    OLO_INFO_MAP,
    get_olo_info,
    HEADER_COLS,
    MONEY_COLS,
    FONT_NAME,
    BOLD,
    TITLE_FONT,
    NORMAL,
    FONT_WHITE_BOLD,
    FILL_HEADER,
    FILL_TOTAL,
    FILL_C_EXTRA,
    FILL_EVEN,
    FILL_ODD,
    THIN_BORDER,
    BORDER,
    ALIGN_CENTER,
    ALIGN_LEFT,
    ALIGN_RIGHT,
    ALIGN_HEADER,
)
from infrastructure.excel_reader import (
    get_excel_engine,
    find_raw_sheet,
    load_raw,
    load_alamat_lookup,
)
from infrastructure.history_repo import (
    read_history_data,
    save_history_copy,
)
from infrastructure.excel_writer import (
    build_customer_sheet,
    create_summary_sheet,
    build_detail_row,
    write_table_header,
    write_data_rows,
    write_subtotal_row,
)
from infrastructure.doc_generator import (
    generate_all_olo_docs,
    get_first_monday,
    replace_dates_in_doc,
)
from service.reconciliation import ReconciliationService


# Alias untuk kompatibilitas nama lama
build_summary_sheet = create_summary_sheet


def main(raw_path, out_path, history_path=None, period_label="", alamat_lookup_file=None):
    """
    Entry point utama yang kompatibel dengan implementasi lama.
    Mendelegasikan pemrosesan ke ReconciliationService di dalam lapisan service/.
    """
    return ReconciliationService.process_reconciliation(
        raw_path=raw_path,
        out_path=out_path,
        history_path=history_path,
        period_label=period_label,
        alamat_lookup_file=alamat_lookup_file,
    )


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print("Usage: python kode.py <input_excel> <output_zip> [history_path] [period_label]")
        sys.exit(1)
    raw = sys.argv[1]
    out = sys.argv[2]
    hist = sys.argv[3] if len(sys.argv) > 3 else None
    period = sys.argv[4] if len(sys.argv) > 4 else ""
    main(raw, out, history_path=hist, period_label=period)
