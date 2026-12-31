"""Fungsi, konstanta, dan helper bersama yang dipakai lintas halaman.

Berisi:
- Konteks aplikasi (state filter, database engine, user login)
- Secrets & autentikasi login
- Koneksi & cache database (dengan invalidasi versi data)
- Penyaringan data & helper format/tabel yang dipakai bersama
"""
from dataclasses import dataclass
import hmac

import pandas as pd
import streamlit as st

import db
import olah
import tampilan as T

# ---------------------------------------------------------------------------
# Konstanta bersama
# ---------------------------------------------------------------------------
KOLOM_RINGKAS = [
    "id", "tahun", "metode", "pltu", "genco", "pekerjaan", "jenis_biomassa",
    "volume_pengadaan", "calon_penyedia", "pic_rks", "tanggal_nodin_rks",
    "status_rks", "pic_pengadaan", "due_date", "tahapan", "persen", "status",
    "mitra_pemasok", "volume_kontrak", "tanggal_kontrak", "hari",
]

LABEL_RIWAYAT = {
    "waktu": "Waktu (WIB)", "nama": "Nama", "aksi": "Aksi", "cara": "Lewat",
    "id_pengadaan": "ID", "pengadaan": "Pengadaan", "kolom": "Kolom",
    "sebelum": "Sebelum", "sesudah": "Sesudah",
}


# ---------------------------------------------------------------------------
# Konteks aplikasi yang diteruskan dari app.py ke setiap halaman
# ---------------------------------------------------------------------------
@dataclass
class KonteksAplikasi:
    engine: object
    nama: str
    bisa_edit: bool
    data: pd.DataFrame
    df: pd.DataFrame
    label_filter: str
    pilih_tahun: list
    tahun_ada: list


# ---------------------------------------------------------------------------
# Secrets & login
# ---------------------------------------------------------------------------
def rahasia(kunci, bawaan=None):
    try:
        bagian = kunci.split(".")
        v = st.secrets
        for b in bagian:
            v = v[b]
        return v
    except Exception:
        return bawaan


def login():
    if st.session_state.get("masuk"):
        return True
    # password juga dicari di bawah [database], kalau baris password tidak sengaja ditaruh di bawah judul itu
    pw_benar = rahasia("password") or rahasia("database.password")
    pw_lihat = rahasia("password_view") or rahasia("database.password_view")  # akun "lihat saja" (opsional)
    pw_benar = str(pw_benar).strip() if pw_benar else None
    pw_lihat = str(pw_lihat).strip() if pw_lihat else None
    T.login_latar()
    if not pw_benar:
        # AMAN: tanpa password di Secrets, website DIKUNCI (tidak pernah terbuka tanpa password)
        st.error("Website dikunci karena password belum diatur di **Secrets**. Admin: buka share.streamlit.io → "
                 "app ini → ⋮ → **Settings → Secrets**, lalu tulis `password = \"...\"` di **baris paling atas** "
                 "(di atas `[database]`), simpan, dan tunggu ±1 menit.")
        st.stop()

    st.markdown('<div style="height:8vh"></div>', unsafe_allow_html=True)
    _, tengah, _ = st.columns([1, 1.1, 1])
    with tengah, st.container(key="login_kartu"):
        T.login_head()
        with st.container(key="login_isi"):
            with st.form("login", border=False):
                nama = st.text_input("Nama Anda", placeholder="Nama lengkap (wajib)",
                                     help="Dicatat di Riwayat Update setiap kali Anda mengubah data.")
                pw = st.text_input("Password", type="password", placeholder="Masukkan password")
                ok = st.form_submit_button("Masuk  →", type="primary", use_container_width=True)
            if ok:
                if hmac.compare_digest(pw.encode(), pw_benar.encode()):
                    peran = "editor"
                elif pw_lihat and hmac.compare_digest(pw.encode(), pw_lihat.encode()):
                    peran = "view"
                else:
                    peran = None
                if peran is None:
                    st.error("Password salah.")
                elif len(nama.strip()) < 3:
                    st.error("Nama wajib diisi (minimal 3 huruf) supaya tercatat di riwayat update.")
                else:
                    st.session_state["masuk"] = True
                    st.session_state["baru_masuk"] = True  # tampilkan loading sekali, saat pertama masuk
                    st.session_state["peran"] = peran
                    st.session_state["nama"] = " ".join(nama.split()).title() if nama.strip().islower() \
                        else " ".join(nama.split())
                    st.rerun()
        T.login_footer()
    return False


# ---------------------------------------------------------------------------
# Database & cache
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def ambil_engine(url):
    return db.buat_engine(url)


@st.cache_data(ttl=300, show_spinner=False)
def muat_data(_engine, versi):
    return db.baca_semua(_engine)


@st.cache_data(ttl=300, show_spinner=False)
def muat_data_lengkap(_engine, versi):
    """Data + kolom turunan (status, %, hari). Dihitung sekali lalu disimpan di cache, bukan tiap klik."""
    return olah.lengkapi(db.baca_semua(_engine))


@st.cache_data(ttl=300, show_spinner=False)
def muat_riwayat(_engine, versi):
    return db.baca_riwayat(_engine)


@st.cache_data(ttl=300, show_spinner=False)
def muat_drp(_engine, versi):
    return db.baca_drp(_engine)


def versi_data():
    return st.session_state.setdefault("versi", 0)


def data_berubah():
    st.session_state["versi"] = versi_data() + 1
    muat_data.clear()
    muat_data_lengkap.clear()
    muat_riwayat.clear()
    muat_drp.clear()


# ---------------------------------------------------------------------------
# Penyaringan & helper format / tabel
# ---------------------------------------------------------------------------
def saring(df: pd.DataFrame, pilih_tahun, pilih_genco, pilih_status, cari: str) -> pd.DataFrame:
    if df.empty:
        return df
    m = pd.Series(True, index=df.index)
    if pilih_tahun:
        m &= df["tahun"].isin(pilih_tahun)
    if pilih_genco:
        m &= df["genco"].isin(pilih_genco)
    if pilih_status:
        m &= df["status"].isin(pilih_status)
    if cari.strip():
        kata = cari.strip().lower()
        # map(olah.teks): sel kosong (NaN/None) jadi "" — astype(str) di pandas 3 membiarkan NaN dan membuat pencarian error
        gabung = df[["pltu", "genco", "pekerjaan", "calon_penyedia", "mitra_pemasok", "nomor_kontrak", "nomor_rks",
                     "nomor_nodin_tor", "nomor_nodin_rks", "pic_rks", "pic_pengadaan", "jenis_biomassa"]] \
            .map(lambda v: olah.teks(v) or "").agg(" ".join, axis=1).str.lower()
        m &= gabung.str.contains(kata, regex=False)
    return df[m]


def fmt_angka(v):
    return f"{v:,.0f}".replace(",", ".")


def kosongkan_teks(t: pd.DataFrame) -> pd.DataFrame:
    """Sel teks yang kosong ditampilkan kosong (bukan 'None')."""
    t = t.copy()
    for k in t.columns:
        if not (pd.api.types.is_numeric_dtype(t[k]) or pd.api.types.is_datetime64_any_dtype(t[k])):
            t[k] = t[k].astype(object).where(t[k].notna(), "")
    return t
