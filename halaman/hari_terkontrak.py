"""Halaman: Hari Terkontrak & % Pencapaian per semester."""
from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

from bersama import KonteksAplikasi
import kinerja as KJ
import olah
import tampilan as T


def _fmt_persen(v):
    return "-" if v is None or pd.isna(v) else f"{v:.1%}".replace(".", ",")


def _fmt_hari(v):
    return "-" if v is None or pd.isna(v) else f"{v:,.1f}".replace(",", "#").replace(".", ",").replace("#", ".")


def tampilkan(ctx: KonteksAplikasi):
    data = ctx.data
    T.banner("Hari Terkontrak & % Pencapaian",
             "Hari kalender dari Tanggal Nodin RKS sampai Tanggal Terkontrak, per semester (seperti sheet Count Hari Terkontrak)",
             "merah")
    if data.empty:
        st.info("Belum ada data.")
        return
    th_kontrak = {d.year for d in data["tanggal_kontrak"].map(olah.tanggal).dropna()}
    c = st.columns([1, 3])
    tahun = c[0].selectbox("Tahun", sorted(th_kontrak | {date.today().year}, reverse=True), key="hari_tahun")
    c[1].caption("Dihitung dari **semua data Molekul** (filter Tahun/Genco di kiri tidak dipakai di halaman ini). "
                 "Cut off & target bisa diubah di file `kinerja.py`.")
    tabs = st.tabs(["Semester I", "Semester II", "Gabungan Semester I + II", "Antar tahun"])
    for sm, tab in zip(["Semester I", "Semester II", "Gabungan"], tabs[:3]):
        with tab:
            _tampil_semester(data, tahun, sm)
    with tabs[3]:
        baris = []
        for th in sorted(th_kontrak):
            for sm in ["Semester I", "Semester II", "Gabungan"]:
                r = KJ.rekap(data, th, sm)
                tot = r.iloc[-1]
                baris.append({"Tahun": th, "Semester": sm, "Jumlah Terkontrak": int(tot["Jumlah Terkontrak"]),
                              **{f"Rata-rata {n}": r.iloc[i]["Hari Rata-rata Terkontrak"] for i, (n, *_) in enumerate(KJ.KELOMPOK)},
                              "% Pencapaian": tot["% Pencapaian"]})
        t = pd.DataFrame(baris)
        st.dataframe(t.style.format({k: _fmt_hari for k in t.columns if k.startswith("Rata")} | {"% Pencapaian": _fmt_persen}),
                     hide_index=True, use_container_width=True)


