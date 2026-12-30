"""Halaman: Dashboard (KPI, grafik status, tabel metode, dan halaman rincian kartu)."""
from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

import db
import ekspor
import konfigurasi as K
import olah
import tampilan as T
from bersama import KonteksAplikasi, fmt_angka
from tabel_kelola import Kolom, tabel_kelola


KOLOM_RINCIAN = [
    "id", "tahun", "status", "metode", "pltu", "genco", "pekerjaan", "jenis_biomassa",
    "volume_pengadaan", "pic_rks", "status_rks", "tanggal_nodin_rks", "pic_pengadaan",
    "tahapan", "due_date", "hari", "mitra_pemasok", "volume_kontrak", "tanggal_kontrak",
    "keterangan_pengadaan",
]

# kolom yang boleh diedit langsung di jendela rincian kartu (key -> pilihan dropdown, None = ketik bebas)
EDIT_RINCIAN = {
    "metode": K.METODE, "pltu": None, "genco": K.GENCO, "pekerjaan": None, "jenis_biomassa": None,
    "volume_pengadaan": None, "pic_rks": K.PIC_RKS, "status_rks": K.STATUS_RKS, "tanggal_nodin_rks": None,
    "pic_pengadaan": K.PIC_PENGADAAN, "tahapan": K.SEMUA_TAHAPAN, "due_date": None, "mitra_pemasok": None,
    "volume_kontrak": None, "tanggal_kontrak": None, "keterangan_pengadaan": None, "jangka_waktu": None,
}

# --- Rincian khusus kartu Total Pengadaan: tabel Molekul & Non Molekul terpisah ---
KOLOM_TOTAL_MOL = [
    "id", "tahun", "genco", "pltu", "jenis_biomassa", "volume_pengadaan", "mitra_pemasok", "tahapan",
    "pic_pengadaan", "due_date", "volume_kontrak", "tanggal_kontrak", "pic_rks", "tanggal_nodin_rks",
]
KOLOM_TOTAL_NON = [
    "id", "tahun", "pekerjaan", "jangka_waktu", "mitra_pemasok", "tahapan", "pic_pengadaan",
    "tanggal_kontrak", "pic_rks",
]

_NAMA_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
_NAMA_BULAN = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
               "September", "Oktober", "November", "Desember"]
_NAMA_BULAN_PDK = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def warna_due(sisa, metode) -> str | None:
    """Warna Due Date sesuai target hari metode (PL & Penunjukan 30, Tender Terbatas 60, Tender Terbuka 90):
    aman = sisa > 50% target · sedang = 20–50% · mendekati = < 20% · lewat = sudah lewat due date."""
    if sisa is None or pd.isna(sisa):
        return None
    target = K.TARGET_HARI.get(olah.teks(metode) or "", 30)
    if sisa < 0:
        return "lewat"
    if sisa < 0.2 * target:
        return "mendekati"
    if sisa <= 0.5 * target:
        return "sedang"
    return "aman"


