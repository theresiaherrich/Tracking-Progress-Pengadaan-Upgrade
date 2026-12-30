"""Halaman: Tracking (daftar data, tambah/ubah, dan upload/download)."""
import streamlit as st

from bersama import KOLOM_RINGKAS, KonteksAplikasi
import db
from halaman import form_pengadaan, upload_download
import konfigurasi as K
import tampilan as T
from tabel_kelola import Kolom, tabel_kelola


def kolom_lengkap():
    ks = [k for k, *_ in K.KOLOM]
    i = ks.index("tahapan") + 1
    return ["id"] + ks[:i] + ["persen", "status"] + ks[i:] + ["hari", "target_hari", "diubah_oleh", "diubah_pada"]


_PILIHAN_TRACKING = {
    "kategori": K.KATEGORI, "metode": K.METODE, "genco": K.GENCO, "pic_rks": K.PIC_RKS,
    "pic_pengadaan": K.PIC_PENGADAAN, "status_rks": K.STATUS_RKS, "tahapan": K.SEMUA_TAHAPAN,
}
_FILTER_TRACKING = {"tahun", "kategori", "metode", "genco", "pic_rks", "pic_pengadaan", "status_rks", "tahapan"}
_AREA_TRACKING = {"nomor_kontrak", "mitra_pemasok", "pekerjaan", "keterangan_rks", "keterangan_pengadaan"}


def kolom_tracking(kunci_kolom: list[str]) -> list[Kolom]:
    """Kolom tabel Tracking (Ringkas / Lengkap). Kolom hitungan (status, %, hari) hanya dibaca."""
    kol = []
    for k in kunci_kolom:
        if k == "id":
            kol.append(Kolom("id", "ID", tipe="id", lebar=80))
        elif k == "persen":
            kol.append(Kolom("persen", K.LABEL["persen"], tipe="persen", lebar=120))
        elif k == "status":
            kol.append(Kolom("status", K.LABEL["status"], tipe="status", filter=True, lebar=150))
        elif k in ("hari", "target_hari"):
            kol.append(Kolom(k, K.LABEL.get(k, k), tipe="int"))
        elif k in ("diubah_oleh", "diubah_pada"):
            kol.append(Kolom(k, K.LABEL.get(k, k)))
        else:
            tipe = K.TIPE.get(k, "text")
            kol.append(Kolom(k, K.LABEL.get(k, k), tipe="area" if k in _AREA_TRACKING else tipe,
                             pilihan=_PILIHAN_TRACKING.get(k), ubah=True,
                             filter=k in _FILTER_TRACKING,
                             lebar=220 if k == "tahapan" else None))
    return kol


def _awal_tambah(nama_tab, ctx: KonteksAplikasi) -> dict:
    """Nilai awal data baru sesuai tab yang sedang dibuka (sama seperti sebelumnya)."""
    r = {}
    if nama_tab in K.METODE:
        r["metode"], r["kategori"] = nama_tab, "Molekul"
    elif nama_tab in K.KATEGORI:
        r["kategori"] = nama_tab
    else:
        r["kategori"] = "Molekul"
    if len(ctx.pilih_tahun) == 1:
        r["tahun"] = ctx.pilih_tahun[0]
    return r


def tampilkan_tracking(ctx: KonteksAplikasi):
    df = ctx.df
    bisa_edit = ctx.bisa_edit
    T.banner("Tracking Progress Pengadaan",
             f"Filter: {ctx.label_filter} · Klik baris untuk memilih, lalu Ubah atau Hapus. Tambah data dengan tombol Tambah."
             if bisa_edit else f"Filter: {ctx.label_filter} · Mode lihat saja", "biru")
    st.caption("Status: " + " · ".join(T.label_status(s) for s in K.STATUS_URUT))
    mode = st.segmented_control("Tampilan kolom", ["Ringkas", "Lengkap"], default="Ringkas")
    kolom_kunci = KOLOM_RINGKAS if mode != "Lengkap" else kolom_lengkap()
    tab = [("Semua", None)] + list(K.TAB)
    urut = df.sort_values(["tahun", "tanggal_nodin_rks", "id"], ascending=[False, False, False],
                          na_position="last") if not df.empty else df
    cara = "Tabel Tracking"
    tabel_kelola(urut, kolom_tracking(kolom_kunci), kunci=f"tracking_{mode}", judul="Daftar Pengadaan",
                 bisa_edit=bisa_edit, tab=tab,
                 ubah=(lambda p: db.ubah(ctx.engine, p, ctx.nama, cara)),
                 hapus=(lambda ids: db.hapus(ctx.engine, ids, ctx.nama, cara)),
                 tambah=(lambda baris: db.tambah(ctx.engine, [baris], ctx.nama, cara)),
                 tambah_awal=(lambda nama_tab: _awal_tambah(nama_tab, ctx)))


def tampilkan(ctx: KonteksAplikasi):
    """Halaman Tracking: daftar data, tambah/ubah, dan upload/download dalam satu halaman."""
    if ctx.bisa_edit:
        opsi = ["Daftar Pengadaan", "Tambah / Ubah", "Upload & Download"]
    else:
        opsi = ["Daftar Pengadaan", "Download"]
    bagian = st.segmented_control("Bagian", opsi, default=opsi[0], key="bagian_tracking",
                                  label_visibility="collapsed") or opsi[0]
    if bagian == "Tambah / Ubah":
        form_pengadaan.tampilkan(ctx)
    elif bagian == "Upload & Download":
        upload_download.tampilkan_upload(ctx)
    elif bagian == "Download":
        upload_download.tampilkan_download(ctx)
    else:
        tampilkan_tracking(ctx)
