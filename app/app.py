"""
app.py - Dasbor Analitik SutanGrill (Streamlit + Plotly).
Jalankan dari folder proyek:  streamlit run app/app.py
"""
import base64
import sys
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import streamlit as st
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core as C  # noqa: E402
import ui  # noqa: E402
from core import BRAND  # noqa: E402

ASSETS = C.ROOT / "assets"
st.set_page_config(page_title="SutanGrill | Dasbor Analitik", page_icon=Image.open(ASSETS / "favicon_64.png"),
                   layout="wide", initial_sidebar_state="expanded")

MODULES = [("Overview", "overview"), ("Alerts", "bell"),
           ("Orders", "orders"), ("Kitchen", "kitchen"), ("Tables", "tables"),
           ("Inventory", "inventory"), ("Food Cost & Profit", "profit"),
           ("Customers", "users"), ("Branches", "store"),
           ("Data & Export", "download"), ("About Data", "info")]
GROUPS = {1: "Menu", 3: "Operasional", 6: "Biaya & Stok", 8: "Pelanggan & Cabang", 10: "Lainnya"}  # label sebelum item ke-n
PAGE_GROUP = {m: next(GROUPS[g] for g in sorted(GROUPS, reverse=True) if g <= i) for i, (m, _) in enumerate(MODULES, 1)}
NO_KPI = {"Alerts", "Data & Export", "About Data"}  # halaman tanpa baris kartu KPI
# aturan insight -> modul yang menampilkan badge jumlah peringatan
RULE_MODULE = {"Low Margin Alert": "Food Cost & Profit", "Kitchen Delay Alert": "Kitchen",
               "Low Stock Alert": "Inventory", "High Waste Alert": "Inventory"}


def nav_css(badges):
    """Ikon, label kelompok, dan badge angka pada menu sidebar (radio)."""
    out = []
    base = "section[data-testid='stSidebar'] div[role='radiogroup'] > div"
    for i, (name, ic) in enumerate(MODULES, 1):
        svg = ui.icon(ic, 20, "black").replace("<svg ", "<svg xmlns='http://www.w3.org/2000/svg' ")
        url = "data:image/svg+xml," + quote(svg)
        out.append(f"{base}:nth-child({i}) p::before {{content:''; display:inline-block; flex:none; width:20px; height:20px; margin-right:.7rem; "
                   f"background:currentColor; -webkit-mask:url(\"{url}\") center/contain no-repeat; mask:url(\"{url}\") center/contain no-repeat;}}")
        if i in GROUPS:
            out.append(f"{base}:nth-child({i})::before {{content:'{GROUPS[i]}'; display:block; font-size:.66rem; letter-spacing:.14em; "
                       f"text-transform:uppercase; color:#A79E91; font-weight:700; margin:{'.2rem' if i == 1 else '1.1rem'} 0 .45rem .3rem;}}")
        n = badges.get(name, 0)
        if n:
            out.append(f"{base}:nth-child({i}) p::after {{content:'{n}'; margin-left:auto; min-width:20px; height:20px; padding:0 6px; "
                       f"border-radius:999px; background:#F5E6E2; color:{BRAND['primary']}; font-size:.7rem; font-weight:800; "
                       f"display:inline-flex; align-items:center; justify-content:center; box-sizing:border-box;}}")
    n = badges.get("Alerts", 0)
    out.append("div.st-key-bell button::after {content:'%s'; position:absolute; top:-7px; right:-7px; min-width:19px; height:19px; "
               "padding:0 5px; border-radius:999px; background:%s; color:#FFF; font-size:.66rem; font-weight:800; display:flex; "
               "align-items:center; justify-content:center; box-sizing:border-box; border:2px solid var(--sg-card); "
               "animation:sg-pulse 500ms ease-out 3;}" % (n, BRAND["primary"] if n else BRAND["success"]))
    return "<style>" + "\n".join(out) + "</style>"


# ------------------------------------------------- preferensi tampilan: tema & kepadatan
QP = st.query_params
if "pref_tema" not in st.session_state:
    st.session_state.pref_tema = "Gelap" if QP.get("tema") == "gelap" else "Terang"
if "pref_padat" not in st.session_state:
    st.session_state.pref_padat = "Ringkas" if QP.get("kepadatan") == "ringkas" else "Nyaman"


def save_prefs():
    st.query_params["tema"] = st.session_state.pref_tema.lower()
    st.query_params["kepadatan"] = st.session_state.pref_padat.lower()


def toggle_theme():
    st.session_state.pref_tema = "Terang" if st.session_state.pref_tema == "Gelap" else "Gelap"
    save_prefs()


def goto(module):
    st.session_state.nav = module


DARK = st.session_state.pref_tema == "Gelap"
COMPACT = st.session_state.pref_padat == "Ringkas"
st.markdown(ui.CSS + ui.theme_css(DARK) + (ui.COMPACT_CSS if COMPACT else ""), unsafe_allow_html=True)


@st.cache_resource(show_spinner="Memuat data...")
def get_data():
    return C.load_data()


@st.cache_resource
def logo_b64():
    return base64.b64encode((ASSETS / "logo_symbol_transparent.png").read_bytes()).decode()


D = get_data()

