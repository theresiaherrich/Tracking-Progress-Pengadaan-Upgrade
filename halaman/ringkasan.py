"""Halaman: Dashboard (KPI, grafik status, tabel metode, dan halaman rincian kartu)."""
from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

from bersama import KonteksAplikasi, data_berubah, fmt_angka, kosongkan_teks, versi_data
import db
import ekspor
import konfigurasi as K
import olah
import sumber_excel as S
import tampilan as T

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

_JS_PROGRESS_TEKS = """function(p){
  var t = p.value; var s = p.data ? p.data._status : '';
  if (!t && p.data && p.data._tahap) { return p.data._tahap; }
  if (!t) { t = s || ''; }
  var ikon = {'Terkontrak':'','Gagal':'','Batal':'','Hold':'','Perlu Dicek':''}[t] || '';
  if (!ikon && s && s !== t) { return t + '  (' + s + ')'; }
  return ikon + t;
}"""
_JS_PROGRESS_WARNA = """function(p){
  var t = p.value || (p.data ? p.data._status : '');
  if (t === 'Terkontrak') return {color:'#15803D', fontWeight:'700', backgroundColor:'#DCFCE7', cursor:'pointer'};
  if (t === 'Gagal' || t === 'Batal') return {color:'#B91C1C', fontWeight:'700', backgroundColor:'#FEE2E2', cursor:'pointer'};
  if (t === 'Hold') return {color:'#A16207', fontWeight:'700', backgroundColor:'#FEF9C3', cursor:'pointer'};
  if (t === 'Perlu Dicek') return {color:'#BE185D', fontWeight:'700', backgroundColor:'#FCE7F3', cursor:'pointer'};
  return {backgroundColor:'#FFFBEB'};
}"""
_JS_DUE_WARNA = """function(p){
  var w = p.data ? p.data._due : '';
  if (w === 'lewat') return {backgroundColor:'#FCA5A5', color:'#7F1D1D', fontWeight:'700'};
  if (w === 'mendekati') return {backgroundColor:'#FDBA74', color:'#7C2D12', fontWeight:'700'};
  if (w === 'sedang') return {backgroundColor:'#FDE68A', color:'#713F12', fontWeight:'600'};
  if (w === 'aman') return {backgroundColor:'#BBF7D0', color:'#14532D', fontWeight:'600'};
  return {backgroundColor:'#FFFBEB'};
}"""

_NAMA_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
_NAMA_BULAN = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
               "September", "Oktober", "November", "Desember"]
