"""Halaman: Tracking (daftar data, tambah/ubah, dan upload/download)."""
import pandas as pd
import streamlit as st

from bersama import KOLOM_RINGKAS, KonteksAplikasi, data_berubah, kosongkan_teks, versi_data
import db
from halaman import form_pengadaan, upload_download
import konfigurasi as K
import olah
import sumber_excel as S
import tampilan as T


def kolom_lengkap():
    ks = [k for k, *_ in K.KOLOM]
    i = ks.index("tahapan") + 1
    return ["id"] + ks[:i] + ["persen", "status"] + ks[i:] + ["hari", "target_hari", "diubah_oleh", "diubah_pada"]


def siapkan_editor(df, kolom):
    d = df[kolom].copy()
    for k in kolom:
        if K.TIPE.get(k) == "date":
            d[k] = pd.to_datetime(d[k], errors="coerce").dt.date
        elif K.TIPE.get(k) in ("num",):
            d[k] = pd.to_numeric(d[k], errors="coerce")
        elif K.TIPE.get(k) == "int":
            d[k] = pd.to_numeric(d[k], errors="coerce").astype("Int64")
        elif k == "status":
            d[k] = d[k].map(T.label_status)
        elif K.TIPE.get(k) == "text" and k not in ("diubah_oleh", "diubah_pada"):
            d[k] = d[k].fillna("").astype(str)  # supaya sel kosong tidak tampil "None"
    return d.reset_index(drop=True)


def konfigurasi_kolom(df):
    def opsi(dasar, kol):
        ada = [x for x in df[kol].dropna().unique().tolist()] if kol in df else []
        return list(dict.fromkeys(dasar + sorted(map(str, ada))))

    cc = {}
    for k in df.columns:
        lab = K.LABEL.get(k, k)
        tipe = K.TIPE.get(k)
        if k == "id":
            cc[k] = st.column_config.NumberColumn("ID", disabled=True, width="small")
        elif k == "persen":
            cc[k] = st.column_config.ProgressColumn(lab, min_value=0, max_value=1, format="percent", width="small")
        elif k in ("status", "hari", "target_hari", "diubah_oleh", "diubah_pada"):
            cc[k] = st.column_config.Column(lab, disabled=True)
        elif k == "metode":
            cc[k] = st.column_config.SelectboxColumn(lab, options=opsi(K.METODE, k))
        elif k == "kategori":
            cc[k] = st.column_config.SelectboxColumn(lab, options=opsi(K.KATEGORI, k))
        elif k == "genco":
            cc[k] = st.column_config.SelectboxColumn(lab, options=opsi(K.GENCO, k))
        elif k == "pic_rks":
            cc[k] = st.column_config.SelectboxColumn(lab, options=opsi(K.PIC_RKS, k))
        elif k == "pic_pengadaan":
            cc[k] = st.column_config.SelectboxColumn(lab, options=opsi(K.PIC_PENGADAAN, k))
        elif k == "status_rks":
            cc[k] = st.column_config.SelectboxColumn(lab, options=opsi(K.STATUS_RKS, k))
        elif k == "tahapan":
            cc[k] = st.column_config.SelectboxColumn(lab, options=opsi(K.SEMUA_TAHAPAN, k), width="medium")
        elif tipe == "date":
            cc[k] = st.column_config.DateColumn(lab, format="DD MMM YYYY")
        elif tipe == "num":
            cc[k] = st.column_config.NumberColumn(lab, format="localized")
        elif tipe == "int":
            cc[k] = st.column_config.NumberColumn(lab, format="%d", step=1)
        else:
            cc[k] = st.column_config.TextColumn(lab)
    return cc