# ------------------------------------------------------------ filter bar
dmin, dmax = D.orders.date.min().date(), D.orders.date.max().date()
names = list(C.SHORT.values())
cats_all = sorted(D.menu.category.unique())

topbar_box = st.container(key="topbar", horizontal=True, vertical_alignment="center", gap="small")
fc = st.columns([1.3, 1.5, 1.7, 0.75], vertical_alignment="bottom")
with fc[0]:
    st.markdown("<span class='sg-filter-mark'></span>", unsafe_allow_html=True)
    rng = st.date_input("Rentang tanggal", value=(dmin, dmax), min_value=dmin, max_value=dmax, format="DD/MM/YYYY")
with fc[1]:
    sel_names = st.multiselect("Cabang", names, default=names)
with fc[2]:
    sel_cats = st.multiselect("Kategori menu", cats_all, default=cats_all,
                              help="Kategori memengaruhi pendapatan, food cost, margin, waktu persiapan, dan keterlambatan. "
                                   "Okupansi dan pemborosan hanya mengikuti tanggal dan cabang.")
d0, d1 = (rng[0], rng[-1]) if isinstance(rng, (tuple, list)) and len(rng) else (rng, rng)
inv_short = {v: k for k, v in C.SHORT.items()}
branch_ids = [inv_short[n] for n in sel_names]
scope = ", ".join(sel_names) if 0 < len(sel_names) < 3 else ("Semua cabang" if sel_names else "Belum ada cabang")

F = C.apply_filters(D, d0, d1, branch_ids, sel_cats) if branch_ids and sel_cats else None
INS = C.build_insights(F) if F is not None and not F.empty else []
badges = {}
for i in INS:
    if i["level"] != "ok":
        badges[RULE_MODULE[i["name"]]] = badges.get(RULE_MODULE[i["name"]], 0) + 1
alerts = sum(badges.values())
if alerts:
    badges["Alerts"] = alerts

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown(ui.sidebar_brand(logo_b64()) + nav_css(badges), unsafe_allow_html=True)
    page = st.radio("Modul dasbor", [m for m, _ in MODULES], key="nav", label_visibility="collapsed")



def bell_body():
    """Isi popover lonceng: daftar empat aturan insight, tiap aturan bisa langsung membuka modulnya."""
    head = f"{alerts} peringatan aktif dari 4 aturan" if alerts else "Tidak ada peringatan aktif"
    st.markdown(f"<div class='sg-pop-title'>{head}</div>", unsafe_allow_html=True)
    if not INS:
        st.markdown("<div class='sg-pop-note'>Pilih minimal satu cabang dan kategori untuk menghitung peringatan.</div>",
                    unsafe_allow_html=True)
        return
    for k, item in enumerate(sorted(INS, key=lambda x: x["level"] == "ok")):
        mod = RULE_MODULE[item["name"]]
        st.markdown(ui.bell_item_html(item, mod), unsafe_allow_html=True)
        st.button(f"Buka {mod}", key=f"bell_go_{k}", on_click=goto, args=(mod,), type="tertiary",
                  icon=":material/arrow_forward:", icon_position="right")
    st.button("Lihat semua di Alerts", key="bell_all", on_click=goto, args=("Alerts",), width="stretch",
              icon=":material/notifications:")


def prefs_body():
    st.markdown("<div class='sg-pop-title'>Tampilan</div>", unsafe_allow_html=True)
    st.segmented_control("Tema", ["Terang", "Gelap"], key="pref_tema", on_change=save_prefs, required=True,
                         format_func=lambda x: (":material/light_mode: " if x == "Terang" else ":material/dark_mode: ") + x)
    st.segmented_control("Kepadatan", ["Nyaman", "Ringkas"], key="pref_padat", on_change=save_prefs, required=True,
                         format_func=lambda x: (":material/view_agenda: " if x == "Nyaman" else ":material/view_compact: ") + x)
    st.markdown("<div class='sg-pref-note'>Ringkas memperkecil jarak, kartu, dan tinggi grafik agar lebih banyak isi muat di layar. "
                "Pilihan disimpan di alamat halaman (URL), sehingga tetap sama saat dimuat ulang atau dibagikan.</div>",
                unsafe_allow_html=True)


with topbar_box:
    st.markdown(ui.crumb_html(page, PAGE_GROUP[page]), unsafe_allow_html=True, width="stretch")
    st.markdown(ui.synth_chip_html(), unsafe_allow_html=True, width="content")
    with st.popover(":material/notifications:", key="bell",
                    help=f"{alerts} peringatan aktif" if alerts else "Tidak ada peringatan aktif"):
        bell_body()
    st.button(":material/light_mode:" if DARK else ":material/dark_mode:", key="theme_btn", on_click=toggle_theme,
              help="Ganti ke mode terang" if DARK else "Ganti ke mode gelap")
    with st.popover(":material/tune:", key="prefs", help="Pengaturan tampilan: tema dan kepadatan"):
        prefs_body()
    st.markdown(ui.user_html(scope), unsafe_allow_html=True, width="content")

if F is None:
    st.warning("Pilih minimal satu cabang dan satu kategori menu.")
    st.stop()
if F.empty:
    st.warning("Tidak ada pesanan pada kombinasi filter ini. Ubah rentang tanggal, cabang, atau kategori.")
    st.stop()