_NAMA_BULAN_PDK = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def tabel_filter(t: pd.DataFrame, kunci: str, tinggi: int = 430, bisa_edit: dict | None = None) -> pd.DataFrame:
    """Tabel dengan filter di setiap judul kolom (seperti filter Excel). Mengembalikan baris yang lolos filter
    (beserta isi sel yang sudah diedit, kalau bisa_edit diisi: {label kolom: pilihan dropdown atau None})."""
    from st_aggrid import AgGrid, GridOptionsBuilder

    gb = GridOptionsBuilder.from_dataframe(t)
    gb.configure_default_column(filter="agTextColumnFilter", floatingFilter=True, sortable=True, resizable=True,
                                minWidth=110, suppressHeaderMenuButton=False,
                                filterParams={"buttons": ["reset"], "maxNumConditions": 1})
    for k in t.columns:
        if pd.api.types.is_numeric_dtype(t[k]):
            gb.configure_column(k, filter="agNumberColumnFilter", type=["numericColumn"])
    lebar = {"Status": 175, "Metode Pengadaan": 175, "PLTU / Lokasi": 190, "Jenis Biomassa": 170,
             "Nama Pekerjaan (Non Molekul)": 200, "Mitra Pemasok": 200, "Keterangan Pengadaan": 240,
             "Progress Pengadaan": 190, "Catatan": 200}
    for k, w in lebar.items():
        if k in t.columns:
            gb.configure_column(k, width=w, minWidth=w)
    if "ID" in t.columns:
        gb.configure_column("ID", width=80, minWidth=70, pinned="left")
    for k, pilihan in (bisa_edit or {}).items():
        if k not in t.columns:
            continue
        kw = {"editable": True, "cellStyle": {"backgroundColor": "#FFFBEB"}}
        if pilihan:
            ada = sorted({v for v in t[k].astype(str) if v and v not in pilihan})
            kw |= {"cellEditor": "agSelectCellEditor", "cellEditorParams": {"values": [""] + list(pilihan) + ada}}
        gb.configure_column(k, headerName=f"{k}", **kw)
    gb.configure_grid_options(enableCellTextSelection=not bisa_edit, ensureDomOrder=True, stopEditingWhenCellsLoseFocus=True,
                              singleClickEdit=False,
                              localeText={"filterOoo": "Filter…", "contains": "Mengandung", "equals": "Sama dengan",
                                          "notContains": "Tidak mengandung", "startsWith": "Diawali",
                                          "endsWith": "Diakhiri", "blank": "Kosong", "notBlank": "Tidak kosong",
                                          "lessThan": "Kurang dari", "greaterThan": "Lebih dari",
                                          "notEqual": "Tidak sama dengan", "resetFilter": "Reset",
                                          "noRowsToShow": "Tidak ada data"})
    hasil = AgGrid(t, gridOptions=gb.build(), height=tinggi, key=kunci, theme="streamlit",
                   update_on=["filterChanged", "cellValueChanged"], data_return_mode="FILTERED_AND_SORTED",
                   show_toolbar=False, show_search=False, show_download_button=False)
    data = hasil["data"] if hasil is not None and hasil["data"] is not None else t
    return pd.DataFrame(data) if not isinstance(data, pd.DataFrame) else data


def _tgl_teks(v):
    d = olah.tanggal(v)
    return d.strftime("%d/%m/%Y") if d else ""


def simpan_rincian(ctx: KonteksAplikasi, asli: pd.DataFrame, hasil: pd.DataFrame, d: pd.DataFrame, judul_kartu: str):
    """Bandingkan isi tabel rincian dengan aslinya, lalu tampilkan tombol simpan."""
    tombol_simpan(ctx, hitung_perubahan(asli, hasil, d), judul_kartu)


def hitung_perubahan(asli: pd.DataFrame, hasil: pd.DataFrame, d: pd.DataFrame) -> dict:
    """{id: {kolom: nilai_baru}} dari sel yang diedit di tabel rincian."""
    if hasil is None or hasil.empty or "ID" not in hasil:
        return {}
    lab2key = {K.LABEL[k]: k for k in EDIT_RINCIAN}
    awal = asli.set_index("ID")
    db_lama = d.set_index("id")
    perubahan = {}
    for r in hasil.to_dict("records"):
        id_ = pd.to_numeric(r.get("ID"), errors="coerce")
        if pd.isna(id_) or int(id_) not in awal.index:
            continue
        id_ = int(id_)
        for lab, k in lab2key.items():
            if lab not in r:
                continue
            baru, dulu = r.get(lab), awal.at[id_, lab]
            if str("" if baru is None or (isinstance(baru, float) and pd.isna(baru)) else baru).strip() == \
                    str("" if dulu is None or (isinstance(dulu, float) and pd.isna(dulu)) else dulu).strip():
                continue
            nilai = olah.rapikan_baris({k: baru if str(baru).strip() != "" else None}).get(k)
            if not S._sama(nilai, olah.rapikan_baris({k: db_lama.at[id_, k]}).get(k)):
                perubahan.setdefault(id_, {})[k] = nilai
    return perubahan


