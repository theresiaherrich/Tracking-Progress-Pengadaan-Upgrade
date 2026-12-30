"""Halaman: DRP vs Realisasi (perbandingan, edit data DRP, dan upload DRP)."""
from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

from bersama import KonteksAplikasi, data_berubah, fmt_angka, muat_drp, versi_data
import db
import drp as D
import konfigurasi as K
import tampilan as T
from tabel_kelola import Kolom, tabel_kelola


def _tabel_vol(t: pd.DataFrame, tinggi=None, tempat=None):
    kol_vol = [k for k in t.columns if "(MT)" in k]
    cfg = {k: st.column_config.NumberColumn(format="localized") for k in kol_vol}
    for k in ("% Terkontrak", "% Terkontrak + Proses"):
        if k in t.columns:
            cfg[k] = st.column_config.ProgressColumn(k, format="percent", min_value=0, max_value=1)
    kw = {"height": tinggi} if tinggi else {}
    (tempat or st).dataframe(t, hide_index=True, use_container_width=True, column_config=cfg, **kw)


def tampilkan(ctx: KonteksAplikasi):
    data = ctx.data
    bisa_edit = ctx.bisa_edit
    T.banner("DRP vs Realisasi",
             "Bandingkan volume di DRP (Dokumen Rencana Pengadaan) dengan yang sudah terkontrak & masih proses", "emas")
    semua_drp = muat_drp(ctx.engine, versi_data())
    th_drp = {int(t) for t in semua_drp["tahun"].dropna()}
    c = st.columns([1, 3])
    opsi = sorted(th_drp | {date.today().year, date.today().year + 1}
                  | ({int(t) for t in data["tahun"].dropna()} if not data.empty else set()), reverse=True)
    tahun = c[0].selectbox("Tahun DRP", opsi, index=opsi.index(date.today().year), key="drp_tahun")
    drp_th = semua_drp[semua_drp["tahun"] == tahun]
    real_th = data[data["tahun"] == tahun] if not data.empty else data
    c[1].caption(f"DRP {tahun}: **{len(drp_th)} paket** · Data tracking tahun {tahun}: **{len(real_th)} pengadaan**. "
                 "Realisasi = data tracking dengan Tahun yang sama. Upload DRP terbaru di tab **Update DRP**.")
    nama_tab = ["Ringkasan", "Per lokasi", "Data DRP"] + (["Update DRP"] if bisa_edit else [])
    tabs = st.tabs(nama_tab)
    if bisa_edit:
        with tabs[3]:
            _update_drp(ctx, tahun, drp_th)
    with tabs[2]:
        _data_drp(ctx, tahun, drp_th)
    if drp_th.empty:
        for t in tabs[:2]:
            with t:
                st.info(f"DRP {tahun} belum ada. " + ("Upload di tab **Update DRP**." if bisa_edit else
                                                      "Minta editor meng-upload DRP."))
        return

    with tabs[0]:
        rm = D.ringkasan_metode(drp_th, real_th)
        rm = rm[rm[["Paket DRP", "Vol DRP (MT)", "Vol Proses (MT)", "Vol Terkontrak (MT)"]].sum(axis=1) > 0]
        tot = rm[["Paket DRP", "Vol DRP (MT)", "Vol Proses (MT)", "Vol Terkontrak (MT)", "Sisa DRP (MT)"]].sum()
        vd = tot["Vol DRP (MT)"] or 0
        pct = (lambda x: f"{x / vd:.1%}".replace(".", ",") + " dari DRP") if vd else (lambda x: "")
        T.kartu([
            ("Volume DRP", f"{fmt_angka(vd)} MT", "#B45309", f"{int(tot['Paket DRP'])} paket Molekul + Beyond kWh"),
            ("Terkontrak", f"{fmt_angka(tot['Vol Terkontrak (MT)'])} MT", "#16A34A", pct(tot["Vol Terkontrak (MT)"])),
            ("Masih proses", f"{fmt_angka(tot['Vol Proses (MT)'])} MT", "#2563EB", pct(tot["Vol Proses (MT)"])),
            ("Sisa (belum diproses)", f"{fmt_angka(tot['Sisa DRP (MT)'])} MT", "#DC2626",
             pct(tot["Sisa DRP (MT)"]) + " · dijumlah per metode & genco"),
        ])
        per_metode = rm.groupby("Metode", as_index=False)[["Paket DRP", "Vol DRP (MT)", "Vol Proses (MT)",
                                                             "Vol Terkontrak (MT)"]].sum()
        per_metode = D._tambah_persen(per_metode)
        kt = T.kartu_judul("Per metode pengadaan", "#B45309", "drp_metode")
        panjang = per_metode.melt(id_vars="Metode", value_vars=["Vol Terkontrak (MT)", "Vol Proses (MT)", "Sisa DRP (MT)"],
                                  var_name="Bagian", value_name="Volume")
        panjang["Bagian"] = panjang["Bagian"].str.replace(" (MT)", "", regex=False)
        grafik = alt.Chart(panjang).mark_bar(cornerRadiusEnd=4).encode(
            y=alt.Y("Metode:N", title=None, axis=alt.Axis(labelLimit=220)), x=alt.X("sum(Volume):Q", title="Volume (MT)", stack="zero"),
            color=alt.Color("Bagian:N", scale=alt.Scale(domain=["Vol Terkontrak", "Vol Proses", "Sisa DRP"],
                                                        range=["#16A34A", "#60A5FA", "#FCA5A5"]),
                            legend=alt.Legend(orient="bottom", title=None)),
            order=alt.Order("Bagian:N", sort="descending"),
            tooltip=["Metode", "Bagian", alt.Tooltip("Volume:Q", format=",.0f")])
        kt.altair_chart(grafik.properties(height=50 * per_metode["Metode"].nunique() + 60), use_container_width=True)
        _tabel_vol(per_metode, tempat=kt)
        kt = T.kartu_judul("Per metode × genco", "#7C3AED", "drp_genco")
        _tabel_vol(rm, tempat=kt)
        nm = D.ringkasan_non_molekul(drp_th, real_th)
        T.judul("Non Molekul (jasa/lainnya)", "#0D9488")
        T.kartu([("Paket DRP", nm["Paket DRP"], "#0D9488", "Non Molekul"),
                 ("Pagu DRP", f"Rp {fmt_angka(nm['Pagu DRP (Rp)'] or 0)}", "#115E59", "total pagu anggaran"),
                 ("Terkontrak", nm["Terkontrak"], "#16A34A", "pengadaan"),
                 ("Masih proses", nm["Proses"], "#2563EB", "pengadaan")])
        with st.expander("Cara hitung"):
            st.markdown(f"""
- **Volume DRP** = total volume paket Molekul + Beyond kWh di DRP {tahun} (versi terakhir yang di-upload).
- **Terkontrak** = Volume Kontrak dari data tracking Tahun {tahun} yang statusnya *Terkontrak*.
- **Masih proses** = Volume Pengadaan dari data tracking Tahun {tahun} yang statusnya *Proses RKS* / *Proses Pengadaan*.
- **Sisa** = Volume DRP − Terkontrak − Proses, dihitung per metode & genco (minimal 0, jadi kelebihan di satu metode tidak mengurangi sisa metode lain).
- Genco yang kosong di data tracking diisi otomatis dari PLTU yang sama.
- DRP tidak memuat **Pengadaan Langsung**, jadi Pengadaan Langsung tampil sebagai realisasi tanpa volume DRP.
- Kalau DRP dimutakhirkan, cukup upload DRP terbaru: DRP lama untuk tahun itu diganti, tahun lain tidak berubah.
""")

    with tabs[1]:
        dl = D.detail_lokasi(drp_th, real_th)
        st.caption("Dicocokkan per **PLTU + jenis biomassa**. Realisasi yang tidak ada di DRP dikumpulkan di baris "
                   "*Di luar DRP*.")
        cari_lok = st.text_input("Cari lokasi / jenis", key="drp_cari")
        if cari_lok.strip():
            dl = dl[dl[["Lokasi", "Jenis", "Genco", "Metode"]].astype(str).agg(" ".join, axis=1).str.lower()
                    .str.contains(cari_lok.strip().lower(), regex=False)]
        _tabel_vol(dl, 600)


