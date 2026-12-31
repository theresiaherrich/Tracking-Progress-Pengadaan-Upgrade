"""Tabel kelola: satu gaya tabel untuk semua tabel yang bisa dicari, difilter, diubah, dan dihapus.

- Tampilan biasa: tabel bisa di-scroll, klik baris untuk memilih (dipakai untuk Hapus).
- Tombol Ubah: masuk mode ubah, sel langsung bisa diedit di tabel. Simpan / Batal.
- Hapus di mode ubah: centang kolom "Hapus" di tabel lalu tekan Hapus.
- Toolbar satu baris: Cari, Filter, Tambah, Ubah, Simpan, Hapus.
"""
import html
import io
import re
from dataclasses import dataclass
from datetime import date

import pandas as pd
import streamlit as st

import konfigurasi as K
import olah
import tampilan as T
from bersama import data_berubah
import ekspor

TINGGI = 520
TIPE_CARI = ("text", "area", "pilih", "status")

CSS = """
.tk-judul{font-size:1.05rem;font-weight:700;color:#0F2F45;display:flex;align-items:center;gap:10px;
  min-height:38px}
.tk-badge{background:#EDF2F7;color:#134A6E;border-radius:999px;padding:2px 10px;font-size:.78rem;font-weight:600}
[class*="st-key-tk_"]{border-radius:14px !important;background:#FFFFFF}
[class*="st-key-tk_"] .tk-info{color:#5B6B76;font-size:.82rem}
[class*="st-key-tk_"] .kosong-none{color:#5B6B76}
[class*="st-key-tk_"] [data-testid="stPopoverBody"]{width:250px;max-width:250px;padding:10px}
[data-testid="stDialog"] [data-testid="stWidgetLabel"]{background:transparent !important;padding:0 !important;margin-bottom:2px}
[data-testid="stDialog"] [data-testid="stWidgetLabel"] p{font-size:.86rem;font-weight:600;color:#0F2F45}
[data-testid="stDialog"] [data-testid="stElementContainer"]{background:transparent !important}
[data-testid="stDialog"] [data-testid="stForm"]{border:none !important;padding:0 !important}
[data-testid="stDialog"] [data-testid="stFileUploaderDropzone"]{border-radius:10px}
"""


@dataclass
class Kolom:
    """Satu kolom tabel. kunci = nama kolom di data (kolom database, atau kolom hitungan)."""
    kunci: str
    label: str
    tipe: str = "text"            # text | area | num | int | date | pilih | status | persen | id
    pilihan: list | None = None   # pilihan dropdown saat diubah / ditambah
    ubah: bool = False            # bisa diubah langsung di tabel (mode Ubah) dan lewat form Tambah
    filter: bool = False          # tampil di tombol Filter
    lebar: int | None = None      # lebar kolom (px)
    isi: object = None            # fungsi(baris) -> nilai yang tampil (None = pakai nilai kolom)
    warna: object = None          # fungsi(baris) -> CSS untuk sel (None = tanpa warna)


# ---------------------------------------------------------------------------
# Helper nilai
# ---------------------------------------------------------------------------
def _angka(v):
    try:
        x = pd.to_numeric(v, errors="coerce")
    except (TypeError, ValueError):
        return None
    return None if pd.isna(x) else float(x)


def _bersih(c: Kolom, v):
    """Ubah nilai sel jadi bentuk yang siap disimpan ke database."""
    if c.tipe == "date":
        return olah.tanggal(v)
    if c.tipe in ("num", "int", "persen"):
        x = _angka(v)
        return None if x is None else (int(x) if c.tipe == "int" else x)
    return olah.teks(v)


def _sama(a, b) -> bool:
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, float) or isinstance(b, float):
        return abs(float(a) - float(b)) < 1e-9
    return a == b


def _ringkas(baris: dict) -> str:
    bagian = [olah.teks(baris.get(k)) for k in ("pltu", "pekerjaan", "mitra_pemasok", "calon_penyedia",
                                                "jenis_biomassa")]
    return " · ".join(b for b in bagian if b) or "(tanpa nama)"


def _css_status(s) -> str:
    warna = K.STATUS_WARNA.get(s)
    if not warna:
        return ""
    return (f"background-color:{T._tint(warna, 0.22)};color:{warna};"
            f"border:1px solid {T._tint(warna, 0.45)}")