def bandingkan(asli: pd.DataFrame, baru: pd.DataFrame):
    """-> (baris_baru, perubahan{id:{}}, id_dihapus)"""
    bisa = [k for k in baru.columns if k in K.TIPE and k not in ("diubah_oleh", "diubah_pada")]
    tambah, ubah = [], {}
    id_asli = set(asli["id"].dropna().astype(int))
    id_baru = set()
    lama = asli.set_index("id")
    for r in baru.to_dict("records"):
        id_ = r.get("id")
        if id_ is None or pd.isna(id_):
            if any(not olah.kosong(r.get(k)) for k in bisa):
                tambah.append({k: r.get(k) for k in bisa})
            continue
        id_ = int(id_)
        id_baru.add(id_)
        beda = {}
        for k in bisa:
            a, b = lama.at[id_, k], r.get(k)
            if not S._sama(olah.rapikan_baris({k: a}).get(k), olah.rapikan_baris({k: b}).get(k)):
                beda[k] = b
        if beda:
            ubah[id_] = beda
    return tambah, ubah, sorted(id_asli - id_baru)


def tampilkan_tracking(ctx: KonteksAplikasi):
    df = ctx.df
    bisa_edit = ctx.bisa_edit
    T.banner("Tracking Progress Pengadaan",
             f"Filter: {ctx.label_filter} · Klik sel untuk mengubah, lalu tekan Simpan perubahan. "
             "Tambah baris di bawah tabel; hapus baris dengan mencentang kotak di kiri lalu pilih hapus baris."
             if bisa_edit else f"Filter: {ctx.label_filter} · Mode lihat saja", "biru")
    st.caption("Status: " + " · ".join(T.label_status(s) for s in K.STATUS_URUT))
    mode = st.segmented_control("Tampilan kolom", ["Ringkas", "Lengkap"], default="Ringkas")
    kolom = KOLOM_RINGKAS if mode != "Lengkap" else kolom_lengkap()
    nama_tab = ["Semua"] + [n for n, _ in K.TAB]
    tabs = st.tabs([f"{n} ({len(df) if n == 'Semua' else int(dict(K.TAB)[n](df).sum()) if not df.empty else 0})"
                    for n in nama_tab])
    for nama, tab in zip(nama_tab, tabs):
        with tab:
            bagian = df if nama == "Semua" or df.empty else df[dict(K.TAB)[nama](df)]
            bagian = bagian.sort_values(["tahun", "tanggal_nodin_rks", "id"], ascending=[False, False, False],
                                        na_position="last")
            asli = siapkan_editor(bagian, kolom)
            kunci = f"ed_{nama}_{mode}_{versi_data()}"
            if not bisa_edit:
                lihat = kosongkan_teks(asli.drop(columns=["id"], errors="ignore"))
                st.dataframe(lihat, column_config=konfigurasi_kolom(asli),
                             hide_index=True, use_container_width=True, height=560)
                continue
            hasil = st.data_editor(asli, key=kunci, column_config=konfigurasi_kolom(asli), hide_index=True,
                                   num_rows="dynamic", use_container_width=True, height=560)
            tambah, ubah, hapus = bandingkan(asli, hasil)
            if tambah or ubah or hapus:
                # baris baru dari tab metode tertentu: isi metode/kategori otomatis
                for r in tambah:
                    if nama in K.METODE:
                        r.setdefault("metode", nama)
                        r["metode"] = r.get("metode") or nama
                        r["kategori"] = r.get("kategori") or "Molekul"
                    elif nama in K.KATEGORI:
                        r["kategori"] = nama
                    else:
                        r["kategori"] = r.get("kategori") or "Molekul"
                    r["tahun"] = r.get("tahun") or (ctx.pilih_tahun[0] if len(ctx.pilih_tahun) == 1 else None)
                st.info(f"Perubahan belum disimpan: **{len(tambah)}** baris baru, **{len(ubah)}** baris diubah, "
                        f"**{len(hapus)}** baris dihapus.")
                c1, c2 = st.columns([1, 4])
                if c1.button("Simpan perubahan", key=f"simpan_{kunci}", type="primary"):
                    db.tambah(ctx.engine, tambah, ctx.nama, f"Tabel ({nama})")
                    db.ubah(ctx.engine, ubah, ctx.nama, f"Tabel ({nama})")
                    db.hapus(ctx.engine, hapus, ctx.nama, f"Tabel ({nama})")
                    data_berubah()
                    st.toast("Tersimpan")
                    st.rerun()
                if c2.button("Batalkan", key=f"batal_{kunci}"):
                    data_berubah()
                    st.rerun()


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