K = C.compute_kpis(F)
with fc[3]:
    st.download_button("Unduh CSV", lambda: F.oc.to_csv(index=False).encode("utf-8"), "pesanan_terfilter_sutangrill.csv", "text/csv",
                       help="Unduh data pesanan sesuai filter aktif", on_click="ignore", icon=":material/download:")

# ------------------------------------------------------------------ hero
INTRO = {
    "Overview": ("Ringkasan Kinerja Restoran", "Pantau pendapatan, kecepatan dapur, dan stok dalam satu layar, lengkap dengan saran tindakan."),
    "Orders": ("Pola Pesanan dan Pelanggan", "Kapan pelanggan datang, apa yang mereka pesan, dan dari mana mereka berasal."),
    "Kitchen": ("Kinerja Dapur", "Waktu persiapan per stasiun dan jam-jam ketika pesanan terlambat."),
    "Inventory": ("Stok dan Pemborosan Bahan", "Bahan yang sering terbuang atau hampir habis sebelum jam sibuk."),
    "Food Cost & Profit": ("Food Cost dan Profitabilitas", "Menu mana yang menyumbang laba dan mana yang menggerus margin."),
    "Tables": ("Okupansi dan Pemakaian Meja", "Berapa lama tamu duduk dan area mana yang paling sering terisi."),
    "Alerts": ("Pusat Peringatan", "Semua temuan dari empat aturan bisnis beserta rincian yang perlu ditindaklanjuti hari ini."),
    "Customers": ("Pelanggan dan Kepuasan", "Rating, ulasan, asal pelanggan, dan cara mereka membayar."),
    "Branches": ("Perbandingan Cabang", "Kinerja tiga cabang berdampingan: kapan ramai, seberapa cepat, dan seberapa untung."),
    "Data & Export": ("Data dan Unduhan", "Ringkasan dataset bersih, log pembersihan, dan unduhan tabel sesuai filter."),
    "About Data": ("Tentang Data dan Metrik", "Definisi KPI, target, aturan insight, cara membaca warna, dan keterbatasan data."),
}
ttl, sub = INTRO[page]
st.markdown(ui.hero(ttl, sub, [("cal", f"{F.d0.day:02d} {C.BULAN[F.d0.month]} {F.d0.year} - {F.d1.day:02d} {C.BULAN[F.d1.month]} {F.d1.year} ({F.n_days} hari)"),
                               ("pin", scope)]), unsafe_allow_html=True)


# -------------------------------------------------------------------- KPI
SER = C.daily_series(F)


def delta_txt(series, good_up=True):
    ch = C.recent_change(series)
    if ch is None or abs(ch) < 0.05:
        return ""
    arrow = "&#9650;" if ch > 0 else "&#9660;"
    return f"{arrow} {C.pct(abs(ch))}"


def kcard(label, value, ico, key=None, raw=None, note="", bar=None, unit="", spark_col=None, delay=0):
    v = f"{value}<small> {unit}</small>" if unit else value
    st_ = C.kpi_status(key, raw) if key else None
    spark = ""
    if spark_col:
        tone = "n" if st_ is None else ("ok" if st_[0] else "bad")
        spark = ui.sparkline(SER[spark_col].tolist(), tone)
    delta = delta_txt(SER[spark_col]) if spark_col else ""
    if st_ is None:
        return ui.kpi_card(label, v, ico, "n", "Pantau", "info", note, spark=spark, delta=delta, delay=delay)
    ok, tgt = st_
    return ui.kpi_card(label, v, ico, "s" if ok else "", "&#10004; Tercapai" if ok else "&#9650; Perhatian",
                       "ok" if ok else "bad", f"Target {C.TARGET_SHORT.get(key, tgt)}", bar, spark=spark, delta=delta, delay=delay)


def kpi_rows():
    r1 = st.columns(4)
    r1[0].markdown(kcard("Total Revenue", C.idr(K["revenue"]), "revenue", note="bersih setelah diskon", spark_col="revenue", delay=0), unsafe_allow_html=True)
    r1[1].markdown(kcard("Total Orders", C.thousands(K["orders"]), "orders", note="pesanan unik", spark_col="orders", delay=50), unsafe_allow_html=True)
    r1[2].markdown(kcard("Avg. Preparation Time", C.num(K["prep"]), "clock", "prep", K["prep"], unit="mnt", spark_col="prep", delay=100), unsafe_allow_html=True)
    r1[3].markdown(kcard("Delayed Orders", C.pct(K["delayed"]), "alert", "delayed", K["delayed"], spark_col="delayed", delay=150), unsafe_allow_html=True)
    r2 = st.columns(4)
    r2[0].markdown(kcard("Occupancy Rate", C.pct(K["occupancy"]), "seat", "occupancy", K["occupancy"], bar=K["occupancy"] / 25 * 100, delay=200), unsafe_allow_html=True)
    r2[1].markdown(kcard("Profit Margin", C.pct(K["margin"]), "percent", "margin", K["margin"], bar=K["margin"] / 56 * 100, delay=250), unsafe_allow_html=True)
    r2[2].markdown(kcard("Food Waste", C.pct(K["waste"]), "leaf", "waste", K["waste"], bar=K["waste"] * 10, delay=300), unsafe_allow_html=True)
    r2[3].markdown(ui.kpi_card("Peringatan Aktif", str(alerts), "bell", "g" if alerts else "s",
                               "Lihat panel insight" if alerts else "&#10004; Semua aman", "alarm" if alerts else "ok", "dari 4 aturan",
                               delay=350), unsafe_allow_html=True)