def _alasan(r) -> str:
    """Penjelasan kenapa satu pengadaan Gagal / Batal / Hold / Perlu Dicek."""
    st_ = r.get("status")
    ket = [f"**Keterangan Pengadaan:** {olah.teks(r.get('keterangan_pengadaan'))}"] if olah.teks(r.get("keterangan_pengadaan")) else []
    if olah.teks(r.get("keterangan_rks")):
        ket.append(f"**Keterangan RKS:** {olah.teks(r.get('keterangan_rks'))}")
    if st_ == "Perlu Dicek":
        mulai = olah.tanggal(r.get("tanggal_nodin_rks")) or olah.tanggal(r.get("tanggal_tor"))
        if olah.belum_ada_rks(r):
            ket.insert(0, "Ada di Rencana Pengadaan tetapi **tidak ditemukan di Monitoring RKS Rendan** "
                          "(belum ada Nomor Nodin TOR/RKS dan PIC RKS). Cek apakah datanya dobel atau belum di-RKS-kan.")
        else:
            lama = f" sejak {mulai:%d/%m/%Y} (**{(date.today() - mulai).days} hari**)" if mulai else ""
            ket.insert(0, f"RKS sudah **Sent to Laksdan**{lama}, tetapi belum ada kabar progres pengadaannya. "
                          "Silakan isi Progress Pengadaan.")
    elif st_ == "Hold" and olah.teks(r.get("status_rks")) in ("Hold", "Lainnya"):
        ket.insert(0, f"Status RKS di Monitoring RKS Rendan: **{'Others' if r.get('status_rks') == 'Lainnya' else 'Hold'}**.")
    elif st_ == "Batal" and olah.teks(r.get("status_rks")) == "Batal":
        ket.insert(0, "Status RKS di Monitoring RKS Rendan: **Batal**.")
    if st_ == "Hold" and not any(k.startswith("Status RKS") for k in ket) and olah.teks(r.get("tahapan")) == "Hold":
        ket.insert(0, "Progress Pengadaan diisi **Hold**.")
    if not (olah.teks(r.get("keterangan_pengadaan")) or olah.teks(r.get("keterangan_rks"))) and st_ != "Perlu Dicek":
        ket.append("_Belum ada keterangan alasannya. Isi kolom Keterangan Pengadaan (bisa langsung diedit di tabel "
                   "Tracking, atau lewat bagian Tambah / Ubah di halaman Tracking)._")
    return "\n\n".join(ket)


LEBAR = {"status": 150, "metode": 170, "pltu": 180, "pekerjaan": 220, "jenis_biomassa": 160,
         "mitra_pemasok": 200, "tahapan": 230, "keterangan_pengadaan": 240, "catatan": 200,
         "jangka_waktu": 140}

_CSS_PROGRES = {
    "Terkontrak": "color:#166534;background-color:#BBF7D0;border:1px solid #86EFAC",
    "Gagal": "color:#991B1B;background-color:#FECACA;border:1px solid #FCA5A5",
    "Batal": "color:#991B1B;background-color:#FECACA;border:1px solid #FCA5A5",
    "Hold": "color:#854D0E;background-color:#FEF08A;border:1px solid #FDE047",
    "Perlu Dicek": "color:#9D174D;background-color:#FBCFE8;border:1px solid #F9A8D4",
}
_CSS_DUE = {
    "lewat": "color:#7F1D1D;background-color:#FCA5A5;border:1px solid #F87171",
    "mendekati": "color:#7C2D12;background-color:#FDBA74;border:1px solid #FB923C",
    "sedang": "color:#713F12;background-color:#FDE68A;border:1px solid #FCD34D",
    "aman": "color:#14532D;background-color:#BBF7D0;border:1px solid #86EFAC",
}


def _progress_teks(r) -> str:
    """Teks Progress Pengadaan: tahapan, atau tahap dari keterangan (Proses Pengadaan), atau status."""
    if olah.teks(r.get("tahapan")):
        return olah.teks(r.get("tahapan"))
    if r.get("status") == "Proses Pengadaan":
        return olah.teks(r.get("keterangan_pengadaan")) or "tahap belum diisi"
    return olah.teks(r.get("status")) or ""


def _css_progres(r) -> str:
    return _CSS_PROGRES.get(_progress_teks(r), "")


def _css_due(r) -> str:
    if r.get("status") not in ("Proses RKS", "Proses Pengadaan"):
        return ""
    dd = olah.tanggal(r.get("due_date"))
    if not dd:
        return ""
    return _CSS_DUE.get(warna_due((dd - date.today()).days, r.get("metode")) or "", "")