def _teks_series(s: pd.Series) -> pd.Series:
    return s.map(olah.teks)


# ---------------------------------------------------------------------------
# Susun tabel tampilan + warna + konfigurasi kolom
# ---------------------------------------------------------------------------
def _siapkan(sl: pd.DataFrame, kolom: list[Kolom]):
    rows = sl.to_dict("records")
    tampil, css = {}, {}
    for c in kolom:
        nilai = [c.isi(r) if c.isi else r.get(c.kunci) for r in rows]
        if c.tipe == "date":
            tampil[c.label] = [olah.tanggal(v) for v in nilai]
        elif c.tipe in ("num", "persen", "int", "id"):
            tampil[c.label] = [_angka(v) for v in nilai]
        else:
            tampil[c.label] = [olah.teks(v) or "" for v in nilai]
        if c.tipe == "status":
            css[c.label] = [_css_status(v) for v in nilai]
        elif c.warna:
            css[c.label] = [c.warna(r) or "" for r in rows]
        else:
            css[c.label] = [""] * len(rows)
    t = pd.DataFrame(tampil)
    for c in kolom:
        if c.tipe in ("int", "id"):
            t[c.label] = pd.to_numeric(t[c.label], errors="coerce").astype("Int64")
    return t, pd.DataFrame(css, index=t.index)


def _konfigurasi(kolom: list[Kolom]) -> dict:
    cfg = {}
    for c in kolom:
        if c.tipe == "id":
            cfg[c.label] = st.column_config.NumberColumn(c.label, format="%d", width="small")
        elif c.tipe == "date":
            cfg[c.label] = st.column_config.DateColumn(c.label, format="DD/MM/YYYY", width=c.lebar)
        elif c.tipe == "num":
            cfg[c.label] = st.column_config.NumberColumn(c.label, format="localized", width=c.lebar)
        elif c.tipe == "int":
            cfg[c.label] = st.column_config.NumberColumn(c.label, format="%d", width=c.lebar)
        elif c.tipe == "persen":
            cfg[c.label] = st.column_config.ProgressColumn(c.label, min_value=0, max_value=1,
                                                           format="percent", width=c.lebar)
        else:
            cfg[c.label] = st.column_config.TextColumn(c.label, width=c.lebar)
    return cfg


def _konfigurasi_edit(kolom: list[Kolom], t: pd.DataFrame) -> dict:
    """Konfigurasi kolom untuk mode Ubah: kolom yang bisa diubah pakai dropdown / isian sesuai tipe."""
    cfg = _konfigurasi(kolom)
    for c in kolom:
        if not c.ubah:
            continue
        if c.tipe == "date":
            cfg[c.label] = st.column_config.DateColumn(c.label, format="DD/MM/YYYY", width=c.lebar)
        elif c.tipe == "int":
            cfg[c.label] = st.column_config.NumberColumn(c.label, format="%d", step=1, width=c.lebar)
        elif c.tipe == "num":
            cfg[c.label] = st.column_config.NumberColumn(c.label, format="%g", width=c.lebar)
        elif c.tipe == "pilih":
            ada = sorted({v for v in t[c.label].astype(str) if v and v not in (c.pilihan or [])})
            cfg[c.label] = st.column_config.SelectboxColumn(c.label, options=list(c.pilihan or []) + ada,
                                                            width=c.lebar)
        else:
            cfg[c.label] = st.column_config.TextColumn(c.label, width=c.lebar)
    return cfg


# ---------------------------------------------------------------------------
# Form Tambah dan dialog Hapus
# ---------------------------------------------------------------------------
def _isian_satu(c: Kolom, kw: str):
    if c.tipe == "date":
        return st.date_input(c.label, value=None, format="DD/MM/YYYY", key=kw)
    if c.tipe in ("num", "int", "persen"):
        return st.number_input(c.label, value=None, step=1 if c.tipe == "int" else None,
                               format="%d" if c.tipe == "int" else "%g", key=kw)
    if c.tipe == "pilih":
        opsi = [""] + list(c.pilihan or [])
        return st.selectbox(c.label, opsi, index=0, format_func=lambda x: x or "—", key=kw)
    if c.tipe == "area":
        return st.text_area(c.label, value="", height=90, key=kw)
    return st.text_input(c.label, value="", key=kw)


