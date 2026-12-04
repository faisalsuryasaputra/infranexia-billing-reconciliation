"""
tests/test_reconciliation.py
Unit test rule engine + integration test alur upload → riwayat → unduh → hapus.
"""
import io
import os

import pandas as pd
import pytest

from domain.constants import KET_INDIKASI_CABUT, KET_INDIKASI_HILANG, KET_PASANG_BARU, KET_TETAP
from service.reconciliation import ReconciliationService

RAW_COLUMNS = [
    "OLO", "NO INTERNET", "SID", "TANGGAL PS", "EXTERNAL ID", "PAKET",
    "BIAYA AKTIVASI", "BIAYA BERLANGGANAN", "BILL OTC", "BILL MRC/PRORATED", "NILAI TAGIHAN", "DISTRICT",
]


def _raw_row(olo, no_internet, mrc=175000, nilai=None, paket="Bitstream Standard", tgl="2026-01-10"):
    return {
        "OLO": olo, "NO INTERNET": no_internet, "SID": f"S{no_internet}", "TANGGAL PS": tgl,
        "EXTERNAL ID": f"ORD-{no_internet}", "PAKET": paket, "BIAYA AKTIVASI": 500000,
        "BIAYA BERLANGGANAN": mrc, "BILL OTC": 500000, "BILL MRC/PRORATED": mrc,
        "NILAI TAGIHAN": mrc if nilai is None else nilai, "DISTRICT": "BALIKPAPAN",
    }


def _raw_excel_bytes(rows):
    buf = io.BytesIO()
    pd.DataFrame(rows, columns=RAW_COLUMNS).to_excel(buf, sheet_name="DATA", index=False)
    return buf.getvalue()


def _raw_pool(rows):
    df = pd.DataFrame(rows, columns=RAW_COLUMNS)
    df["_no_int_norm"] = df["NO INTERNET"].astype(str)
    return {"AULIANET": df.set_index("_no_int_norm", drop=False)}


# ── Rule engine ──────────────────────────────────────────────────────────────

def test_rule_engine_classifies_each_category():
    master = {"AULIANET": {
        "111": {"LAYANAN": "Bitstream Standard", "MRC": 175000, "KETERANGAN": KET_TETAP},   # tetap
        "222": {"LAYANAN": "Bitstream Standard", "MRC": 175000, "KETERANGAN": KET_TETAP},   # upgrade
        "333": {"LAYANAN": "Bitstream Standard", "MRC": 175000, "KETERANGAN": KET_TETAP},   # tagihan 0
        "444": {"LAYANAN": "Bitstream Standard", "MRC": 175000, "KETERANGAN": KET_TETAP},   # hilang
        "555": {"LAYANAN": "Bitstream Standard", "MRC": 175000, "KETERANGAN": KET_INDIKASI_CABUT},  # churn
    }}
    raw = _raw_pool([
        _raw_row("AULIANET", "111"),
        _raw_row("AULIANET", "222", mrc=290000),
        _raw_row("AULIANET", "333", nilai=0),
        _raw_row("AULIANET", "999"),  # baru
    ])

    result = ReconciliationService.run_rule_engine(master, raw, use_api_crosscheck=False)["AULIANET"]
    by_key = {r["NO_INTERNET"]: r for r in result["existing"] + result["baru"] if r.get("NO_INTERNET")}
    stats = result["stats"]

    assert stats["tetap"] == 1 and stats["update"] == 1 and stats["upgrade"] == 1
    assert stats["indikasi_cabut"] == 1 and stats["indikasi_hilang"] == 1
    assert stats["pasang_baru"] == 1 and stats["churn_eksekusi"] == 1

    # Existing: OTC selalu 0, subtotal = MRC flat
    assert by_key["111"]["TAGIHAN_OTC"] == 0 and by_key["111"]["SUB_TOTAL"] == 175000
    assert by_key["222"]["SUB_TOTAL"] == 290000
    # Pasang baru: OTC + MRC prorata
    assert by_key["999"]["KETERANGAN"].startswith(KET_PASANG_BARU)
    assert by_key["999"]["SUB_TOTAL"] == 500000 + 175000
    assert [r for r in result["existing"] if r.get("KETERANGAN") == KET_INDIKASI_HILANG]
    assert [c for c in result["churn"]]


# ── Alur upload end-to-end ───────────────────────────────────────────────────

def _upload(client, filename, rows):
    return client.post('/upload', data={'files[]': (io.BytesIO(_raw_excel_bytes(rows)), filename)},
                       content_type='multipart/form-data')


def test_upload_rejects_non_excel(auth_client):
    res = auth_client.post('/upload', data={'files[]': (io.BytesIO(b'MZ\x90\x00 not excel'), 'evil.xlsx')},
                           content_type='multipart/form-data')
    assert res.status_code == 400


