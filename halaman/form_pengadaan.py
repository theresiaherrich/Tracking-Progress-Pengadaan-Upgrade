"""Bagian halaman Tracking: Form Tambah / Ubah satu data pengadaan."""
from datetime import date

import streamlit as st

from bersama import LABEL_RIWAYAT, KonteksAplikasi, data_berubah, muat_riwayat, versi_data
import db
import konfigurasi as K
import olah
import sumber_excel as S
import tampilan as T


def _pilih(label, opsi, nilai, key):
    opsi = list(opsi)
    if nilai and nilai not in opsi:
        opsi = opsi + [nilai]
    opsi = [""] + opsi
    return st.selectbox(label, opsi, index=opsi.index(nilai) if nilai in opsi else 0, key=key) or None


def tampilkan(ctx: KonteksAplikasi):
    df = ctx.df
    T.judul("Tambah / Ubah Data Pengadaan")
    st.caption("Isi atau perbarui satu pengadaan lewat form")
    pilihan = ["Tambah pengadaan baru"]
    peta = {}
    for r in df.sort_values("id", ascending=False).to_dict("records"):
        teks = f"#{int(r['id'])} · {r.get('tahun') or '-'} · {r.get('metode') or r.get('kategori') or '-'} · " \
               f"{r.get('pltu') or r.get('pekerjaan') or '-'} · {r.get('jenis_biomassa') or ''} · {r.get('calon_penyedia') or ''}"
        pilihan.append(teks)
        peta[teks] = r
    pilih = st.selectbox("Pilih data yang mau diubah (atau tambah baru). Gunakan filter/cari di kiri untuk mempersempit.",
                         pilihan)
    r = peta.get(pilih, {})
    baru = not r
    p = f"f{r.get('id', 'baru')}_{versi_data()}_"  # awalan key widget

    def tgl(label, k, kol):
        return kol.date_input(label, value=olah.tanggal(r.get(k)), key=p + k, format="DD/MM/YYYY")

    def num(label, k, kol):
        v = olah.angka(r.get(k))
        return kol.number_input(label, value=v, key=p + k, step=1.0, format="%.0f")

    def txt(label, k, kol, area=False):
        f = kol.text_area if area else kol.text_input
        return f(label, value=r.get(k) or "", key=p + k)

    nilai = {}
    T.kotak_form("Rincian Pengadaan", "#1F4E79")
    c = st.columns(4)
    nilai["tahun"] = c[0].number_input("Tahun", value=int(r["tahun"]) if r.get("tahun") else date.today().year,
                                       step=1, key=p + "tahun")
    with c[1]:
        nilai["kategori"] = _pilih("Kategori", K.KATEGORI, r.get("kategori") or "Molekul", p + "kategori")
    with c[2]:
        nilai["metode"] = _pilih("Metode Pengadaan", K.METODE, r.get("metode"), p + "metode")
    with c[3]:
        nilai["genco"] = _pilih("Genco", K.GENCO, r.get("genco"), p + "genco")
    c = st.columns(4)
    nilai["pltu"] = txt("PLTU / Lokasi", "pltu", c[0])
    nilai["jenis_biomassa"] = txt("Jenis Biomassa", "jenis_biomassa", c[1])
    nilai["gcv"] = num("Kalori / GCV", "gcv", c[2])
    nilai["pekerjaan"] = txt("Nama Pekerjaan (Non Molekul)", "pekerjaan", c[3])
    c = st.columns(4)
    nilai["sumber_biomassa"] = txt("Sumber Biomassa", "sumber_biomassa", c[0])
    nilai["moda_transportasi"] = txt("Moda Transportasi", "moda_transportasi", c[1])
    nilai["volume_drp"] = num("Volume DRP (MT)", "volume_drp", c[2])
    nilai["volume_pengadaan"] = num("Volume Pengadaan (MT)", "volume_pengadaan", c[3])
    c = st.columns(4)
    nilai["jangka_waktu"] = txt("Jangka Waktu", "jangka_waktu", c[0])
    nilai["calon_penyedia"] = txt("Calon Penyedia", "calon_penyedia", c[1])

    T.kotak_form("Progress Rendan (TOR & RKS)", "#7030A0")
    c = st.columns(4)
    nilai["tanggal_tor"] = tgl("Tanggal Nodin TOR", "tanggal_tor", c[0])
    nilai["nomor_nodin_tor"] = txt("Nomor Nodin TOR", "nomor_nodin_tor", c[1])
    with c[2]:
        nilai["pic_rks"] = _pilih("PIC RKS", K.PIC_RKS, r.get("pic_rks"), p + "pic_rks")
    with c[3]:
        nilai["status_rks"] = _pilih("Status RKS", K.STATUS_RKS, r.get("status_rks") or "On Progress", p + "status_rks")
    c = st.columns(4)
    nilai["nomor_rks"] = txt("Nomor RKS", "nomor_rks", c[0])
    nilai["tanggal_rks"] = tgl("Tanggal RKS", "tanggal_rks", c[1])
    nilai["nomor_nodin_rks"] = txt("Nomor Nodin RKS", "nomor_nodin_rks", c[2])
    nilai["tanggal_nodin_rks"] = tgl("Tanggal Nodin RKS", "tanggal_nodin_rks", c[3])
    nilai["keterangan_rks"] = txt("Keterangan RKS", "keterangan_rks", st)

    T.kotak_form("Progress Laksdan (Pengadaan)", "#C55A11")
    c = st.columns(4)
    with c[0]:
        nilai["pic_pengadaan"] = _pilih("PIC Pengadaan", K.PIC_PENGADAAN, r.get("pic_pengadaan"), p + "pic_pengadaan")
    nilai["due_date"] = tgl("Due Date Pengadaan", "due_date", c[1])
    with c[2]:
        daftar = K.TAHAPAN.get(nilai["metode"] or "", K.SEMUA_TAHAPAN[:-len(K.TAHAPAN_AKHIR)]) + K.TAHAPAN_AKHIR
        nilai["tahapan"] = _pilih("Progress Pengadaan (tahapan)", daftar, r.get("tahapan"), p + "tahapan")
    pers = olah.hitung_persen({"tahapan": nilai["tahapan"], "metode": nilai["metode"]})
    c[3].metric("% Progress (otomatis)", f"{pers:.0%}")
    nilai["keterangan_pengadaan"] = txt("Keterangan Pengadaan", "keterangan_pengadaan", st)

    T.kotak_form("Kontrak", "#2E7D32")
    c = st.columns(4)
    nilai["nomor_kontrak"] = txt("Nomor Kontrak (boleh lebih dari 1, pisahkan dengan Enter)", "nomor_kontrak", c[0], area=True)
    nilai["mitra_pemasok"] = txt("Mitra Pemasok (boleh lebih dari 1)", "mitra_pemasok", c[1], area=True)
    nilai["volume_kontrak"] = num("Volume Kontrak Total (MT)", "volume_kontrak", c[2])
    nilai["tanggal_kontrak"] = tgl("Tanggal Terkontrak", "tanggal_kontrak", c[3])
    if nilai["tanggal_kontrak"] and nilai["tahapan"] != "Terkontrak":
        st.caption("Tanggal terkontrak sudah diisi — jangan lupa ubah *Progress Pengadaan* menjadi **Terkontrak**.")

    st.divider()
    c1, c2, c3 = st.columns([1, 1, 3])
    if baru:
        if c1.button("Simpan sebagai data baru", type="primary"):
            if not (nilai["pltu"] or nilai["pekerjaan"]):
                st.error("Isi minimal PLTU / Lokasi atau Nama Pekerjaan.")
            else:
                db.tambah(ctx.engine, [nilai], ctx.nama, "Form")
                data_berubah()
                st.success("Data baru tersimpan")
                st.rerun()
    else:
        if c1.button("Simpan perubahan", type="primary"):
            lama = olah.rapikan_baris({k: r.get(k) for k in nilai})
            barunya = olah.rapikan_baris(nilai)
            beda = {k: v for k, v in barunya.items() if not S._sama(v, lama.get(k))}
            if beda:
                db.ubah(ctx.engine, {int(r["id"]): beda}, ctx.nama, "Form")
                data_berubah()
                st.success(f"{len(beda)} kolom diperbarui")
                st.rerun()
            else:
                st.info("Tidak ada yang berubah.")
        with c2.popover("Hapus data ini"):
            st.write("Yakin mau menghapus data ini? Tidak bisa dibatalkan.")
            if st.button("Ya, hapus", type="primary"):
                db.hapus(ctx.engine, [int(r["id"])], ctx.nama, "Form")
                data_berubah()
                st.rerun()
        c3.caption(f"Terakhir diubah oleh **{r.get('diubah_oleh') or '-'}** pada {r.get('diubah_pada') or '-'}")
        rw = muat_riwayat(ctx.engine, versi_data())
        rw = rw[rw["id_pengadaan"] == int(r["id"])]
        with st.expander(f"Riwayat data ini ({len(rw)} catatan)"):
            if rw.empty:
                st.caption("Belum ada riwayat perubahan untuk data ini.")
            else:
                st.dataframe(rw[["waktu", "nama", "aksi", "cara", "kolom", "sebelum", "sesudah"]].rename(columns=LABEL_RIWAYAT),
                             hide_index=True, use_container_width=True)