def _isian(kolom: list[Kolom], pref: str) -> dict:
    nilai = {}
    kiri, kanan = st.columns(2)
    isi = [c for c in kolom if c.ubah]
    for i, c in enumerate(isi):
        with (kiri if i % 2 == 0 else kanan):
            nilai[c.kunci] = _isian_satu(c, f"{pref}_{c.kunci}")
    return nilai


def _baca_baris(df: pd.DataFrame, kolom: list[Kolom], awal: dict | None):
    """Cocokkan kolom file dengan kolom tabel, validasi tiap baris.

    Mengembalikan (siap, dilewati, tak_dikenal):
      siap       : list dict baris yang siap ditambahkan
      dilewati   : list (nomor_baris_di_file, alasan)
      tak_dikenal: nama kolom di file yang tidak dipakai
    """
    peta = {}
    for c in kolom:
        if c.ubah:
            for nama in (c.label, c.kunci):
                peta.setdefault(str(nama).strip().lower(), c)
    cocok = {col: peta[str(col).strip().lower()] for col in df.columns if str(col).strip().lower() in peta}
    tak_dikenal = [str(col) for col in df.columns if col not in cocok]
    siap, dilewati = [], []
    for i, row in df.iterrows():
        baris, alasan = {}, None
        for col, c in cocok.items():
            v = row[col]
            if pd.isna(v) or str(v).strip() == "":
                continue
            nilai = _bersih(c, v)
            if nilai is None:
                alasan = f"{c.label}: nilai “{v}” tidak dikenali"
                break
            if c.tipe == "pilih" and c.pilihan and nilai not in c.pilihan:
                alasan = f"{c.label}: “{nilai}” tidak ada di pilihan"
                break
            baris[c.kunci] = nilai
        if alasan is None and not baris:
            alasan = "baris kosong"
        if alasan:
            dilewati.append((int(i) + 2, alasan))  # +2: baris judul dan nomor mulai dari 1
        else:
            siap.append({**(awal or {}), **baris})
    return siap, dilewati, tak_dikenal


def _tabel_contoh(kolom: list[Kolom]) -> bytes:
    """Template Excel kosong dengan judul kolom yang bisa diisi."""
    buf = io.BytesIO()
    pd.DataFrame(columns=[c.label for c in kolom if c.ubah]).to_excel(buf, index=False)
    return buf.getvalue()


def _pratinjau(df: pd.DataFrame, kolom: list[Kolom], awal, pref: str, tambah):
    siap, dilewati, tak_dikenal = _baca_baris(df, kolom, awal)
    c = st.columns(3)
    c[0].metric("Siap ditambahkan", len(siap))
    c[1].metric("Dilewati", len(dilewati))
    c[2].metric("Kolom diabaikan", len(tak_dikenal))
    if tak_dikenal:
        st.caption("Kolom yang tidak dikenali dan diabaikan: " + ", ".join(tak_dikenal))
    if dilewati:
        with st.expander(f"Lihat {len(dilewati)} baris yang dilewati"):
            st.dataframe(pd.DataFrame(dilewati, columns=["Baris di file", "Alasan"]), hide_index=True,
                         use_container_width=True)
    if not siap:
        st.warning("Tidak ada baris yang bisa ditambahkan. Perbaiki baris yang dilewati, lalu coba lagi.")
        return
    label = {c.kunci: c.label for c in kolom}
    with st.expander("Pratinjau", expanded=True):
        st.dataframe(pd.DataFrame(siap).rename(columns=label).head(50), hide_index=True, use_container_width=True)
        if len(siap) > 50:
            st.caption(f"Menampilkan 50 dari {len(siap)} baris.")
    if st.button(f"Tambahkan {len(siap)} data", type="primary", key=f"{pref}_go", use_container_width=True):
        for baris in siap:
            tambah(baris)
        data_berubah()
        st.rerun()