def test_upload_flow_uses_previous_month_as_master(auth_client, app):
    jan = [_raw_row("AULIANET", "111"), _raw_row("AULIANET", "222")]
    res = _upload(auth_client, "Data Mentah Januari 2026.xlsx", jan)
    assert res.status_code == 200, res.get_json()
    body = res.get_json()
    assert body['filename'] == 'Hasil_TIF4_Januari_2026.xlsx'
    assert body['used_previous_month'] is False

    # Bulan berikutnya: 111 tetap ada, 333 baru → 111 harus menjadi existing berdasar N-1
    feb = [_raw_row("AULIANET", "111", tgl="2026-02-05"), _raw_row("AULIANET", "333", tgl="2026-02-05")]
    res = _upload(auth_client, "Data Mentah Februari 2026.xlsx", feb)
    body = res.get_json()
    assert res.status_code == 200, body
    assert body['used_previous_month'] is True
    aul = next(o for o in body['summary']['per_olo'] if o['olo'] == 'AULIANET')
    assert aul['record_existing'] >= 1
    assert aul['record_ao'] == 1

    # Riwayat & unduhan
    names = [h['filename'] for h in auth_client.get('/api/history').get_json()]
    assert 'Hasil_TIF4_Februari_2026.xlsx' in names
    dl = auth_client.get('/api/download/Hasil_TIF4_Februari_2026.xlsx')
    assert dl.status_code == 200 and dl.data[:2] == b'PK'
    assert auth_client.get('/api/history/summary/Hasil_TIF4_Februari_2026.xlsx').status_code == 200


def test_reupload_same_month_serves_latest_file(auth_client):
    """Regresi: dulu BLOB lama di DB menang atas file baru di disk saat diunduh."""
    _upload(auth_client, "Mentah Maret 2026.xlsx", [_raw_row("AULIANET", "111")])
    first = auth_client.get('/api/download/Hasil_TIF4_Maret_2026.xlsx').data
    _upload(auth_client, "Mentah Maret 2026.xlsx", [_raw_row("AULIANET", "111"), _raw_row("AULIANET", "777")])
    second = auth_client.get('/api/download/Hasil_TIF4_Maret_2026.xlsx').data
    assert first != second
    df = pd.read_excel(io.BytesIO(second), sheet_name=None, header=None)
    assert any(df_s.astype(str).apply(lambda c: c.str.contains('777')).any().any() for df_s in df.values())


def test_download_restored_from_database_when_disk_missing(auth_client, app):
    _upload(auth_client, "Mentah April 2026.xlsx", [_raw_row("AULIANET", "111")])
    os.remove(os.path.join(app.config['HISTORY_DIR'], 'Hasil_TIF4_April_2026.xlsx'))
    res = auth_client.get('/api/download/Hasil_TIF4_April_2026.xlsx')
    assert res.status_code == 200 and res.data[:2] == b'PK'


def test_delete_removes_disk_db_and_blob(auth_client, app):
    _upload(auth_client, "Mentah Mei 2026.xlsx", [_raw_row("AULIANET", "111")])
    # Berkas lain dengan prefix sama tidak boleh ikut terhapus
    other = os.path.join(app.config['HISTORY_DIR'], 'Hasil_TIF4_Mei_2026_catatan.xlsx')
    with open(other, 'wb') as f:
        f.write(b'PK')

    res = auth_client.delete('/api/history/delete/Hasil_TIF4_Mei_2026.xlsx')
    assert res.status_code == 200
    assert auth_client.get('/api/download/Hasil_TIF4_Mei_2026.xlsx').status_code == 404
    assert 'Hasil_TIF4_Mei_2026.xlsx' not in [h['filename'] for h in auth_client.get('/api/history').get_json()]
    assert os.path.exists(other)


@pytest.mark.parametrize("name", ["app.py", "..%2Fapp.py", "foo%2F", "requirements.txt"])
def test_delete_rejects_unsafe_names(auth_client, app, name):
    res = auth_client.delete(f'/api/history/delete/{name}')
    assert res.status_code in (400, 404)
    assert os.path.exists(os.path.join(app.root_path, 'app.py'))
    assert os.path.exists(os.path.join(app.root_path, 'requirements.txt'))


def test_generate_ba_from_history(auth_client, monkeypatch):
    # Konversi PDF tidak diuji di sini (butuh LibreOffice)
    monkeypatch.setattr("infrastructure.doc_generator.convert_docx_to_pdf", lambda *a, **k: None)
    _upload(auth_client, "Mentah Desember 2026.xlsx", [_raw_row("AULIANET", "111", tgl="2026-12-03")])
    res = auth_client.post('/api/generate-ba', data={
        'filename': 'Hasil_TIF4_Desember_2026.xlsx',
        'selected_olos': '["AULIANET"]',
    })
    body = res.get_json()
    assert res.status_code == 200, body
    assert body['filename'] == 'Paket_BA_Desember_2026.zip'
    dl = auth_client.get(body['download_url'])
    assert dl.status_code == 200

    import zipfile
    names = zipfile.ZipFile(io.BytesIO(dl.data)).namelist()
    assert 'Hasil_TIF4_Desember_2026.xlsx' in names
    assert any(n.endswith('.docx') for n in names)
