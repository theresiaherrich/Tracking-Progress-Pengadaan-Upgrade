"""Website Tracking Progress Pengadaan Biomassa.

Jalankan di laptop:   streamlit run app.py
Password & alamat database diatur di .streamlit/secrets.toml (lihat README).
"""
from datetime import date

import streamlit as st

from bersama import (
    KonteksAplikasi,
    ambil_engine,
    data_berubah,
    login,
    muat_data_lengkap,
    rahasia,
    saring,
    versi_data,
)
from halaman import drp_realisasi, hari_terkontrak, pic, ringkasan, riwayat, tracking
import konfigurasi as K
import tampilan as T

VERSI_KODE = "30 Des 2026 · v38"  # dinaikkan setiap ada update kode, untuk cek apakah website sudah memakai kode terbaru

st.set_page_config(page_title="Tracking Pengadaan Biomassa", layout="wide")
T.pasang_gaya()

if not login():
    st.stop()

# loading pengganti pop-up "menunggu database": muncul sekali saat baru masuk, lalu hilang
LOADER = st.empty()
_baru_masuk = st.session_state.pop("baru_masuk", False)
_pindah = st.session_state.pop("memuat", False)  # diset saat kartu Dashboard diklik
if _baru_masuk or _pindah:
    LOADER.markdown(T.loader_html("Menyiapkan dashboard…" if _baru_masuk else "Memuat rincian…"),
                    unsafe_allow_html=True)

NAMA = st.session_state["nama"]
BISA_EDIT = st.session_state.get("peran", "editor") == "editor"  # False = akun lihat saja (view only)

DB_URL = rahasia("database.url")
try:
    ENGINE = ambil_engine(DB_URL)
except Exception as e:  # tampilkan pesan yang mudah dipahami
    LOADER.empty()
    st.error("Gagal terhubung ke database. Cek lagi isi `[database] url` di Secrets.")
    st.exception(e)
    st.stop()

DATA = muat_data_lengkap(ENGINE, versi_data())


def _balik_filter():
    st.session_state["filter_buka"] = not st.session_state.get("filter_buka", False)


def _balik_pin():
    """Pin sidebar: kalau di-pin, menu tetap terbuka walaupun kursor tidak di atasnya."""
    st.session_state["sidebar_pinned"] = not st.session_state.get("sidebar_pinned", False)


# ---------------------------------------------------------------------------
# Navigasi & sidebar (Overview / Projects / Analytics, ikon Material)
# ---------------------------------------------------------------------------
SEKSI_MENU = {
    "Overview": [
        ("Dashboard", lambda: ringkasan.tampilkan(CTX), "dashboard", True, ":material/home:"),
        ("Riwayat Update", lambda: riwayat.tampilkan(CTX), "riwayat", False, ":material/history:"),
    ],
    "Projects": [
        ("Tracking", lambda: tracking.tampilkan(CTX), "tracking", False, ":material/assignment:"),
        ("Per PIC", lambda: pic.tampilkan(CTX), "per-pic", False, ":material/group:"),
    ],
    "Analytics": [
        ("Hari Terkontrak", lambda: hari_terkontrak.tampilkan(CTX), "hari-terkontrak", False, ":material/schedule:"),
        ("DRP vs Realisasi", lambda: drp_realisasi.tampilkan(CTX), "drp-vs-realisasi", False, ":material/query_stats:"),
    ],
}
SEKSI_ST = {
    seksi: [st.Page(fn, title=judul, url_path=url, default=bawaan_default)
            for judul, fn, url, bawaan_default, _ikon in daftar]
    for seksi, daftar in SEKSI_MENU.items()
}
# dicari berdasarkan judul: halaman default Streamlit punya url_path kosong
IKON_HALAMAN = {judul: ikon for daftar in SEKSI_MENU.values() for judul, _f, _u, _d, ikon in daftar}
NAVIGASI = st.navigation(SEKSI_ST, position="hidden")

PINNED = st.session_state.get("sidebar_pinned", False)

