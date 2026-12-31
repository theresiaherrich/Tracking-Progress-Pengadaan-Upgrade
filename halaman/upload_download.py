"""Bagian halaman Tracking: Upload & Download Excel."""
from datetime import date
import hashlib

import pandas as pd
import streamlit as st

from bersama import KonteksAplikasi, data_berubah, muat_data, versi_data
import db
import ekspor
import konfigurasi as K
import sumber_excel as S
import tampilan as T

NAMA_JENIS = {
    "template": "File Tracking (hasil download dari website ini)",
    "rks": "Monitoring RKS Rendan",
    "rencana": "Rencana Pengadaan Biomassa",
    "kontrak": "Rekap Kontrak Biomassa",
}


def tampilkan_download(ctx: KonteksAplikasi):
    T.judul("Download Excel")
    st.caption("Unduh data tracking (akun lihat saja tidak bisa upload/ubah data)")
    _isi_download(ctx)


def _isi_download(ctx: KonteksAplikasi):
    st.markdown("File Excel berisi sheet **Ringkasan**, **Rekap PIC**, satu sheet per **metode** "
                "(mirip Excel tracking), dan sheet **Data** (bisa diedit lalu di-upload kembali).")
    c = st.columns(2)
    with c[0]:
        T.tombol_unduh(f"Download sesuai filter ({len(ctx.df)} baris)", lambda: ekspor.buat_excel(ctx.df),
                       f"Tracking_Pengadaan_{date.today():%Y%m%d}.xlsx", key="unduh_filter",
                       nama_tombol="Download sesuai filter")
    with c[1]:
        T.tombol_unduh(f"Download semua data ({len(ctx.data)} baris)", lambda: ekspor.buat_excel(ctx.data),
                       f"Tracking_Pengadaan_Semua_{date.today():%Y%m%d}.xlsx", key="unduh_semua",
                       nama_tombol="Download semua data")


def tampilkan_upload(ctx: KonteksAplikasi):
    T.judul("Upload & Download Excel")
    st.caption("Update banyak data sekaligus dari file Excel, atau unduh cadangan")
    t1 = st.container()
    st.caption("Download Excel")
    t2 = st.container()
    st.caption("Hapus semua data")
    t3 = st.container()

    with t1:
        st.markdown("""
Bisa upload **satu atau beberapa file sekaligus**:
- **File Tracking** hasil *Download* dari website ini (sheet `Data`) → baris dengan **ID** akan diubah, baris **tanpa ID** ditambahkan.
  Cocok untuk update banyak data sekaligus di Excel.
- **Monitoring RKS Rendan**, **Rencana Pengadaan Biomassa**, dan/atau **Rekap Kontrak Biomassa** → website mencocokkan
  otomatis dengan data yang sudah ada: data baru ditambahkan, kolom kosong dilengkapi, status/PIC/kontrak diperbarui.
  Data yang sudah ada **tidak dihapus**.
""")
        files = st.file_uploader("Pilih file Excel (.xlsx)", type=["xlsx", "xlsm"], accept_multiple_files=True)
        if files:
            isi = {f.name: f.getvalue() for f in files}
            sidik = hashlib.md5(b"".join(sorted(isi.values())) + str(versi_data()).encode()).hexdigest()
            if st.session_state.get("upload_sidik") != sidik:
                with st.spinner("Membaca & mencocokkan file… (bisa ±30 detik untuk file besar)"):
                    try:
                        jenis = {n: S.jenis_file(b) for n, b in isi.items()}
                        data_lama = muat_data(ctx.engine, versi_data())
                        tambah, ubah, log = [], {}, {}
                        sumber = {j: isi[n] for n, j in jenis.items() if j in ("rks", "rencana", "kontrak")}
                        if sumber:
                            tambah, ubah, log = S.gabungkan(data_lama, sumber.get("rks"), sumber.get("rencana"),
                                                            sumber.get("kontrak"))
                        for n, j in jenis.items():
                            if j == "template":
                                t_, u_, nbaca = S.baca_template(isi[n], data_lama)
                                tambah += t_
                                for k, v in u_.items():
                                    ubah.setdefault(k, {}).update(v)
                                log[f"{n}: baris dibaca"] = nbaca
                        st.session_state["upload_hasil"] = (jenis, tambah, ubah, log)
                        st.session_state["upload_sidik"] = sidik
                    except Exception as e:
                        st.error("File tidak bisa dibaca. Pastikan formatnya sama seperti biasanya.")
                        st.exception(e)
                        return
            jenis, tambah, ubah, log = st.session_state["upload_hasil"]
            for n, j in jenis.items():
                (st.success if j != "tidak dikenal" else st.error)(f"**{n}** → {NAMA_JENIS.get(j, 'Format tidak dikenali')}")
            c = st.columns(2)
            c[0].metric("Baris baru yang akan ditambahkan", len(tambah))
            c[1].metric("Baris lama yang akan diperbarui", len(ubah))
            with st.expander("Detail pencocokan"):
                st.json(log)
            if tambah:
                with st.expander(f"Lihat {len(tambah)} baris baru"):
                    st.dataframe(pd.DataFrame(tambah).rename(columns=K.LABEL), hide_index=True)
            if ubah:
                with st.expander(f"Lihat {len(ubah)} baris yang diperbarui"):
                    lama = ctx.data.set_index("id") if not ctx.data.empty else pd.DataFrame()
                    rinci = []
                    for i, d in list(ubah.items())[:500]:
                        for k, v in d.items():
                            rinci.append({"ID": i, "PLTU": lama.at[i, "pltu"] if i in lama.index else "",
                                          "Kolom": K.LABEL.get(k, k),
                                          "Sebelum": str(lama.at[i, k]) if i in lama.index else "",
                                          "Sesudah": str(v)})
                    st.dataframe(pd.DataFrame(rinci), hide_index=True)
            if (tambah or ubah) and st.button("Simpan ke database", type="primary"):
                with st.spinner("Menyimpan…"):
                    cara = "Upload Excel: " + ", ".join(isi)
                    # cegah_duplikat: data yang sudah ada (sama identitasnya) tidak dimasukkan dua kali
                    masuk = db.tambah(ctx.engine, tambah, ctx.nama, cara[:200], cegah_duplikat=True)
                    db.ubah(ctx.engine, ubah, ctx.nama, cara[:200])
                data_berubah()
                st.session_state.pop("upload_sidik", None)
                dobel = len(tambah) - masuk
                pesan = f"Selesai! {masuk} baris ditambahkan, {len(ubah)} baris diperbarui"
                if dobel:
                    pesan += f", {dobel} baris dilewati karena sudah ada di database (tidak diduplikat)"
                st.success(pesan)
            elif not (tambah or ubah):
                st.info("Tidak ada perubahan — semua data di file sudah sama dengan database.")

    with t2:
        _isi_download(ctx)

    with t3:
        st.warning("Menghapus **semua** data di database. Download dulu sebagai cadangan!")
        konfirmasi = st.text_input("Ketik HAPUS SEMUA untuk melanjutkan")
        if st.button("Hapus semua data", disabled=konfirmasi != "HAPUS SEMUA"):
            n = db.hapus_semua(ctx.engine, ctx.nama)
            data_berubah()
            st.success(f"{n} baris dihapus.")
