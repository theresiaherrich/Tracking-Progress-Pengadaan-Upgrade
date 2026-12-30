"""Halaman: Jumlah Pengadaan per PIC (Laksdan / Rendan)."""
import altair as alt
import streamlit as st

from bersama import KOLOM_RINGKAS, KonteksAplikasi
import ekspor
import konfigurasi as K
import olah
import tampilan as T


def tampilkan(ctx: KonteksAplikasi):
    df = ctx.df
    T.banner("Jumlah Pengadaan per PIC",
             f"Filter: {ctx.label_filter} · Kalau satu pengadaan dipegang 2 PIC (misal 'Febri/Tutuko'), "
             "dihitung untuk masing-masing PIC.", "ungu")
    peran = st.segmented_control("Peran", ["PIC Pengadaan (Laksdan)", "PIC RKS (Rendan)"],
                                 default="PIC Pengadaan (Laksdan)")
    kol = "pic_rks" if peran and "RKS" in peran else "pic_pengadaan"
    if df.empty:
        st.info("Belum ada data.")
        return
    t = ekspor.rekap_pic(df, kol)
    kosong_status = [s for s in K.STATUS_URUT if s in t.columns and t[s].sum() == 0]
    tampil = t.drop(columns=kosong_status)
    kt = T.kartu_judul("Rekap status per PIC", "#134A6E", "rekap_pic")
    kt.dataframe(T.warnai_status(tampil), hide_index=True, use_container_width=True,
                 column_config={"PIC": st.column_config.TextColumn(width="large")})

    panjang = t.melt(id_vars=["PIC"], value_vars=[s for s in K.STATUS_URUT if s in t.columns],
                     var_name="Status", value_name="Jumlah")
    panjang = panjang[panjang["Jumlah"] > 0]
    ch = alt.Chart(panjang).mark_bar().encode(
        y=alt.Y("PIC:N", sort=t["PIC"].tolist(), title=None, axis=alt.Axis(labelLimit=260)),
        x=alt.X("Jumlah:Q", title="Jumlah pengadaan"),
        color=alt.Color("Status:N", scale=alt.Scale(domain=list(K.STATUS_WARNA), range=list(K.STATUS_WARNA.values()))),
        order=alt.Order("Status:N"),
        tooltip=["PIC", "Status", "Jumlah"]).properties(height=max(200, 32 * len(t)))
    kg = T.kartu_judul("Grafik status per PIC", "#134A6E", "grafik_pic")
    kg.altair_chart(ch, use_container_width=True)

    kt = T.kartu_judul("Daftar pengadaan per PIC", "#7C3AED", "daftar_pic")
    pic = kt.selectbox("Pilih PIC", t["PIC"].tolist())
    if pic:
        if pic.startswith("("):
            d = df[df[kol].isna()]
            d = d[[olah.label_pic_kosong(r, kol) == pic for r in d.to_dict("records")]]
        else:
            d = df[df[kol].fillna("").map(lambda x: pic in olah.pecah_pic(x))]
        d = d.assign(status=d["status"].map(T.label_status))
        kt.dataframe(d[[k for k in KOLOM_RINGKAS if k in d.columns]].rename(columns=K.LABEL), hide_index=True,
                     use_container_width=True,
                     column_config={"% Progress": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1)})