# -------------------------------------------------------------- kartu
_seq = [0]


def card_menu(key, title, sub, data):
    """Menu titik tiga di kanan atas kartu: keterangan dan unduh data kartu."""
    with st.popover(":material/more_vert:", help="Opsi kartu", key=f"pop_{key}"):
        st.markdown(f"<div class='sg-pop-title'>{title}</div><div class='sg-pop-note'>{sub or 'Mengikuti filter aktif.'}<br>"
                    f"Sumber: data sintetis SutanGrill, {F.d0:%d/%m}-{F.d1:%d/%m/%Y}, {scope}.</div>", unsafe_allow_html=True)
        if data is not None and len(data):
            st.download_button("Unduh data kartu (CSV)", lambda d=data: d.to_csv(index=False).encode("utf-8"), f"sutangrill_{key}.csv", "text/csv",
                               key=f"dl_{key}", on_click="ignore", icon=":material/download:", width="stretch")


def card(key, title, sub="", fig=None, fig_fn=None, control=None, body=None, data=None, ckey=None):
    """Kartu putih: judul Fraunces + subjudul, kontrol opsional (segmented), menu titik tiga, lalu grafik/isi.
    Kunci berawalan 'h' menandai grafik batang horizontal (animasi tumbuh dari kiri)."""
    _seq[0] += 1
    st.markdown(f"<style>.st-key-card_{key}{{animation-delay:{min(_seq[0], 8) * 50}ms}}</style>", unsafe_allow_html=True)
    with st.container(key=f"card_{key}"):
        with st.container(horizontal=True, vertical_alignment="top", wrap=False, key=f"hd_{key}"):
            st.markdown(ui.card_head(title, sub), unsafe_allow_html=True, width="stretch")
            val = control() if control else None
            if fig_fn is not None:
                fig = fig_fn(val)
            if data is None and fig is not None:
                data = C.fig_to_frame(fig)
            elif callable(data):
                data = data(val)
            card_menu(key, title, sub, data)
        if fig is not None:
            fig.update_layout(title=None, margin=dict(t=20))
            if COMPACT:
                fig.update_layout(height=int((fig.layout.height or 380) * .8))
            if DARK:
                C.theme_fig(fig)
            st.plotly_chart(fig, width="stretch", key=ckey or f"pl_{key}", config={"displaylogo": False})
        if body:
            body(val)


def seg(label, options, key):
    def _c():
        v = st.segmented_control(label, options, default=options[0], key=key, label_visibility="collapsed")
        return v or options[0]
    return _c


BR_OPTS = (["Semua cabang"] + sel_names) if len(sel_names) > 1 else sel_names
BR_KEY = "_".join(n.split()[0].lower() for n in sel_names)


def pick_branch(key):
    """Dropdown cabang yang ringkas untuk header kartu (kunci ikut pilihan cabang di filter)."""
    def _c():
        return st.selectbox("Cabang", BR_OPTS, key=f"{key}_{BR_KEY}", label_visibility="collapsed", width=190)
    return _c


def branch_summary():
    g = F.oc.groupby("cabang").agg(rev=("net_sales", "sum"), gp=("gross_profit", "sum"), n=("order_id", "count"), late=("is_delayed", "mean"))
    tot = g.rev.sum()
    rows = ""
    for name, r in g.sort_values("rev", ascending=False).iterrows():
        late = r.late * 100
        bad = late >= 10
        rows += (f"<div class='br-row'><div class='br-h'><b>{name}</b>"
                 f"<span class='kpi-tag {'bad' if bad else 'ok'}'>{'&#9650;' if bad else '&#10004;'} {C.pct(late)} terlambat</span></div>"
                 f"<div class='bar mid' style='margin:0'><i style='width:{r.rev / tot * 100:.0f}%'></i></div>"
                 f"<div class='br-m'><span><b>{C.idr(r.rev)}</b> ({r.rev / tot * 100:.0f}% dari total)</span>"
                 f"<span><b>{C.thousands(r.n)}</b> pesanan</span><span>margin <b>{C.pct(r.gp / r.rev * 100)}</b></span></div></div>")
    st.markdown(rows + "<div class='sg-card-sub' style='margin-top:.5rem'>Status terlambat: target di bawah 10% pesanan.</div>",
                unsafe_allow_html=True)


if page not in NO_KPI:
    kpi_rows()