def _kolom_drp() -> list[Kolom]:
    """Kolom tabel DRP. Kolom 'tahun' tidak ditampilkan karena sudah dipilih di atas."""
    pilihan = {"kategori": ["Molekul", "Beyond kWh", "Non Molekul"], "metode": K.METODE}
    filter_ = {"kategori", "metode", "genco", "sumber", "moda"}
    kol = [Kolom("id", "ID", tipe="id", lebar=70)]
    for k, lab in D.KOLOM_DRP:
        if k == "tahun":
            continue
        tipe = {"int": "int", "num": "num", "date": "date"}.get(D.TIPE_DRP.get(k), "text")
        if k in pilihan:
            tipe = "pilih"
        kol.append(Kolom(k, lab, tipe=tipe, pilihan=pilihan.get(k), ubah=True, filter=k in filter_,
                         lebar=200 if k in ("jenis", "lokasi") else None))
    return kol


def _data_drp(ctx: KonteksAplikasi, tahun, drp_th):
    urut = {"Molekul": 0, "Beyond kWh": 1, "Non Molekul": 2}
    tampil = drp_th.assign(_u=drp_th["kategori"].map(urut).fillna(3)).sort_values(["_u", "no"])
    tampil = tampil.drop(columns=["_u"]).reset_index(drop=True)
    c = st.columns([1, 1, 3])
    c[0].download_button(f"Download DRP {tahun}", D.buat_excel(drp_th), file_name=f"DRP_{tahun}.xlsx",
                         use_container_width=True, disabled=drp_th.empty)
    c[1].download_button("Template DRP kosong", D.buat_excel(drp_th.iloc[0:0]), file_name="Template_DRP.xlsx",
                         use_container_width=True)
    if ctx.bisa_edit:
        c[2].caption("Klik satu baris, lalu **Ubah** atau **Hapus**. Tambah baris dengan tombol **Tambah**.")

    def _tulis(baris):  # DRP satu tahun ditulis ulang utuh, sama seperti saat upload DRP
        db.ganti_drp(ctx.engine, tahun, [D.rapikan(r) for r in baris], ctx.nama, "Tabel DRP")

    def ubah(perubahan):
        baris = drp_th.to_dict("records")
        for r in baris:
            if int(r["id"]) in perubahan:
                r.update(perubahan[int(r["id"])])
        _tulis(baris)

    def hapus(ids):
        buang = {int(i) for i in ids}
        _tulis([r for r in drp_th.to_dict("records") if int(r["id"]) not in buang])

    def tambah(baris):
        _tulis(drp_th.to_dict("records") + [{**baris, "tahun": int(tahun)}])

    tabel_kelola(tampil, _kolom_drp(), kunci=f"drp_{tahun}", judul=f"DRP {tahun}", bisa_edit=ctx.bisa_edit,
                 ubah=ubah if ctx.bisa_edit else None, hapus=hapus if ctx.bisa_edit else None,
                 tambah=tambah if ctx.bisa_edit else None)