def tombol_simpan(ctx: KonteksAplikasi, perubahan: dict, judul_kartu: str):
    if not perubahan:
        return
    n_kolom = sum(len(v) for v in perubahan.values())
    st.info(f"Ada perubahan yang belum disimpan: **{len(perubahan)}** pengadaan, **{n_kolom}** sel.")
    c1, c2 = st.columns([1, 3])
    if c1.button("Simpan perubahan", type="primary", key=f"simpan_rinci_{judul_kartu}"):
        db.ubah(ctx.engine, perubahan, ctx.nama, f"Rincian kartu ({judul_kartu})")
        data_berubah()
        st.toast("Tersimpan")
        st.rerun()
    if c2.button("Batalkan", key=f"batal_rinci_{judul_kartu}"):
        data_berubah()
        st.rerun()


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


def _siapkan_tabel_total(x: pd.DataFrame, kolom: list[str]) -> pd.DataFrame:
    t = x[kolom].copy()
    t["_status"] = x["status"].values
    hari_ini = date.today()
    t["_sisa"] = [((olah.tanggal(dd) - hari_ini).days if olah.tanggal(dd) and s_ in ("Proses RKS", "Proses Pengadaan")
                   else None) for dd, s_ in zip(x["due_date"], x["status"])]
    t["_sisa"] = pd.to_numeric(t["_sisa"], errors="coerce")
    # tahap proses pengadaan dari kolom Keterangan (Excel Rencana Pengadaan), kalau Progress belum diisi
    t["_tahap"] = [("" if olah.teks(th) or s_ != "Proses Pengadaan" else
                    (olah.teks(ket) or "tahap belum diisi")) for th, s_, ket in
                   zip(x["tahapan"], x["status"], x["keterangan_pengadaan"])]
    t["_due"] = [warna_due(n, m) or "" for n, m in zip(t["_sisa"], x["metode"])]
    t["_alasan"] = [(_alasan(r).replace("**", "").replace("_", "") if r["status"] in ("Gagal", "Batal", "Hold", "Perlu Dicek")
                     else "") for r in x.to_dict("records")]
    for k in ("tanggal_nodin_rks", "due_date", "tanggal_kontrak"):
        if k in t:
            t[k] = t[k].map(_tgl_teks)
    for k in ("id", "tahun"):
        t[k] = pd.to_numeric(t[k], errors="coerce").astype("Int64")
    return kosongkan_teks(t).rename(columns=K.LABEL | {"id": "ID"})


def _grid_total(t: pd.DataFrame, kunci: str, tinggi: int, bisa_edit: bool):
    from st_aggrid import AgGrid, GridOptionsBuilder, JsCode

    gb = GridOptionsBuilder.from_dataframe(t)
    gb.configure_default_column(filter="agTextColumnFilter", floatingFilter=True, sortable=True, resizable=True,
                                minWidth=105, filterParams={"buttons": ["reset"], "maxNumConditions": 1})
    for k in ("_status", "_sisa", "_due", "_alasan", "_tahap"):
        gb.configure_column(k, hide=True)
    for k in t.columns:
        if k not in ("_sisa",) and pd.api.types.is_numeric_dtype(t[k]):
            gb.configure_column(k, filter="agNumberColumnFilter", type=["numericColumn"])
    lebar = {"PLTU / Lokasi": 180, "Jenis Biomassa": 160, "Mitra Pemasok": 200, "Progress Pengadaan": 200,
             "Nama Pekerjaan (Non Molekul)": 260, "Jangka Waktu": 140}
    for k, w in lebar.items():
        if k in t.columns:
            gb.configure_column(k, width=w, minWidth=w)
    gb.configure_column("ID", width=80, minWidth=70, pinned="left")
    if bisa_edit:
        for k, pilihan in EDIT_RINCIAN.items():
            lab = K.LABEL[k]
            if lab not in t.columns:
                continue
            kw = {"editable": True, "cellStyle": {"backgroundColor": "#FFFBEB"}}
            if pilihan:
                ada = sorted({v for v in t[lab].astype(str) if v and v not in pilihan})
                kw |= {"cellEditor": "agSelectCellEditor", "cellEditorParams": {"values": [""] + list(pilihan) + ada}}
            gb.configure_column(lab, headerName=f"{lab}", **kw)
    prog = K.LABEL["tahapan"]
    gb.configure_column(prog, valueFormatter=JsCode(_JS_PROGRESS_TEKS), cellStyle=JsCode(_JS_PROGRESS_WARNA),
                        editable=bisa_edit, headerName=prog, tooltipField="_alasan",
                        filterValueGetter=JsCode("function(p){return p.data['%s'] || p.data._tahap || p.data._status;}" % prog))
    due = K.LABEL["due_date"]
    if due in t.columns:
        gb.configure_column(due, cellStyle=JsCode(_JS_DUE_WARNA), editable=bisa_edit,
                            headerName=due)
    gb.configure_selection("single", use_checkbox=False)
    gb.configure_grid_options(ensureDomOrder=True, stopEditingWhenCellsLoseFocus=True, tooltipShowDelay=200,
                              tooltipInteraction=True,
                              localeText={"filterOoo": "Filter…", "contains": "Mengandung", "equals": "Sama dengan",
                                          "notContains": "Tidak mengandung", "blank": "Kosong",
                                          "notBlank": "Tidak kosong", "noRowsToShow": "Tidak ada data"})
    return AgGrid(t, gridOptions=gb.build(), height=tinggi, key=kunci, theme="streamlit", allow_unsafe_jscode=True,
                  update_on=["filterChanged", "cellValueChanged", "selectionChanged"],
                  data_return_mode="FILTERED_AND_SORTED", show_toolbar=False, show_search=False,
                  show_download_button=False)