def _kolom_satu(k: str, total: bool = False) -> Kolom:
    """Satu kolom tabel dari konfigurasi. total=True memakai tampilan Rincian Total (progress & due berwarna)."""
    if total and k == "tahapan":
        return Kolom("tahapan", "Progress Pengadaan", tipe="pilih", pilihan=K.SEMUA_TAHAPAN, ubah=True,
                     filter=True, lebar=LEBAR["tahapan"], isi=_progress_teks, warna=_css_progres)
    if total and k == "due_date":
        return Kolom("due_date", K.LABEL[k], tipe="date", ubah=True, warna=_css_due, lebar=130)
    if k == "hari":
        tipe = "int"
    elif k == "status":
        tipe = "status"
    else:
        tipe = K.TIPE.get(k, "text")
    pil = EDIT_RINCIAN.get(k)
    if pil is not None and tipe == "text":
        tipe = "pilih"
    return Kolom(k, K.LABEL.get(k, k), tipe=tipe, pilihan=pil, ubah=k in EDIT_RINCIAN,
                 filter=tipe in ("pilih", "status") or k == "tahun", lebar=LEBAR.get(k))


def _kolom_daftar(keys: list[str], x: pd.DataFrame, total: bool = False) -> list[Kolom]:
    kol = []
    for k in keys:
        if k not in x.columns:
            continue
        if k == "id":
            kol.append(Kolom("id", "ID", tipe="id", lebar=80))
        elif k == "catatan":
            kol.append(Kolom("catatan", "Catatan", lebar=LEBAR["catatan"]))
        else:
            kol.append(_kolom_satu(k, total))
    return kol


def _cb_ubah(ctx: KonteksAplikasi, cara: str):
    return lambda perubahan: db.ubah(ctx.engine, perubahan, ctx.nama, cara)


def _cb_hapus(ctx: KonteksAplikasi, cara: str):
    return lambda ids: db.hapus(ctx.engine, ids, ctx.nama, cara)


def rincian_total(ctx: KonteksAplikasi, judul_kartu: str, d: pd.DataFrame):
    x = d.sort_values(["tahun", "tanggal_nodin_rks", "id"], ascending=False, na_position="last")
    mol = x[x["kategori"] != "Non Molekul"]
    non = x[x["kategori"] == "Non Molekul"]
    st.caption("Pakai kotak **Cari** atau tombol **Filter** untuk menyaring. **Klik satu baris** untuk memilih: "
               "penjelasan (misal kenapa Gagal / Batal / Hold / Perlu Dicek) muncul di bawah tabel.")
    st.caption("Due Date (sesuai target metode: PL & Penunjukan 30 hari, Tender Terbatas 60, Tender Terbuka 90): "
               "aman (sisa > 50% target) · sedang (20–50%) · mendekati (< 20%) · lewat.")
    ids, pilih = set(), []
    for nama, bag, keys in (("Molekul", mol, KOLOM_TOTAL_MOL), ("Non Molekul", non, KOLOM_TOTAL_NON)):
        if bag.empty:
            st.caption(f"{nama}: tidak ada.")
            continue
        cara = f"Rincian total ({nama})"
        hasil = tabel_kelola(bag, _kolom_daftar(keys, bag, total=True), kunci=f"total_{nama}_{judul_kartu}",
                             judul=f"{nama}", bisa_edit=ctx.bisa_edit, ubah=_cb_ubah(ctx, cara),
                             hapus=_cb_hapus(ctx, cara))
        ids |= hasil["lolos"]
        pilih += hasil["pilih"]
    if pilih and pilih[0] in set(d["id"]):  # penjelasan langsung di bawah tabel yang diklik
        r = d[d["id"] == pilih[0]].iloc[0].to_dict()
        nama_p = " · ".join(str(v) for v in (r.get("pltu") or r.get("pekerjaan"), r.get("jenis_biomassa"),
                                             r.get("mitra_pemasok") or r.get("calon_penyedia")) if olah.teks(v))
        with st.container(border=True):
            st.markdown(f"**Penjelasan #{pilih[0]}** · {nama_p} · {T.label_status(r.get('status'))}")
            st.markdown(_alasan(r))
    st.caption(f"Filter di samping kiri: {ctx.label_filter} · **{len(ids)} dari {len(d)} pengadaan** tampil")
    st.download_button("Download daftar ini (Excel)", ekspor.buat_excel(d[d["id"].isin(ids)]),
                       file_name=f"Rincian_Total_Pengadaan_{date.today():%Y%m%d}.xlsx")


