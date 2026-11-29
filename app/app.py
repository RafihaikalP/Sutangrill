"""
app.py - Dasbor Analitik SutanGrill (Streamlit + Plotly).
Jalankan dari folder proyek:  streamlit run app/app.py
"""
import base64
import sys
from pathlib import Path
from urllib.parse import quote

import streamlit as st
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402
import ui  # noqa: E402
from core import BRAND  # noqa: E402

ASSETS = C.ROOT / "assets"
st.set_page_config(page_title="SutanGrill | Dasbor Analitik", page_icon=Image.open(ASSETS / "favicon_64.png"),
                   layout="wide", initial_sidebar_state="expanded")

MODULES = [("Overview", "overview"), ("Orders", "orders"), ("Kitchen", "kitchen"),
           ("Inventory", "inventory"), ("Food Cost & Profit", "profit"), ("Tables", "tables")]


def nav_icon_css():
    """Ikon di depan tiap menu sidebar (mask SVG, warna mengikuti teks)."""
    out = []
    for i, (_, ic) in enumerate(MODULES, 1):
        svg = ui.icon(ic, 20, "black").replace("<svg ", "<svg xmlns='http://www.w3.org/2000/svg' ")
        url = "data:image/svg+xml," + quote(svg)
        out.append(f"section[data-testid='stSidebar'] div[role='radiogroup'] > div:nth-child({i}) p::before "
                   f"{{content:''; display:inline-block; width:20px; height:20px; margin-right:.7rem; vertical-align:-4px; "
                   f"background:currentColor; -webkit-mask:url(\"{url}\") center/contain no-repeat; mask:url(\"{url}\") center/contain no-repeat;}}")
    return "<style>" + "\n".join(out) + "</style>"


st.markdown(ui.CSS + nav_icon_css(), unsafe_allow_html=True)


@st.cache_resource(show_spinner="Memuat data...")
def get_data():
    return C.load_data()


@st.cache_resource
def logo_b64():
    return base64.b64encode((ASSETS / "logo_symbol_transparent.png").read_bytes()).decode()


D = get_data()

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown(ui.sidebar_brand(logo_b64()), unsafe_allow_html=True)
    page = st.radio("Modul dasbor", [m for m, _ in MODULES], key="nav", label_visibility="collapsed")
    st.markdown("<div class='sg-side-foot'><b>Data sintetis</b><br>1-31 Oktober 2026, tiga cabang di Padang. "
                "Dibuat untuk tugas Visualisasi Data (DIF61143).</div>", unsafe_allow_html=True)

# ------------------------------------------------------------ filter bar
dmin, dmax = D.orders.date.min().date(), D.orders.date.max().date()
names = list(C.SHORT.values())
cats_all = sorted(D.menu.category.unique())
fc = st.columns([1.3, 1.5, 1.7, 0.75], vertical_alignment="bottom")
with fc[0]:
    st.markdown("<span class='sg-filter-mark'></span>", unsafe_allow_html=True)
    rng = st.date_input("Rentang tanggal", value=(dmin, dmax), min_value=dmin, max_value=dmax)
with fc[1]:
    sel_names = st.multiselect("Cabang", names, default=names)
with fc[2]:
    sel_cats = st.multiselect("Kategori menu", cats_all, default=cats_all,
                              help="Kategori memengaruhi pendapatan, food cost, margin, waktu persiapan, dan keterlambatan. "
                                   "Okupansi dan pemborosan hanya mengikuti tanggal dan cabang.")
d0, d1 = (rng[0], rng[-1]) if isinstance(rng, (tuple, list)) and len(rng) else (rng, rng)
inv_short = {v: k for k, v in C.SHORT.items()}
branch_ids = [inv_short[n] for n in sel_names]

if not branch_ids or not sel_cats:
    st.warning("Pilih minimal satu cabang dan satu kategori menu.")
    st.stop()
F = C.apply_filters(D, d0, d1, branch_ids, sel_cats)
if F.empty:
    st.warning("Tidak ada pesanan pada kombinasi filter ini. Ubah rentang tanggal, cabang, atau kategori.")
    st.stop()
K = C.compute_kpis(F)
with fc[3]:
    st.download_button("Unduh CSV", F.oc.to_csv(index=False).encode("utf-8"), "pesanan_terfilter_sutangrill.csv", "text/csv",
                       help="Unduh data pesanan sesuai filter aktif")