def _baris_terpilih(hasil) -> int | None:
    sel = getattr(hasil, "selected_rows", None) if hasil is not None else None
    if sel is None:
        return None
    sel = pd.DataFrame(sel)
    if sel.empty or "ID" not in sel:
        return None
    v = pd.to_numeric(sel["ID"].iloc[0], errors="coerce")
    return None if pd.isna(v) else int(v)


def rincian_total(ctx: KonteksAplikasi, judul_kartu: str, d: pd.DataFrame):
    x = d.sort_values(["tahun", "tanggal_nodin_rks", "id"], ascending=False, na_position="last")
    mol = x[x["kategori"] != "Non Molekul"]
    non = x[x["kategori"] == "Non Molekul"]
    st.caption("Ketik di kotak bawah judul kolom untuk memfilter. **Klik satu baris** untuk melihat penjelasannya "
               "(misal kenapa Gagal / Batal / Hold / Perlu Dicek)."
               + (" Kolom berlatar kuning bisa diedit dengan **klik 2x**." if ctx.bisa_edit else ""))
    st.caption("Due Date (sesuai target metode: PL & Penunjukan 30 hari, Tender Terbatas 60, Tender Terbuka 90): "
               "aman (sisa > 50% target) · sedang (20–50%) · mendekati (< 20%) · lewat. "
               "Progress: Terkontrak · Gagal/Batal · Hold · Perlu Dicek (arahkan mouse ke sel untuk penjelasan).")
    perubahan, ids, pilih = {}, set(), None
    for nama, bag, kolom, tinggi in (("Molekul", mol, KOLOM_TOTAL_MOL, 420),
                                     ("Non Molekul", non, KOLOM_TOTAL_NON, 300)):
        T.judul(f"{nama} ({len(bag)})", "#0F5C46" if nama == "Molekul" else "#0D9488")
        if bag.empty:
            st.caption("Tidak ada.")
            continue
        t = _siapkan_tabel_total(bag, kolom)
        hasil = _grid_total(t, f"gt_{nama}_{judul_kartu}_{versi_data()}", tinggi, ctx.bisa_edit)
        lolos = pd.DataFrame(hasil["data"]) if hasil is not None and hasil["data"] is not None else t
        ids |= set(pd.to_numeric(lolos["ID"], errors="coerce").dropna().astype(int))
        if ctx.bisa_edit:
            for k, v in hitung_perubahan(t.drop(columns=["_status", "_sisa", "_due", "_alasan", "_tahap"]), lolos, d).items():
                perubahan.setdefault(k, {}).update(v)
        pilih = _baris_terpilih(hasil)
        if pilih is not None and pilih in set(d["id"]):  # penjelasan langsung di bawah tabel yang diklik
            r = d[d["id"] == pilih].iloc[0].to_dict()
            nama_p = " · ".join(str(v) for v in (r.get("pltu") or r.get("pekerjaan"), r.get("jenis_biomassa"),
                                                 r.get("mitra_pemasok") or r.get("calon_penyedia")) if olah.teks(v))
            with st.container(border=True):
                st.markdown(f"**Penjelasan #{pilih}** · {nama_p} · {T.label_status(r.get('status'))}")
                st.markdown(_alasan(r))
    tombol_simpan(ctx, perubahan, judul_kartu)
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
    x["Metode / Kategori"] = x["metode"].where(x["kategori"] == "Molekul", x["kategori"]).fillna("(Belum diisi)")
    urut = ["tanggal_kontrak"] if judul_kartu.startswith(("Terkontrak", "Volume")) else ["tanggal_nodin_rks"]
    x = x.sort_values(urut + ["id"], ascending=False, na_position="last")
    t = x[[k for k in KOLOM_RINCIAN if k in x.columns]].copy()
    t.insert(3, "catatan", ["Belum ada PIC Pengadaan" if st_ == "Proses Pengadaan" and not olah.teks(p) else ""
                            for st_, p in zip(x["status"], x["pic_pengadaan"])])
    t["status"] = t["status"].map(T.label_status)
    for k in ("tanggal_nodin_rks", "due_date", "tanggal_kontrak"):
        t[k] = t[k].map(_tgl_teks)
    for k in ("id", "tahun", "hari"):
        t[k] = pd.to_numeric(t[k], errors="coerce").astype("Int64")
    if not t["catatan"].any():
        t = t.drop(columns=["catatan"])
    t = kosongkan_teks(t).rename(columns=K.LABEL | {"id": "ID", "status": "Status", "hari": "Hari",
                                                    "catatan": "Catatan"})
    st.caption("Ketik di kotak bawah judul kolom untuk memfilter (misal PLTU, metode, PIC), atau klik judul kolom "
               "kolom untuk pilihan filter lain. Klik judul kolom untuk mengurutkan.")
    edit_lab = {K.LABEL[k]: v for k, v in EDIT_RINCIAN.items()} if ctx.bisa_edit else None
    if ctx.bisa_edit:
        st.caption("Kolom berlatar kuning bisa diedit: **klik 2x** sel → ubah → Enter. Tanggal ditulis "
                   "DD/MM/YYYY. Setelah selesai, tekan **Simpan perubahan** di bawah tabel.")
    lolos = tabel_filter(t, f"grid_{judul_kartu}_{versi_data()}", bisa_edit=edit_lab)
    if ctx.bisa_edit:
        simpan_rincian(ctx, t, lolos, d, judul_kartu)
    ids = set(pd.to_numeric(lolos["ID"], errors="coerce").dropna().astype(int)) if "ID" in lolos else set(x["id"])
    x = x[x["id"].isin(ids)]
    st.caption(f"Filter di samping kiri: {ctx.label_filter} · **{len(x)} dari {len(d)} pengadaan** tampil")
    st.download_button("Download daftar ini (Excel)", ekspor.buat_excel(d[d["id"].isin(ids)]),
                       file_name=f"Rincian_{judul_kartu.replace(' ', '_').replace('/', '')}_{date.today():%Y%m%d}.xlsx")
    if x.empty:
        return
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
    if ctx.bisa_edit:
        st.caption("Untuk mengubah data, pakai halaman **Tracking** (bagian Daftar Pengadaan atau Tambah / Ubah), cari dengan ID di atas.")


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
            st.rerun()
    if n_cek:
        st.warning(f"Ada **{n_cek}** pengadaan berstatus **Perlu Dicek**: sudah dikirim ke Laksdan tapi belum ada "
                   "kabar progresnya, atau ada di Rencana Pengadaan tapi tidak ada di Monitoring RKS Rendan. Klik kartu **Perlu Dicek** untuk melihat daftarnya, lalu update "
                   "kolom *Progress Pengadaan*-nya.")

    if True:
        T.judul("Jumlah per metode & status", "#0F5C46")
        t = df.assign(metode=df["metode"].fillna("(Belum diisi)"))
        t.loc[t["kategori"].isin(["Non Molekul", "Beyond kWh"]), "metode"] = t["kategori"]
        tab = pd.crosstab(t["metode"], t["status"])
        tab = tab[[s for s in K.STATUS_URUT if s in tab.columns]]
        tab.insert(0, "Total", tab.sum(axis=1))
        tab.loc["TOTAL"] = tab.sum()
        st.dataframe(T.warnai_status(tab), use_container_width=True)
    kiri, kanan = st.columns([2, 3])
    with kiri:
        T.judul("Komposisi status", "#7C3AED")
        d = df["status"].value_counts().rename_axis("Status").reset_index(name="Jumlah")
        ch = alt.Chart(d).mark_arc(innerRadius=60).encode(
            theta="Jumlah:Q",
            color=alt.Color("Status:N", scale=alt.Scale(domain=list(K.STATUS_WARNA), range=list(K.STATUS_WARNA.values()))),
            tooltip=["Status", "Jumlah"])
        st.altair_chart(ch, use_container_width=True)

    with kanan:
        T.judul("Volume per metode (MT)", "#B45309")
        v = df[df["kategori"] == "Molekul"].groupby(df["metode"].fillna("(Belum diisi)")).agg(
            **{"Volume Pengadaan": ("volume_pengadaan", lambda x: pd.to_numeric(x, errors="coerce").sum()),
               "Volume Terkontrak": ("volume_kontrak", lambda x: pd.to_numeric(x, errors="coerce").sum())})
        st.dataframe(v.style.format(lambda x: fmt_angka(x)), use_container_width=True)

    T.judul("Lama proses sampai terkontrak (hari, dari Nodin RKS)", "#2563EB")
    ter = df[(df["status"] == "Terkontrak") & df["hari"].notna() & df["metode"].isin(K.METODE)]
    if not ter.empty:
        h = ter.groupby("metode")["hari"].agg(["count", "mean", "min", "max"]).round(1)
        h.columns = ["Jumlah", "Rata-rata", "Tercepat", "Terlama"]
        h["Target"] = [K.TARGET_HARI.get(m) for m in h.index]
        h["Sesuai Target"] = ter.assign(ok=ter["hari"] <= ter["target_hari"]).groupby("metode")["ok"].mean().map("{:.0%}".format)
        st.dataframe(h, use_container_width=True)

    T.judul("Proses yang sudah lewat due date", "#DC2626")
    lewat = lewat_due
    if lewat.empty:
        st.success("Tidak ada pengadaan yang lewat due date.")
    else:
        st.dataframe(lewat[["id", "metode", "pltu", "jenis_biomassa", "pic_pengadaan", "due_date", "tahapan", "hari"]]
                     .rename(columns=K.LABEL), hide_index=True, use_container_width=True)

    if len(ctx.tahun_ada) > 1:
        T.judul("Tren per tahun (semua tahun)", "#0D9488")
        d = data.dropna(subset=["tahun"]).assign(Tahun=lambda x: x["tahun"].astype(int).astype(str))
        d = d.groupby(["Tahun", "status"]).size().reset_index(name="Jumlah")
        ch = alt.Chart(d).mark_bar().encode(
            x="Tahun:N", y="Jumlah:Q",
            color=alt.Color("status:N", title="Status",
                            scale=alt.Scale(domain=list(K.STATUS_WARNA), range=list(K.STATUS_WARNA.values()))),
            tooltip=["Tahun", "status", "Jumlah"])
        st.altair_chart(ch, use_container_width=True)