def rincian_kartu(ctx: KonteksAplikasi, judul_kartu: str, d: pd.DataFrame):
    """Isi halaman rincian: daftar pengadaan di balik satu kartu Ringkasan (tampil full layar, bukan pop-up)."""
    if d.empty:
        st.caption(f"Filter: {ctx.label_filter} · **0 pengadaan**")
        st.info("Tidak ada pengadaan di sini.")
        return
    if judul_kartu == "Total Pengadaan":
        rincian_total(ctx, judul_kartu, d)
        return
    x = d.copy()
    urut = ["tanggal_kontrak"] if judul_kartu.startswith(("Terkontrak", "Volume")) else ["tanggal_nodin_rks"]
    x = x.sort_values(urut + ["id"], ascending=False, na_position="last")
    x["catatan"] = ["Belum ada PIC Pengadaan" if st_ == "Proses Pengadaan" and not olah.teks(p) else ""
                    for st_, p in zip(x["status"], x["pic_pengadaan"])]
    keys = list(KOLOM_RINCIAN)
    if x["catatan"].any():
        keys.insert(keys.index("status") + 1, "catatan")
    st.caption(f"Filter: {ctx.label_filter}. Pakai **Cari**, **Filter**, atau klik judul kolom untuk mengurutkan. "
               "**Klik satu baris**, lalu **Ubah** atau **Hapus**.")
    lolos = tabel_kelola(x, _kolom_daftar(keys, x), kunci=f"kartu_{judul_kartu}", judul=judul_kartu,
                         bisa_edit=ctx.bisa_edit, ubah=_cb_ubah(ctx, f"Rincian kartu ({judul_kartu})"),
                         hapus=_cb_hapus(ctx, f"Rincian kartu ({judul_kartu})"))
    ids = lolos["lolos"]
    x = x[x["id"].isin(ids)]
    st.caption(f"Filter di samping kiri: {ctx.label_filter} · **{len(x)} dari {len(d)} pengadaan** tampil")
    st.download_button("Download daftar ini (Excel)", ekspor.buat_excel(d[d["id"].isin(ids)]),
                       file_name=f"Rincian_{judul_kartu.replace(' ', '_').replace('/', '')}_{date.today():%Y%m%d}.xlsx")
    if x.empty:
        return
    x["Metode / Kategori"] = x["metode"].where(x["kategori"] == "Molekul", x["kategori"]).fillna("(Belum diisi)")
    vol = pd.to_numeric(x["volume_kontrak"], errors="coerce")
    x["_vol"] = vol.where(x["status"] == "Terkontrak")
    x["_volp"] = pd.to_numeric(x["volume_pengadaan"], errors="coerce")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Per metode** (mengikuti filter tabel)")
        r = x.groupby("Metode / Kategori").agg(Jumlah=("id", "count"), **{"Vol Pengadaan (MT)": ("_volp", "sum"),
                                                                           "Vol Terkontrak (MT)": ("_vol", "sum")})
        if not (x["status"] == "Terkontrak").any():
            r = r.drop(columns=["Vol Terkontrak (MT)"])
        r = r.sort_values("Jumlah", ascending=False)
        r.loc["TOTAL"] = r.sum()
        st.dataframe(r.style.format({k: fmt_angka for k in r.columns}), use_container_width=True)
    with c2:
        st.markdown("**Per PIC Pengadaan** (mengikuti filter tabel)")
        pic = x.assign(PIC=x["pic_pengadaan"].map(olah.pecah_pic)).explode("PIC")
        pic["PIC"] = pic["PIC"].fillna("(Belum ada PIC Pengadaan)")
        rp = pic.groupby("PIC").size().sort_values(ascending=False).rename("Jumlah").to_frame()
        if x["status"].nunique() > 1:
            rp = rp.join(pd.crosstab(pic["PIC"], pic["status"].map(T.label_status)))
        st.dataframe(rp, use_container_width=True,
                     column_config={"PIC": st.column_config.TextColumn(width="medium")})