# ----------------------------------------------------- halaman tambahan
def page_alerts():
    c1, c2 = st.columns([1, 1.25])
    with c1:
        st.markdown(ui.insight_panel(INS, open_all=True), unsafe_allow_html=True)
    with c2:
        dl = C.alert_delay_table(F)
        card("al_delay", "Jam Rawan Keterlambatan", "Kombinasi cabang-jam dengan minimal 10 pesanan dan lebih dari 20% terlambat",
             data=dl, body=lambda _: st.markdown(ui.table_html(
                 ["Cabang", "Jam", "Pesanan", "Terlambat", ""],
                 [[f"<b>{r.cabang}</b>", f"{int(r.hour):02d}.00-{int(r.hour) + 1:02d}.00", C.thousands(r.pesanan), (C.pct(r.terlambat), "bad"),
                   ui.mini_bar(r.terlambat, 40)] for r in dl.head(10).itertuples()],
                 ["", "", "r", "r", ""]), unsafe_allow_html=True))
        stk = C.alert_stock_table(F)
        last = F.inv.date.max()
        card("al_stock", "Bahan di Bawah Level Pesan Ulang",
             f"Posisi stok akhir pada {last:%d/%m/%Y} (hari terakhir filter)" if len(F.inv) else "",
             data=stk, body=lambda _: st.markdown(ui.table_html(
                 ["Bahan", "Cabang", "Stok akhir", "Level pesan ulang", "Kurang"],
                 [[f"<b>{r.item_name}</b>", r.cabang, C.num(r.stock_end_kg, 2) + " kg", C.num(r.reorder_level_kg, 2) + " kg",
                   (C.num(r.kurang_kg, 2) + " kg", "bad")] for r in stk.itertuples()],
                 ["", "", "r", "r", "r"]), unsafe_allow_html=True))
        ws = C.alert_waste_table(F)
        card("al_waste", "Pemborosan per Bahan", "Nilai bahan terbuang dibagi nilai bahan terpakai; ambang 8%",
             data=ws, body=lambda _: st.markdown(ui.table_html(
                 ["Bahan", "Terbuang", "Nilai terbuang", "Pemborosan", "Terhadap ambang 8%"],
                 [[f"<b>{r.item_name}</b>", C.num(r.kg, 2) + " kg", C.idr(r.terbuang), (C.pct(r.persen), "bad" if r.persen > 8 else ""),
                   ui.mini_bar(r.persen, 16, "bad" if r.persen > 8 else "mid")] for r in ws.itertuples()],
                 ["", "r", "r", "r", ""]), unsafe_allow_html=True))


def page_customers():
    c1, c2 = st.columns(2)
    with c1:
        card("rdist", "Sebaran Rating Pelanggan", f"{C.thousands(len(F.fb))} ulasan; maroon = rating 1-2 (tidak puas)",
             fig=C.fig_rating_dist(F))
    with c2:
        card("rprep", "Rating menurut Waktu Persiapan",
             "Rating cenderung lebih rendah pada pesanan yang lebih lama. Ini asosiasi, bukan bukti sebab-akibat.",
             fig=C.fig_rating_by_prep(F))
    c3, c4 = st.columns(2)
    with c3:
        card("harea", "Asal Pelanggan Teratas", "10 kecamatan/daerah dengan pesanan terbanyak (lokasi pendekatan)",
             fig=C.fig_top_areas(F))
    with c4:
        card("hpay", "Metode Pembayaran", "'Tidak diketahui' = nilai kosong yang diimputasi saat pembersihan data",
             fig=C.fig_payment(F))

    def comments_body(sort):
        tc = C.top_comments(F, sort)
        st.markdown(ui.table_html(
            ["Komentar pelanggan", "Jumlah", "Rating rata-rata", ""],
            [[f"&ldquo;{k}&rdquo;", C.thousands(r.jumlah), (C.num(r.rating, 2), "bad" if r.rating < 3 else "ok" if r.rating >= 4 else ""),
              ui.mini_bar(r.rating, 5, "bad" if r.rating < 3 else "ok" if r.rating >= 4 else "mid")] for k, r in tc.iterrows()],
            ["", "r", "r", ""], cls="wrap"), unsafe_allow_html=True)
    card("comments", "Ulasan yang Sering Muncul", "Komentar teks dari ulasan pelanggan (data sintetis)",
         control=seg("Urutkan", ["Paling sering", "Rating terendah"], "seg_comments"),
         data=lambda s_: C.top_comments(F, s_).reset_index(), body=comments_body)


def page_branches():
    sc = C.branch_scorecard(F)
    spec = [("pendapatan", "Pendapatan", C.idr, "up", None), ("pesanan", "Pesanan", C.thousands, "up", None),
            ("aov", "Nilai rata-rata", C.idr, "up", None), ("margin", "Margin", C.pct, "up", "margin"),
            ("prep", "Persiapan", lambda v: C.num(v) + " mnt", "down", "prep"), ("terlambat", "Terlambat", C.pct, "down", "delayed"),
            ("rating", "Rating", lambda v: C.num(v, 2), "up", None), ("okupansi", "Okupansi", C.pct, "up", "occupancy"),
            ("pemborosan", "Pemborosan", C.pct, "down", "waste")]
    rows = []
    for _, r in sc.iterrows():
        row = [f"<b>{r.cabang}</b>"]
        for col, _lab, fmt, direction, key in spec:
            v = r[col]
            best = len(sc) > 1 and v == (sc[col].max() if direction == "up" else sc[col].min())
            st_ = C.kpi_status(key, v) if key else None
            cls = "" if st_ is None else ("ok" if st_[0] else "bad")
            row.append((("<span class='best' title='terbaik di antara cabang'>&#9733;</span>" if best else "") + fmt(v), cls))
        rows.append(row)
    card("score", "Rapor Cabang", "Hijau = target tercapai, maroon = belum; &#9733; = cabang terbaik pada metrik itu",
         data=sc, body=lambda _: st.markdown(ui.table_html(["Cabang"] + [x[1] for x in spec], rows, [""] + ["r"] * len(spec)),
                                             unsafe_allow_html=True))
    c1, c2 = st.columns(2)
    with c1:
        card("bday", "Pesanan per Hari dalam Seminggu", "Rata-rata pesanan per tanggal untuk tiap hari", fig=C.fig_branch_weekday(F))
    with c2:
        card("bhour", "Profil Jam Ramai per Cabang", "Rata-rata pesanan per hari pada tiap jam", fig=C.fig_branch_hour(F))
    c3, c4 = st.columns([1.2, 1])
    with c3:
        card("baov", "Nilai Pesanan Rata-rata", "Per cabang dan jenis pesanan (setelah diskon)", fig=C.fig_branch_aov(F))
    with c4:
        card("branch2", "Porsi Pendapatan Cabang", "Pendapatan, margin, dan ketepatan waktu per cabang",
             body=lambda _: branch_summary(),
             data=F.oc.groupby("cabang").agg(pendapatan=("net_sales", "sum"), pesanan=("order_id", "count")).reset_index())


