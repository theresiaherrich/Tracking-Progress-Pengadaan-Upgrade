"""Tes logika inti: status, progres, due date, dan persen pencapaian.
Jalankan dari folder proyek:  pytest -q
"""
import datetime as dt

import pytest

import konfigurasi as K
import kinerja
import olah


# --- status ---------------------------------------------------------------
@pytest.mark.parametrize("baris, hasil", [
    ({"tahapan": "Terkontrak"}, "Terkontrak"),
    ({"tahapan": "Gagal", "status_rks": "On Progress"}, "Gagal"),
    ({"status_rks": "Batal"}, "Batal"),
    ({"status_rks": "Hold"}, "Hold"),
    ({"status_rks": "Sent to Laksdan"}, "Proses Pengadaan"),
    ({"pic_pengadaan": "Ardan", "status_rks": "On Progress"}, "Proses Pengadaan"),
    ({"status_rks": "Lainnya"}, "Hold"),
    ({"status_rks": "On Progress", "pic_rks": "Aidah"}, "Proses RKS"),
    ({"status_rks": "Need Revision", "nomor_rks": "R-1"}, "Proses RKS"),
])
def test_hitung_status(baris, hasil):
    assert olah.hitung_status(baris) == hasil


def test_perlu_dicek_jika_belum_ada_rks_sama_sekali():
    # tidak ada nodin, tidak ada PIC RKS, status On Progress -> Perlu Dicek
    assert olah.hitung_status({"status_rks": "On Progress"}) == "Perlu Dicek"


def test_status_terkontrak_menang_dari_status_rks():
    assert olah.hitung_status({"tahapan": "Terkontrak", "status_rks": "Batal"}) == "Terkontrak"


# --- progres --------------------------------------------------------------
def test_progres_kosong_dan_tahap_akhir_nol():
    assert olah.hitung_persen({"tahapan": None}) == 0.0
    for akhir in K.TAHAPAN_AKHIR:
        assert olah.hitung_persen({"tahapan": akhir, "metode": "Tender Terbuka"}) == 0.0


def test_progres_urutan_tahapan_naik_dan_sampai_100_persen():
    tahap = K.TAHAPAN["Penunjukan Langsung"]
    nilai = [olah.hitung_persen({"tahapan": t, "metode": "Penunjukan Langsung"}) for t in tahap]
    assert nilai == sorted(nilai)
    assert nilai[-1] == 1.0
    assert all(0 < x <= 1 for x in nilai)


# --- due date -------------------------------------------------------------
@pytest.mark.parametrize("metode", list(K.TARGET_HARI))
def test_due_date_otomatis_sesuai_target_metode(metode):
    mulai = dt.date(2026, 1, 1)
    due = olah.due_date_otomatis({"metode": metode, "tanggal_nodin_rks": mulai})
    assert due == mulai + dt.timedelta(days=K.TARGET_HARI[metode])


def test_due_date_tidak_menimpa_yang_sudah_diisi():
    isi = dt.date(2026, 5, 5)
    r = {"metode": "Tender Terbuka", "tanggal_nodin_rks": dt.date(2026, 1, 1), "due_date": isi}
    assert olah.due_date_otomatis(r) == isi


def test_due_date_kosong_jika_tidak_ada_nodin():
    assert olah.due_date_otomatis({"metode": "Tender Terbuka"}) is None


# --- persen pencapaian (kinerja) -----------------------------------------
def test_persen_pencapaian_tepat_target_100_persen():
    assert kinerja.persen_pencapaian(30, 30) == pytest.approx(1.0)


def test_persen_pencapaian_turun_1_persen_tiap_7_hari_terlambat():
    assert kinerja.persen_pencapaian(37, 30) == pytest.approx(0.99)


def test_persen_pencapaian_tanpa_data():
    assert kinerja.persen_pencapaian(None, 30) is None
