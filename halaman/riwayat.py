"""Halaman: Riwayat Update Data."""
from datetime import date
import io

import pandas as pd
import streamlit as st

from bersama import LABEL_RIWAYAT, KonteksAplikasi, fmt_angka, muat_riwayat, versi_data
import tampilan as T

WARNA_AKSI = {
    "Tambah": "#16A34A", "Ubah": "#2563EB", "Hapus": "#DC2626",
    "Hapus semua": "#7F1D1D", "Ganti DRP": "#B45309",
}


def tampilkan(ctx: KonteksAplikasi):
    T.banner("Riwayat Update Data",
             "Siapa mengubah data apa, dan kapan. Tercatat otomatis dari tabel, form, dan upload Excel.", "nila")
    rw = muat_riwayat(ctx.engine, versi_data())
    if rw.empty:
        st.info("Belum ada riwayat. Setiap kali ada yang menambah, mengubah, atau menghapus data, catatannya muncul di sini.")
        return
    rw["tanggal"] = pd.to_datetime(rw["waktu"], errors="coerce").dt.date
    hari_ini = pd.Timestamp.now(tz="Asia/Jakarta").date()
    terakhir = rw.iloc[0]
    T.kartu([
        ("Total catatan", fmt_angka(len(rw)), "#4338CA", "semua perubahan"),
        ("Hari ini", fmt_angka(int((rw["tanggal"] == hari_ini).sum())), "#2563EB", str(hari_ini)),
        ("Orang yang mengupdate", rw["nama"].nunique(), "#7C3AED", "nama unik"),
        ("Update terakhir", terakhir["nama"], "#0F5C46", terakhir["waktu"]),
    ])

    c = st.columns([2, 2, 2, 3])
    nama = c[0].multiselect("Nama", sorted(rw["nama"].dropna().unique()), placeholder="Semua nama")
    aksi = c[1].multiselect("Aksi", list(WARNA_AKSI), placeholder="Semua aksi")
    tmin, tmax = rw["tanggal"].min(), rw["tanggal"].max()
    rentang = c[2].date_input("Tanggal", value=(max(tmin, tmax - pd.Timedelta(days=30).to_pytimedelta()), tmax),
                              min_value=tmin, max_value=tmax, format="DD/MM/YYYY")
    cari_rw = c[3].text_input("Cari (PLTU, kolom, nilai, ID…)", key="cari_riwayat")
    d = rw
    if nama:
        d = d[d["nama"].isin(nama)]
    if aksi:
        d = d[d["aksi"].isin(aksi)]
    if isinstance(rentang, (list, tuple)) and len(rentang) == 2:
        d = d[(d["tanggal"] >= rentang[0]) & (d["tanggal"] <= rentang[1])]
    if cari_rw.strip():
        gab = d[["pengadaan", "kolom", "sebelum", "sesudah", "cara", "id_pengadaan"]].map(lambda v: "" if pd.isna(v) else str(v)).agg(" ".join, axis=1)
        d = d[gab.str.lower().str.contains(cari_rw.strip().lower(), regex=False)]

    kt = T.kartu_judul("Ringkasan per orang", "#4338CA", "per_orang")
    per = d.groupby("nama").agg(**{
        "Jumlah catatan": ("id", "count"),
        "Pengadaan disentuh": ("id_pengadaan", "nunique"),
        "Tambah": ("aksi", lambda x: int((x == "Tambah").sum())),
        "Ubah (kolom)": ("aksi", lambda x: int((x == "Ubah").sum())),
        "Hapus": ("aksi", lambda x: int(x.str.startswith("Hapus").sum())),
        "Terakhir update": ("waktu", "max"),
    }).sort_values("Terakhir update", ascending=False).reset_index().rename(columns={"nama": "Nama"})
    if per.empty:
        kt.markdown('<div class="kosong-none">None</div>', unsafe_allow_html=True)
    else:
        kt.dataframe(per, hide_index=True, use_container_width=True)

    kt = T.kartu_judul(f"Detail perubahan ({len(d)} catatan)", "#2563EB", "detail_riwayat")
    def _buat_riwayat_excel(d=d):
        buf = io.BytesIO()
        d.drop(columns=["tanggal"]).rename(columns=LABEL_RIWAYAT).to_excel(buf, index=False, sheet_name="Riwayat")
        return buf.getvalue()
    with kt:  # file hanya dibuat saat tombol diklik (bukan setiap halaman dirender)
        T.tombol_unduh("Download riwayat (sesuai filter)", _buat_riwayat_excel,
                       f"Riwayat_Update_{date.today():%Y%m%d}.xlsx", key="unduh_riwayat",
                       nama_tombol="Download riwayat")
    tampil = d.drop(columns=["tanggal", "id"]).copy()
    tampil["aksi"] = tampil["aksi"].map(lambda a: {"Tambah": "Tambah", "Ubah": "Ubah", "Hapus": "Hapus",
                                                    "Hapus semua": "Hapus semua",
                                                    "Ganti DRP": "Ganti DRP"}.get(a, a))
    kt.dataframe(tampil.rename(columns=LABEL_RIWAYAT), hide_index=True, use_container_width=True, height=520,
                 column_config={"ID": st.column_config.NumberColumn(format="%d")})