@st.cache_data
def cleaning_log():
    f = C.ROOT / "reports" / "cleaning_log.csv"
    return pd.read_csv(f) if f.exists() else pd.DataFrame()


def page_data():
    st.markdown(ui.stat_tiles([("orders", C.thousands(len(F.oc)), "pesanan sesuai filter"),
                               ("inventory", C.thousands(len(F.it)), "baris item pesanan"),
                               ("leaf", C.thousands(len(F.inv)), "baris stok harian bahan"),
                               ("users", C.thousands(len(F.fb)), "ulasan pelanggan")]), unsafe_allow_html=True)
    c1, c2 = st.columns([1.3, 1])
    with c1:
        cols = ["order_id", "cabang", "order_datetime", "order_type", "payment_method", "net_sales", "prep_minutes", "is_delayed"]

        def preview(_):
            rows = [[r.order_id, r.cabang, f"{r.order_datetime:%d/%m/%Y %H:%M}", r.order_type, r.payment_method,
                     C.idr(r.net_sales), C.num(r.prep_minutes), ("Terlambat", "bad") if r.is_delayed else ("Tepat", "ok")]
                    for r in F.oc[cols].head(100).itertuples()]
            st.markdown("<div class='sg-scroll'>" + ui.table_html(
                ["ID", "Cabang", "Waktu", "Jenis", "Bayar", "Penjualan", "Persiapan (mnt)", "Status"], rows,
                ["", "", "", "", "", "r", "r", ""]) + "</div>", unsafe_allow_html=True)
        card("preview", "Pratinjau Pesanan", f"100 baris pertama dari {C.thousands(len(F.oc))} pesanan sesuai filter; semua baris ada di unduhan",
             data=F.oc[cols], body=preview)
    with c2:
        def downloads(_):
            tabs = [("Pesanan (orders)", F.oc, "orders"), ("Item pesanan (order_items)", F.it, "order_items"),
                    ("Stok bahan (inventory)", F.inv, "inventory"), ("Ulasan (feedback)", F.fb, "feedback")]
            for lab, df, fn in tabs:
                st.download_button(f"{lab} - {C.thousands(len(df))} baris", lambda d=df: d.to_csv(index=False).encode("utf-8"),
                                   f"sutangrill_{fn}_terfilter.csv", "text/csv", key=f"dlx_{fn}", on_click="ignore",
                                   icon=":material/download:", width="stretch")
        card("dls", "Unduh Tabel Terfilter", "Format CSV (UTF-8), mengikuti tanggal, cabang, dan kategori yang dipilih", body=downloads)
    log = cleaning_log()
    card("log", "Log Pembersihan Data", "Masalah kualitas data yang sengaja disisipkan pada data mentah dan cara menanganinya",
         data=log, body=lambda _: st.markdown(ui.table_html(
             ["Masalah", "Ditemukan", "Teknik", "Alasan", "Sesudah"],
             [[f"<b>{r.masalah}</b>", C.thousands(r.jumlah_ditemukan), r.teknik, r.alasan, (C.thousands(r.jumlah_setelah), "ok")]
              for r in log.itertuples()], ["", "r", "", "", "r"], cls="wrap"), unsafe_allow_html=True))


