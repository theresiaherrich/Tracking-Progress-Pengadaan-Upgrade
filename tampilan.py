"""Tampilan: warna, banner judul, kartu angka, badge status.

Ganti warna di sini kalau mau tema lain.
"""
import html

import pandas as pd
import streamlit as st

import konfigurasi as K

# Lambang warna untuk status (dipakai di tabel)
IKON_STATUS = {
    "Proses RKS": "",
    "Proses Pengadaan": "",
    "Terkontrak": "",
    "Gagal": "",
    "Hold": "",
    "Batal": "",
    "Perlu Dicek": "",
}

# Gradasi banner per halaman
GRADASI = {
    "hijau": "linear-gradient(120deg,#0B5D45 0%,#13906A 55%,#3CC48A 100%)",
    "biru": "linear-gradient(120deg,#1E3A8A 0%,#2563EB 55%,#38BDF8 100%)",
    "ungu": "linear-gradient(120deg,#4C1D95 0%,#7C3AED 55%,#C084FC 100%)",
    "oranye": "linear-gradient(120deg,#9A3412 0%,#EA580C 55%,#FBBF24 100%)",
    "toska": "linear-gradient(120deg,#115E59 0%,#0D9488 55%,#5EEAD4 100%)",
    "nila": "linear-gradient(120deg,#312E81 0%,#4338CA 50%,#EC4899 100%)",
    "merah": "linear-gradient(120deg,#7F1D1D 0%,#DC2626 55%,#FB923C 100%)",
    "emas": "linear-gradient(120deg,#78350F 0%,#B45309 50%,#FACC15 100%)",
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, button, input, textarea, select {
  font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
}
/* latar halaman: hijau muda lembut */
[data-testid="stAppViewContainer"] {
  background: radial-gradient(circle at 100% 0%, #D9F2E6 0%, rgba(217,242,230,0) 40%),
              radial-gradient(circle at 0% 100%, #E3ECFF 0%, rgba(227,236,255,0) 45%), #F2F7F5;
}
[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2.2rem; }

/* sidebar: rail ikon (64px). Melebar jadi panel penuh saat kursor di atas sidebar. Tanpa tombol buka/tutup. */
[data-testid="stSidebar"] { background: #F6F7F9; border-right: 1px solid #E2E6EC !important;
  width: 64px !important; min-width: 64px !important; max-width: 64px !important; overflow-x: hidden !important;
  transition: width .2s ease, min-width .2s ease, max-width .2s ease; }
[data-testid="stSidebar"]:hover { width: 280px !important; min-width: 280px !important; max-width: 280px !important; }
[data-testid="stSidebar"] > div { overflow: visible !important; }
[data-testid="stSidebar"] > div:first-child { position: relative; width: 100% !important; padding-top: 1.1rem; }
[data-testid="stSidebarHeader"], [data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarResizer"],
[data-testid="stSidebarResizeHandle"] { display: none !important; }
[data-testid="stSidebarUserContent"] { padding-top: 0 !important; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stSidebarContent"] { padding-left: 0 !important; padding-right: 0 !important; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stSidebarUserContent"] { padding: 0 10px !important; margin: 0 !important; width: 64px !important; box-sizing: border-box !important; }
[data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] label { color: #1F2A37; }
[data-testid="stSidebar"] hr { border-color: #E2E6EC; }

/* judul sidebar (dasar) */
.brand { padding: 0 40px 14px 4px; border-bottom: 1px solid #E2E6EC; margin-bottom: 14px; }
.brand-judul { font-size: 1.05rem; font-weight: 800; color: #0B3553 !important; line-height: 1.3; }
.brand-sub { font-size: .78rem; color: #6B7786 !important; margin-top: 2px; }

/* rail: sembunyikan teks saat kursor tidak di sidebar */
[data-testid="stSidebar"]:not(:hover) .brand-judul, [data-testid="stSidebar"]:not(:hover) .brand-sub,
[data-testid="stSidebar"]:not(:hover) .seksi-side, [data-testid="stSidebar"]:not(:hover) .kartu-akses,
[data-testid="stSidebar"]:not(:hover) .st-key-cari, [data-testid="stSidebar"]:not(:hover) .st-key-panel_filter_buka,
[data-testid="stSidebar"]:not(:hover) [data-testid="stPageLink-NavLink"] p,
[data-testid="stSidebar"]:not(:hover) [data-testid="stPopover"] p,
[data-testid="stSidebar"]:not(:hover) [data-testid="stAlert"] { display: none !important; }
[data-testid="stSidebar"]:not(:hover) .brand { border-bottom: none; padding: 0 0 12px; margin-bottom: 8px; text-align: center; }
[data-testid="stSidebar"]:not(:hover) .brand::before { content: "TP"; display: flex; width: 44px; height: 44px; margin: 0 auto;
  align-items: center; justify-content: center; background: #0B3553; color: #FFFFFF; border-radius: 8px; font-weight: 800; font-size: .85rem; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stPageLink-NavLink"] { justify-content: center; padding: 8px 0; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stPopover"] button { justify-content: center; padding: 8px 0; }
[data-testid="stSidebar"]:not(:hover) .st-key-btn_filter button { padding: 0; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stPageLink-NavLink"] { width: 44px !important; min-width: 44px; height: 44px; min-height: 44px;
  padding: 0 !important; margin: 0 auto 6px; display: flex !important; align-items: center !important; justify-content: center !important; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stPageLink-NavLink"] * { font-size: 22px !important; line-height: 1 !important; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stPageLink-NavLink"] > span:last-child { display: none !important; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stPageLink-NavLink"] > span { margin: 0 !important; padding: 0 !important; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stPopoverButton"] span[style*="display: contents"] { display: none !important; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stPageLink-NavLink"] svg { width: 22px !important; height: 22px !important; }
[data-testid="stSidebar"]:not(:hover) .st-key-btn_filter button { width: 44px !important; min-height: 44px; height: 44px; margin: 0 auto; display: flex !important; align-items: center !important; justify-content: center !important; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stHorizontalBlock"] { flex-direction: column !important; gap: 0 !important; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stColumn"] { width: 100% !important; min-width: 0 !important; flex: none !important; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stColumn"]:has(.st-key-cari) { display: none !important; }
[data-testid="stSidebar"]:not(:hover) .st-key-btn_filter { width: 44px !important; margin: 0 auto 12px; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stPopover"] button { width: 44px !important; min-height: 44px; height: 44px; margin: 0 auto;
  display: flex !important; align-items: center !important; justify-content: center !important; padding: 0 !important; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stPopoverButton"] { position: relative !important; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stPopoverButton"] > div { justify-content: center !important; width: 100%; margin: 0 !important; gap: 0 !important; }
[data-testid="stSidebar"]:not(:hover) [data-testid="stPopoverButton"] div[aria-hidden="true"] { position: absolute !important; width: 0 !important; overflow: hidden !important; }

/* kolom pencarian: teks rata kiri, ikon kaca pembesar di kiri */
[data-testid="stSidebar"] [data-testid="stTextInput"] input,
.st-key-cari input { text-align: left !important; padding: 9px 12px 9px 34px !important; background: #FFFFFF !important;
  border-radius: 8px; color: #1F2A37 !important; border-color: #D5DBE3 !important;
  background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='16' height='16' fill='none' stroke='%236B7786' stroke-width='2'><circle cx='7' cy='7' r='5'/><path d='M11 11l3.5 3.5'/></svg>") !important;
  background-repeat: no-repeat !important; background-position: 11px center !important; }
[data-testid="stSidebar"] input:focus { border-color: #0B3553 !important; box-shadow: 0 0 0 1px #0B3553 !important; }
[data-testid="stSidebar"] input::placeholder { text-align: left; }

/* warna pilihan (multiselect, fokus): navy, bukan hijau */
[data-testid="stSidebar"] [data-baseweb="tag"] { background-color: #0B3553 !important; border-radius: 6px; }
[data-testid="stSidebar"] [data-baseweb="tag"] span, [data-testid="stSidebar"] [data-baseweb="tag"] svg { color: #FFFFFF !important; fill: #FFFFFF !important; }
[data-testid="stSidebar"] [data-baseweb="select"] > div:first-child { background: #FFFFFF !important; border-radius: 8px; border-color: #D5DBE3 !important; }
[data-testid="stSidebar"] [data-baseweb="select"] > div:focus-within,
[data-testid="stSidebar"] [data-baseweb="input"]:focus-within { border-color: #0B3553 !important; box-shadow: 0 0 0 1px #0B3553 !important; }
[data-baseweb="menu"] [aria-selected="true"] { background-color: rgba(11,53,83,.12) !important; }

/* tombol filter: netral (putih, garis abu), ikon saja */
.st-key-btn_filter button { background: #FFFFFF !important; border: 1px solid #D5DBE3 !important; color: #1F2A37 !important;
  border-radius: 8px; min-height: 2.5rem; box-shadow: none !important; }
.st-key-btn_filter button:hover { background: #EBEEF3 !important; }

/* panel filter: navy transparan */
.st-key-panel_filter_buka { background: rgba(11,53,83,.07); border: 1px solid rgba(11,53,83,.22); border-radius: 10px;
  padding: 10px 10px 4px; margin: 10px 0 6px; }
.st-key-panel_filter_buka label p { color: #0B3553 !important; }
.filter-judul { color: #0B3553 !important; font-weight: 700; font-size: .9rem; margin: 2px 0 8px 2px; }

/* tooltip tombol filter: navy transparan */
[data-testid="stTooltipContent"], [role="tooltip"] { background: rgba(11,53,83,.9) !important; color: #FFFFFF !important; border-radius: 6px; }

/* judul seksi */
.seksi-side { font-size: .72rem; text-transform: uppercase; letter-spacing: .08em; font-weight: 600;
  color: #8A94A3 !important; margin: 12px 0 6px 4px; }

/* item menu: border tipis, font sama, tanpa bayangan saat fokus; aktif tampak timbul */
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {
  display: flex; align-items: center; min-height: 40px; padding: 8px 12px; border-radius: 8px;
  background: #F6F7F9; border: 1px solid #E2E6EC !important; text-decoration: none !important; margin-bottom: 4px;
  box-shadow: none; outline: none !important; transition: background .15s ease, box-shadow .15s ease; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p,
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] span { font-size: .95rem !important; line-height: 1.25 !important;
  font-weight: 500 !important; color: #1F2A37 !important; margin: 0 !important; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover { background: #EBEEF3; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:focus,
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:focus-visible { box-shadow: none; outline: none !important; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:active { box-shadow: 0 1px 3px rgba(11,53,83,.12); }
.st-key-nav_aktif [data-testid="stPageLink-NavLink"] { background: #FFFFFF !important; border-color: #0B3553 !important;
  box-shadow: 0 3px 8px rgba(11,53,83,.16) !important; }
.st-key-nav_aktif [data-testid="stPageLink-NavLink"] p,
.st-key-nav_aktif [data-testid="stPageLink-NavLink"] span { font-weight: 700 !important; color: #0B3553 !important; }

/* kartu akses */
.kartu-akses { background: #FFFFFF; border: 1px solid #E2E6EC; border-radius: 10px; padding: 12px 14px; margin: 14px 0 10px; }
.akun-label { font-size: .68rem; text-transform: uppercase; letter-spacing: .08em; color: #8A94A3 !important; }
.akun-nama { font-weight: 700; font-size: .95rem; color: #0B3553 !important; }
.akun-peran { font-size: .8rem; color: #6B7786 !important; }

/* profil (popover): navy transparan */
[data-testid="stSidebar"] [data-testid="stPopover"] button { background: rgba(11,53,83,.08) !important;
  border: 1px solid rgba(11,53,83,.22) !important; color: #0B3553 !important; border-radius: 8px; min-height: 2.5rem;
  box-shadow: none !important; }
[data-testid="stPopoverBody"] { background: #FFFFFF !important; border: 1px solid rgba(11,53,83,.18) !important;
  box-shadow: 0 4px 12px rgba(11,53,83,.08) !important; }
[data-testid="stPopoverBody"] button { background: rgba(11,53,83,.07) !important; color: #0B3553 !important;
  border: 1px solid rgba(11,53,83,.2) !important; box-shadow: none !important; }
[data-testid="stPopoverBody"] button p { color: #0B3553 !important; }

/* banner judul */
.banner { border-radius: 20px; padding: 26px 30px; color: #fff; margin-bottom: 18px;
  box-shadow: 0 10px 30px rgba(15,60,45,.18); position: relative; overflow: hidden; }
.banner::after { content: ""; position: absolute; right: -60px; top: -60px; width: 220px; height: 220px;
  border-radius: 50%; background: rgba(255,255,255,.12); }
.banner h1 { color: #fff !important; font-size: 2rem; font-weight: 800; margin: 0; padding: 0; }
.banner p { margin: 6px 0 0; opacity: .92; font-size: 1rem; }

/* kartu angka */
.kpi-grid { display: flex; flex-wrap: wrap; gap: 14px; margin: 4px 0 18px; }
.kpi { flex: 1 1 150px; min-width: 0; border-radius: 16px; padding: 16px 18px; color: #fff; box-shadow: 0 6px 18px rgba(0,0,0,.10); }
.kpi .lab { font-size: .82rem; letter-spacing: .04em; text-transform: uppercase; opacity: .9; font-weight: 600; }
.kpi .val { font-size: clamp(1.3rem, 1.9vw, 2rem); white-space: nowrap; font-weight: 800; line-height: 1.15; margin-top: 4px; font-variant-numeric: tabular-nums; }
.kpi .sub { font-size: .8rem; opacity: .85; }

/* kartu yang bisa diklik (st.container key "kk_...") */
[class*="st-key-kk_"] { position: relative; gap: 0; margin-bottom: 8px; }
[class*="st-key-kk_"] .kpi { min-height: 132px; margin-bottom: 4px; transition: transform .15s ease, box-shadow .15s ease; }
[class*="st-key-kk_"] .kpi .klik { font-size: .72rem; margin-top: 6px; background: rgba(255,255,255,.22);
  display: inline-block; padding: 2px 9px; border-radius: 999px; font-weight: 600; }
[class*="st-key-kk_"]:hover .kpi { transform: translateY(-3px); box-shadow: 0 12px 26px rgba(0,0,0,.18); }
[class*="st-key-kk_"] div[data-testid="stElementContainer"]:has(.stButton) {
  position: absolute; inset: 0; z-index: 2; margin: 0; }
[class*="st-key-kk_"] .stButton, [class*="st-key-kk_"] .stButton button {
  width: 100%; height: 100%; opacity: 0; cursor: pointer; }

/* judul bagian */
.judul-seksi { display: flex; align-items: center; gap: 10px; font-weight: 800; font-size: 1.2rem;
  color: #10352A; margin: 22px 0 10px; }
.judul-seksi span.pil { width: 10px; height: 26px; border-radius: 6px; background: var(--w, #13906A); }

/* kotak tabel & grafik */
[data-testid="stDataFrame"], [data-testid="stVegaLiteChart"], [data-testid="stArrowVegaLiteChart"] {
  background: #fff; border-radius: 14px; padding: 6px; box-shadow: 0 4px 16px rgba(16,53,42,.08);
}
/* tab */
button[data-baseweb="tab"] { border-radius: 999px; padding: 6px 14px; margin-right: 4px;
  background: #fff; border: 1px solid #CFE3DA; }
button[data-baseweb="tab"][aria-selected="true"] { background: #13906A; border-color: #13906A; }
button[data-baseweb="tab"][aria-selected="true"] p { color: #fff !important; }
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] { display: none; }

/* form: kelompok berwarna */
.kotak-form { border-left: 6px solid var(--w); background: #fff; border-radius: 12px; padding: 4px 14px; margin: 18px 0 8px;
  font-weight: 800; color: var(--w); font-size: 1.1rem; }
[data-testid="stMetric"] { background: #fff; border-radius: 14px; padding: 12px 16px; box-shadow: 0 4px 14px rgba(16,53,42,.08); }

/* login */
.login-kartu { max-width: 480px; }
</style>
"""


def pasang_gaya():
    st.markdown(CSS, unsafe_allow_html=True)


def banner(judul: str, keterangan: str = "", warna: str = "hijau"):
    st.markdown(
        f'<div class="banner" style="background:{GRADASI.get(warna, GRADASI["hijau"])}">'
        f'<h1>{html.escape(judul)}</h1><p>{keterangan}</p></div>',
        unsafe_allow_html=True)


def kartu(daftar):
    """daftar = [(label, nilai, warna_hex, keterangan_kecil), ...]"""
    isi = "".join(
        f'<div class="kpi" style="background:linear-gradient(135deg,{w} 0%,{_terang(w)} 100%)">'
        f'<div class="lab">{html.escape(lab)}</div><div class="val">{html.escape(str(val))}</div>'
        f'<div class="sub">{html.escape(sub or "")}</div></div>'
        for lab, val, w, sub in daftar)
    st.markdown(f'<div class="kpi-grid">{isi}</div>', unsafe_allow_html=True)


def kartu_klik(daftar, kunci: str):
    """Seperti kartu(), tapi tiap kartu bisa diklik. Mengembalikan index kartu yang diklik (atau None)."""
    diklik = None
    kolom = st.columns(len(daftar), gap="small")
    for i, ((lab, val, w, sub), kol) in enumerate(zip(daftar, kolom)):
        with kol, st.container(key=f"kk_{kunci}_{i}"):
            st.markdown(
                f'<div class="kpi" style="background:linear-gradient(135deg,{w} 0%,{_terang(w)} 100%)">'
                f'<div class="lab">{html.escape(lab)}</div><div class="val">{html.escape(str(val))}</div>'
                f'<div class="sub">{html.escape(sub or "")}</div><div class="klik">klik untuk rincian</div></div>',
                unsafe_allow_html=True)
            if st.button(f"Rincian {lab}", key=f"kkb_{kunci}_{i}", use_container_width=True):
                diklik = i
    return diklik


def judul(teks: str, warna: str = "#13906A"):
    st.markdown(f'<div class="judul-seksi" style="--w:{warna}"><span class="pil"></span>{html.escape(teks)}</div>',
                unsafe_allow_html=True)


def kotak_form(teks: str, warna: str):
    st.markdown(f'<div class="kotak-form" style="--w:{warna}">{html.escape(teks)}</div>', unsafe_allow_html=True)


def _terang(hexw: str, f=0.35):
    h = hexw.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    r, g, b = (int(c + (255 - c) * f) for c in (r, g, b))
    return f"#{r:02X}{g:02X}{b:02X}"


def _tint(hexw: str, alpha=0.18):
    h = hexw.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


def label_status(s):
    return f"{IKON_STATUS.get(s, '')} {s}".strip() if isinstance(s, str) and s else s


def warnai_status(df: pd.DataFrame):
    """Styler: kolom bernama status diberi warna lembut; kolom 'Status' berisi teks diwarnai per baris."""
    def warna_kolom(col):
        w = K.STATUS_WARNA.get(col.name)
        if not w:
            return [""] * len(col)
        return [f"background-color:{_tint(w, 0.22)};color:#10261E;font-weight:600" if (pd.notna(v) and v != 0) else ""
                for v in col]

    sty = df.style.apply(warna_kolom, axis=0)
    if "Total" in df.columns:
        sty = sty.apply(lambda c: ["background-color:#E6F4EE;font-weight:800"] * len(c), subset=["Total"])
    angka = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    return sty.format(lambda v: f"{v:,.0f}".replace(",", ".") if pd.notna(v) and float(v).is_integer()
                      else (f"{v:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".") if pd.notna(v) else "-"),
                      subset=angka)


# ---------------------------------------------------------------------------
# Halaman LOGIN
# ---------------------------------------------------------------------------
# Gambar latar. None = pakai placeholder gradien. Lihat tutorial untuk memasang gambar.
BG_LOGIN_URL = None

CSS_LOGIN = """
<style>
[data-testid="stHeader"], [data-testid="stToolbar"] { display: none !important; }
[data-testid="stAppViewContainer"] {
  background: __LATAR__ !important;
}
[data-testid="stAppViewContainer"]::before {
  content: ""; position: fixed; inset: 0; background: rgba(8, 28, 40, .45); pointer-events: none;
}
.block-container { padding-top: 7vh !important; position: relative; z-index: 1; }

/* kartu login */
[class*="st-key-login_card"] {
  background: #FFFFFF; border-radius: 18px; overflow: hidden; max-width: 480px; margin: 0 auto;
  box-shadow: 0 24px 60px rgba(0, 0, 0, .35); gap: 0 !important;
}
[class*="st-key-login_isi"] { padding: 22px 30px 14px; gap: .6rem; }
[class*="st-key-login_isi"] .stMarkdown p { margin: 0; }

/* kepala (biru tua + logo + garis tiga warna) */
.lg-head { background: #134A6E; padding: 20px 26px; display: flex; align-items: center; gap: 14px; }
.lg-logo { width: 52px; height: 52px; border-radius: 8px; background: #F5C518;
  display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.lg-judul1 { color: #FFFFFF; font-weight: 800; font-size: 1.05rem; line-height: 1.2; }
.lg-judul2 { color: #D6E6F2; font-size: .9rem; margin-top: 2px; }
.lg-strip { display: flex; height: 4px; }
.lg-strip span { flex: 1; }
.lg-strip span:nth-child(1) { background: #F5C518; }
.lg-strip span:nth-child(2) { background: #1E90D6; }
.lg-strip span:nth-child(3) { background: #E0302A; }

/* judul di dalam kartu */
.lg-eyebrow { color: #8A6A12; font-size: .78rem; letter-spacing: .14em; font-weight: 700; }
.lg-h { color: #134A6E; font-size: 1.7rem; font-weight: 800; line-height: 1.2; margin-top: 4px; }
.lg-desc { color: #4B5B66; font-size: .95rem; margin-top: 4px; }

/* form */
[class*="st-key-login_isi"] [data-baseweb="input"] { border-radius: 10px; background: #EEF4FB; }
[class*="st-key-login_isi"] button[kind^="primary"] {
  background: #134A6E; border: none; border-radius: 12px; font-weight: 700; padding: .6rem 1rem;
}
[class*="st-key-login_isi"] button[kind^="primary"]:hover { background: #0E3A57; }

/* kaki */
.lg-foot { background: #F4F6F8; border-top: 1px solid #E3E8EC; padding: 12px 26px;
  color: #5B6B76; font-size: .85rem; display: flex; gap: 8px; align-items: center; }
</style>
"""

SVG_PETIR = ('<svg width="30" height="30" viewBox="0 0 24 24">'
             '<path d="M13 2 4 14h6l-1 8 9-12h-6z" fill="#E0302A" stroke="#1E90D6" stroke-width="1"/></svg>')


def pasang_gaya_login():
    latar = (f"url('{BG_LOGIN_URL}') center / cover no-repeat" if BG_LOGIN_URL
             else "linear-gradient(160deg, #1F3B4D 0%, #3E5563 50%, #6B6E5E 100%)")
    st.markdown(CSS_LOGIN.replace("__LATAR__", latar), unsafe_allow_html=True)


def kepala_login():
    return ('<div class="lg-head"><div class="lg-logo">' + SVG_PETIR + '</div>'
            '<div><div class="lg-judul1">PT PLN Energi Primer Indonesia</div>'
            '<div class="lg-judul2">Monitoring Pasokan Bioenergi</div></div></div>'
            '<div class="lg-strip"><span></span><span></span><span></span></div>')


def judul_login():
    return ('<div class="lg-eyebrow">BIOENERGI MONITORING · 2026</div>'
            '<div class="lg-h">Masuk ke dashboard</div>'
            '<div class="lg-desc">Masukkan password akses untuk melanjutkan.</div>')


def kaki_login():
    return '<div class="lg-foot">🛡️ Akses internal PT PLN EPI</div>'