@st.dialog("Tambah data", width="large")
def _dialog_tambah(kolom, tambah, awal, pref):
    if awal:
        st.caption("Otomatis diisi: " + ", ".join(f"{k} = {v}" for k, v in awal.items()))
    t_form, t_imp, t_tempel = st.tabs(["Isi form", "Import Excel", "Tempel dari Excel"])

    with t_form:
        with st.form(f"{pref}_form", border=False):
            nilai = _isian(kolom, f"{pref}_tb")
            kirim = st.form_submit_button("Simpan data baru", type="primary", use_container_width=True)
        if kirim:
            baris = {c.kunci: _bersih(c, nilai.get(c.kunci)) for c in kolom if c.ubah}
            baris = {k: v for k, v in baris.items() if v not in (None, "")}
            if not baris:
                st.error("Isi minimal satu kolom.")
            else:
                tambah({**(awal or {}), **baris})
                data_berubah()
                st.rerun()

    with t_imp:
        st.caption("Unggah file Excel (.xlsx) atau CSV. Baris pertama harus berisi judul kolom seperti di tabel.")
        st.download_button("Unduh template kosong", _tabel_contoh(kolom), file_name="template_tambah_data.xlsx",
                           icon=":material/download:", key=f"{pref}_tpl")
        berkas = st.file_uploader("File Excel atau CSV", type=["xlsx", "xlsm", "csv"], key=f"{pref}_berkas")
        if berkas is not None:
            try:
                df_file = (pd.read_csv(berkas) if berkas.name.lower().endswith(".csv")
                           else pd.read_excel(berkas))
            except Exception:
                st.error("File tidak bisa dibaca. Pastikan file Excel atau CSV yang benar.")
            else:
                _pratinjau(df_file, kolom, awal, f"{pref}_imp", tambah)

    with t_tempel:
        st.caption("Salin baris dari Excel (termasuk baris judul kolom), lalu tempel di kotak ini.")
        teks = st.text_area("Tempel di sini", height=160, key=f"{pref}_tempel",
                            placeholder="Judul kolom dipisah tab, lalu tiap baris data.")
        if teks.strip():
            try:
                df_tempel = pd.read_csv(io.StringIO(teks), sep="\t", dtype=str)
            except Exception:
                df_tempel = None
            if df_tempel is None or df_tempel.shape[1] < 2:
                st.error("Data belum terbaca. Salin dari Excel (dipisah tab) dengan baris pertama berisi judul kolom.")
            else:
                _pratinjau(df_tempel, kolom, awal, f"{pref}_tmp", tambah)



@st.dialog("Hapus data")
def _dialog_hapus(ids, daftar, hapus, pref):
    st.write(f"Yakin mau menghapus **{len(ids)} data** berikut? Tindakan ini tidak bisa dibatalkan.")
    for teks in daftar:
        st.caption(teks)
    c1, c2 = st.columns(2)
    if c1.button("Ya, hapus", type="primary", key=f"{pref}_yahapus", use_container_width=True):
        hapus(ids)
        data_berubah()
        st.rerun()
    if c2.button("Batal", key=f"{pref}_batalhapus", use_container_width=True):
        st.rerun()


def _balik(kunci: str):
    st.session_state[kunci] = not st.session_state.get(kunci, False)