def page_about():
    c1, c2 = st.columns([1.2, 1])
    with c1:
        kpis = [("Total Revenue", "Jumlah pendapatan bersih item setelah diskon", "Pantau"),
                ("Total Orders", "Jumlah pesanan unik", "Pantau"),
                ("Avg. Preparation Time", "Rata-rata menit dari pesanan masuk sampai siap", "&le; 10 menit"),
                ("Delayed Orders", "Persentase pesanan dengan waktu persiapan &gt; 15 menit", "&lt; 10%"),
                ("Occupancy Rate", "Menit meja terisi dibagi kapasitas (22 meja x 12 jam x hari)", "&ge; 25%"),
                ("Profit Margin", "(Pendapatan bersih - food cost) / pendapatan bersih", "&ge; 56%"),
                ("Food Waste", "Nilai bahan terbuang / nilai bahan terpakai", "&le; 2,5%"),
                ("Peringatan Aktif", "Jumlah aturan insight yang sedang memicu peringatan", "0 dari 4")]
        card("kpidef", "Definisi KPI dan Target", "Target adalah usulan proyek (Bab I), bukan standar industri",
             body=lambda _: st.markdown(ui.table_html(["KPI", "Definisi", "Target"], [[f"<b>{a}</b>", b, c] for a, b, c in kpis],
                                                      ["", "", ""], cls="wrap"), unsafe_allow_html=True))
        rules = [("Low Margin Alert", "Ada menu dengan margin kotor per porsi di bawah 25%"),
                 ("Kitchen Delay Alert", "Kombinasi cabang-jam (minimal 10 pesanan) dengan keterlambatan di atas 20%"),
                 ("Low Stock Alert", "Bahan dengan stok akhir di bawah level pesan ulang pada hari terakhir filter"),
                 ("High Waste Alert", "Bahan dengan pemborosan di atas 8%")]
        card("rules", "Aturan Panel Insight", "Dihitung ulang setiap kali filter berubah",
             body=lambda _: st.markdown(ui.table_html(["Aturan", "Kondisi pemicu"], [[f"<b>{a}</b>", b] for a, b in rules],
                                                      ["", ""], cls="wrap"), unsafe_allow_html=True))
    with c2:
        def about_body(_):
            st.markdown(
                "<div class='about'><div class='note-box'><b>Data sintetis.</b> Seluruh data dibangkitkan dengan Python (seed 61143) "
                "untuk periode 1-31 Oktober 2026. Pola bisnis sengaja dirancang, sehingga temuan <b>tidak dapat digeneralisasi</b> "
                "ke restoran nyata.</div>"
                "<p><b>Cara membaca warna</b></p><ul>"
                f"<li><span class='legend-sw' style='background:{BRAND['primary']}'></span>Maroon: masalah atau belum mencapai target</li>"
                f"<li><span class='legend-sw' style='background:{BRAND['success']}'></span>Hijau: target tercapai atau aman</li>"
                f"<li><span class='legend-sw' style='background:{BRAND['neutral']}'></span>Charcoal/abu: informasi tanpa penilaian</li>"
                "<li>Cabang dibedakan juga dengan gaya garis: Khatib Sulaiman solid, Limau Manis putus-putus, Pondok titik-titik.</li></ul>"
                "<p><b>Keterbatasan</b></p><ul>"
                "<li>Periode hanya 31 hari, sehingga pola musiman tidak terlihat.</li>"
                "<li>Koordinat kecamatan asal pelanggan bersifat pendekatan.</li>"
                "<li>Hubungan keterlambatan dan rating adalah asosiasi, bukan sebab-akibat.</li>"
                "<li>Filter kategori tidak memengaruhi okupansi dan pemborosan bahan.</li></ul>"
                "<p><b>Sumber</b>: tabel bersih di <code>data/clean</code>; log pembersihan di <code>reports/cleaning_log.csv</code>. "
                "Tugas Visualisasi Data (DIF61143), Teknik Informatika, Universitas Andalas.</p></div>", unsafe_allow_html=True)
        card("about", "Tentang Dasbor Ini", "Asal data, cara membaca, dan batas penafsiran", body=about_body)


PAGES_EXTRA = {"Alerts": page_alerts, "Customers": page_customers, "Branches": page_branches,
               "Data & Export": page_data, "About Data": page_about}

# -------------------------------------------------------------- halaman
if page == "Overview":
    c1, c2 = st.columns([1.65, 1])
    with c1:
        card("trend", "Tren Pendapatan Harian per Cabang", "Garis solid, putus, dan titik membedakan cabang tanpa bergantung warna",
             fig=C.fig_rev_trend(F))
    with c2:
        mix = C.order_mix(F)

        def mix_body(_):
            st.markdown(ui.mix_summary(mix, {k: (C.dark_swap(v) if DARK else v) for k, v in C.MIX_COLOR.items()}, C.thousands, C.pct, C.idr), unsafe_allow_html=True)
            st.button("Lihat detail di modul Orders", icon=":material/arrow_forward:", icon_position="right",
                      on_click=goto, args=("Orders",), width="stretch", key="go_orders")
        card("mix", "Komposisi Jenis Pesanan", "Dine-in, takeaway, dan delivery", fig=C.fig_order_donut(F), body=mix_body,
             data=mix.reset_index())

    c3, c4 = st.columns([1.65, 1])
    with c3:
        card("week", "Pendapatan per Minggu per Cabang", "Blok 7 hari dari awal filter; arsiran membedakan cabang",
             fig_fn=lambda m: C.fig_weekly_branch(F, m), control=seg("Metrik", ["Pendapatan", "Pesanan"], "seg_week"))
    with c4:
        st.markdown(ui.insight_panel(INS), unsafe_allow_html=True)

    c5, c6 = st.columns([1.65, 1])
    with c5:
        card("prio", "Menu Prioritas Tindakan", "Margin kotor per porsi terhadap target 56%; di bawah 25% perlu tindakan",
             control=seg("Urutkan", ["Margin terendah", "Porsi terbanyak", "Laba terbesar"], "seg_prio"),
             data=lambda s: C.menu_priority(F, s).reset_index(),
             body=lambda s: st.markdown(ui.priority_table(C.menu_priority(F, s), C.thousands, C.pct, C.idr), unsafe_allow_html=True))
    with c6:
        rows = C.kpi_progress(K)
        card("rings", "Capaian Lima Target KPI", "Persentase capaian terhadap target masing-masing",
             data=pd.DataFrame(rows),
             body=lambda _: st.markdown(ui.ring_card(rows, C.num), unsafe_allow_html=True))

    c7, c8 = st.columns([1.65, 1])
    with c7:
        card("hcat", "Pendapatan per Kategori Menu", "Diurutkan dari terbesar", fig=C.fig_rev_category(F))
    with c8:
        card("branch", "Ringkasan Cabang", "Pendapatan, margin, dan ketepatan waktu per cabang",
             body=lambda _: branch_summary(),
             data=F.oc.groupby("cabang").agg(pendapatan=("net_sales", "sum"), pesanan=("order_id", "count"),
                                              terlambat=("is_delayed", "mean")).reset_index())
