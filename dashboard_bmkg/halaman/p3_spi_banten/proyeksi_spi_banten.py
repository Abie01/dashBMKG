"""Dashboard proyeksi SPI Banten 2026-2100 (versi mandiri, bergaya dashboard BMKG x IPB).

Jalankan: streamlit run app_dashboard_spi.py   (folder results/ di sebelah file ini, atau satu tingkat di atasnya).
Isi results/: data.npz, summary.json, batas.geojson, t08/metrik_ensemble.csv, t12/perubahan_kekeringan.csv.
Logo (opsional): assets/logo_bmkg.png dan assets/logo_ipb.png.
Metode: downscaling statistik (GLM, RF, XGBoost, NN, ensemble) CMCC-ESM2 SSP370 -> CHIRPS 0,05 derajat. Kontrak data: Tahap 14.
"""
import base64
import html
import json
import re
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.colors import sample_colorscale
from plotly.subplots import make_subplots

st.set_page_config(page_title="Proyeksi SPI Banten", page_icon="🌧️", layout="wide", initial_sidebar_state="collapsed")

# ------------------------------------------------------------------ warna dan tema (disamakan dengan dashboard BMKG x IPB)
NAVY, BLUE, ORANGE, TEAL = "#0b2a4a", "#1f6fb5", "#e8710a", "#0f8b8d"
BLUE_LINE, GRID, INK, INK2, ZERO = "#9db4cc", "#e6ebf1", "#10243b", "#44566c", "#8793a3"
FONT = "Poppins, 'Segoe UI', sans-serif"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
R = next((c for c in (HERE / "results", ROOT / "results", Path.cwd() / "results") if (c / "data.npz").exists()), HERE / "results")