def _tampil_semester(data: pd.DataFrame, tahun, sm):
    r = KJ.rekap(data, tahun, sm)
    d = KJ.data_semester(data, tahun, sm)
    tot = r.iloc[-1]
    kartu = [("% Pencapaian (rata-rata)", _fmt_persen(tot["% Pencapaian"]), "#DC2626",
              "rata-rata 3 kelompok metode")]
    for i, (nama, _, target, *_) in enumerate(KJ.KELOMPOK):
        b = r.iloc[i]
        kartu.append((nama, f"{_fmt_hari(b['Hari Rata-rata Terkontrak'])} hari", ["#7C3AED", "#2563EB", "#0D9488"][i],
                      f"target {target} hari · {int(b['Jumlah Terkontrak'])} kontrak · {_fmt_persen(b['% Pencapaian'])}"))
    T.kartu(kartu)

    if sm == "Gabungan":
        ket = "Semester I (terkontrak 1 Jan–30 Jun) + Semester II (terkontrak 1 Jul–31 Des)"
    else:
        (m0, d0), (m1, d1), i_cut = KJ.SEMESTER[sm]
        ket = f"Terkontrak {date(tahun, m0, d0):%d/%m/%Y} – {date(tahun, m1, d1):%d/%m/%Y}; cut off Nodin RKS: " + \
              "; ".join(f"{n} {date(tahun, *cut[i_cut - 3]):%d/%m/%Y}" for n, _, _, *cut in KJ.KELOMPOK)
    tag = sm.lower().replace(" ", "_")  # key unik per tab semester
    kt = T.kartu_judul(f"Rekap {sm} {tahun}", "#DC2626", f"rekap_{tag}")
    kt.caption(ket)
    tampil_r = r.copy()
    for k in ("Hari Target", "Tercepat", "Terlama"):
        tampil_r[k] = tampil_r[k].map(lambda v: "-" if v is None or pd.isna(v) else f"{v:.0f}")
    tampil_r["Hari Rata-rata Terkontrak"] = tampil_r["Hari Rata-rata Terkontrak"].map(_fmt_hari)
    for k in ("Sesuai Target", "% Pencapaian"):
        tampil_r[k] = tampil_r[k].map(_fmt_persen)
    tampil_r["Jumlah Terkontrak"] = tampil_r["Jumlah Terkontrak"].astype(int)
    kt.dataframe(tampil_r.style.apply(lambda baris: ["font-weight:700;background-color:#FEE2E2" if baris.name == len(r) - 1
                                                     else "" for _ in baris], axis=1),
                 hide_index=True, use_container_width=True)

    if not d.empty:
        g = r.iloc[:-1].dropna(subset=["Hari Rata-rata Terkontrak"])
        if not g.empty:
            kg = T.kartu_judul("Hari rata-rata terkontrak per metode", "#DC2626", f"grafik_hari_{tag}")
            dasar = alt.Chart(g).encode(y=alt.Y("Metode Pengadaan:N", title=None, sort=None,
                                                axis=alt.Axis(labelLimit=260)))
            bar = dasar.mark_bar(cornerRadiusEnd=6, color="#F87171").encode(
                x=alt.X("Hari Rata-rata Terkontrak:Q", title="Hari rata-rata terkontrak"),
                tooltip=["Metode Pengadaan", alt.Tooltip("Hari Rata-rata Terkontrak:Q", format=".1f"), "Hari Target"])
            tgt = dasar.mark_tick(color="#10261E", thickness=3, size=30).encode(x="Hari Target:Q")
            kg.altair_chart((bar + tgt).properties(height=60 * len(g) + 30), use_container_width=True)
            kg.caption("Batang = rata-rata hari terkontrak · garis hitam = target hari")

        kt = T.kartu_judul(f"Daftar pengadaan yang dihitung ({len(d)})", "#7C3AED", f"daftar_hari_{tag}")
        tampil = d[["Semester", "Kelompok", "metode", "pltu", "genco", "jenis_biomassa", "mitra_pemasok", "nomor_nodin_rks",
                    "tgl_nodin", "tgl_kontrak", "Hari Terkontrak", "Target", "pic_pengadaan"]].rename(columns={
            "metode": "Metode", "pltu": "PLTU", "genco": "Genco", "jenis_biomassa": "Jenis Biomassa",
            "mitra_pemasok": "Mitra", "nomor_nodin_rks": "Nomor Nodin RKS", "tgl_nodin": "Tgl Nodin RKS",
            "tgl_kontrak": "Tgl Terkontrak", "pic_pengadaan": "PIC Pengadaan"})
        if sm != "Gabungan":
            tampil = tampil.drop(columns=["Semester"])
        tampil = tampil.sort_values(["Kelompok", "Hari Terkontrak"])
        kt.dataframe(tampil.style.apply(lambda col: ["background-color:#FEE2E2" if h > t else "background-color:#DCFCE7"
                                                     for h, t in zip(tampil["Hari Terkontrak"], tampil["Target"])],
                                        subset=["Hari Terkontrak"]),
                     hide_index=True, use_container_width=True, height=420,
                     column_config={"Tgl Nodin RKS": st.column_config.DateColumn(format="DD/MM/YYYY"),
                                    "Tgl Terkontrak": st.column_config.DateColumn(format="DD/MM/YYYY")})
        kt.caption("sesuai target · melebihi target")
    else:
        st.info("Belum ada pengadaan Molekul yang terkontrak pada periode ini.")

    blm = KJ.belum_terkontrak(data, tahun, sm)
    with st.expander(f"Sudah lewat cut off Nodin RKS tapi belum terkontrak ({len(blm)}) — info saja, tidak masuk rata-rata"):
        if blm.empty:
            st.caption("Tidak ada.")
        else:
            st.dataframe(blm[["Kelompok", "pltu", "jenis_biomassa", "nomor_nodin_rks", "tgl_nodin", "tahapan", "status",
                              "pic_pengadaan"]].rename(columns={"pltu": "PLTU", "jenis_biomassa": "Jenis Biomassa",
                                                                "nomor_nodin_rks": "Nomor Nodin RKS", "tgl_nodin": "Tgl Nodin RKS",
                                                                "tahapan": "Progress", "status": "Status",
                                                                "pic_pengadaan": "PIC Pengadaan"}),
                         hide_index=True, use_container_width=True)
    with st.expander("Cara hitung"):
        st.markdown("""
- **Hari terkontrak** = Tanggal Terkontrak − Tanggal Nodin RKS (hari kalender). Hanya pengadaan **Molekul** berstatus **Terkontrak**.
- **Semester I**: terkontrak s.d. 30 Juni, Nodin RKS paling lambat **31 Maret** (Tender Terbuka), **30 April** (Tender Terbatas), **31 Mei** (Pengadaan & Penunjukan Langsung).
- **Semester II**: terkontrak 1 Juli s.d. 31 Desember, Nodin RKS paling lambat **30 September** (Tender Terbuka), **31 Oktober** (Tender Terbatas), **30 November** (Pengadaan & Penunjukan Langsung).
- **Pengadaan Langsung & Penunjukan Langsung** dirata-rata bersama (target 30 hari). Tender Terbatas target 60 hari, Tender Terbuka 90 hari.
- **% Pencapaian** = 100% − (rata-rata hari − target hari) ÷ 7 × 1% (rumus Excel). Lebih cepat dari target → di atas 100%.
- **% Pencapaian total** = rata-rata % dari 3 kelompok metode. Berlaku otomatis untuk tahun berapa pun (2027, 2028, dst).
""")