def _update_drp(ctx: KonteksAplikasi, tahun, drp_th):
    st.markdown("""
Upload **DRP terbaru** (file **PDF** seperti *Pembaruan DRP*, atau **Excel** dari tombol *Download DRP / Template*).
Tahun DRP dibaca dari file (judul "... Tahun 2026" di PDF, atau kolom Tahun di Excel).
DRP lama **untuk tahun itu** akan **diganti** dengan yang baru; tahun lain tidak berubah.
""")
    f = st.file_uploader("Pilih file DRP (.pdf / .xlsx)", type=["pdf", "xlsx"], key=f"up_drp_{versi_data()}")
    if not f:
        return
    try:
        with st.spinner("Membaca DRP…"):
            baris = D.baca_pdf(f.getvalue()) if f.name.lower().endswith(".pdf") else D.baca_excel(f.getvalue())
    except Exception as e:
        st.error("File DRP tidak bisa dibaca. Pastikan formatnya sama seperti DRP biasanya / template Excel.")
        st.exception(e)
        return
    if not baris:
        st.error("Tidak ada paket DRP yang terbaca dari file ini.")
        return
    th_file = {r.get("tahun") for r in baris if r.get("tahun")}
    th = st.number_input("Tahun DRP", min_value=2000, max_value=2100, step=1,
                         value=int(th_file.pop()) if len(th_file) == 1 else int(tahun))
    baru = pd.DataFrame(baris)
    baru["volume"] = pd.to_numeric(baru["volume"], errors="coerce")
    lama = muat_drp(ctx.engine, versi_data())
    lama = lama[lama["tahun"] == th]
    ring = baru.groupby("kategori").agg(Paket=("jenis", "count"), Volume=("volume", "sum")).reset_index()
    T.kartu([("Paket terbaca", len(baru), "#B45309", f.name[:40]),
             ("Volume (MT)", fmt_angka(baru["volume"].sum()), "#16A34A", "semua kategori"),
             (f"DRP {th} sekarang", f"{len(lama)} paket", "#64748B", "akan diganti")])
    st.dataframe(ring.rename(columns={"kategori": "Kategori"}), hide_index=True,
                 column_config={"Volume": st.column_config.NumberColumn(format="localized")})
    with st.expander("Lihat semua paket yang terbaca"):
        st.dataframe(baru[[k for k, _ in D.KOLOM_DRP]].rename(columns=D.LABEL_DRP), hide_index=True,
                     use_container_width=True)
    if st.button(f"Ganti DRP {th} dengan file ini", type="primary"):
        for r in baris:
            r["tahun"] = th
        n = db.ganti_drp(ctx.engine, th, baris, ctx.nama, f"Upload DRP: {f.name}")
        data_berubah()
        st.success(f"DRP {th} diperbarui: {n} paket")
        st.rerun()