elif page == "Orders":
    c1, c2 = st.columns([1.2, 1])
    with c1: card("clock_o", "Jam Ramai Pesanan", "Pesanan per hari tiap jam; maroon = paling ramai",
                  fig_fn=lambda m: C.fig_orders_clock(F, m), control=seg("Hari", ["Semua hari", "Hari kerja", "Akhir pekan"], "seg_clock_o"))
    with c2: card("omix", "Jenis Pesanan per Cabang", "Dine-in, takeaway, dan delivery", fig=C.fig_order_mix(F))
    c3, c4 = st.columns([1, 1.4])
    with c3: card("rating", "Rating Pelanggan", "Rata-rata rating pesanan tepat waktu vs terlambat (asosiasi, bukan sebab-akibat)", fig=C.fig_rating(F))
    with c4: card("map", "Asal Pelanggan", "Ukuran titik = jumlah pesanan, warna = pendapatan. Koordinat kecamatan bersifat pendekatan.",
                  fig=C.fig_origin_map(F))
elif page == "Kitchen":
    c1, c2 = st.columns(2)
    with c1: card("vhist", "Sebaran Waktu Persiapan", "Batang maroon = lewat 15 menit (terlambat)", fig=C.fig_prep_hist(F))
    with c2: card("box", "Waktu Persiapan per Stasiun", "Diurutkan dari median terlama", fig=C.fig_station_box(F))
    c3, c4 = st.columns([1.2, 1])
    with c3: card("clock_d", "Jam Rawan Keterlambatan", "% lewat 15 menit; maroon > 20%, emas 10-20%",
                  fig_fn=lambda b: C.fig_delay_clock(F, b), control=pick_branch("pick_clock_d"))
    with c4: card("dbr", "Keterlambatan per Cabang", "Garis putus = target 10%; maroon = di atas target", fig=C.fig_delay_branch(F))
elif page == "Inventory":
    c1, c2 = st.columns(2)
    with c1: card("hwaste", "Pemborosan per Bahan", "Garis putus = ambang 8%; maroon = di atas ambang", fig=C.fig_waste(F))
    with c2: card("hstock", "Kejadian Stok Habis", "Jumlah hari-bahan dengan stok tidak mencukupi", fig=C.fig_stockout(F))
    items_list = sorted(F.inv.item_name.unique())

    def pick_item():
        return st.selectbox("Bahan", items_list, index=items_list.index("Udang") if "Udang" in items_list else 0,
                            label_visibility="collapsed", key="pick_item", width=220)
    card("level", "Tingkat Stok per Bahan", "Stok akhir harian dibanding level pemesanan ulang (jumlah cabang terpilih)",
         fig_fn=lambda it: C.fig_stock_level(F, it), control=pick_item)
elif page == "Food Cost & Profit":
    c1, c2 = st.columns(2)
    with c1: card("hmargin", "Margin per Menu", "Maroon = margin di bawah 25%", fig=C.fig_margin_bar(F))
    with c2: card("scatter", "Harga vs Margin", "Ukuran titik = porsi terjual", fig=C.fig_price_margin(F))
    c3, c4 = st.columns([1, 1.3])
    with c3: card("htop", "Menu Penyumbang Laba", "10 menu dengan laba kotor terbesar", fig=C.fig_top_profit(F))
    with c4: card("catp", "Laba per Kategori", "Pendapatan, food cost, dan laba kotor", fig=C.fig_cat_profit(F))
elif page == "Alerts":
    PAGES_EXTRA["Alerts"]()
elif page == "Customers":
    PAGES_EXTRA["Customers"]()
elif page == "Branches":
    PAGES_EXTRA["Branches"]()
elif page == "Data & Export":
    PAGES_EXTRA["Data & Export"]()
elif page == "About Data":
    PAGES_EXTRA["About Data"]()
else:
    c1, c2 = st.columns([1.1, 1])
    with c1: card("clock_t", "Okupansi Meja per Jam", "% menit meja terisi; hijau = capai target 25%",
                  fig_fn=lambda b: C.fig_occ_clock(F, b), control=pick_branch("pick_clock_t"))
    with c2: card("dur", "Durasi Duduk Tamu", "Lama pemakaian meja menurut jumlah tamu", fig=C.fig_table_duration(F))
    card("use", "Pemakaian Meja", "Jumlah pesanan dine-in per meja; arsiran membedakan cabang", fig=C.fig_table_use(F))

st.html(ui.COUNTUP_JS, unsafe_allow_javascript=True)