# ---------------------------------------------------------------------------
# Komponen utama
# ---------------------------------------------------------------------------
def tabel_kelola(df: pd.DataFrame, kolom: list[Kolom], *, kunci: str, judul: str, bisa_edit: bool,
                 tab: list | None = None, ubah=None, hapus=None, tambah=None, tambah_awal=None,
                 pilih: bool = True, pesan_bantuan: str | None = None) -> dict:
    """Tampilkan tabel kelola.

    df          : data mentah (wajib kolom 'id').
    kolom       : daftar Kolom; urutan = urutan kolom di tabel. Kolom 'id' sebaiknya yang pertama.
    tab         : [(nama, fungsi_filter(df)->bool Series atau None untuk semua)] — tab status di atas tabel.
    ubah        : fungsi(perubahan: {id: {kolom: nilai}}) -> None. Tanpa ini, tombol Ubah tidak tampil.
    hapus       : fungsi(ids: [int]) -> None. Tanpa ini, tombol Hapus tidak tampil.
    tambah      : fungsi(baris: dict) -> None. Tanpa ini, tombol Tambah tidak tampil.
    tambah_awal : fungsi(nama_tab) -> dict nilai awal untuk data baru (misal metode dari tab).
    pilih       : False = baris tidak bisa dipilih.

    Mengembalikan {"lolos": set[int] id yang lolos filter & pencarian, "pilih": list[int] id yang dipilih}.
    """
    k = re.sub(r"\W", "_", kunci)
    d = df.reset_index(drop=True)
    bisa_ubah = bisa_edit and ubah is not None and any(c.ubah for c in kolom)
    bisa_tambah = bisa_edit and tambah is not None
    bisa_hapus = bisa_edit and hapus is not None
    pref = f"tk_{k}"
    mode_key = f"{pref}_mode"
    if not bisa_ubah:
        st.session_state[mode_key] = False
    mode = bool(st.session_state.get(mode_key, False))

    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)
    with st.container(border=True, key=f"tk_{k}"):
        # --- judul ---
        st.markdown(f'<div class="tk-judul">{html.escape(judul)} '
                    f'<span class="tk-badge">{len(d):,}</span></div>'.replace(",", "."),
                    unsafe_allow_html=True)

        # --- tab status ---
        m = pd.Series(True, index=d.index)
        pilih_tab = None
        if tab:
            nama_tab = [n for n, _ in tab]
            masks = {n: (f(d).fillna(False) if f else pd.Series(True, index=d.index)) for n, f in tab}
            pilih_tab = st.segmented_control("Status", nama_tab, default=nama_tab[0], key=f"{pref}_tab",
                                             format_func=lambda n: f"{n} · {int(masks[n].sum())}" if n in masks else str(n),
                                             label_visibility="collapsed") or nama_tab[0]
            m &= masks[pilih_tab]

        # --- toolbar satu baris: cari | filter | tambah | ubah | simpan | hapus ---
        # kolom toolbar hanya untuk tombol yang benar-benar tampil (tidak ada celah kosong)
        slot = (["cari", "filter"] + (["tambah"] if bisa_tambah else []) + (["ubah"] if bisa_ubah else [])
                + (["simpan"] if mode else []) + (["hapus"] if bisa_hapus else []) + ["export"])
        ix = {nama: i for i, nama in enumerate(slot)}
        tb = st.columns([3] + [1.4] * (len(slot) - 1), vertical_alignment="center")
        sig_filter = []
        with tb[ix["filter"]].popover("Filter", icon=":material/filter_alt:", use_container_width=True):
            for c in kolom:
                if not c.filter or c.kunci not in d:
                    continue
                opsi = sorted({v for v in _teks_series(d[c.kunci]).dropna() if v})
                pilih_f = st.multiselect(c.label, opsi, key=f"{pref}_f_{c.kunci}", placeholder=c.label,
                                         label_visibility="collapsed")
                sig_filter.append(tuple(pilih_f))
                if pilih_f:
                    m &= _teks_series(d[c.kunci]).isin(pilih_f)
        with tb[ix["cari"]]:
            cari = st.text_input("Cari", key=f"{pref}_cari", placeholder="Cari di semua kolom…",
                                 label_visibility="collapsed")
        kata = cari.strip().lower()
        if kata:
            kolom_cari = [c.kunci for c in kolom if c.tipe in TIPE_CARI and c.kunci in d]
            gabung = d[kolom_cari].map(lambda v: olah.teks(v) or "").agg(" ".join, axis=1).str.lower()
            m &= gabung.str.contains(kata, regex=False)

        lolos = d[m]
        sig = hash((pilih_tab, kata, tuple(sig_filter))) % 10**9
        # --- Export Excel: di toolbar, sebaris dengan Filter/Ubah/Hapus (data yang sedang tampil) ---
        tb[ix["export"]].download_button("Export Excel", ekspor.buat_excel(lolos) if not lolos.empty else b"",
                              file_name=f"{k}_{date.today():%Y%m%d}.xlsx", use_container_width=True,
                              disabled=lolos.empty, key=f"{pref}_btn_export")

        # --- isi tabel ---
        ids_pilih: list[int] = []
        ed = None
        if lolos.empty:
            st.markdown('<div class="kosong-none">None</div>', unsafe_allow_html=True)
        elif mode:
            t, _ = _siapkan(lolos, kolom)
            if bisa_hapus:
                t["Hapus"] = False
            cfg = _konfigurasi_edit(kolom, t)
            if bisa_hapus:
                cfg["Hapus"] = st.column_config.CheckboxColumn("Hapus", default=False, width="small")
            tidak_bisa = [c.label for c in kolom if not c.ubah or c.tipe == "status"]
            ed = st.data_editor(t, key=f"{pref}_ed_{sig}", hide_index=True, height=TINGGI,
                                column_config=cfg, disabled=tidak_bisa, num_rows="fixed",
                                use_container_width=True)
            if bisa_hapus:
                ids_pilih = [int(v) for v in ed.loc[ed["Hapus"] == True, "ID"]]  # noqa: E712
        else:
            t, css = _siapkan(lolos, kolom)
            sty = t.style.apply(lambda _: css, axis=None)
            kunci_grid = f"{pref}_grid_{sig}"
            if pilih:
                ev = st.dataframe(sty, on_select="rerun", selection_mode="multi-row", hide_index=True,
                                  height=TINGGI, use_container_width=True, column_config=_konfigurasi(kolom),
                                  key=kunci_grid)
                baris_pilih = list(ev.selection.rows)
            else:
                st.dataframe(sty, hide_index=True, height=TINGGI, use_container_width=True,
                             column_config=_konfigurasi(kolom), key=kunci_grid)
                baris_pilih = []
            ids_hal = [int(v) for v in lolos["id"]]
            ids_pilih = [ids_hal[i] for i in baris_pilih if i < len(ids_hal)]

        # --- tombol aksi (diisi setelah tabel supaya membaca pilihan terbaru) ---
        n = len(ids_pilih)
        if bisa_tambah and tb[ix["tambah"]].button("Tambah", icon=":material/add:", key=f"{pref}_btn_tambah",
                                        use_container_width=True):
            _dialog_tambah(kolom, tambah, tambah_awal(pilih_tab) if tambah_awal else {}, pref)
        if bisa_ubah:
            tb[ix["ubah"]].button("Batal" if mode else "Ubah", icon=":material/close:" if mode else ":material/edit:",
                         key=f"{pref}_btn_ubah", on_click=_balik, args=(mode_key,), use_container_width=True)
        if mode and ed is not None and tb[ix["simpan"]].button("Simpan", type="primary", icon=":material/save:",
                                                    key=f"{pref}_btn_simpan", use_container_width=True):
            perubahan = {}
            for rec in ed.to_dict("records"):
                id_ = int(rec["ID"])
                asal = lolos[lolos["id"] == id_].iloc[0].to_dict()
                for c in kolom:
                    if not c.ubah:
                        continue
                    baru, lama = _bersih(c, rec.get(c.label)), _bersih(c, asal.get(c.kunci))
                    if not _sama(baru, lama):
                        perubahan.setdefault(id_, {})[c.kunci] = baru
            if not perubahan:
                st.toast("Tidak ada yang berubah.")
            else:
                ubah(perubahan)
                data_berubah()
                st.session_state[mode_key] = False
                st.toast(f"Tersimpan: {len(perubahan)} data diubah")
                st.rerun()
        if bisa_hapus and tb[ix["hapus"]].button(f"Hapus ({n})" if n else "Hapus", icon=":material/delete:",
                                       key=f"{pref}_btn_hapus", disabled=n == 0, use_container_width=True):
            daftar = [f"ID {r['id']} · {_ringkas(r)}" for r in d[d["id"].isin(ids_pilih)].to_dict("records")]
            _dialog_hapus(ids_pilih, daftar, hapus, pref)

        # --- keterangan di bawah tabel ---
        info = f"Menampilkan {len(lolos):,} dari {len(d):,} data".replace(",", ".")
        if mode:
            info += " · mode ubah: klik sel untuk mengubah, centang **Hapus** untuk menghapus baris"
        elif pilih and n:
            info += f" · {n} data dipilih"
        elif pilih:
            info += " · klik baris untuk memilih"
        if pesan_bantuan:
            info += f" · {pesan_bantuan}"
        st.caption(info)

    return {"lolos": set(pd.to_numeric(lolos["id"], errors="coerce").dropna().astype(int)),
            "pilih": ids_pilih}
