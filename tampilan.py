"""Tampilan: sidebar rail ikon, hero header, banner halaman, kartu angka, tab, dan tabel.

Gabungan sidebar collapsible (v23) dengan design tokens corporate PT PLN EPI.
Ganti URL gambar/logo di bagian atas file ini (biarkan None untuk placeholder kosong).
"""
import html
import re

import pandas as pd
import streamlit as st

import aset
import konfigurasi as K

# ---------------------------------------------------------------------------
# Logo & latar (isi alamat file di folder static, atau biarkan None = blank)
# ---------------------------------------------------------------------------
# File di folder static/ (dilayani Streamlit lewat app/static/...)
# Gambar disimpan di aset.py (base64), jadi tampil tanpa perlu folder static. None = kosong (placeholder)
LOGO_HERO_URL = aset.LOGO_URI      # logo di header Dashboard
BG_HERO_URL = aset.HEADER_URI      # gambar latar header Dashboard
LOGO_BANNER_URL = aset.LOGO_URI    # logo di header halaman lain
BG_BANNER_URL = aset.HEADER_URI    # gambar latar header halaman lain
BG_LOGIN_URL = aset.HEADER_URI     # gambar latar halaman login
LOGO_LOGIN_URL = aset.LOGO_URI     # logo di kartu login

# Kecerahan gambar header: 0 = gambar terang penuh, 1 = gelap pekat. Naikkan kalau ingin lebih gelap.
BG_HEADER_GELAP = 0.28

# Token warna utama (selaras referensi PT PLN EPI — Monitoring Pasokan Bioenergi)
PALET = {
    "navy": "#134A6E",
    "navy_tua": "#0D3550",
    "navy_rail": "#0B3553",
    "teal": "#0F6A58",
    "emas": "#F5C518",
    "biru_pln": "#1E90D6",
    "merah_pln": "#E0302A",
    "kanvas": "#F3F6F9",
    "kartu": "#FFFFFF",
    "header_tabel": "#EDF2F7",
    "border": "#DCE5EC",
    "teks": "#0F2F45",
    "teks_redup": "#5B6B76",
    "sukses": "#0E9F6E",
    "peringatan": "#D97706",
    "bahaya": "#DC2626",
    "netral": "#64748B",
}

# Ikon garis SVG (gaya Lucide/Feather, tanpa emoji)
_IKON_PATH = {
    "chart": '<path d="M3 3v18h18"/><path d="M7 16v-4"/><path d="M12 16V8"/><path d="M17 16v-6"/>',
    "clipboard": '<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M9 12h6"/><path d="M9 16h6"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5"/>',
    "edit": '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
    "upload": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>',
    "history": '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l3 2"/>',
    "search": '<circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
    "alert": '<path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
    "check_circle": '<circle cx="12" cy="12" r="9"/><path d="m9 12 2 2 4-4"/>',
    "x_circle": '<circle cx="12" cy="12" r="9"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/>',
    "pause_circle": '<circle cx="12" cy="12" r="9"/><line x1="10" y1="15" x2="10" y2="9"/><line x1="14" y1="15" x2="14" y2="9"/>',
    "layers": '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="14" y2="17"/>',
    "package": '<path d="m7.5 4.27 9 5.15"/><path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/>',
    "activity": '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
    "user_x": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><line x1="17" y1="8" x2="22" y2="13"/><line x1="22" y1="8" x2="17" y2="13"/>',
    "info": '<circle cx="12" cy="12" r="9"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/>',
    "arrow_right": '<line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "image": '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L5 21"/>',
}

# Pemetaan otomatis label kartu -> ikon garis SVG
_IKON_OTOMATIS = [
    ("total pengadaan", "layers"),
    ("volume", "package"),
    ("proses rks", "file"),
    ("proses pengadaan", "activity"),
    ("terkontrak", "check_circle"),
    ("hold", "pause_circle"),
    ("gagal", "x_circle"),
    ("belum ada pic", "user_x"),
    ("perlu dicek", "alert"),
    ("lewat due", "clock"),
    ("pencapaian", "target"),
    ("tender", "clock"),
    ("penunjukan", "clock"),
    ("pengadaan langsung", "clock"),
    ("sisa", "alert"),
    ("pagu", "file"),
    ("paket", "package"),
    ("catatan", "file"),
    ("hari ini", "clock"),
    ("orang", "users"),
    ("update terakhir", "history"),
]

# Tanpa emoji: teks status bersih untuk tabel/dataframe native
IKON_STATUS = {
    "Proses RKS": "",
    "Proses Pengadaan": "",
    "Terkontrak": "",
    "Gagal": "",
    "Hold": "",
    "Batal": "",
    "Perlu Dicek": "",
}

# Warna aksen (dipertahankan untuk kompatibilitas pemanggilan halaman)
AKSEN = {
    "hijau": "#0E9F6E",
    "biru": "#1E90D6",
    "ungu": "#6D28D9",
    "oranye": "#D97706",
    "toska": "#0F6A58",
    "nila": "#134A6E",
    "merah": "#DC2626",
    "emas": "#F5C518",
}

GRADASI = {
    "hijau": "linear-gradient(120deg,#0D3550 0%,#134A6E 60%,#1D5F8A 100%)",
}

_RE_EMOJI = re.compile(
    r"^[\s\U0001F000-\U0001FAFF\U00002600-\U000027BF\U00002300-\U000023FF"
    r"\U00002B00-\U00002BFF\U0000FE00-\U0000FE0F\U0000200D\U00002190-\U000021FF"
    r"\U000025A0-\U000025FF\U00002900-\U0000297F]+"
)


def _bersih_emoji(teks: str) -> str:
    if not isinstance(teks, str):
        return str(teks)
    return _RE_EMOJI.sub("", teks).strip()


def ikon_svg(nama: str, warna: str = "currentColor", ukuran: int = 18, stroke: float = 1.9) -> str:
    """Kembalikan SVG inline bersih bergaya outline (tanpa emoji)."""
    path = _IKON_PATH.get(nama, _IKON_PATH["info"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{ukuran}" height="{ukuran}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{warna}" stroke-width="{stroke}" '
        f'stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0;display:block">{path}</svg>'
    )


def _pilih_ikon_kartu(label: str, ikon: str | None = None) -> str:
    if ikon and ikon in _IKON_PATH:
        return ikon
    teks = (label or "").lower()
    for kata, nama in _IKON_OTOMATIS:
        if kata in teks:
            return nama
    return "chart"


def _warna_ikon_dari_judul(judul_teks: str, ikon: str | None = None) -> str:
    if ikon and ikon in _IKON_PATH:
        return ikon
    t = (judul_teks or "").lower()
    if "dashboard" in t or "ringkasan" in t:
        return "chart"
    if "tracking" in t:
        return "clipboard"
    if "pic" in t:
        return "users"
    if "hari terkontrak" in t:
        return "clock"
    if "drp" in t:
        return "target"
    if "tambah" in t or "ubah" in t:
        return "edit"
    if "upload" in t:
        return "upload"
    if "download" in t:
        return "download"
    if "riwayat" in t:
        return "history"
    return "layers"


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
  --pln-navy: #134A6E;
  --pln-navy-dark: #0D3550;
  --pln-teal: #0F6A58;
  --pln-gold: #F5C518;
  --pln-blue: #1E90D6;
  --pln-red: #E0302A;
  --pln-bg: #F3F6F9;
  --pln-surface: #FFFFFF;
  --pln-surface-alt: #EDF2F7;
  --pln-border: #DCE5EC;
  --pln-text: #0F2F45;
  --pln-muted: #5B6B76;
  --pln-shadow-sm: 0 1px 3px rgba(15, 47, 69, .06);
  --pln-shadow-md: 0 6px 18px rgba(15, 47, 69, .09);
  --pln-radius: 12px;
}