# ------------------------------------------------------------------ hero
INTRO = {
    "Overview": ("Ringkasan Kinerja Restoran", "Pantau pendapatan, kecepatan dapur, dan stok dalam satu layar, lengkap dengan saran tindakan."),
    "Orders": ("Pola Pesanan dan Pelanggan", "Kapan pelanggan datang, apa yang mereka pesan, dan dari mana mereka berasal."),
    "Kitchen": ("Kinerja Dapur", "Waktu persiapan per stasiun dan jam-jam ketika pesanan terlambat."),
    "Inventory": ("Stok dan Pemborosan Bahan", "Bahan yang sering terbuang atau hampir habis sebelum jam sibuk."),
    "Food Cost & Profit": ("Food Cost dan Profitabilitas", "Menu mana yang menyumbang laba dan mana yang menggerus margin."),
    "Tables": ("Okupansi dan Pemakaian Meja", "Berapa lama tamu duduk dan area mana yang paling sering terisi."),
}
ttl, sub = INTRO[page]
st.markdown(ui.hero(ttl, sub, [("cal", f"{F.d0:%d %b %Y} - {F.d1:%d %b %Y} ({F.n_days} hari)"),
                               ("pin", ", ".join(sel_names) if len(sel_names) < 3 else "Semua cabang")]),
            unsafe_allow_html=True)


# -------------------------------------------------------------------- KPI
def kcard(label, value, ico, key=None, raw=None, note="", bar=None, unit=""):
    v = f"{value}<small> {unit}</small>" if unit else value
    st_ = C.kpi_status(key, raw) if key else None
    if st_ is None:
        return ui.kpi_card(label, v, ico, "n", "Pantau", "info", note)
    ok, tgt = st_
    return ui.kpi_card(label, v, ico, "s" if ok else "", "&#10004; Tercapai" if ok else "&#9650; Perhatian",
                       "ok" if ok else "bad", f"Target {tgt}", bar)


def kpi_row():
    alerts = sum(1 for i in C.build_insights(F) if i["level"] != "ok")
    r1 = st.columns(4)
    r1[0].markdown(kcard("Total Revenue", C.idr(K["revenue"]), "revenue", note="bersih setelah diskon"), unsafe_allow_html=True)
    r1[1].markdown(kcard("Total Orders", C.thousands(K["orders"]), "orders", note="pesanan unik"), unsafe_allow_html=True)
    r1[2].markdown(kcard("Avg. Preparation Time", C.num(K["prep"]), "clock", "prep", K["prep"], unit="mnt"), unsafe_allow_html=True)
    r1[3].markdown(kcard("Delayed Orders", C.pct(K["delayed"]), "alert", "delayed", K["delayed"], bar=K["delayed"] * 4), unsafe_allow_html=True)
    r2 = st.columns(4)
    r2[0].markdown(kcard("Occupancy Rate", C.pct(K["occupancy"]), "seat", "occupancy", K["occupancy"], bar=K["occupancy"] * 2), unsafe_allow_html=True)
    r2[1].markdown(kcard("Profit Margin", C.pct(K["margin"]), "percent", "margin", K["margin"], bar=K["margin"]), unsafe_allow_html=True)
    r2[2].markdown(kcard("Food Waste", C.pct(K["waste"]), "leaf", "waste", K["waste"], bar=K["waste"] * 10), unsafe_allow_html=True)
    r2[3].markdown(ui.kpi_card("Peringatan Aktif", str(alerts), "bell", "g" if alerts else "s",
                               "Lihat panel insight" if alerts else "Semua aman", "bad" if alerts else "ok", "dari 4 aturan"),
                   unsafe_allow_html=True)


def card(key, fig, ckey, title, sub=""):
    with st.container(key=f"card_{key}"):
        st.markdown(f"<div class='sg-card-title'>{title}</div>" + (f"<div class='sg-card-sub'>{sub}</div>" if sub else ""), unsafe_allow_html=True)
        fig.update_layout(title=None, margin=dict(t=20))
        st.plotly_chart(fig, width="stretch", key=ckey, config={"displaylogo": False})