_BASE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');
:root{--hdr:56px; --flt:80px; --kpi:72px; --ftr:32px; --gap:8px;}
header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], footer, #MainMenu {display:none !important;}
html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"], section.main {background:#eef2f7 !important; color:§INK; color-scheme:light; font-family:"Poppins","Segoe UI",sans-serif;}
html, body, [data-testid="stAppViewContainer"] {overflow-x:hidden !important;}
[data-testid="stMain"] {overflow-y:auto !important;}
.block-container, [data-testid="stMainBlockContainer"], .stMainBlockContainer {padding:0 .6rem 0 .6rem !important; max-width:100% !important;}
[data-testid="stMain"] > div:first-child, [data-testid="stMainBlockContainer"] > div:first-child {padding-top:0 !important; margin-top:0 !important;}
[data-testid="stVerticalBlock"] {gap:var(--gap) !important;}
[data-testid="stHorizontalBlock"] {gap:var(--gap) !important;}
div[data-testid="stElementContainer"] {margin:0 !important; flex-shrink:0 !important;}
.st-key-filt {flex-shrink:0 !important;}
[data-testid="stMarkdown"], [data-testid="stMarkdownContainer"] {margin:0 !important;}
[data-testid="stMarkdownContainer"] p {margin:0 !important;}
div[data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] style) {display:none !important;}
/* header */
.hdr {margin:0 -.6rem; height:var(--hdr); background:#fff; color:§NAVY; display:flex; align-items:center; gap:10px; padding:0 .6rem; border-bottom:3px solid §ORANGE; box-sizing:border-box; box-shadow:0 1px 6px rgba(11,42,74,.10);}
.hdr .lg {height:44px;flex:none;display:flex;align-items:center;} .hdr .lg img {height:44px;width:auto;display:block;} .hdr .lg + .lg {margin-left:14px;}
.hdr .ttl {flex:1; text-align:center; min-width:0;}
.hdr h1 {font-size:18px; margin:0; padding:0; font-weight:700; color:§NAVY; line-height:1.15; letter-spacing:.2px;}
.hdr .sub {font-size:11px; color:#5b6b7f; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.hdr .bx {flex:none; border:1px solid #d3dde9; border-radius:8px; padding:3px 12px; font-size:11px; line-height:1.25; text-align:center; color:#41546b; background:#f4f7fb; width:210px; box-sizing:border-box;}
.hdr .bx b {color:§NAVY; font-size:12px;}
/* filter */
.st-key-filt {position:sticky; top:0; z-index:30; height:var(--flt); background:§NAVY; border:1px solid #0b2a4a; border-radius:10px; padding:4px 12px !important; box-sizing:border-box; overflow:hidden; justify-content:center;}
.st-key-filt [data-testid="stHorizontalBlock"] {align-items:flex-start;}
.st-key-filt [data-testid="stColumn"]:nth-child(n+5) {padding-top:16px;}
.st-key-filt label p, .st-key-filt [data-testid="stWidgetLabel"] p, .st-key-filt label {color:#b9cde3 !important;}
.st-key-filt [data-baseweb="select"] > div, .st-key-filt div[role="group"], .st-key-filt [data-baseweb="input"], .st-key-filt [data-baseweb="base-input"] {background:#15395f !important; border-color:rgba(255,255,255,.22) !important; color:#fff !important;}
.st-key-filt input, .st-key-filt [data-baseweb="select"] div, .st-key-filt [data-baseweb="select"] span, .st-key-filt div[role="combobox"] {color:#fff !important; -webkit-text-fill-color:#fff !important;}
.st-key-filt svg {fill:#fff !important; color:#fff !important;}
.st-key-filt .stButton button, .st-key-filt [data-testid="stPopover"] > button, .st-key-filt [data-testid="stPopoverButton"], .st-key-filt button {background:transparent !important; color:#fff !important; border:1px solid rgba(255,255,255,.55) !important;}
.st-key-filt button * {color:#fff !important; -webkit-text-fill-color:#fff !important;}
.st-key-filt [data-testid="stWidgetLabel"], .st-key-filt [data-testid="stWidgetLabel"] * {color:#b9cde3 !important; -webkit-text-fill-color:#b9cde3 !important; font-weight:600 !important;}
.st-key-filt [data-baseweb="select"] button {border:0 !important; background:transparent !important;}
.st-key-filt button:hover {background:rgba(255,255,255,.12) !important;}
[data-testid="stSelectbox"] *, [data-testid="stDateInput"] * {font-size:12px !important;}
[data-testid="stWidgetLabel"] p {font-size:10.5px !important; color:#5b6b7f; text-transform:uppercase; letter-spacing:.4px; font-weight:600;}
[data-testid="stWidgetLabel"] {min-height:0 !important; margin:0 0 2px 0 !important; height:auto !important;}
div[data-baseweb="select"] {min-height:30px !important;}
div[data-baseweb="select"] > div {background:#fff !important; color:§INK !important; border-radius:6px !important; min-height:30px !important; height:30px !important; border:1px solid #dde4ec !important;}
div[data-baseweb="select"] * {font-size:12px !important; color:§INK;}
.stButton button, [data-testid="stPopover"] > button, [data-testid="stPopoverButton"] {height:30px !important; min-height:30px !important; padding:0 10px !important; background:#fff !important; color:§BLUE !important; border:1px solid §BLUE !important; border-radius:6px !important;}
.stButton button p, [data-testid="stPopover"] button p {color:§BLUE !important; font-size:12px !important;}
/* KPI */
.kpis {display:grid; grid-template-columns:repeat(4,1fr); gap:var(--gap); height:var(--kpi);}
.kpi {background:#fff;border:1px solid #dde4ec;border-top:3px solid #c5d3e2;border-radius:10px;padding:4px 11px;min-width:0;overflow:hidden;box-sizing:border-box;box-shadow:0 1px 2px rgba(11,42,74,.06);font-variant-numeric:tabular-nums;}
.kpi.key {background:#f0f8f8;border-color:#bfe0e0;border-top-color:§TEAL;}
.kpi.key.hot {background:#fff6ec;border-color:#f3d4b0;border-top-color:§ORANGE;}
.kpi .l {font-size:11px;color:§INK2;font-weight:600;text-transform:uppercase;letter-spacing:.3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.kpi .v {font-size:20px;font-weight:700;line-height:1.2;color:§INK;white-space:nowrap;}
.kpi.key .v {font-size:24px;line-height:1.1;}
.kpi .v small {font-size:12px;font-weight:600;color:§INK2;}
.kpi .s {font-size:11px;line-height:1.3;color:§INK2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.tp {border-bottom:1px dotted #5b6b7f; cursor:help;} .kpi .l .tp {border-bottom:none;}
.chip {display:inline-block;font-size:10.5px;font-weight:700;padding:0 6px;border-radius:9px;vertical-align:middle;margin-left:4px;}
/* kartu: judul, info, ringkasan */
.ct {font-size:12px;font-weight:650;color:§NAVY;padding:6px 10px 0;height:28px;box-sizing:border-box;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.ct span {font-weight:500;color:#44566c;font-size:11px;margin-left:8px;background:#eef2f7;border-radius:10px;padding:1px 8px;}
.ins {font-size:11.5px;color:§INK2;padding:0 12px;height:20px;line-height:20px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-variant-numeric:tabular-nums;} .ins b {color:§NAVY;}
.note {font-size:11px;line-height:1.3;color:#5b6b7f;padding:2px 10px 0;height:30px;overflow:hidden;}
.sumw {display:grid;grid-template-columns:repeat(4,1fr);gap:8px;padding:6px 10px 0;height:58px;box-sizing:border-box;}
.sum {border-left:3px solid §BLUE;padding-left:7px;min-width:0;overflow:hidden;}
.sum .l {font-size:10.5px;color:#5b6b7f;text-transform:uppercase;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.sum .v {font-size:13.5px;font-variant-numeric:tabular-nums;font-weight:700;color:§INK;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;line-height:1.2;}
.sum .s {font-size:11px;color:#44566c;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
/* footer */
.foot {height:var(--ftr); display:grid; grid-template-columns:auto 1fr; gap:var(--gap); box-sizing:border-box;}
.foot > div {background:#fff; border:1px solid #dde4ec; border-radius:8px; display:flex; align-items:center; padding:0 12px; font-size:11px; color:§INK2; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; gap:8px;}
.foot .pill {background:§NAVY; color:#d7e4f2; padding:3px 10px; border-radius:12px; font-size:11px;}
.foot .dot {display:inline-block;width:7px;height:7px;border-radius:50%;background:#5ad18f;margin-right:6px;}
.foot .w {color:#8a4300;}
@media (max-width:1200px) {.kpis {grid-template-columns:repeat(2,1fr); height:auto;} .kpi {height:72px;} .st-key-filt {height:auto !important; min-height:var(--flt);}}
</style>
"""
for _k, _v in {"§INK2": INK2, "§INK": INK, "§NAVY": NAVY, "§BLUE": BLUE, "§ORANGE": ORANGE, "§TEAL": TEAL}.items():
    _BASE = _BASE.replace(_k, _v)
st.markdown(_BASE, unsafe_allow_html=True)


def logo(fn):
    """Logo dari assets/<fn>.(png|jpg|jpeg|webp) di sebelah file ini atau satu tingkat di atasnya; kosong bila tidak ada."""
    for d in (HERE / "assets", ROOT / "assets"):
        for ext in ("png", "jpg", "jpeg", "webp"):
            f = d / f"{fn}.{ext}"
            if f.exists():
                return f'<div class="lg"><img src="data:image/{ext};base64,{base64.b64encode(f.read_bytes()).decode()}"></div>'
    return ""


REF, UJI = (1981, 2014), (2015, 2025)
JEND = {"2026-2050": (2026, 2050), "2051-2075": (2051, 2075), "2076-2100": (2076, 2100)}
RENT = {"1981-2014": REF, "2015-2025": UJI, **JEND}          # urutan kolom tabel bulan kering
SKALA = {1: "cepat", 3: "musiman", 6: "menengah", 9: "agak panjang", 12: "panjang"}
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
# warna data = warna tema: CHIRPS navy, model teal, GCM oranye; status memakai merah/hijau/abu seperti halaman 1
COL = {"chirps": NAVY, "model": TEAL, "gcm": ORANGE, "ok": "#2e9e4f", "warn": ORANGE, "bad": "#d62728", "info": "#7f7f7f", "abu": BLUE_LINE}
DRY, WET = "#b01e1e", BLUE
# kering = oranye-merah, basah = biru, tengah hampir putih
SPI_SCALE = [[0, "#7F1D1D"], [0.15, ORANGE], [0.35, "#f6c48f"], [0.5, "#f4f4f4"], [0.65, BLUE_LINE], [0.85, BLUE], [1, NAVY]]
NORMAL_KERING = 15.87      # P(Z <= -1) x 100: porsi bulan kering bila iklim tidak berubah
GLOSS = {
    "SPI": "Standardized Precipitation Index: hujan terakumulasi k bulan dibanding normalnya. Negatif = lebih kering, positif = lebih basah.",
    "Bulan kering": "Bulan dengan SPI ≤ −1. Bila iklim tidak berubah, porsinya ±15,9%. pp = poin persen.",
    "KS D": "Jarak sebaran Kolmogorov–Smirnov antara hasil model dan CHIRPS pada uji 2015–2025. 0 = sebaran sama; makin kecil makin baik.",
}


def p(x, d=1, plus=False):
    """Format angka gaya Indonesia (koma desimal)."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    s = f"{x:+,.{d}f}" if plus else f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")


def esc(x):
    return html.escape(str(x), quote=True)


def tip(txt, key):
    return f'<span class="tp" title="{esc(GLOSS[key])}">{txt}</span>'


# ------------------------------------------------------------------ gaya khusus halaman ini (tema dasar ada di tema.py)
_CSS = """
<style>
/* Satu layar: tinggi area kartu = var(--M) dari tema.py. Baris 1 = 62% (--R1), baris 2 = sisanya (--R2). Semua selector dibatasi ke .stApp. */
.stApp {--M:max(380px, calc(100vh - var(--hdr) - var(--flt) - var(--kpi) - var(--ftr) - 5*var(--gap) - 8px));
  --R1:calc((var(--M) - var(--gap)) * .62); --R2:calc(var(--M) - var(--gap) - var(--R1)); --HD:30px; --IN:20px;}
.stApp .st-key-filt [data-testid="stColumn"]:nth-child(-n+4) {padding-top:0 !important;}
.stApp .st-key-filt [data-testid="stColumn"]:nth-child(n+5) {padding-top:16px !important;}
@media (min-width:1201px) {.stApp .kpis {grid-template-columns:repeat(4,1fr);}}
.stApp .kpi .v.dry {color:§DRY;} .stApp .kpi .v.wet {color:§BLUE;}
.stApp .chip.dry {background:#fde3e3; color:#b01e1e; margin:0 0 0 6px;} .stApp .chip.wet {background:#dbe8f5; color:§BLUE; margin:0 0 0 6px;}
/* kartu */
.stApp [class*="st-key-card_"], .stApp [class*="st-key-head_"] {flex:0 0 auto !important;}
.stApp [class*="st-key-card_"] > *, .stApp [class*="st-key-head_"] > * {flex-shrink:0 !important;}
.stApp [class*="st-key-card_"] {background:#fff; border:1px solid #dde4ec; border-radius:10px; box-shadow:0 1px 2px rgba(11,42,74,.06); overflow:hidden; gap:0 !important; padding:0 !important; box-sizing:border-box;}
.stApp .st-key-card_map, .stApp .st-key-card_prof, .stApp .st-key-card_kering {height:var(--R1);}
.stApp .st-key-card_kab, .stApp .st-key-card_val, .stApp .st-key-card_yakin {height:var(--R2);}
.stApp [class*="st-key-head_"] {height:var(--HD); padding:0 !important; overflow:hidden;}
.stApp [class*="st-key-head_"] [data-testid="stHorizontalBlock"] {align-items:center; padding-right:8px; flex-wrap:nowrap;}
.stApp [class*="st-key-head_"] [data-testid="stHorizontalBlock"] > div:last-child {display:flex; justify-content:flex-end;}
.stApp [class*="st-key-head_"] [data-testid="stHorizontalBlock"] > div:last-child > div {width:auto !important;}
.stApp [class*="st-key-head_"] .ct {padding-top:7px; height:var(--HD);}
.stApp .st-key-head_map [data-testid="stHorizontalBlock"] > div:last-child > div {width:100% !important;}
.stApp .st-key-head_map [data-testid="stColumn"] {min-width:0 !important;}
.stApp .st-key-head_map [data-testid="stSelectbox"] {margin:0 !important; padding:0 !important;}
.stApp .st-key-head_map [data-testid="stSelectbox"] [data-testid="stWidgetLabel"] {display:none !important;}
.stApp .st-key-head_map [data-baseweb="select"] {min-height:24px !important; height:24px !important;}
.stApp .st-key-head_map [data-baseweb="select"] > div {min-height:24px !important; height:24px !important; border-radius:6px !important;}
.stApp .st-key-head_map [data-baseweb="select"] > div > div {padding-top:0 !important; padding-bottom:0 !important; line-height:22px !important;}
.stApp .st-key-head_map [data-baseweb="select"] svg {width:14px !important; height:14px !important;}
.stApp .st-key-head_map [data-baseweb="select"] * {font-size:11px !important;}
/* kontrol segmen: navy, aktif biru (sama dengan halaman 1 dan 2) */
.stApp [class*="st-key-head_"] [data-testid="stButtonGroup"] button, .stApp [class*="st-key-head_"] [data-baseweb="button-group"] button {min-height:22px !important; height:24px !important; padding:0 8px !important; background:§NAVY !important; border:1px solid §NAVY !important;}
.stApp [class*="st-key-head_"] button p, .stApp [class*="st-key-head_"] button div, .stApp [class*="st-key-head_"] button span {color:#fff !important; -webkit-text-fill-color:#fff !important; font-size:11px !important;}
.stApp [class*="st-key-head_"] button[aria-checked="true"], .stApp [class*="st-key-head_"] button[aria-pressed="true"], .stApp [class*="st-key-head_"] button[data-testid="stBaseButton-segmented_controlActive"] {background:§BLUE !important; border-color:§BLUE !important;}
/* baris info satu baris; teks lengkap ada di tooltip */
.stApp [class*="st-key-card_"] .ins {height:var(--IN); line-height:var(--IN); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; padding:0 12px;}
/* ringkasan peta: kolom di samping peta */
.stApp .sumw {display:flex; flex-direction:column; justify-content:center; gap:8px; height:calc(var(--R1) - var(--HD) - 2px); padding:0 10px 0 0; box-sizing:border-box;}
.stApp .sumw .sum .l {font-size:10px;} .stApp .sumw .sum .v {font-size:12.5px;}
.stApp [data-testid="stPlotlyChart"] {padding:0 4px; box-sizing:border-box;}
/* tinggi grafik = tinggi kartu - kepala - baris info - border */
§CHARTS
/* tingkat keyakinan: tabel ringkas (aspek, status, angka) */
.stApp .kyw {height:calc(var(--R2) - var(--HD) - 2px); overflow-y:auto; padding:2px 10px 4px;}
.stApp table.kyt {width:100%; border-collapse:collapse; font-size:11.5px;}
.stApp table.kyt td {padding:5px 4px; border-bottom:1px solid #eef2f7; white-space:nowrap;}
.stApp table.kyt tr:last-child td {border-bottom:0;}
.stApp table.kyt td:first-child {font-weight:600; color:§INK;}
.stApp table.kyt td:last-child {text-align:right; color:§INK2; font-variant-numeric:tabular-nums;}
.stApp .kp {display:inline-block; font-size:10.5px; font-weight:700; padding:0 8px; border-radius:9px; line-height:17px;}
@media (max-width:1200px) {.stApp {--R1:400px; --R2:300px;}}
</style>
"""


def _tinggi(key, expr):
    """Paksa tinggi grafik Plotly ber-key `key` (pola sama dengan halaman 1)."""
    sel = ", ".join(f".stApp .st-key-{key}{x}" for x in ("", ' [data-testid="stPlotlyChart"]', " .js-plotly-plot", " .plot-container",
                                                          " .svg-container", " .main-svg"))
    return f".stApp .st-key-{key} {{flex:0 0 auto !important;}} {sel} {{height:{expr} !important;}}\n"


_CHARTS = (_tinggi("peta3", "calc(var(--R1) - var(--HD) - 2px)")
           + "".join(_tinggi(k, "calc(var(--R1) - var(--HD) - var(--IN) - 2px)") for k in ("c3_prof", "c3_kering"))
           + "".join(_tinggi(k, "calc(var(--R2) - var(--HD) - var(--IN) - 2px)") for k in ("c3_kab", "c3_val")))
for _k, _v in {"§INK2": INK2, "§INK": INK, "§NAVY": NAVY, "§BLUE": BLUE, "§DRY": DRY, "§CHARTS": _CHARTS}.items():
    _CSS = _CSS.replace(_k, _v)
st.markdown(_CSS, unsafe_allow_html=True)


# ------------------------------------------------------------------ data
def _csv(path, **kw):
    try:
        return pd.read_csv(path, **kw)
    except Exception:
        return None


@st.cache_data(show_spinner="Memuat data SPI Banten…")
def muat(folder):
    f = Path(folder)
    d = np.load(f / "data.npz", allow_pickle=False)
    D_ = {k: d[k] for k in d.files}
    S_ = json.loads((f / "summary.json").read_text(encoding="utf-8"))
    try:
        gj = json.loads((f / "batas.geojson").read_text(encoding="utf-8"))
    except Exception:
        gj = None
    return D_, S_, gj, _csv(f / "t12" / "perubahan_kekeringan.csv"), _csv(f / "t08" / "metrik_ensemble.csv", index_col=0)


if not (R / "data.npz").exists() or not (R / "summary.json").exists():
    st.error("Folder results/ belum lengkap (data.npz atau summary.json tidak ditemukan). Jalankan Tahap 14, lalu letakkan results/ "
             "di dalam data_dashboard/ (atau di sebelah app.py).")
    st.stop()

D, SUM, GJ, TAB_CHG, EV = muat(str(R))
OPSI = {m: s for m, s in (("Ensemble", "ensemble"), ("RF", "rf")) if f"pr_{s}" in D}      # model downscaling yang tersedia
if not OPSI:
    st.error("data.npz tidak memuat deret hasil downscaling (pr_ensemble atau pr_rf). Jalankan ulang Tahap 14.")
    st.stop()
KAB, LAT, LON, N = D["kabkota"].astype(str), D["lat"], D["lon"], len(D["lat"])
YR_C = 1981 + np.arange(D["pr_chirps"].shape[0]) // 12


def kat(v):
    """Bahasa awam untuk SPI rata-rata periode (dibaca relatif terhadap 1981-2014, yang nilainya sekitar 0)."""
    if not np.isfinite(v):
        return "tidak ada data"
    for batas, nama in ((-2, "kering ekstrem"), (-1.5, "sangat kering"), (-1, "kering"), (-0.5, "agak kering"), (-0.15, "sedikit lebih kering")):
        if v <= batas:
            return nama
    if v < 0.15:
        return "mendekati normal"
    return "sedikit lebih basah" if v < 0.5 else "agak basah" if v < 1 else "basah"


def tahunan(P, cells):
    return P[:, cells].astype("float64").mean(1).reshape(-1, 12).sum(1)


def tahunan_gcm(cells):
    return D["pr_gcm"][:, D["grid_gcm"][cells]].astype("float64").mean(1).reshape(-1, 12).sum(1)


@st.cache_data(show_spinner=False)
def kering_sel(seri, k):
    """% bulan kering (SPI <= -1) per sel untuk tiap rentang di RENT -> (N, 5); NaN bila rentang tidak tercakup penuh oleh deret."""
    X = D[f"spi{k}_{seri}"]
    yrs = YR_C if seri == "chirps" else 1981 + np.arange(D[f"pr_{seri}"].shape[0]) // 12
    out = np.full((X.shape[1], len(RENT)), np.nan)
    for j, (a, b) in enumerate(RENT.values()):
        m = (yrs >= a) & (yrs <= b)
        if m.any() and yrs[m].max() == b:
            x = X[m].astype("float32"); v = np.isfinite(x); n = v.sum(0)
            out[:, j] = np.where(n > 0, 100.0 * ((x <= -1.0) & v).sum(0) / np.maximum(n, 1), np.nan)
    return out


@st.cache_data(show_spinner=False)
def spi_rata(seri, k, a, b):
    """SPI rata-rata per sel pada tahun a..b -> (N,); NaN bila tidak ada data."""
    X = D[f"spi{k}_{seri}"]
    yrs = YR_C if seri == "chirps" else 1981 + np.arange(D[f"pr_{seri}"].shape[0]) // 12
    m = (yrs >= a) & (yrs <= b)
    if not m.any():
        return np.full(X.shape[1], np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)
        return np.nanmean(X[m].astype("float32"), axis=0)


def spi_tahunan(seri, yrs, cells, k):
    """SPI rata-rata wilayah per tahun. None bila deret tidak ada atau bukan grid 396 sel."""
    kunci = f"spi{k}_{seri}"
    if kunci not in D or D[kunci].shape[1] != N:
        return None
    x = pd.DataFrame(D[kunci][:, cells].astype("float32")).mean(axis=1)       # NaN awal (k-1 bulan) diabaikan
    return x.groupby(np.asarray(yrs)[: len(x)]).mean()


def garis_batas(gj):
    xs, ys = [], []
    if gj is None:
        return xs, ys

    def cincin(c):
        a = np.asarray(c, dtype=float)
        xs.extend(a[:, 0].tolist() + [None]); ys.extend(a[:, 1].tolist() + [None])

    def geom(g):
        if g["type"] == "Polygon":
            for c in g["coordinates"]: cincin(c)
        elif g["type"] == "MultiPolygon":
            for poly in g["coordinates"]:
                for c in poly: cincin(c)
        elif g["type"] == "GeometryCollection":
            for x in g["geometries"]: geom(x)

    if gj["type"] == "FeatureCollection":
        for f in gj["features"]: geom(f["geometry"])
    elif gj["type"] == "Feature":
        geom(gj["geometry"])
    else:
        geom(gj)
    return xs, ys


def kisi(z, cells=None):
    """Nilai per sel -> matriks (lat x lon) untuk heatmap; sel di luar `cells` jadi NaN."""
    la0, lo0 = LAT.min(), LON.min()
    i, j = np.rint((LAT - la0) / 0.05).astype(int), np.rint((LON - lo0) / 0.05).astype(int)
    Z = np.full((i.max() + 1, j.max() + 1), np.nan)
    ok = np.ones(N, bool) if cells is None else np.isin(np.arange(N), cells)
    Z[i[ok], j[ok]] = np.asarray(z)[ok]
    return Z, la0 + 0.05 * np.arange(Z.shape[0]), lo0 + 0.05 * np.arange(Z.shape[1]), (i, j)


# ------------------------------------------------------------------ state, pilihan filter, dan angka utama
SS = st.session_state
WILS = ["Seluruh Banten"] + sorted(set(KAB))
DEF = {"s3_model": list(OPSI)[0], "s3_k": 3 if 3 in SKALA else list(SKALA)[0], "s3_wil": "Seluruh Banten", "s3_win": "2076-2100"}
for _k, _v in DEF.items():
    SS.setdefault(_k, _v)
SS.setdefault("s3_mode", "Rata-rata")
SS.setdefault("s3_bl", 1)
if SS["s3_model"] not in OPSI:
    SS["s3_model"] = DEF["s3_model"]
if SS["s3_wil"] not in WILS:
    SS["s3_wil"] = "Seluruh Banten"


def reset_all():
    for k, v in DEF.items():
        SS[k] = v
    SS["s3_mode"], SS["s3_bl"] = "Rata-rata", 1
    for w, (a, _b) in JEND.items():
        SS[f"s3_th_{w}"] = a


MODEL, K, WIL, WIN = SS["s3_model"], SS["s3_k"], SS["s3_wil"], SS["s3_win"]
SER = OPSI[MODEL]                                                          # nama deret di data.npz: "ensemble" atau "rf"
YR_M = 1981 + np.arange(D[f"pr_{SER}"].shape[0]) // 12
SPI_VALID = bool(SUM.get("spi_valid_ensemble" if SER == "ensemble" else "spi_valid", False))
CELLS = np.arange(N) if WIL == "Seluruh Banten" else np.where(KAB == WIL)[0]
NAMA_WIL = "Banten" if WIL == "Seluruh Banten" else WIL
W = WIN.replace("-", "–")
A_W, B_W = JEND[WIN]
J_W = 2 + list(JEND).index(WIN)                                            # kolom periode terpilih di tabel bulan kering

yil = np.arange(1981, 2101)
a_c, a_m, a_g = tahunan(D["pr_chirps"], CELLS), tahunan(D[f"pr_{SER}"], CELLS), tahunan_gcm(CELLS)
ref_i, win_i = (yil >= REF[0]) & (yil <= REF[1]), (yil >= A_W) & (yil <= B_W)
d_m, d_g = 100 * (a_m[win_i].mean() / a_m[ref_i].mean() - 1), 100 * (a_g[win_i].mean() / a_g[ref_i].mean() - 1)
KM, KC = kering_sel(SER, K), kering_sel("chirps", K)
f0, f1 = float(np.nanmean(KM[CELLS, 0])), float(np.nanmean(KM[CELLS, J_W])); df_ = f1 - f0
S_CELL = spi_rata(SER, K, A_W, B_W)                                        # SPI rata-rata periode proyeksi per sel
s1 = float(np.nanmean(S_CELL[CELLS]))
teruskan = (abs(d_m) >= 0.8 * abs(d_g) and d_m * d_g > 0) if abs(d_g) >= 1 else None     # sinyal GCM sampai ke hasil downscaling

NAMA_EV = {"ensemble": "Ensemble rata-rata", "rf": "RF (penuh)"}[SER]
ks_m = ks_g = ks_1 = None
if EV is not None and {NAMA_EV, "R0 GCM mentah", "R1 klimatologi"} <= set(EV.index):
    ks_m, ks_g, ks_1 = (float(EV.loc[n, "KS_D"]) for n in (NAMA_EV, "R0 GCM mentah", "R1 klimatologi"))

kata = "lebih kering" if d_g < 0 else "lebih basah"
kalimat_m = "meneruskan sinyal itu" if teruskan else "memberi sinyal yang lebih kecil atau berbeda" if teruskan is False else "memberi perubahan kecil"
BANNER = (f"Intinya: SPI-{K} rata-rata {NAMA_WIL} pada {W} = {p(s1, 2, True)} ({kat(s1)} dibanding 1981–2014). Bulan kering (SPI ≤ −1) "
          f"{'naik' if df_ > 0 else 'turun'} dari {p(f0, 0)}% ke {p(f1, 0)}% ({p(df_, 0, True)} pp). GCM mentah memproyeksikan hujan {kata} "
          f"({p(d_g, 1, True)}%); {MODEL} {kalimat_m} ({p(d_m, 1, True)}%)."
          + ("" if SPI_VALID else " SPI belum lolos uji distribusi: baca sebagai indikasi."))

# ------------------------------------------------------------------ header
st.markdown(
    f'<div class="hdr">{logo("logo_bmkg")}{logo("logo_ipb")}<div class="ttl"><h1>Dashboard Proyeksi SPI Banten 2026–2100</h1>'
    f'<div class="sub">Downscaling statistik CMCC-ESM2 SSP370 → CHIRPS 0,05° · SPI-1 sampai SPI-12 · {int(SUM.get("n_sel", N))} sel</div></div>'
    '<div class="bx"><b>Gemala Aleida Fitri</b><br>Statistika dan Sains Data · IPB</div></div>', unsafe_allow_html=True)

# ------------------------------------------------------------------ filter (bar navy)
with st.container(key="filt"):
    f1_, f2_, f3_, f4_, f5_, f6_ = st.columns([1.3, 1.5, 1.9, 1.5, .6, .8])
    f1_.selectbox("Model", list(OPSI), key="s3_model")
    f2_.selectbox("Skala SPI", list(SKALA), key="s3_k", format_func=lambda k: f"SPI-{k} ({SKALA[k]})")
    f3_.selectbox("Wilayah", WILS, key="s3_wil",
                  format_func=lambda x: x if x == "Seluruh Banten" else f"{x} ({int((KAB == x).sum())} sel)")
    f4_.selectbox("Periode proyeksi", list(JEND), key="s3_win", format_func=lambda w: w.replace("-", "–"))
    f5_.button("Reset", on_click=reset_all, width="stretch")
    with f6_.popover("ⓘ Catatan", width="stretch"):
        st.markdown(
            f"**Ringkasan pilihan saat ini**\n\n{BANNER}\n\n"
            "**Catatan metode dan batasan**\n"
            "- **Metode.** Downscaling statistik tanpa perfect prognosis (GLM, RF, XGBoost, NN, dan ensemble rata-ratanya): "
            "CMCC-ESM2 SSP370 → CHIRPS 0,05°. Tidak ada pelatihan model saat dashboard berjalan.\n"
            "- **SPI.** Standardized Precipitation Index skala 1–12 bulan; acuan 1981–2014 (nilai rata-rata ≈ 0). "
            "Bulan kering = SPI ≤ −1; bila iklim tidak berubah porsinya ±15,9%.\n"
            "- **Kategori SPI bulanan.** ≤ −2 kering ekstrem · −2 s.d. −1,5 sangat kering · −1,5 s.d. −1 kering · −1 s.d. +1 normal · ≥ +1 basah.\n"
            "- **Peta.** Rata-rata periode bernilai kecil sehingga skala warna menyesuaikan; mode Satu bulan memakai skala tetap ±2,5 "
            "dan hanya contoh iklim (urutan bulan mengikuti GCM, bukan ramalan bulan tertentu).\n"
            "- **Validasi.** Uji 2015–2025: model harus berada di kiri garis klimatologi (putus-putus) agar dianggap berguna. KS D = beda sebaran; "
            "galat kuantil dalam mm/bulan.\n"
            "- **Cakupan.** Satu GCM, satu skenario, satu anggota: tanpa rentang ketidakpastian. * = kurang dari 10 sel.\n"
            "- **pp** = poin persen. Sumber: CHIRPS, CMCC-ESM2 SSP370, GADM.")

# ------------------------------------------------------------------ helper tampilan
CFG = dict(displaylogo=False, displayModeBar=False)
PLOT = dict(width="stretch", config=CFG, theme=None)


def style_fig(fig, legend=True, top=None):
    """Tinggi grafik mengikuti CSS kartu (tata letak satu layar)."""
    fig.update_layout(
        height=None, autosize=True, margin=dict(l=8, r=8, t=top if top is not None else (26 if legend else 6), b=6),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", separators=",.", font=dict(family=FONT, size=11, color=INK2),
        hoverlabel=dict(bgcolor="white", font=dict(family=FONT, size=11, color=INK)), showlegend=legend,
        legend=dict(orientation="h", y=1.12, x=0, bgcolor="rgba(0,0,0,0)", font=dict(size=11)))
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=GRID, automargin=True, tickfont=dict(color=INK2, size=11))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor="rgba(0,0,0,0)", automargin=True, tickfont=dict(color=INK2, size=11))
    return fig


def ct(title, sub=""):
    s = f" <span>{esc(sub)}</span>" if sub else ""
    return f'<div class="ct" title="{esc(title + (" · " + sub if sub else ""))}">{title}{s}</div>'


def ins(txt, title=None):
    plain = esc(re.sub(r"<[^>]+>", "", title or txt))
    st.markdown(f'<div class="ins" title="{plain}">{txt}</div>', unsafe_allow_html=True)


MSG = 'style="padding:14px 12px"'


def galat(nama, e):
    st.markdown(f'<div class="note" {MSG}>Panel {esc(nama)} gagal dimuat: {esc(e)}</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------ KPI
def kpi(cls, label, v_html, sub, v_cls=""):
    return (f'<div class="kpi {cls}"><div class="l">{label}</div><div class="v {v_cls}">{v_html}</div>'
            f'<div class="s" title="{esc(re.sub("<[^>]+>", "", sub))}">{sub}</div></div>')


def chip_spi(v):
    return f'<span class="chip {"dry" if v < 0 else "wet"}">{"Kering" if v < 0 else "Basah"}</span>'


v_cls1 = "dry" if s1 <= -0.15 else "wet" if s1 >= 0.15 else ""
k4 = (kpi("", tip("Kecocokan sebaran", "KS D") + " · uji 2015–2025", f'{p(ks_m, 2)} <small>KS D</small>',
          f"GCM mentah {p(ks_g, 2)} · klimatologi {p(ks_1, 2)} · 0 = sama")
      if ks_m is not None else kpi("", "Kecocokan sebaran", "–", "tabel validasi belum diekspor"))
st.markdown(
    '<div class="kpis">'
    + kpi("key", f"{tip(f'SPI-{K}', 'SPI')} rata-rata · {W}", f'{p(s1, 2, True)}{chip_spi(s1)}',
          f"{kat(s1)} · acuan 1981–2014 = 0 · {MODEL}", v_cls1)
    + kpi("key hot", f"{tip('Bulan kering', 'Bulan kering')} (SPI-{K} ≤ −1)", f'{p(f1, 0)}<small>%</small>',
          f"dari {p(f0, 0)}% pada 1981–2014 ({p(df_, 0, True)} pp) · normal {p(NORMAL_KERING, 1)}%")
    + kpi("", f"Perubahan hujan · {W}", f'{p(d_m, 1, True)}<small>%</small>',
          f"{MODEL} · GCM mentah {p(d_g, 1, True)}% · CHIRPS {p(a_c.mean(), 0)} mm/th")
    + k4 + "</div>", unsafe_allow_html=True)

# ------------------------------------------------------------------ tata letak satu layar: 2 baris x 3 kartu
# Baris 1: peta SPI | SPI dari waktu ke waktu | frekuensi bulan kering.  Baris 2: per kab/kota | validasi model | tingkat keyakinan.
WC = [1.5, 1.25, .95]

# ======================= BARIS 1 =======================
c1, c2, c3 = st.columns(WC, gap="small")

with c1.container(key="card_map"):
    mode = SS.get("s3_mode") or "Rata-rata"
    with st.container(key="head_map"):
        if mode == "Satu bulan":
            h1, h2, h3, h4 = st.columns([1.2, 1.3, .8, .8], vertical_alignment="center")
        else:
            h1, h2 = st.columns([1.3, 1.3], vertical_alignment="center")
        h1.markdown(ct(f"Peta SPI-{K}", f"0,05° · {W}" if mode == "Rata-rata" else "contoh iklim"), unsafe_allow_html=True)
        h2.segmented_control("Mode peta", ["Rata-rata", "Satu bulan"], key="s3_mode", label_visibility="collapsed")
        if mode == "Satu bulan":
            th = h3.selectbox("Tahun", list(range(A_W, B_W + 1)), key=f"s3_th_{WIN}", label_visibility="collapsed")
            bl = h4.selectbox("Bulan", list(range(1, 13)), format_func=lambda m: BULAN[m - 1], key="s3_bl", label_visibility="collapsed")
    try:
        mp, sp = st.columns([3.4, 1], gap="small")                                                 # peta | ringkasan di samping
        bar_tick = {}
        if mode == "Satu bulan":
            z = D[f"spi{K}_{SER}"][(th - 1981) * 12 + (bl - 1)].astype("float32")
            zmin, zmax = -2.5, 2.5                                                                 # skala tetap: kategori SPI terbaca langsung
            bar_tick = dict(tickvals=[-2, -1, 0, 1, 2], ticktext=["−2", "−1", "0", "1", "2"])
        else:
            z = S_CELL
            m_ = max(0.3, float(np.ceil(np.nanmax(np.abs(z[CELLS])) * 10) / 10))                    # skala menyesuaikan: rata-rata periode bernilai kecil
            zmin, zmax = -m_, m_
        Z, la, lo, (ii, jj) = kisi(z, CELLS)
        T = np.full(Z.shape, "", dtype=object); T[ii, jj] = KAB
        bx, by = garis_batas(GJ)
        fig = go.Figure()
        if WIL != "Seluruh Banten":
            Zb, _, _, _ = kisi(np.ones(N))
            fig.add_trace(go.Heatmap(x=lo, y=la, z=Zb, colorscale=[[0, "#e3e7eb"], [1, "#e3e7eb"]], showscale=False, hoverinfo="skip"))
        fig.add_trace(go.Heatmap(x=lo, y=la, z=Z, text=T, colorscale=SPI_SCALE, zmin=zmin, zmax=zmax, xgap=1, ygap=1,
                                 hovertemplate="%{text}<br>SPI %{z:+.2f}<extra></extra>",
                                 colorbar=dict(title=dict(text="SPI", side="top", font=dict(size=10, color=INK2)), thickness=10, len=0.8, x=1.0, y=0.5, yanchor="middle",
                                               tickfont=dict(size=10, color=INK2), **bar_tick)))
        fig.add_trace(go.Scatter(x=bx, y=by, mode="lines", line=dict(color="#555", width=1), hoverinfo="skip", showlegend=False))
        style_fig(fig, legend=False)
        fig.update_layout(margin=dict(l=0, r=0, t=8, b=8), hovermode="closest", dragmode=False, uirevision=f"{WIL}|{K}")
        fig.update_xaxes(visible=False, constrain="domain")
        fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1, constrain="domain")
        with mp:
            st.plotly_chart(fig, key="peta3", width="stretch", theme=None,
                            config=dict(displaylogo=False, displayModeBar=False, scrollZoom=False, doubleClick=False))
        zc = np.asarray(z, float)[CELLS]
        okc = np.isfinite(zc)
        if okc.any():
            lo_i, hi_i = int(np.nanargmin(zc)), int(np.nanargmax(zc))
            sm = [("Rerata wilayah", p(float(np.nanmean(zc)), 2, True), kat(float(np.nanmean(zc))) if mode == "Rata-rata" else f"{BULAN[bl - 1]} {th}"),
                  ("Sel terkering", p(float(zc[lo_i]), 2, True), KAB[CELLS][lo_i]),
                  ("Sel terbasah", p(float(zc[hi_i]), 2, True), KAB[CELLS][hi_i]),
                  ("Wilayah", esc(NAMA_WIL), f"{len(CELLS)} sel")]
        else:
            sm = [("Wilayah", esc(NAMA_WIL), f"{len(CELLS)} sel")] * 4
        with sp:
            st.markdown('<div class="sumw">' + "".join(
                f'<div class="sum"><div class="l">{l}</div><div class="v" title="{esc(re.sub("<[^>]+>", "", v))} · {esc(t)}">{v}</div><div class="s">{esc(t)}</div></div>'
                for l, v, t in sm) + "</div>", unsafe_allow_html=True)
    except Exception as e:
        galat("peta", e)

with c2.container(key="card_prof"):
    with st.container(key="head_prof"):
        st.markdown(ct("SPI dari waktu ke waktu", f"SPI-{K} · rata-rata {NAMA_WIL}" + ("" if SPI_VALID else " · indikasi")), unsafe_allow_html=True)
    ins(f'SPI-{K} {W}: <b>{p(s1, 2, True)}</b> ({kat(s1)}) · bulan kering {p(f0, 0)}% → <b>{p(f1, 0)}%</b> ({p(df_, 0, True)} pp)', title=BANNER)
    try:
        s_m = spi_tahunan(SER, YR_M, CELLS, K)
        if s_m is None or s_m.dropna().empty:
            raise ValueError(f"deret spi{K} tidak ditemukan di data.npz")
        garis = {"CHIRPS": (spi_tahunan("chirps", YR_C, CELLS, K), COL["chirps"]), f"{MODEL} (5 th)": (s_m, COL["model"]),
                 "GCM mentah": (spi_tahunan("gcm", 1981 + np.arange(D[f"spi{K}_gcm"].shape[0]) // 12, CELLS, K) if f"spi{K}_gcm" in D else None, COL["gcm"])}
        fig = go.Figure()
        fig.add_vrect(x0=2025.5, x1=2100.5, fillcolor=TEAL, opacity=0.07, line_width=0)           # periode proyeksi
        fig.add_hline(y=-1, line_dash="dash", line_color=DRY, line_width=1)                       # ambang bulan kering
        fig.add_hline(y=0, line_color=ZERO, line_width=1)
        fig.add_trace(go.Bar(x=s_m.index, y=s_m.values, name="Tahunan", showlegend=False,
                             marker_color=["rgba(232,113,10,.55)" if v < 0 else "rgba(31,111,181,.55)" for v in s_m.values],
                             hovertemplate="%{x}: %{y:+.2f}<extra>SPI tahunan</extra>"))
        for nm, (s, c) in garis.items():
            if s is None or s.dropna().empty:
                continue
            sm_ = s.rolling(5, center=True, min_periods=3).mean()
            fig.add_trace(go.Scatter(x=sm_.index, y=sm_.values, mode="lines", name=nm, line=dict(color=c, width=2.2),
                                     hovertemplate="%{x}: %{y:+.2f}<extra>" + nm + "</extra>"))
        fig.add_annotation(x=1981, y=-1, text="ambang bulan kering −1", showarrow=False, xanchor="left", yanchor="top", font=dict(size=10, color=DRY))
        fig.add_annotation(x=2027, xref="x", y=1.0, yref="paper", text="proyeksi →", showarrow=False, xanchor="left", yanchor="top", yshift=-2, font=dict(size=10, color=TEAL))
        lo_, hi_ = float(s_m.min()), float(s_m.max())
        style_fig(fig)
        fig.update_layout(bargap=0.15, hovermode="x unified", margin=dict(t=32),
                          legend=dict(y=1.0, yanchor="bottom", font=dict(size=10.5), tracegroupgap=0))
        fig.update_yaxes(title=dict(text="SPI", font=dict(size=10, color=INK2)), range=[min(-1.3, lo_ - 0.1), max(0.8, hi_ + 0.1)])
        fig.update_xaxes(range=[1980, 2101])
        st.plotly_chart(fig, key="c3_prof", **PLOT)
    except Exception as e:
        galat("SPI", e)

with c3.container(key="card_kering"):
    with st.container(key="head_kering"):
        st.markdown(ct("Seberapa sering bulan kering", f"SPI-{K} ≤ −1 · {NAMA_WIL}"), unsafe_allow_html=True)
    ins(f'Normal <b>{p(NORMAL_KERING, 1)}%</b> · {W}: <b>{p(f1, 0)}%</b> · acuan 1981–2014: {p(f0, 0)}%')
    try:
        lab = [w.replace("-", "–") for w in RENT]
        mv = [float(np.nanmean(KM[CELLS, j])) for j in range(len(RENT))]
        cv = [float(np.nanmean(KC[CELLS, j])) if np.isfinite(KC[CELLS, j]).any() else None for j in range(len(RENT))]
        gv = [None] * len(RENT)
        if WIL == "Seluruh Banten" and TAB_CHG is not None:
            try:
                t = TAB_CHG[(TAB_CHG["deret"] == "GCM mentah") & (TAB_CHG["skala"] == K)].set_index("jendela")
                if len(t):
                    gv[0] = float(t["kering_ref_%"].iloc[0])
                    for i, w in enumerate(RENT):
                        if w in t.index:
                            gv[i] = float(t.loc[w, "kering_jendela_%"])
            except Exception:
                gv = [None] * len(RENT)
        fig = go.Figure()
        fig.add_hrect(y0=0, y1=NORMAL_KERING, fillcolor=ZERO, opacity=0.08, line_width=0)           # zona "normal"
        fig.add_hline(y=NORMAL_KERING, line_dash="dash", line_color=ZERO, line_width=1)
        fig.add_trace(go.Bar(x=lab, y=mv, name=MODEL, marker_color=COL["model"], text=[f"{v:.0f}%" for v in mv], textposition="outside",
                             cliponaxis=False, textfont=dict(size=10.5, color=INK)))
        if any(v is not None for v in gv):
            fig.add_trace(go.Bar(x=lab, y=gv, name="GCM mentah", marker_color=COL["gcm"], text=[f"{v:.0f}%" if v is not None else "" for v in gv],
                                 textposition="outside", cliponaxis=False, textfont=dict(size=10.5, color=INK)))
        fig.add_trace(go.Scatter(x=lab, y=cv, mode="markers", name="CHIRPS", connectgaps=False,
                                 marker=dict(symbol="diamond", size=10, color=COL["chirps"], line=dict(color="white", width=1.5))))
        style_fig(fig)
        fig.update_layout(barmode="group", bargap=0.22, hovermode="x unified")
        fig.update_yaxes(range=[0, max([v for v in mv + gv if v is not None] + [NORMAL_KERING]) * 1.35], title=dict(text="% bulan", font=dict(size=10, color=INK2)))
        st.plotly_chart(fig, key="c3_kering", **PLOT)
    except Exception as e:
        galat("kekeringan", e)

# ======================= BARIS 2 =======================
c4, c5, c6 = st.columns(WC, gap="small")

with c4.container(key="card_kab"):
    with st.container(key="head_kab"):
        st.markdown(ct("SPI per kab/kota", f"SPI-{K} · {W}"), unsafe_allow_html=True)
    try:
        t = (pd.DataFrame({"kab": KAB, "s": S_CELL, "d": KM[:, J_W] - KM[:, 0]}).groupby("kab")
             .agg(s=("s", "mean"), d=("d", "mean"), n=("s", "size")).sort_values("s"))
        ins(f'Terkering <b>{esc(t.index[0])}</b> ({p(t["s"].iloc[0], 2, True)}) · terbasah <b>{esc(t.index[-1])}</b> ({p(t["s"].iloc[-1], 2, True)})')
        lemah, pil = (t["n"] < 10).to_numpy(), (t.index == WIL)
        mm = max(0.6, float(t["s"].abs().max()))                                                    # warna batang memakai skala yang sama dengan peta
        warna = [COL["info"] if l else sample_colorscale(SPI_SCALE, [float(np.clip(0.5 + v / (2 * mm), 0, 1))])[0] for l, v in zip(lemah, t["s"])]
        fig = go.Figure(go.Bar(
            x=t["s"], y=[f"{k}{'*' if l else ''}" for k, l in zip(t.index, lemah)], orientation="h",
            marker=dict(color=warna, line=dict(color=[INK if s else "rgba(16,36,59,.25)" for s in pil], width=[2 if s else 0.8 for s in pil])),
            text=[p(v, 2, True) for v in t["s"]], textposition="outside", cliponaxis=False, textfont=dict(size=10.5, color=INK),
            customdata=t["d"], hovertemplate="%{y}: SPI %{x:+.2f}<br>bulan kering %{customdata:+.1f} pp<extra></extra>"))
        fig.add_vline(x=0, line_color=ZERO, line_width=1)
        lim = max(0.3, float(t["s"].abs().max()))
        style_fig(fig, legend=False)
        fig.update_layout(bargap=0.25, hovermode="closest", margin=dict(l=8, r=36, t=4, b=4))
        fig.update_xaxes(range=[-lim * 1.5, lim * 1.5], title=dict(text="SPI rata-rata (0 = acuan 1981–2014)", font=dict(size=10, color=INK2)))
        fig.update_yaxes(tickfont=dict(size=10.5, color=INK))
        st.plotly_chart(fig, key="c3_kab", **PLOT)
    except Exception as e:
        galat("kab/kota", e)

with c5.container(key="card_val"):
    with st.container(key="head_val"):
        st.markdown(ct("Validasi model", "uji 2015–2025"), unsafe_allow_html=True)
    try:
        if EV is None:
            raise ValueError("results/t08/metrik_ensemble.csv belum diekspor")
        ins(f'Model ({MODEL}) harus di kiri garis <b>klimatologi</b> (putus-putus) · ★ = model terpilih')
        urut = [("R0 GCM mentah", "GCM mentah", COL["gcm"]), ("R1 klimatologi", "Klimatologi", COL["chirps"]), ("GLM (penuh)", "GLM", COL["abu"]),
                ("NN (penuh)", "NN", COL["abu"]), ("RF (penuh)", "RF", COL["abu"]), ("XGB (penuh)", "XGB", COL["abu"]),
                ("Ensemble rata-rata", "Ensemble", COL["abu"])]
        urut = [(k, n + (" ★" if k == NAMA_EV else ""), COL["model"] if k == NAMA_EV else c) for k, n, c in urut if k in EV.index]
        nama = [u[1] for u in urut]; warna = [u[2] for u in urut]
        fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.06, subplot_titles=("Beda sebaran (KS D)", "Galat kuantil (mm/bln)"))
        for c, (kol, d) in enumerate([("KS_D", 2), ("RMSE_kuantil", 0)], start=1):
            v = [float(EV.loc[u[0], kol]) for u in urut]
            fig.add_trace(go.Bar(y=nama, x=v, orientation="h", marker_color=warna, text=[p(x, d) for x in v], textposition="outside",
                                 textfont=dict(size=10, color=INK), cliponaxis=False, showlegend=False, hovertemplate="%{y}: %{x:.3f}<extra></extra>"), row=1, col=c)
            if "R1 klimatologi" in EV.index:                                                        # garis acuan: model harus berada di kirinya
                fig.add_vline(x=float(EV.loc["R1 klimatologi", kol]), line_dash="dot", line_color=NAVY, line_width=1.5, row=1, col=c)
            fig.update_xaxes(range=[0, max(v) * 1.35], row=1, col=c)
        style_fig(fig, legend=False, top=22)
        fig.update_layout(bargap=0.25, hovermode="closest")
        fig.update_yaxes(autorange="reversed", automargin=True, tickfont=dict(size=10.5, color=INK))
        fig.update_annotations(font=dict(size=10, color=INK2))
        st.plotly_chart(fig, key="c3_val", **PLOT)
    except Exception as e:
        galat("validasi", e)

with c6.container(key="card_yakin"):
    with st.container(key="head_yakin"):
        st.markdown(ct("Tingkat keyakinan", "baca hasil dengan hati-hati"), unsafe_allow_html=True)
    if ks_m is None:
        sebaran = (COL["info"], "Belum ada", "uji belum diekspor", "Hasil uji belum diekspor")
    elif ks_m < ks_1:
        sebaran = (COL["ok"], "Lolos", f"KS D {p(ks_m, 2)} < {p(ks_1, 2)}", "Lebih baik dari klimatologi")
    elif ks_m < ks_g:
        sebaran = (COL["warn"], "Sebagian", f"KS D {p(ks_m, 2)} vs {p(ks_1, 2)}", "Lebih baik dari GCM mentah, belum melampaui klimatologi")
    else:
        sebaran = (COL["bad"], "Belum lolos", f"KS D {p(ks_m, 2)} vs {p(ks_g, 2)}", "Tidak lebih baik dari GCM mentah")
    ITEM = {
        "Sinyal": (COL["ok"] if teruskan else COL["warn"], "Searah" if teruskan else "Berbeda" if teruskan is False else "Kecil",
                   f"{p(d_m, 1, True)}% vs GCM {p(d_g, 1, True)}%", f"Perubahan hujan {MODEL} dibanding GCM mentah"),
        "Sebaran": sebaran,
        "SPI": (COL["ok"] if SPI_VALID else COL["bad"], "Lolos" if SPI_VALID else "Belum lolos", "uji distribusi",
                "Distribusi SPI cocok" if SPI_VALID else "SPI belum lolos uji distribusi: baca sebagai indikasi"),
        "Waktu": (COL["warn"], "Terbatas", "ikut GCM", "Urutan bulan ikut GCM: baca frekuensi, bukan bulan tertentu"),
        "Cakupan": (COL["info"], "Terbatas", "1 GCM · SSP370", "1 GCM, 1 skenario, 1 anggota, tanpa rentang ketidakpastian"),
    }

    def _tint(h, a=0.14):
        return "rgba(%d,%d,%d,%s)" % (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), a)

    st.markdown('<div class="kyw"><table class="kyt">' + "".join(
        f'<tr title="{esc(n + ": " + d)}"><td>{esc(n)}</td><td><span class="kp" style="color:{w};background:{_tint(w)}">{esc(h)}</span></td><td>{esc(a)}</td></tr>'
        for n, (w, h, a, d) in ITEM.items()) + "</table></div>", unsafe_allow_html=True)

# ------------------------------------------------------------------ footer
_full = esc("Downscaling statistik CMCC-ESM2 SSP370 → CHIRPS 0,05° (satu GCM, satu skenario, satu anggota). SPI bulanan: ≤ −2 kering ekstrem · −2 s.d. −1,5 sangat kering · "
            "−1,5 s.d. −1 kering · −1 s.d. +1 normal · ≥ +1 basah. Bulan kering = SPI ≤ −1; rata-rata periode dibaca relatif terhadap 1981–2014 (≈ 0). "
            "pp = poin persen; * = kurang dari 10 sel. Detail metode ada di tombol Catatan.")
_warn = "Hasil indikatif: 1 GCM, 1 skenario" + ("" if SPI_VALID else ", SPI belum lolos uji")
_upd = str(SUM.get("dibuat_utc", ""))[:10]
st.markdown(
    f'<div class="foot"><div>Info data <span class="pill"><span class="dot"></span>SPI 1981–2100 · acuan 1981–2014'
    f'{" · diperbarui " + _upd if _upd else ""}</span></div>'
    f'<div><b>CHIRPS</b> · CMCC-ESM2 SSP370 · GADM · <span class="w">{esc(_warn)}</span>'
    f' · <span class="tp" title="{_full}">Selengkapnya ⓘ</span></div></div>', unsafe_allow_html=True)