html, body, [class*="css"], .stMarkdown, .stText, button, input, textarea, select {
  font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
}
[data-testid="stAppViewContainer"] { background: linear-gradient(165deg, #F2F7FB 0%, #EEF3F8 42%, #F7F5F0 100%); }
[data-testid="stHeader"] { background: transparent; }

/* lebar konten: header/banner full-width (tepi ke tepi area konten), tanpa efek kartu */
:root { --gutter: 2.25rem; }
@media (max-width: 640px) { :root { --gutter: 1rem; } }
.block-container { padding-top: 0 !important; padding-left: var(--gutter) !important; padding-right: var(--gutter) !important; }

/* sidebar desktop: rail ikon (64px), melebar jadi panel saat kursor di atasnya */
[data-testid="stSidebar"] { background: #F6F7F9; border-right: 1px solid #E2E6EC !important;
  width: 64px !important; min-width: 64px !important; max-width: 64px !important; overflow-x: hidden !important;
  transition: width .2s ease, min-width .2s ease, max-width .2s ease; }
[data-testid="stSidebar"]:is(:hover, :has(.st-key-panel_filter_buka)) { width: 280px !important; min-width: 280px !important; max-width: 280px !important; }
[data-testid="stSidebar"] > div { overflow: visible !important; }
[data-testid="stSidebar"] > div:first-child { position: relative; width: 100% !important; padding-top: 1.1rem; }
[data-testid="stSidebarHeader"], [data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarResizer"],
[data-testid="stSidebarResizeHandle"] { display: none !important; }
[data-testid="stSidebarUserContent"] { padding-top: 0 !important; }
[data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] label { color: #1F2A37; }
[data-testid="stSidebar"] hr { border-color: #E2E6EC; }

/* judul sidebar (dasar) */
.brand { padding: 0 40px 14px 4px; border-bottom: 1px solid #E2E6EC; margin-bottom: 14px; }
.brand-judul { font-size: 1.05rem; font-weight: 800; color: #0B3553 !important; line-height: 1.3; }
.brand-sub { font-size: .78rem; color: #6B7786 !important; margin-top: 2px; }

/* rail desktop: saat kursor tidak di sidebar, tampilkan ikon saja */
@media (min-width: 769px) {
  [data-testid="stSidebar"] { margin-left: 0 !important; transform: none !important; visibility: visible !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stSidebarContent"] { padding-left: 0 !important; padding-right: 0 !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stSidebarUserContent"] { padding: 0 10px !important; margin: 0 !important; width: 64px !important; box-sizing: border-box !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) .brand-judul, [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) .brand-sub,
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) .seksi-side, [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) .kartu-akses,
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) .st-key-cari, [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) .st-key-panel_filter_buka,
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stPageLink-NavLink"] p,
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stPopover"] p,
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stAlert"] { display: none !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) .brand { border-bottom: none; padding: 0 0 12px; margin-bottom: 8px; text-align: center; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) .brand::before { content: "TP"; display: flex; width: 44px; height: 44px; margin: 0 auto;
    align-items: center; justify-content: center; background: #0B3553; color: #FFFFFF; border-radius: 8px; font-weight: 800; font-size: .85rem; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stPageLink-NavLink"] { width: 44px !important; min-width: 44px; height: 44px; min-height: 44px;
    padding: 0 !important; margin: 0 auto 6px; display: flex !important; align-items: center !important; justify-content: center !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stPageLink-NavLink"] * { font-size: 22px !important; line-height: 1 !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stPageLink-NavLink"] > span:last-child { display: none !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stPageLink-NavLink"] > span { margin: 0 !important; padding: 0 !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stPageLink-NavLink"] svg { width: 22px !important; height: 22px !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stPopover"] button { width: 44px !important; min-height: 44px; height: 44px; margin: 0 auto;
    display: flex !important; align-items: center !important; justify-content: center !important; padding: 0 !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stPopoverButton"] { position: relative !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stPopoverButton"] > div { justify-content: center !important; width: 100%; margin: 0 !important; gap: 0 !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stPopoverButton"] div[aria-hidden="true"] { position: absolute !important; width: 0 !important; overflow: hidden !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stPopoverButton"] span[style*="display: contents"] { display: none !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) .st-key-btn_filter { width: 44px !important; margin: 0 auto 12px; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) .st-key-btn_filter button { width: 44px !important; min-height: 44px; height: 44px; margin: 0 auto; padding: 0 !important;
    display: flex !important; align-items: center !important; justify-content: center !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stHorizontalBlock"] { flex-direction: column !important; gap: 0 !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stColumn"] { width: 100% !important; min-width: 0 !important; flex: none !important; }
  [data-testid="stSidebar"]:not(:is(:hover, :has(.st-key-panel_filter_buka))) [data-testid="stColumn"]:has(.st-key-cari) { display: none !important; }
}

/* navbar mobile sendiri (burger + judul). Tersembunyi di desktop. */
.m-topbar { display: none; }

/* sidebar mobile (layar <= 768px): panel penuh yang dibuka dan ditutup lewat tombol menu */
@media (max-width: 768px) {
  [data-testid="stSidebar"], [data-testid="stSidebar"]:hover { width: min(300px, 84vw) !important;
    min-width: min(300px, 84vw) !important; max-width: min(300px, 84vw) !important; overflow-x: hidden !important; }
  [data-testid="stSidebarHeader"], [data-testid="stSidebarCollapseButton"] { display: flex !important; }
  [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] { display: flex !important; }
  [data-testid="stSidebarCollapsedControl"] button, [data-testid="stExpandSidebarButton"],
  [data-testid="stSidebarCollapseButton"] button { background: #FFFFFF !important; border: 1px solid #D5DBE3 !important;
    border-radius: 8px !important; color: #0B3553 !important; }
  [data-testid="stSidebarContent"] { padding: 0 14px !important; }
  [data-testid="stSidebarUserContent"] { padding: 0 !important; width: 100% !important; }
  [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] { flex-direction: row !important; flex-wrap: nowrap !important; gap: 8px !important; }
  [data-testid="stSidebar"] [data-testid="stColumn"] { min-width: 0 !important; }
  [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] { min-height: 44px; }

  /* header navy di atas, konten dimulai di bawahnya (tidak tumpang tindih) */
  [data-testid="stHeader"] { background: #0B3553 !important; border-bottom: none !important; height: 3.25rem !important; }
  [data-testid="stToolbar"], [data-testid="stDecoration"] { display: none !important; }
  .block-container { padding-top: 3.25rem !important; }

  /* tombol menu: ikon burger putih, tanpa kotak dan tanpa panah */
  [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] { display: flex !important; align-items: center !important; }
  [data-testid="stSidebarCollapsedControl"] { position: fixed !important; top: .25rem !important; left: .5rem !important; z-index: 1000 !important; }
  [data-testid="stSidebarCollapsedControl"] button, [data-testid="stExpandSidebarButton"] { background: transparent !important; border: none !important;
    box-shadow: none !important; width: 44px !important; height: 44px !important; min-width: 44px !important; padding: 0 !important;
    display: flex !important; align-items: center !important; justify-content: center !important; position: relative !important; }
  [data-testid="stSidebarCollapsedControl"] button svg, [data-testid="stExpandSidebarButton"] svg { display: none !important; }
  [data-testid="stSidebarCollapsedControl"] button::before, [data-testid="stExpandSidebarButton"]::before {
    content: ""; display: block; width: 24px; height: 24px; background: #FFFFFF;
    -webkit-mask: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'><path d='M3 6h18M3 12h18M3 18h18' stroke='black' stroke-width='2.2' stroke-linecap='round'/></svg>") center / contain no-repeat;
    mask: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'><path d='M3 6h18M3 12h18M3 18h18' stroke='black' stroke-width='2.2' stroke-linecap='round'/></svg>") center / contain no-repeat; }

  /* tombol tutup (X) di dalam sidebar: ikon putih juga */
  [data-testid="stSidebarCollapseButton"] button { background: transparent !important; border: none !important; box-shadow: none !important; }
  [data-testid="stSidebarCollapseButton"] button svg { fill: #0B3553 !important; color: #0B3553 !important; }

  /* navbar mobile sendiri menggantikan tombol bawaan Streamlit (semua tombol bawaan disembunyikan) */
  [data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapsedControl"], [data-testid="stSidebarCollapseButton"],
  [data-testid="stHeader"] { display: none !important; }
  .m-topbar { display: flex !important; position: fixed; top: 0; left: 0; right: 0; height: 3.25rem; z-index: 1001;
    background: #0B3553; align-items: center; gap: 10px; padding: 0 12px; box-sizing: border-box; }
  .m-menu summary { list-style: none; cursor: pointer; width: 44px; height: 44px; display: flex; align-items: center; justify-content: center; }
  .m-menu summary::-webkit-details-marker { display: none; }
  .m-judul { color: #FFFFFF; font-weight: 800; font-size: 1rem; line-height: 1.2; }
  :root:not(:has(.m-menu[open])) [data-testid="stSidebar"] { transform: translateX(-105%) !important; visibility: hidden !important; }
  :root:has(.m-menu[open]) [data-testid="stSidebar"] { transform: none !important; visibility: visible !important;
    position: fixed !important; top: 3.25rem !important; bottom: 0 !important; left: 0 !important; height: auto !important;
    width: min(300px, 84vw) !important; min-width: min(300px, 84vw) !important; max-width: min(300px, 84vw) !important;
    z-index: 1000 !important; overflow-y: auto !important; box-shadow: 0 8px 24px rgba(0, 0, 0, .25); background: #F6F7F9 !important; }
}

/* kolom pencarian: teks rata kiri, ikon kaca pembesar di kiri */
[data-testid="stSidebar"] [data-testid="stTextInput"] input,
.st-key-cari input { text-align: left !important; padding: 9px 12px 9px 34px !important; background: #FFFFFF !important;
  border-radius: 8px; color: #1F2A37 !important; border-color: #D5DBE3 !important;
  background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='16' height='16' fill='none' stroke='%236B7786' stroke-width='2'><circle cx='7' cy='7' r='5'/><path d='M11 11l3.5 3.5'/></svg>") !important;
  background-repeat: no-repeat !important; background-position: 11px center !important; }
[data-testid="stSidebar"] input::placeholder { text-align: left; }

/* warna pilihan (multiselect, fokus): navy, bukan hijau */
/* chip pilihan (2026 ×): navy, teks putih */
[data-testid="stSidebar"] [data-testid="stMultiSelect"] [data-baseweb="tag"] { background-color: #134A6E !important; border-radius: 6px; }
/* teks chip: putih, dipaksa lewat color, fill, dan -webkit-text-fill-color (menimpa warna bawaan Streamlit) */
[data-testid="stSidebar"] [data-baseweb="tag"] span:not([role]), [data-testid="stSidebar"] [data-baseweb="tag"] *,
[data-testid="stSidebar"] [data-baseweb="tag"] span, [data-testid="stSidebar"] [data-baseweb="tag"] div,
[data-testid="stSidebar"] [data-baseweb="tag"] p { color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; fill: #FFFFFF !important; opacity: 1 !important; }
[data-testid="stSidebar"] [data-baseweb="select"] > div:first-child { background: #FFFFFF !important; border: none !important;
  border-radius: 8px; box-shadow: none !important; }
[data-testid="stSidebar"] [data-baseweb="select"] > div:focus-within,
[data-testid="stSidebar"] [data-baseweb="select"] input,
[data-testid="stSidebar"] [data-baseweb="input"]:focus-within { border: none !important; box-shadow: none !important; outline: none !important; }
[data-baseweb="menu"] { border: none !important; box-shadow: 0 6px 18px rgba(0, 0, 0, .18) !important; border-radius: 8px !important; }
[data-baseweb="menu"] [aria-selected="true"] { background-color: rgba(11,53,83,.12) !important; }

/* dropdown filter: tanpa border dan tanpa garis fokus di semua elemen dalamnya */
[data-testid="stSidebar"] [data-testid="stMultiSelect"] *:not([data-baseweb="tag"]) { border: none !important; outline: none !important; box-shadow: none !important; }
[data-testid="stSidebar"] [data-testid="stMultiSelect"] [data-baseweb="input"] { border: none !important; }

/* tombol filter: netral (putih, garis abu), ikon saja */
.st-key-btn_filter button { background: #FFFFFF !important; border: 1px solid #D5DBE3 !important; color: #1F2A37 !important;
  border-radius: 8px; min-height: 2.5rem; box-shadow: none !important; }
.st-key-btn_filter button:hover { background: #EBEEF3 !important; }

/* panel filter: navy transparan (seperti sebelumnya), tanpa border */
.st-key-panel_filter_buka { background: rgba(11,53,83,.07); border: 1px solid rgba(11,53,83,.22); border-radius: 10px;
  padding: 10px 10px 4px; margin: 10px 0 6px; }
.st-key-panel_filter_buka label p { color: #0B3553 !important; }
.filter-judul { color: #0B3553 !important; font-weight: 700; font-size: .9rem; margin: 2px 0 8px 2px; }

/* teks pada tag pilihan (mis. 2026 ×) selalu putih */

/* tooltip tombol filter: navy transparan */
[data-testid="stTooltipContent"], [role="tooltip"] { background: rgba(11,53,83,.9) !important; color: #FFFFFF !important; border-radius: 6px; }

/* judul seksi sidebar */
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

/* ------------------------------------------------------------------------- */
/* HERO HEADER RINGKASAN (selaras referensi PT PLN EPI + slot img blank)     */
/* ------------------------------------------------------------------------- */
.hero-ringkasan {
  position: relative;
  border-radius: 0;
  overflow: hidden;
  margin: 0 calc(-1 * var(--gutter)) 20px;
  padding: 3.6rem var(--gutter) 1.8rem;
  color: #FFFFFF;
  background-color: #0B3553;
  box-shadow: none;
}
.hero-overlay {
  position: relative;
  z-index: 2;
  display: flex;
  flex-direction: column;
  gap: 28px;
}
.hero-bg-blank {
  position: absolute;
  inset: 0;
  z-index: 0;
  background: linear-gradient(110deg, #07263D 0%, #0C3655 52%, #134A6E 100%);
}
.hero-bg-blank-box {
  position: absolute;
  right: 26px;
  top: 50%;
  transform: translateY(-50%);
  width: 38%;
  height: 78%;
  border-radius: 10px;
  border: 1.5px dashed rgba(255, 255, 255, .14);
  background: rgba(255, 255, 255, .02);
  pointer-events: none;
  z-index: 1;
}
.hero-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}
.hero-brand {
  display: flex;
  align-items: center;
  gap: 13px;
  min-width: 0;
}
.hero-logo-kosong, .hero-logo-img {
  width: 52px;
  height: 52px;
  border-radius: 10px;
  flex-shrink: 0;
  box-sizing: border-box;
}
.hero-logo-kosong {
  background: rgba(255, 255, 255, .08);
  border: 1.5px dashed rgba(255, 255, 255, .48);
}
.hero-logo-img {
  object-fit: contain;            /* logo utuh di dalam kotak, tidak ditarik */
  background: #FFF31E;
  padding: 6px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, .18);
}
.hero-org { font-size: 15px; font-weight: 700; color: #FFFFFF; line-height: 1.25; }
.hero-suborg { font-size: 13px; color: #C7DCEB; line-height: 1.3; margin-top: 1px; }
.hero-tanggal { font-size: 13px; color: #DCEAF3; font-weight: 500; white-space: nowrap; }
.hero-bottom {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
}
.hero-title-wrap { min-width: 0; flex: 1 1 360px; }
.hero-title {
  font-size: clamp(24px, 2.5vw, 34px);
  font-weight: 800;
  color: #FFFFFF;
  line-height: 1.12;
  letter-spacing: -0.02em;
  margin: 0;
}
.hero-desc {
  font-size: 14px;
  color: #C7DCEB;
  line-height: 1.48;
  margin-top: 8px;
  max-width: 580px;
}
.hero-stats {
  display: flex;
  align-items: flex-end;
  gap: 22px;
  flex-shrink: 0;
}
.hero-stat { display: flex; flex-direction: column; gap: 3px; }
.hero-stat-lab { font-size: 12px; font-weight: 500; color: #C7DCEB; white-space: nowrap; }
.hero-stat-val {
  font-size: 20px;
  font-weight: 800;
  color: #FFFFFF;
  line-height: 1.15;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.hero-stat-div {
  width: 1px;
  height: 38px;
  background: rgba(255, 255, 255, .24);
  flex-shrink: 0;
}

/* garis atas pengelompokan KPI (selaras "Berjalan" / "Dalam kajian") */
.seksi-garis {
  border-top: 2.5px solid var(--sg, #0E9F6E);
  padding-top: 7px;
  margin: 14px 0 8px;
  font-size: 13px;
  font-weight: 700;
  color: var(--pln-text);
  letter-spacing: .01em;
}

/* banner judul halaman lain (kompak + blank logo placeholder + strip 3 warna) */
.banner-x {
  background: linear-gradient(120deg, #0D3550 0%, #134A6E 62%, #1C5D85 100%);
  color: #FFFFFF;
  border-radius: 0;
  overflow: hidden;
  margin: 0 calc(-1 * var(--gutter)) 18px;
  box-shadow: none;
}
.banner-x-body {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 3.6rem var(--gutter) 1.5rem;
}
.bx-logo-kosong, .bx-logo-img {
  width: 52px;
  height: 52px;
  border-radius: 10px;
  flex-shrink: 0;
  box-sizing: border-box;
}
.bx-logo-kosong {
  background: rgba(255, 255, 255, .07);
  border: 1.5px dashed rgba(255, 255, 255, .45);
}
.bx-logo-img {
  object-fit: contain;
  background: #FFF31E;
  padding: 6px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, .18);
}
.bx-teks { min-width: 0; flex: 1; }
.bx-eyebrow {
  font-size: 12px;
  font-weight: 600;
  letter-spacing: .06em;
  text-transform: uppercase;
  color: #C7DCEB;
  margin-bottom: 2px;
}
.bx-judul { font-size: 23px; font-weight: 800; line-height: 1.2; color: #FFFFFF; }
.bx-ket { font-size: 13.5px; color: #DCEAF3; margin-top: 4px; line-height: 1.4; }
.bx-ikon-chip {
  width: 42px;
  height: 42px;
  border-radius: 10px;
  background: rgba(255, 255, 255, .11);
  border: 1px solid rgba(255, 255, 255, .20);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.bx-strip { display: flex; height: 4px; width: 100%; }
.bx-strip span { flex: 1; }
.bx-strip span:nth-child(1) { background: #F5C518; }
.bx-strip span:nth-child(2) { background: #1E90D6; }
.bx-strip span:nth-child(3) { background: #E0302A; }

/* kartu angka (putih bersih, hairline border, ikon garis SVG) */
.kpi-grid { display: flex; flex-wrap: wrap; gap: 12px; margin: 4px 0 18px; }
.kpi {
  flex: 1 1 170px;
  min-width: 0;
  background: var(--pln-surface);
  border: 1px solid var(--pln-border);
  border-radius: 12px;
  padding: 14px 16px;
  color: var(--pln-text);
  box-shadow: var(--pln-shadow-sm);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 6px;
}
.kpi-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; }
.kpi .lab {
  font-size: 12px;
  letter-spacing: .02em;
  color: var(--pln-muted);
  font-weight: 600;
  line-height: 1.3;
}
.kpi-ikon {
  width: 34px;
  height: 34px;
  border-radius: 9px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  background: var(--kpi-bg, #EDF2F7);
  border: 1px solid var(--kpi-bd, #DCE5EC);
}
.kpi .val {
  font-size: clamp(1.3rem, 1.8vw, 1.85rem);
  white-space: nowrap;
  font-weight: 800;
  line-height: 1.15;
  color: var(--kpi-c, #0F3A56);
  font-variant-numeric: tabular-nums;
  margin-top: 2px;
}
.kpi .sub { font-size: 12px; color: var(--pln-muted); line-height: 1.35; min-height: 2.7em; }

/* kartu KPI yang bisa diklik (container key "kk_...") */
[class*="st-key-kk_"] { position: relative; gap: 0; margin-bottom: 10px; }
[class*="st-key-kk_"] .kpi {
  height: 100%;
  min-height: 176px;
  margin-bottom: 2px;
  transition: transform .15s ease, box-shadow .15s ease, border-color .15s ease;
}
[class*="st-key-kk_"] .kpi .klik {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  width: fit-content;
  font-size: 12px;
  font-weight: 600;
  color: var(--pln-navy);
  background: var(--pln-surface-alt);
  border: 1px solid var(--pln-border);
  padding: 2px 9px;
  border-radius: 999px;
  margin-top: 4px;
}
/* hover: border & shadow mengikuti warna teks angka di kartu (lebar border tidak berubah) */
[class*="st-key-kk_"]:hover .kpi {
  transform: translateY(-2px);
  border-color: var(--kpi-c);
  box-shadow: 0 10px 24px color-mix(in srgb, var(--kpi-c) 34%, transparent);
}
[class*="st-key-kk_"]:hover .kpi .klik {
  color: var(--kpi-c);
  border-color: var(--kpi-c);
}
.klik-ringkas { display: none; }

/* layar kecil: tombol jadi "Rincian" saja dan kartu tersusun 2 kolom yang rapi */
@media (max-width: 640px) {
  .klik-penuh { display: none; }
  .klik-ringkas { display: inline; }
}
@media (max-width: 900px) {
  [data-testid="stHorizontalBlock"]:has([class*="st-key-kk_"]) { flex-wrap: wrap !important; }
  [data-testid="stHorizontalBlock"]:has([class*="st-key-kk_"]) > [data-testid="stColumn"] {
    flex: 0 0 calc(50% - 8px) !important; width: calc(50% - 8px) !important; min-width: calc(50% - 8px) !important;
  }
}
[class*="st-key-kk_"] div[data-testid="stElementContainer"]:has(.stButton) {
  position: absolute; inset: 0; z-index: 2; margin: 0;
}
[class*="st-key-kk_"] .stButton, [class*="st-key-kk_"] .stButton button {
  width: 100%; height: 100%; opacity: 0; cursor: pointer;
}

/* judul bagian */
.judul-seksi {
  display: flex;
  align-items: center;
  gap: 9px;
  font-weight: 800;
  font-size: 1.08rem;
  color: var(--pln-text);
  margin: 22px 0 10px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--pln-border);
}
.judul-seksi span.pil {
  width: 4px;
  height: 18px;
  border-radius: 4px;
  background: var(--w, #134A6E);
  flex-shrink: 0;
}

/* kotak tabel & grafik */
[data-testid="stDataFrame"], [data-testid="stVegaLiteChart"], [data-testid="stArrowVegaLiteChart"] {
  background: var(--pln-surface);
  border: 1px solid var(--pln-border);
  border-radius: 12px;
  padding: 8px;
  box-shadow: var(--pln-shadow-sm);
}

/* tab underline (sesuai referensi Ringkasan | Tren Pasokan | Mutu GCV) */
[data-baseweb="tab-list"] {
  gap: 6px;
  border-bottom: 1px solid var(--pln-border) !important;
  background: transparent;
}
button[data-baseweb="tab"] {
  border-radius: 0 !important;
  padding: 8px 14px 10px !important;
  margin-right: 4px !important;
  background: transparent !important;
  border: none !important;
  border-bottom: 3px solid transparent !important;
}
button[data-baseweb="tab"] p {
  color: var(--pln-muted) !important;
  font-weight: 600 !important;
  font-size: 14px !important;
}
button[data-baseweb="tab"]:hover p {
  color: var(--pln-text) !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
  background: transparent !important;
  border-bottom: 3px solid var(--pln-gold) !important;
}
button[data-baseweb="tab"][aria-selected="true"] p {
  color: var(--pln-navy) !important;
  font-weight: 700 !important;
}
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] { display: none !important; }

/* form: kelompok rapi */
.kotak-form {
  background: var(--pln-surface);
  border: 1px solid var(--pln-border);
  border-left: 4px solid var(--pln-navy);
  border-radius: 10px;
  padding: 7px 14px;
  margin: 18px 0 8px;
  font-weight: 700;
  color: var(--pln-navy);
  font-size: 1rem;
  box-shadow: var(--pln-shadow-sm);
}
[data-testid="stMetric"] {
  background: var(--pln-surface);
  border: 1px solid var(--pln-border);
  border-radius: 12px;
  padding: 12px 16px;
  box-shadow: var(--pln-shadow-sm);
}

/* ------------------------------------------------------------------------- */
/* LOGIN (mengikuti referensi: latar penuh, kartu putih di tengah, strip 3 warna) */
/* ------------------------------------------------------------------------- */
[data-testid="stAppViewContainer"]:has(.login-latar) { background: transparent !important; }
[data-testid="stAppViewContainer"]:has(.login-latar) [data-testid="stMain"] { background: transparent !important; }
.login-latar {
  position: fixed; inset: 0; z-index: 0;
  background: linear-gradient(135deg, #07263D 0%, #0C3655 50%, #134A6E 100%);
}
.login-latar-box {
  position: absolute; inset: 6% 5%; border-radius: 14px;
  border: 1.5px dashed rgba(255, 255, 255, .12);
}
[data-testid="stAppViewContainer"]:has(.login-latar) [data-testid="stMain"] { position: relative; z-index: 1; }
.st-key-login_kartu {
  position: relative; z-index: 2; max-width: 480px; margin: 0 auto !important;
  background: #FFFFFF; border-radius: 16px; gap: 0 !important;
  box-shadow: 0 24px 60px rgba(0, 0, 0, .35);
}
.login-head {
  display: flex; align-items: center; gap: 14px; padding: 20px 24px;
  background: linear-gradient(120deg, #0D3550 0%, #134A6E 100%); color: #FFFFFF;
  border-radius: 16px 16px 0 0;
}
.login-logo-kosong, .login-logo-img { width: 56px; height: 56px; border-radius: 12px; flex-shrink: 0; box-sizing: border-box; }
.login-logo-kosong { background: rgba(255, 255, 255, .08); border: 1.5px dashed rgba(255, 255, 255, .5); }
.login-logo-img { object-fit: contain; background: #FFF31E; padding: 7px; box-shadow: 0 2px 8px rgba(0, 0, 0, .18); }
.login-head-org { font-size: 16px; font-weight: 800; line-height: 1.25; }
.login-head-sub { font-size: 13.5px; color: #C7DCEB; margin-top: 2px; }
.login-strip { display: flex; height: 4px; }
.login-strip span { flex: 1; }
.login-strip span:nth-child(1) { background: #F5C518; }
.login-strip span:nth-child(2) { background: #1E90D6; }
.login-strip span:nth-child(3) { background: #E0302A; }
.login-eyebrow { font-size: 12px; font-weight: 700; letter-spacing: .08em; color: #8A6A0A; margin: 22px 26px 0; }
.login-judul { font-size: 26px; font-weight: 800; color: #0B3553; margin: 4px 26px 0; line-height: 1.2; }
.login-ket { font-size: 14px; color: #5B6B76; margin: 6px 26px 18px; }
.st-key-login_isi { padding: 0 26px 22px !important; gap: 0 !important; }
.st-key-login_isi [data-testid="stForm"] { border: none !important; padding: 0 !important; }
.st-key-login_isi [data-testid="InputInstructions"], .st-key-login_isi [data-testid="stTextInputInstructions"] { display: none !important; }
.st-key-login_isi label p { font-weight: 700 !important; color: #0F2F45 !important; font-size: 14px !important; }
/* border hanya di pembungkus input (bukan di input & pembungkus sekaligus, supaya tidak ganda) */
.st-key-login_isi [data-testid="stTextInputRootElement"] {
  background-color: #EEF4FB !important; border: 1.5px solid #B9CCDD !important; border-radius: 10px !important;
  box-shadow: none !important; overflow: hidden;
}
.st-key-login_isi [data-testid="stTextInputRootElement"]:focus-within { border-color: #134A6E !important; box-shadow: 0 0 0 3px rgba(19, 74, 110, .18) !important; }
.st-key-login_isi [data-testid="stTextInputRootElement"] button {
  border: none !important; border-left: 1px solid #B9CCDD !important; background: transparent !important; border-radius: 0 !important;
  box-shadow: none !important;
}
.st-key-login_isi [data-testid="stTextInputField"] {
  background-color: transparent !important; border: none !important; border-radius: 0 !important; box-shadow: none !important;
  padding: 10px 14px 10px 40px !important; height: 46px; color: #0F2F45 !important;
}
/* ikon di pembungkus (bukan di input), supaya tetap tampil saat kolom diisi */
.st-key-login_isi [data-testid="stTextInputRootElement"] { position: relative; }
.st-key-login_isi [data-testid="stTextInputRootElement"]::before {
  content: ""; position: absolute; left: 13px; top: 50%; transform: translateY(-50%);
  width: 18px; height: 18px; pointer-events: none; z-index: 1; background-repeat: no-repeat; background-size: 18px 18px;
  background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%23134A6E' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><circle cx='12' cy='8' r='4'/><path d='M4 21a8 8 0 0 1 16 0'/></svg>");
}
.st-key-login_isi [data-testid="stTextInputRootElement"]:has(input[type="password"])::before {
  background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%23134A6E' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><rect x='4' y='11' width='16' height='10' rx='2'/><path d='M8 11V7a4 4 0 0 1 8 0v4'/></svg>");
}

.st-key-login_isi [data-testid="stFormSubmitButton"] button {
  width: 100%; height: 50px; border-radius: 12px; border: none !important;
  background: #134A6E !important; color: #FFFFFF !important; font-weight: 700; font-size: 16px;
  box-shadow: 0 6px 16px rgba(19, 74, 110, .25);
}
.st-key-login_isi [data-testid="stFormSubmitButton"] button:hover { background: #0D3550 !important; }
.login-footer {
  display: flex; align-items: center; gap: 8px; padding: 13px 26px; background: #F5F7FA;
  border-top: 1px solid #E5EAF0; font-size: 13px; color: #6B7786; border-radius: 0 0 16px 16px;
}

/* ------------------------------------------------------------------------- */
/* halaman rincian kartu: header full-width, lalu kartu putih berisi navbar    */
/* ------------------------------------------------------------------------- */
.st-key-kartu_rincian {
  background: #FFFFFF; border: 1px solid var(--pln-border); border-radius: 12px;
  box-shadow: var(--pln-shadow-sm); padding: 14px 18px 18px; margin-top: 16px;
}
.st-key-navbar_rincian { margin-bottom: 6px; }
.st-key-navbar_rincian button { border-radius: 8px !important; font-weight: 600 !important; }

/* ------------------------------------------------------------------------- */
/* LOADING (pengganti pop-up "Menghubungkan ke database") + sembunyikan default */
/* ------------------------------------------------------------------------- */
[data-testid="stStatusWidget"], [data-testid="stSpinner"] { display: none !important; }
.app-loader {
  position: fixed; inset: 0; z-index: 9999; display: flex; flex-direction: column;
  align-items: center; justify-content: center; gap: 16px;
  background: radial-gradient(circle at 50% 35%, #FFFFFF 0%, #F3F6F9 60%); animation: loader-masuk .25s ease-out;
}
@keyframes loader-masuk { from { opacity: 0; } to { opacity: 1; } }
.app-loader-logo { width: 56px; height: 56px; border-radius: 14px; background: #134A6E;
  display: flex; align-items: center; justify-content: center; box-shadow: 0 8px 22px rgba(19, 74, 110, .25); }
.app-loader-logo span { width: 22px; height: 22px; border-radius: 6px; background: #F5C518; animation: loader-denyut 1.1s ease-in-out infinite; }
@keyframes loader-denyut { 0%, 100% { transform: scale(.85); opacity: .75; } 50% { transform: scale(1); opacity: 1; } }
.app-loader-judul { font-size: 16px; font-weight: 800; color: #0B3553; }
.app-loader-sub { font-size: 13px; color: #5B6B76; margin-top: -10px; }
.app-loader-bar { width: 240px; height: 4px; border-radius: 4px; background: #DCE5EC; overflow: hidden; position: relative; }
.app-loader-bar::after { content: ""; position: absolute; top: 0; left: 0; height: 100%; width: 38%;
  background: linear-gradient(90deg, #134A6E, #1E90D6, #F5C518); border-radius: 4px; animation: loader-geser 1.2s ease-in-out infinite; }
@keyframes loader-geser { 0% { transform: translateX(-100%); } 100% { transform: translateX(270%); } }

/* SEMUA kartu bagian (judul + tabel/grafik di dalamnya): gaya card yang sama */
[class*="st-key-kartu_"]:not(.st-key-kartu_rincian) {
  background: #FFFFFF; border: 1px solid var(--pln-border); border-radius: 12px;
  box-shadow: var(--pln-shadow-sm); padding: 14px 16px 16px; margin-bottom: 14px;
}
[class*="st-key-kartu_"] .judul-seksi { margin-top: 0; }
[class*="st-key-kartu_"] [data-testid="stDataFrame"],
[class*="st-key-kartu_"] [data-testid="stVegaLiteChart"],
[class*="st-key-kartu_"] [data-testid="stArrowVegaLiteChart"] {
  border: none !important; box-shadow: none !important; padding: 0 !important; background: transparent !important;
}
/* dua kartu sejajar di Dashboard: tinggi sama */
/* dua card sejajar kiri-kanan dengan tinggi sama (minimal 300px, bertambah kalau isinya lebih tinggi) */
[data-testid="stHorizontalBlock"]:has(.st-key-kartu_komposisi) { align-items: stretch !important; }
.st-key-kartu_komposisi, .st-key-kartu_volume { height: 100%; min-height: 300px; margin-bottom: 0; }
@media (max-width: 900px) {
  [data-testid="stHorizontalBlock"]:has(.st-key-kartu_komposisi) { flex-wrap: wrap !important; }
  [data-testid="stHorizontalBlock"]:has(.st-key-kartu_komposisi) > [data-testid="stColumn"] {
    width: 100% !important; min-width: 100% !important; flex: 1 1 100% !important;
  }
  .st-key-kartu_komposisi, .st-key-kartu_volume { margin-bottom: 14px; }
}


/* ===== TEMA: latar soft gradient senada (biru-abu lembut), kartu putih tetap bersih ===== */
[data-testid="stAppViewContainer"] {
  background: linear-gradient(165deg, #F3F7FB 0%, #E8EFF7 55%, #EEF3F8 100%) !important;
}
[data-testid="stMain"], [data-testid="stMain"] p, [data-testid="stMain"] label, [data-testid="stMain"] li {
  color: #0F2F45;
}
[data-testid="stMain"] [data-testid="stCaptionContainer"] p { color: #5B6B76 !important; }
/* kartu & panel putih: teks tetap gelap */
[class*="st-key-kartu_"], [class*="st-key-tk_"], [data-testid="stDataFrame"], [data-testid="stDialog"],
[data-testid="stPopoverBody"], [data-testid="stForm"], [class*="st-key-login_kartu"] {
  color: #0F2F45;
}
[class*="st-key-kartu_"] [data-testid="stCaptionContainer"] p,
[class*="st-key-tk_"] [data-testid="stCaptionContainer"] p,
[data-testid="stDialog"] [data-testid="stCaptionContainer"] p { color: #5B6B76 !important; }
[class*="st-key-kartu_"] .judul-seksi, [class*="st-key-tk_"] .judul-seksi { color: #0B3553; }

/* tipografi konsisten: satu keluarga font, satu skala berat */
html, body, [class*="css"], .stMarkdown, button, input, textarea, select { font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif !important; }
[data-testid="stMain"] h1, [data-testid="stMain"] h2 { font-weight: 800 !important; letter-spacing: -.01em; }
[data-testid="stMain"] h3, [data-testid="stMain"] h4 { font-weight: 700 !important; }
[data-testid="stMain"] label p, [data-testid="stWidgetLabel"] p { font-weight: 600 !important; font-size: .86rem !important; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p,
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] span:not([data-testid]) { font-weight: 600 !important; font-size: .92rem !important; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] span[data-testid] { font-weight: 400 !important; }
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] svg, [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] svg * { stroke-width: 1.8 !important; }
.st-key-nav_aktif [data-testid="stPageLink-NavLink"] p,
.st-key-nav_aktif [data-testid="stPageLink-NavLink"] span:not([data-testid]) { font-weight: 700 !important; }
.seksi-side { font-weight: 700 !important; font-size: .7rem !important; letter-spacing: .1em !important; }
.judul-seksi, .tk-judul { font-weight: 700 !important; font-size: 1.02rem !important; }

/* keterangan "None" untuk tabel/daftar yang kosong */
.kosong-none { color: #5B6B76; font-size: .9rem; font-weight: 600; padding: 14px 4px; }
/* keterangan di dalam card putih tetap abu gelap (menang atas aturan latar navy) */
[data-testid="stMain"] [class*="st-key-tk_"] [data-testid="stCaptionContainer"] p,
[data-testid="stMain"] [class*="st-key-kartu_"] [data-testid="stCaptionContainer"] p { color: #5B6B76 !important; }
/* judul & keterangan langsung di latar navy: terang */
[data-testid="stMain"] .judul-seksi { color: #0B3553 !important; }
[data-testid="stMain"] .judul-seksi::before { background: #134A6E !important; }
[data-testid="stMain"] [data-testid="stCaptionContainer"] p { color: #5B6B76 !important; }
/* alert (info/peringatan/sukses/galat) di latar navy: teks gelap di atas latar terangnya sendiri */
[data-testid="stMain"] [data-testid="stAlert"] p, [data-testid="stMain"] [data-testid="stAlert"] li,
[data-testid="stMain"] [data-testid="stAlert"] strong, [data-testid="stMain"] [data-testid="stAlert"] span,
[data-testid="stMain"] [data-testid="stAlert"] code { color: #1F2A37 !important; }
.seksi-garis { color: #0B3553 !important; }
/* tombol segmen (role=radio): tidak terpilih putih + teks gelap; terpilih navy + teks putih */
[data-testid="stMain"] button[role="radio"] { background: #FFFFFF !important; border-color: #C9D5E2 !important; }
[data-testid="stMain"] button[role="radio"], [data-testid="stMain"] button[role="radio"] * { color: #0F2F45 !important; font-weight: 600 !important; }
[data-testid="stMain"] button[role="radio"][aria-checked="true"] { background: #134A6E !important; border-color: #134A6E !important; }
[data-testid="stMain"] button[role="radio"][aria-checked="true"], [data-testid="stMain"] button[role="radio"][aria-checked="true"] * { color: #FFFFFF !important; }
/* kontrol segmen & tombol: teks selalu terbaca (gelap di atas putih, putih di atas navy terpilih) */
[data-testid="stSegmentedControl"] button { background: #FFFFFF !important; border-color: #C9D5E2 !important; }
[data-testid="stSegmentedControl"] button *, [data-testid="stSegmentedControl"] button p, [data-testid="stSegmentedControl"] button span { color: #0F2F45 !important; font-weight: 600 !important; }
[data-testid="stSegmentedControl"] button[aria-checked="true"] { background: #134A6E !important; border-color: #134A6E !important; }
[data-testid="stSegmentedControl"] button[aria-checked="true"] *, [data-testid="stSegmentedControl"] button[aria-checked="true"] p, [data-testid="stSegmentedControl"] button[aria-checked="true"] span { color: #FFFFFF !important; }
[class*="st-key-tk_"] button p, [class*="st-key-tk_"] button span { color: #0F2F45 !important; font-weight: 600 !important; }
[class*="st-key-tk_"] button:disabled p, [class*="st-key-tk_"] button:disabled span { color: #94A3B8 !important; }
[class*="st-key-tk_"] [data-testid="stSegmentedControl"] button[aria-checked="true"] p { color: #FFFFFF !important; }
[data-testid="stMain"] button[kind="secondary"] p { color: #0F2F45; }
[class*="st-key-kartu_"] .seksi-garis, [class*="st-key-tk_"] .seksi-garis { color: #0B3553 !important; }
/* ------------------------------------------------------------------------- */
/* PERBAIKAN WARNA TEKS (putih): tombol utama, tombol login, dan chip filter  */
/* ditaruh paling akhir supaya menang atas aturan warna gelap di atasnya        */
/* ------------------------------------------------------------------------- */
/* tombol utama (Simpan, Tambah, Masuk, dst): teks & ikon putih di atas latar navy */
button[kind="primary"] p, button[kind="primary"] span, button[kind="primary"] svg,
button[data-testid="stBaseButton-primary"] p, button[data-testid="stBaseButton-primary"] span,
button[data-testid="stBaseButton-primary"] svg,
[class*="st-key-tk_"] button[kind="primary"] p, [class*="st-key-tk_"] button[kind="primary"] span,
[class*="st-key-tk_"] button[data-testid="stBaseButton-primary"] p,
[class*="st-key-tk_"] button[data-testid="stBaseButton-primary"] span,
.st-key-login_isi [data-testid="stFormSubmitButton"] button p,
.st-key-login_isi [data-testid="stFormSubmitButton"] button span,
.st-key-login_isi [data-testid="stFormSubmitButton"] button svg {
  color: #FFFFFF !important; fill: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important;
}
/* chip pilihan di panel filter sidebar (mis. 2026 ×, UIK ×, Hold ×): teks putih */
.st-key-panel_filter_buka [data-baseweb="tag"], .st-key-panel_filter_buka [data-baseweb="tag"] *,
[data-testid="stSidebar"] [data-baseweb="tag"], [data-testid="stSidebar"] [data-baseweb="tag"] * {
  color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; fill: #FFFFFF !important;
}
</style>
"""


def pasang_gaya():
    st.markdown(CSS, unsafe_allow_html=True)


def banner_hero(
    judul: str,
    keterangan: str = "",
    tanggal_teks: str = "",
    stat_kiri: tuple[str, str] | None = None,
    stat_kanan: tuple[str, str] | None = None,
    suborg: str = "Tracking Pengadaan Biomassa",
):
    """Hero header halaman Ringkasan bergaya referensi dengan blank logo & blank bg image."""
    logo = (
        f'<img class="hero-logo-img" src="{LOGO_HERO_URL}" alt="Logo">'
        if LOGO_HERO_URL
        else '<div class="hero-logo-kosong" title="Placeholder logo"></div>'
    )
    if BG_HERO_URL:
        bg_layer = (
            f'<div class="hero-bg-blank" style="background:{_lapisan_gelap()},'
            f'url(\'{BG_HERO_URL}\') center/cover no-repeat;"></div>'
        )
    else:
        bg_layer = '<div class="hero-bg-blank"></div>'

    stats_html = ""
    if stat_kiri or stat_kanan:
        bagian = []
        if stat_kiri:
            bagian.append(
                f'<div class="hero-stat">'
                f'<div class="hero-stat-lab">{html.escape(str(stat_kiri[0]))}</div>'
                f'<div class="hero-stat-val">{html.escape(str(stat_kiri[1]))}</div>'
                f'</div>'
            )
        if stat_kiri and stat_kanan:
            bagian.append('<div class="hero-stat-div"></div>')
        if stat_kanan:
            bagian.append(
                f'<div class="hero-stat">'
                f'<div class="hero-stat-lab">{html.escape(str(stat_kanan[0]))}</div>'
                f'<div class="hero-stat-val">{html.escape(str(stat_kanan[1]))}</div>'
                f'</div>'
            )
        stats_html = f'<div class="hero-stats">{"".join(bagian)}</div>'

    tgl_html = f'<div class="hero-tanggal">{html.escape(tanggal_teks)}</div>' if tanggal_teks else ""
    desc_html = f'<div class="hero-desc">{html.escape(keterangan)}</div>' if keterangan else ""
    st.markdown(
        f'<div class="hero-ringkasan">'
        f'{bg_layer}'
        f'<div class="hero-overlay">'
        f'<div class="hero-top">'
        f'<div class="hero-brand">{logo}'
        f'<div><div class="hero-org">PT PLN Energi Primer Indonesia</div>'
        f'<div class="hero-suborg">{html.escape(suborg)}</div></div></div>'
        f'{tgl_html}</div>'
        f'<div class="hero-bottom">'
        f'<div class="hero-title-wrap"><h1 class="hero-title">{html.escape(_bersih_emoji(judul))}</h1>{desc_html}</div>'
        f'{stats_html}</div>'
        f'</div></div>',
        unsafe_allow_html=True,
    )


def seksi_garis(teks: str, warna: str = "#0E9F6E"):
    """Label pengelompokan KPI dengan garis atas tipis berwarna (selaras referensi)."""
    st.markdown(
        f'<div class="seksi-garis" style="--sg:{warna}">{html.escape(_bersih_emoji(teks))}</div>',
        unsafe_allow_html=True,
    )


def _lapisan_gelap() -> str:
    """Lapisan navy transparan di atas gambar header, untuk menurunkan kecerahan."""
    a = BG_HEADER_GELAP
    return f"linear-gradient(rgba(7,38,61,{a}),rgba(7,38,61,{a}))"


def _latar_css(url: str | None) -> str:
    """Latar navy kosong; kalau URL gambar diisi, gambar ditaruh di bawah lapisan gelap."""
    gradasi = "linear-gradient(120deg,#0D3550 0%,#134A6E 62%,#1C5D85 100%)"
    return f"background:{gradasi};" if not url else (
        f"background:{_lapisan_gelap()},url('{url}') center/cover no-repeat;")


def login_latar():
    """Latar penuh layar untuk halaman login (kosong dulu, siap diisi gambar)."""
    if BG_LOGIN_URL:
        latar = f"background:{_lapisan_gelap()},url('{BG_LOGIN_URL}') center/cover no-repeat;"
    else:
        latar = ""
    kotak = "" if BG_LOGIN_URL else '<div class="login-latar-box"></div>'  # kotak placeholder hanya saat belum ada gambar
    st.markdown(f'<div class="login-latar" style="{latar}">{kotak}</div>',
                unsafe_allow_html=True)


def login_head():
    """Header kartu login: logo kosong, nama organisasi, dan strip 3 warna."""
    logo = (f'<img class="login-logo-img" src="{LOGO_LOGIN_URL}" alt="Logo">' if LOGO_LOGIN_URL
            else '<div class="login-logo-kosong" title="Placeholder logo"></div>')
    st.markdown(
        f'<div class="login-head">{logo}<div>'
        f'<div class="login-head-org">PT PLN Energi Primer Indonesia</div>'
        f'<div class="login-head-sub">Monitoring Pasokan Bioenergi</div></div></div>'
        f'<div class="login-strip"><span></span><span></span><span></span></div>'
        f'<div class="login-eyebrow">BIOENERGI MONITORING · 2026</div>'
        f'<div class="login-judul">Masuk ke dashboard</div>'
        f'<div class="login-ket">Masukkan password akses untuk melanjutkan.</div>',
        unsafe_allow_html=True)


def loader_html(teks: str = "Menyiapkan dashboard…") -> str:
    """Loading saat pertama masuk: pengganti pop-up 'menunggu database' (logo kosong + bar bergerak)."""
    logo = (f'<img src="{LOGO_LOGIN_URL}" alt="" style="width:56px;height:56px;border-radius:14px;object-fit:contain">'
            if LOGO_LOGIN_URL else '<div class="app-loader-logo"><span></span></div>')
    return (f'<div class="app-loader">{logo}'
            f'<div class="app-loader-judul">Tracking Pengadaan Biomassa</div>'
            f'<div class="app-loader-bar"></div>'
            f'<div class="app-loader-sub">{html.escape(teks)}</div></div>')


def login_footer():
    st.markdown(
        f'<div class="login-footer">{ikon_svg("shield", "#6B7786", 16, 1.9)}'
        f'<span>Akses internal PT PLN EPI</span></div>',
        unsafe_allow_html=True)


@st.dialog("Unduh file", width="small")
def _dialog_unduh(nama_tombol: str, buat, nama_file: str):
    """Hanya dijalankan saat tombol diklik: file dibuat sekarang, bukan setiap halaman dirender."""
    with st.spinner("Menyiapkan file…"):
        data = buat()
    st.download_button(nama_tombol, data, file_name=nama_file, icon=":material/download:",
                       type="primary", use_container_width=True)


def tombol_unduh(label: str, buat, nama_file: str, key: str, disabled: bool = False,
                 nama_tombol: str | None = None):
    """Tombol unduh yang malas: `buat()` (mis. pembuat Excel yang berat) baru dipanggil saat tombol diklik.

    Sebelumnya Excel dibuat setiap kali halaman dijalankan ulang (setiap klik / ketik), sehingga
    halaman Tracking dan Upload terasa lambat. Sekarang klik tombol -> jendela kecil -> unduh.
    """
    if st.button(label, icon=":material/download:", key=key, disabled=disabled, use_container_width=True):
        _dialog_unduh(nama_tombol or f"Unduh {nama_file}", buat, nama_file)


def banner(judul: str, keterangan: str = "", warna: str = "hijau", ikon: str | None = None):
    """Banner judul halaman lain: full-width, latar gambar kosong (placeholder), dan strip 3 warna."""
    judul_bersih = _bersih_emoji(judul)
    if LOGO_BANNER_URL:
        logo = f'<img class="bx-logo-img" src="{LOGO_BANNER_URL}" alt="Logo">'
    else:
        logo = '<div class="bx-logo-kosong" title="Placeholder logo"></div>'
    chip = ""  # ikon kotak di kanan header dihapus (tidak punya fungsi)
    ket_html = f'<div class="bx-ket">{keterangan}</div>' if keterangan else ""
    st.markdown(
        f'<div class="banner-x" style="{_latar_css(BG_BANNER_URL)}">'
        f'<div class="banner-x-body">{logo}'
        f'<div class="bx-teks">'
        f'<div class="bx-eyebrow">PT PLN Energi Primer Indonesia</div>'
        f'<div class="bx-judul">{html.escape(judul_bersih)}</div>'
        f'{ket_html}</div>{chip}</div>'
        f'<div class="bx-strip"><span></span><span></span><span></span></div>'
        f'</div>',
        unsafe_allow_html=True)


def _markup_kpi(lab: str, val, w: str, sub: str, ikon: str | None = None, klik: bool = False) -> str:
    nama_ikon = _pilih_ikon_kartu(lab, ikon)
    bg_ikon = _tint(w, 0.10)
    bd_ikon = _tint(w, 0.24)
    klik_html = (
        f'<div class="klik">{ikon_svg("search", "#134A6E", 12, 2.2)}<span class="klik-penuh">Lihat rincian</span>'
        f'<span class="klik-ringkas">Rincian</span></div>'
        if klik else ""
    )
    return (
        f'<div class="kpi" style="--kpi-c:{w};--kpi-bg:{bg_ikon};--kpi-bd:{bd_ikon}">'
        f'<div class="kpi-top">'
        f'<div class="lab">{html.escape(lab)}</div>'
        f'<div class="kpi-ikon">{ikon_svg(nama_ikon, w, 17, 1.9)}</div>'
        f'</div>'
        f'<div class="val">{html.escape(str(val))}</div>'
        f'<div class="sub">{html.escape(sub or "")}</div>'
        f'{klik_html}'
        f'</div>'
    )


def kartu(daftar):
    """daftar = [(label, nilai, warna_hex, keterangan_kecil[, nama_ikon]), ...]"""
    isi = "".join(_markup_kpi(*item) for item in daftar)
    st.markdown(f'<div class="kpi-grid">{isi}</div>', unsafe_allow_html=True)


def kartu_klik(daftar, kunci: str):
    """Seperti kartu(), tapi tiap kartu bisa diklik. Mengembalikan index kartu yang diklik (atau None)."""
    diklik = None
    kolom = st.columns(len(daftar), gap="small")
    for i, (item, kol) in enumerate(zip(daftar, kolom)):
        lab = item[0]
        with kol, st.container(key=f"kk_{kunci}_{i}"):
            st.markdown(_markup_kpi(*item, klik=True), unsafe_allow_html=True)
            if st.button(f"Rincian {lab}", key=f"kkb_{kunci}_{i}", use_container_width=True):
                diklik = i
    return diklik


def kartu_judul(teks: str, warna: str = "#134A6E", kunci: str = "x"):
    """Kartu putih berisi judul bagian. Mengembalikan container: tabel/grafik ditulis lewat container ini
    (misal kt.dataframe(...)) supaya judul & isinya berada di dalam satu card yang sama."""
    box = st.container(key=f"kartu_{kunci}")
    with box:
        judul(teks, warna)
    return box


def judul(teks: str, warna: str = "#134A6E"):
    teks_bersih = _bersih_emoji(teks)
    st.markdown(
        f'<div class="judul-seksi" style="--w:{warna}"><span class="pil"></span>{html.escape(teks_bersih)}</div>',
        unsafe_allow_html=True)


def kotak_form(teks: str, warna: str = "#134A6E"):
    teks_bersih = _bersih_emoji(teks)
    st.markdown(f'<div class="kotak-form">{html.escape(teks_bersih)}</div>', unsafe_allow_html=True)


def badge_status(s: str) -> str:
    """Kembalikan HTML badge status bersih (titik warna + teks, tanpa emoji)."""
    if not isinstance(s, str) or not s:
        return ""
    w = K.STATUS_WARNA.get(s, PALET["netral"])
    bg = _tint(w, 0.12)
    bd = _tint(w, 0.28)
    return (
        f'<span style="display:inline-flex;align-items:center;gap:6px;padding:2px 9px;'
        f'border-radius:999px;font-size:12px;font-weight:600;color:{w};'
        f'background:{bg};border:1px solid {bd}">'
        f'<span style="width:7px;height:7px;border-radius:50%;background:{w}"></span>'
        f'{html.escape(s)}</span>'
    )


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
    return s.strip() if isinstance(s, str) and s else s


def warnai_status(df: pd.DataFrame):
    """Styler: kolom bernama status diberi warna lembut; kolom 'Total' memakai tone netral corporate."""
    def warna_kolom(col):
        w = K.STATUS_WARNA.get(col.name)
        if not w:
            return [""] * len(col)
        return [f"background-color:{_tint(w, 0.14)};color:#0F2F45;font-weight:600" if (pd.notna(v) and v != 0) else ""
                for v in col]

    sty = df.style.apply(warna_kolom, axis=0)
    if "Total" in df.columns:
        sty = sty.apply(lambda c: ["background-color:#EDF2F7;color:#0F3A56;font-weight:700"] * len(c), subset=["Total"])
    angka = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    return sty.format(lambda v: f"{v:,.0f}".replace(",", ".") if pd.notna(v) and float(v).is_integer()
                      else (f"{v:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".") if pd.notna(v) else "-"),
                      subset=angka)


def menu_mobile() -> str:
    """Navbar mobile: tombol burger (membuka sidebar lewat <details>) dan judul aplikasi.
    Ditampilkan hanya di layar kecil lewat CSS (.m-topbar). Tanpa spasi kosong di awal baris agar tidak jadi blok kode."""
    burger = ('<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" '
              'stroke-width="2.2" stroke-linecap="round"><path d="M3 6h18M3 12h18M3 18h18"/></svg>')
    return ('<div class="m-topbar"><details class="m-menu"><summary aria-label="Buka menu">' + burger +
            '</summary></details><div class="m-judul">Tracking Pengadaan</div></div>')