with st.sidebar:
    st.markdown(
        '<div class="brand"><div class="brand-judul">Tracking Pengadaan</div>'
        '<div class="brand-sub">Biomassa · Rendan &amp; Laksdan</div></div>',
        unsafe_allow_html=True)
    if PINNED:  # penanda untuk CSS: sidebar tetap terbuka (container disembunyikan lewat CSS)
        with st.container(key="sidebar_pinned"):
            st.markdown('<span class="penanda-pin"></span>', unsafe_allow_html=True)
    with st.container(key="btn_pin"):
        st.button("Lepas pin menu" if PINNED else "Pin menu terbuka",
                  icon=":material/keep_off:" if PINNED else ":material/push_pin:",
                  key="tombol_pin", on_click=_balik_pin,
                  help="Menu tetap terbuka walaupun kursor tidak di atasnya" if not PINNED else "Kembali buka saat disentuh kursor")
    if not DB_URL:
        st.warning("Mode coba (database lokal). Data tidak permanen di Streamlit Cloud. "
                   "Isi `[database] url` di Secrets supaya data tersimpan dan bisa dipakai bersama.")

    # baris pencarian + tombol ikon filter. Panel filter terbuka di dalam sidebar (di bawah pencarian).
    kol_cari, kol_filter = st.columns([5, 1], vertical_alignment="center", gap="small")
    with kol_cari, st.container(key="cari"):
        cari = st.text_input("Cari", placeholder="Cari PLTU, mitra, nomor, PIC", label_visibility="collapsed")
    with kol_filter, st.container(key="btn_filter"):
        st.button("", icon=":material/filter_alt:", key="tombol_filter", on_click=_balik_filter, help="Filter data")

    tahun_ada = sorted({int(t) for t in DATA["tahun"].dropna()}, reverse=True) if not DATA.empty else []
    th_ini = date.today().year
    bawaan = [th_ini] if th_ini in tahun_ada else tahun_ada[:1]
    simpan = st.session_state.setdefault("filter_nilai", {"tahun": bawaan, "genco": [], "status": []})
    if st.session_state.get("filter_buka", False):
        with st.container(key="panel_filter_buka"):
            st.markdown('<div class="filter-judul">Filter data</div>', unsafe_allow_html=True)
            pilih_tahun = st.multiselect("Tahun", tahun_ada, default=simpan["tahun"], placeholder="Semua tahun",
                                         key="f_tahun")
            pilih_genco = st.multiselect("Genco", sorted(DATA["genco"].dropna().unique()) if not DATA.empty else [],
                                         default=simpan["genco"], placeholder="Semua genco", key="f_genco")
            pilih_status = st.multiselect("Status", K.STATUS_URUT, default=simpan["status"],
                                          placeholder="Semua status", key="f_status")
        simpan.update(tahun=pilih_tahun, genco=pilih_genco, status=pilih_status)
    else:
        pilih_tahun, pilih_genco, pilih_status = simpan["tahun"], simpan["genco"], simpan["status"]

    for seksi, daftar in SEKSI_ST.items():
        st.markdown(f'<div class="seksi-side">{seksi}</div>', unsafe_allow_html=True)
        for halaman in daftar:
            ikon = IKON_HALAMAN.get(halaman.title)
            aktif = halaman.url_path == NAVIGASI.url_path
            kunci = "nav_aktif" if aktif else "nav_" + halaman.url_path.replace("-", "_")
            with st.container(key=kunci):
                st.page_link(halaman, label=halaman.title, icon=ikon)

    st.markdown(
        f'<div class="kartu-akses"><div class="akun-label">Akses</div>'
        f'<div class="akun-nama">{"Editor" if BISA_EDIT else "Lihat saja"}</div>'
        f'<div class="akun-peran">{"Bisa menambah dan mengubah data" if BISA_EDIT else "Hanya melihat dan mengunduh data"}</div></div>',
        unsafe_allow_html=True)

    with st.popover(NAMA, icon=":material/account_circle:", use_container_width=True):
        st.markdown(f"**{NAMA}**")
        st.caption("Editor" if BISA_EDIT else "Lihat saja")
        st.divider()
        if st.button("Muat ulang data", use_container_width=True):
            data_berubah()
            st.rerun()
        if st.button("Keluar", use_container_width=True):
            st.session_state.clear()
            st.rerun()

DF = saring(DATA, pilih_tahun, pilih_genco, pilih_status, cari)
LABEL_FILTER = ", ".join(map(str, pilih_tahun)) if pilih_tahun else "Semua tahun"

CTX = KonteksAplikasi(
    engine=ENGINE,
    nama=NAMA,
    bisa_edit=BISA_EDIT,
    data=DATA,
    df=DF,
    label_filter=LABEL_FILTER,
    pilih_tahun=pilih_tahun,
    tahun_ada=tahun_ada,
)

# halaman rincian kartu hanya berlaku di Dashboard: keluar dari Dashboard, tutup rincian
if NAVIGASI.title != "Dashboard":  # halaman default punya url_path kosong, jadi cek judulnya
    st.session_state.pop("kartu_terbuka", None)

try:
    NAVIGASI.run()  # loader tetap tampil sampai halaman selesai dirender
finally:
    LOADER.empty()