def branch_summary():
    g = F.oc.groupby("cabang").agg(rev=("net_sales", "sum"), gp=("gross_profit", "sum"), n=("order_id", "count"), late=("is_delayed", "mean"))
    tot = g.rev.sum()
    rows = ""
    for name, r in g.sort_values("rev", ascending=False).iterrows():
        late = r.late * 100
        bad = late >= 10
        rows += (f"<div style='display:grid;grid-template-columns:1.2fr 1fr 1fr auto;gap:.6rem;align-items:center;padding:.55rem 0;border-top:1px solid {BRAND['grid']}'>"
                 f"<div><b>{name}</b><div class='bar' style='margin:.3rem 0 0'><i style='width:{r.rev / tot * 100:.0f}%;background:{BRAND['neutral']}'></i></div></div>"
                 f"<div style='font-size:.85rem'>{C.idr(r.rev)}<div class='kpi-sub'>{r.rev / tot * 100:.0f}% dari total</div></div>"
                 f"<div style='font-size:.85rem'>{C.pct(r.gp / r.rev * 100)}<div class='kpi-sub'>margin</div></div>"
                 f"<span class='kpi-tag {'bad' if bad else 'ok'}'>{'&#9650;' if bad else '&#10004;'} {C.pct(late)} terlambat</span></div>")
    st.markdown(f"<div class='ins-wrap' style='padding-bottom:.6rem'><div class='sg-card-title'>Ringkasan Cabang</div>"
                f"<div class='sg-card-sub'>Pendapatan, margin, dan ketepatan waktu per cabang</div>{rows}</div>", unsafe_allow_html=True)


kpi_row()

# -------------------------------------------------------------- halaman
if page == "Overview":
    c1, c2 = st.columns([1.55, 1])
    with c1:
        card("trend", C.fig_rev_trend(F), "ov_trend", "Tren Pendapatan Harian", "Garis berbeda gaya per cabang agar terbaca tanpa warna")
        st.write("")
        card("cat", C.fig_rev_category(F), "ov_cat", "Pendapatan per Kategori Menu")
    with c2:
        st.markdown(ui.insight_panel(C.build_insights(F)), unsafe_allow_html=True)
        st.write("")
        branch_summary()
elif page == "Orders":
    c1, c2 = st.columns([1.2, 1])
    with c1: card("heat", C.fig_orders_heat(F), "or_heat", "Pesanan per Jam dan Hari", "Semakin pekat semakin ramai")
    with c2:
        card("mix", C.fig_order_mix(F), "or_mix", "Komposisi Jenis Pesanan")
    c3, c4 = st.columns([1, 1.4])
    with c3: card("rating", C.fig_rating(F), "or_rating", "Rating Pelanggan")
    with c4: card("map", C.fig_origin_map(F), "or_map", "Asal Pelanggan", "Ukuran titik = jumlah pesanan, warna = pendapatan. Koordinat kecamatan bersifat pendekatan.")
elif page == "Kitchen":
    c1, c2 = st.columns(2)
    with c1: card("hist", C.fig_prep_hist(F), "ki_hist", "Sebaran Waktu Persiapan")
    with c2: card("box", C.fig_station_box(F), "ki_box", "Waktu Persiapan per Stasiun")
    c3, c4 = st.columns([1.3, 1])
    with c3: card("dheat", C.fig_delay_heat(F), "ki_heat", "Pesanan Terlambat per Jam dan Cabang")
    with c4: card("dbr", C.fig_delay_branch(F), "ki_branch", "Keterlambatan per Cabang")
elif page == "Inventory":
    c1, c2 = st.columns(2)
    with c1: card("waste", C.fig_waste(F), "inv_waste", "Pemborosan per Bahan")
    with c2: card("stock", C.fig_stockout(F), "inv_stock", "Kejadian Stok Habis")
    items_list = sorted(F.inv.item_name.unique())
    pick = st.selectbox("Telusuri stok per bahan", items_list, index=items_list.index("Udang") if "Udang" in items_list else 0)
    card("level", C.fig_stock_level(F, pick), "inv_level", f"Tingkat Stok: {pick}")
elif page == "Food Cost & Profit":
    c1, c2 = st.columns(2)
    with c1: card("margin", C.fig_margin_bar(F), "fc_margin", "Margin per Menu")
    with c2: card("scatter", C.fig_price_margin(F), "fc_scatter", "Harga vs Margin")
    c3, c4 = st.columns([1, 1.3])
    with c3: card("top", C.fig_top_profit(F), "fc_top", "Menu Penyumbang Laba")
    with c4: card("cat", C.fig_cat_profit(F), "fc_cat", "Laba per Kategori")
else:
    card("oheat", C.fig_occ_heat(F), "tb_heat", "Okupansi per Jam dan Hari")
    c1, c2 = st.columns(2)
    with c1: card("dur", C.fig_table_duration(F), "tb_dur", "Durasi Duduk Tamu")
    with c2: card("use", C.fig_table_use(F), "tb_use", "Pemakaian Meja")