def _waktu_hero(data: pd.DataFrame):
    """Kembalikan (tanggal_indonesia, label_data_per) dalam zona WIB."""
    skrg = pd.Timestamp.now(tz="Asia/Jakarta")
    tgl_panjang = f"{_NAMA_HARI[skrg.weekday()]}, {skrg.day} {_NAMA_BULAN[skrg.month]} {skrg.year}"
    terakhir = None
    if not data.empty and "diubah_pada" in data.columns:
        ts = pd.to_datetime(data["diubah_pada"], errors="coerce").dropna()
        if not ts.empty:
            terakhir = ts.max()
    patokan = terakhir if terakhir is not None else skrg
    data_per = f"{patokan.day} {_NAMA_BULAN_PDK[patokan.month]} {patokan.year}, {patokan:%H:%M}"
    return tgl_panjang, data_per


def _susun_kartu(ctx: KonteksAplikasi, df: pd.DataFrame):
    """Hitung angka tiap kartu Ringkasan. Mengembalikan (baris_status, baris_volume, jumlah_perlu_dicek, lewat_due).
    Tiap baris: (judul, nilai, warna, keterangan, data_pengadaan_di_balik_kartu)."""
    jml = df["status"].value_counts()
    n = len(df)

    def persen(x):
        return f"{x / n:.0%} dari total" if n else ""
    gb_ = int(jml.get("Gagal", 0) + jml.get("Batal", 0))
    n_hold = int(jml.get("Hold", 0))
    vol_kontrak = pd.to_numeric(df["volume_kontrak"], errors="coerce")
    hari_ini = pd.Timestamp(date.today())
    lewat_due = df[(df["status"] == "Proses Pengadaan") & (pd.to_datetime(df["due_date"], errors="coerce") < hari_ini)]
    n_cek = int(jml.get("Perlu Dicek", 0))
    tanpa_pic = df[(df["status"] == "Proses Pengadaan") & df["pic_pengadaan"].map(lambda v: not olah.teks(v))]
    baris1 = [
        ("Total Pengadaan", n, "#0F5C46", ctx.label_filter, df),
        ("Proses RKS", int(jml.get("Proses RKS", 0)), K.STATUS_WARNA["Proses RKS"], "On Progress di Rendan",
         df[df["status"] == "Proses RKS"]),
        ("Proses Pengadaan", int(jml.get("Proses Pengadaan", 0)), K.STATUS_WARNA["Proses Pengadaan"],
         f"{len(tanpa_pic)} belum ada PIC", df[df["status"] == "Proses Pengadaan"]),
        ("Terkontrak", int(jml.get("Terkontrak", 0)), K.STATUS_WARNA["Terkontrak"], persen(jml.get("Terkontrak", 0)),
         df[df["status"] == "Terkontrak"]),
        ("Hold", n_hold, K.STATUS_WARNA["Hold"], "ditunda (On Hold / Others di RKS)", df[df["status"] == "Hold"]),
    ]
    baris2 = [
        ("Gagal / Batal", gb_, K.STATUS_WARNA["Gagal"], persen(gb_), df[df["status"].isin(["Gagal", "Batal"])]),
        ("Volume Terkontrak", fmt_angka(vol_kontrak[df["status"] == "Terkontrak"].sum()), "#B45309", "MT",
         df[(df["status"] == "Terkontrak") & vol_kontrak.notna()]),
        ("Belum Ada PIC", len(tanpa_pic), "#0E7490", "masuk proses pengadaan, PIC belum diisi", tanpa_pic),
        ("Perlu Dicek", n_cek, "#B91C1C", "belum ada kabar / belum ada di Monitoring RKS", df[df["status"] == "Perlu Dicek"]),
        ("Lewat Due Date", len(lewat_due), "#9333EA", "proses pengadaan melewati due date", lewat_due),
    ]
    return baris1, baris2, n_cek, lewat_due


def _tutup_rincian():
    """Dipanggil tombol Kembali: kembali ke tampilan Dashboard."""
    st.session_state.pop("kartu_terbuka", None)


def _navbar_rincian():
    """Navbar halaman rincian: hanya tombol Kembali, berada di dalam kartu di bawah header."""
    with st.container(key="navbar_rincian"):
        st.button("Kembali", icon=":material/arrow_back:", key="kembali_dashboard", on_click=_tutup_rincian)


def _halaman_rincian(ctx: KonteksAplikasi, judul_kartu: str, d: pd.DataFrame):
    """Halaman rincian satu kartu: header full-width di atas, lalu kartu berisi navbar Kembali dan tabel."""
    T.banner(f"Rincian: {judul_kartu}", f"{len(d)} pengadaan · filter: {ctx.label_filter}", "hijau")
    with st.container(key="kartu_rincian"):
        _navbar_rincian()
        rincian_kartu(ctx, judul_kartu, d)


def tampilkan(ctx: KonteksAplikasi):
    df = ctx.df
    data = ctx.data
    kartu_buka = st.session_state.get("kartu_terbuka")
    if kartu_buka and not df.empty:
        baris1, baris2, _, _ = _susun_kartu(ctx, df)
        cocok = [b for b in baris1 + baris2 if b[0] == kartu_buka]
        if cocok:
            _halaman_rincian(ctx, cocok[0][0], cocok[0][4])
            return
    st.session_state.pop("kartu_terbuka", None)

    tgl_panjang, data_per = _waktu_hero(data)
    T.banner_hero(
        "Dashboard Progress Pengadaan",
        f"Filter: {ctx.label_filter} · Pantau progres RKS, pengadaan, kontrak, dan target waktu dalam satu tampilan.",
        tanggal_teks=tgl_panjang,
        stat_kiri=("Total pengadaan", fmt_angka(len(df))),
        stat_kanan=("Data per", data_per),
    )
    if df.empty:
        st.info("Belum ada data. Buka halaman **Tracking**, lalu pilih bagian **Upload & Download** untuk mengisi data awal.")
        return
    baris1, baris2, n_cek, lewat_due = _susun_kartu(ctx, df)
    for label_seksi, warna_seksi, baris, kunci in (
        ("Dashboard status", "#0E9F6E", baris1, "r1"),
        ("Volume & monitoring", "#F59E0B", baris2, "r2"),
    ):
        T.seksi_garis(label_seksi, warna_seksi)
        i = T.kartu_klik([b[:4] for b in baris], kunci)
        if i is not None:
            # buka halaman rincian penuh (bukan pop-up): simpan judul kartu, lalu tampilkan ulang
            st.session_state["kartu_terbuka"] = baris[i][0]
            st.session_state["memuat"] = True  # tampilkan loading sampai halaman rincian siap
            st.rerun()
    if n_cek:
        st.warning(f"Ada **{n_cek}** pengadaan berstatus **Perlu Dicek**: sudah dikirim ke Laksdan tapi belum ada "
                   "kabar progresnya, atau ada di Rencana Pengadaan tapi tidak ada di Monitoring RKS Rendan. Klik kartu **Perlu Dicek** untuk melihat daftarnya, lalu update "
                   "kolom *Progress Pengadaan*-nya.")

    if True:
        kt = T.kartu_judul("Jumlah per metode & status", "#0F5C46", "metode")
        t = df.assign(metode=df["metode"].fillna("(Belum diisi)"))
        t.loc[t["kategori"].isin(["Non Molekul", "Beyond kWh"]), "metode"] = t["kategori"]
        tab = pd.crosstab(t["metode"], t["status"])
        tab = tab[[s for s in K.STATUS_URUT if s in tab.columns]]
        tab.insert(0, "Total", tab.sum(axis=1))
        tab.loc["TOTAL"] = tab.sum()
        kt.dataframe(T.warnai_status(tab), use_container_width=True)
    kiri, kanan = st.columns(2, gap="medium")
    with kiri:
        kt = T.kartu_judul("Komposisi status", "#134A6E", "komposisi")
        d = df["status"].value_counts().rename_axis("Status").reset_index(name="Jumlah")
        ch = alt.Chart(d).mark_arc(innerRadius=38).encode(
            theta="Jumlah:Q",
            color=alt.Color("Status:N",
                            scale=alt.Scale(domain=list(K.STATUS_WARNA), range=list(K.STATUS_WARNA.values())),
                            legend=alt.Legend(orient="right", title=None, labelLimit=200)),
            tooltip=["Status", "Jumlah"]
        ).properties(height=180, background="transparent").configure_view(fill=None, stroke=None)
        kt.altair_chart(ch, use_container_width=True)  # tinggi 180px = diameter donut, legend di sebelahnya

    with kanan:
        kt = T.kartu_judul("Volume per metode (MT)", "#134A6E", "volume")
        v = df[df["kategori"] == "Molekul"].groupby(df["metode"].fillna("(Belum diisi)")).agg(
            **{"Volume Pengadaan": ("volume_pengadaan", lambda x: pd.to_numeric(x, errors="coerce").sum()),
               "Volume Terkontrak": ("volume_kontrak", lambda x: pd.to_numeric(x, errors="coerce").sum())})
        kt.dataframe(v.style.format(lambda x: fmt_angka(x)), use_container_width=True)

    kt = T.kartu_judul("Lama proses sampai terkontrak (hari, dari Nodin RKS)", "#2563EB", "lama")
    ter = df[(df["status"] == "Terkontrak") & df["hari"].notna() & df["metode"].isin(K.METODE)]
    if not ter.empty:
        h = ter.groupby("metode")["hari"].agg(["count", "mean", "min", "max"]).round(1)
        h.columns = ["Jumlah", "Rata-rata", "Tercepat", "Terlama"]
        h["Target"] = [K.TARGET_HARI.get(m) for m in h.index]
        h["Sesuai Target"] = ter.assign(ok=ter["hari"] <= ter["target_hari"]).groupby("metode")["ok"].mean().map("{:.0%}".format)
        kt.dataframe(h, use_container_width=True)
    else:
        kt.caption("Belum ada pengadaan Molekul yang terkontrak.")

    kt = T.kartu_judul("Proses yang sudah lewat due date", "#DC2626", "lewat")
    lewat = lewat_due
    if lewat.empty:
        kt.success("Tidak ada pengadaan yang lewat due date.")
    else:
        kt.dataframe(lewat[["id", "metode", "pltu", "jenis_biomassa", "pic_pengadaan", "due_date", "tahapan", "hari"]]
                     .rename(columns=K.LABEL), hide_index=True, use_container_width=True)

    if len(ctx.tahun_ada) > 1:
        kt = T.kartu_judul("Tren per tahun (semua tahun)", "#0D9488", "tren")
        d = data.dropna(subset=["tahun"]).assign(Tahun=lambda x: x["tahun"].astype(int).astype(str))
        d = d.groupby(["Tahun", "status"]).size().reset_index(name="Jumlah")
        ch = alt.Chart(d).mark_bar().encode(
            x="Tahun:N", y="Jumlah:Q",
            color=alt.Color("status:N", title="Status",
                            scale=alt.Scale(domain=list(K.STATUS_WARNA), range=list(K.STATUS_WARNA.values()))),
            tooltip=["Tahun", "status", "Jumlah"]).properties(background="transparent").configure_view(fill=None, stroke=None)
        kt.altair_chart(ch, use_container_width=True)
