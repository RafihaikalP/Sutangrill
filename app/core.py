"""
core.py - logika data dashboard SutanGrill (tanpa Streamlit agar mudah diuji).
Isi: pemuatan data, filter, KPI, aturan insight otomatis, dan pembuat grafik Plotly.
"""
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from brand import BRAND  # noqa: E402

DATA = ROOT / "data" / "clean"
LATE_MIN = 15
SHORT = {"B01": "Khatib Sulaiman", "B02": "Limau Manis", "B03": "Pondok"}
HARI = {"Monday": "Senin", "Tuesday": "Selasa", "Wednesday": "Rabu", "Thursday": "Kamis",
        "Friday": "Jumat", "Saturday": "Sabtu", "Sunday": "Minggu"}
HARI_URUT = list(HARI.values())
BR_COLOR = {"Khatib Sulaiman": BRAND["primary"], "Limau Manis": BRAND["secondary"], "Pondok": BRAND["neutral"]}
BR_DASH = {"Khatib Sulaiman": "solid", "Limau Manis": "dash", "Pondok": "dot"}
FONT_BODY = "Plus Jakarta Sans, Segoe UI, Arial, sans-serif"
FONT_HEAD = "Fraunces, Georgia, serif"

# Target KPI (usulan, Bab I.6): arah "up" = makin tinggi makin baik, "down" = makin rendah makin baik
TARGETS = {
    "prep": ("down", 10.0, "10 menit atau kurang"),
    "delayed": ("down", 10.0, "di bawah 10%"),
    "occupancy": ("up", 25.0, "25% atau lebih"),
    "margin": ("up", 56.0, "56% atau lebih"),
    "waste": ("down", 2.5, "2,5% atau kurang"),
}


# ------------------------------------------------------------------ format
def idr(x):
    if pd.isna(x):
        return "-"
    if abs(x) >= 1e9:
        return "Rp" + f"{x/1e9:.2f}".replace(".", ",") + " miliar"
    if abs(x) >= 1e6:
        return "Rp" + f"{x/1e6:.1f}".replace(".", ",") + " juta"
    return "Rp" + f"{x:,.0f}".replace(",", ".")


def pct(x, d=1):
    return "-" if pd.isna(x) else f"{x:.{d}f}%".replace(".", ",")


def num(x, d=1):
    return "-" if pd.isna(x) else f"{x:.{d}f}".replace(".", ",")


def thousands(x):
    return f"{int(x):,}".replace(",", ".")


# -------------------------------------------------------------------- data
@dataclass
class Data:
    orders: pd.DataFrame
    items: pd.DataFrame
    menu: pd.DataFrame
    branches: pd.DataFrame
    areas: pd.DataFrame
    fb: pd.DataFrame
    inv: pd.DataFrame
    occ: pd.DataFrame


def load_data() -> Data:
    orders = pd.read_csv(DATA / "orders.csv", parse_dates=["order_datetime"])
    orders["date"] = pd.to_datetime(orders["date"])
    orders["cabang"] = orders.branch_id.map(SHORT)
    orders["hari"] = orders.day_name.map(HARI)
    menu = pd.read_csv(DATA / "menu_cost.csv")
    items = pd.read_csv(DATA / "order_items.csv")
    items = items.merge(menu[["menu_id", "menu_name", "category", "station", "price", "margin_pct", "is_low_margin"]], on="menu_id")
    items = items.merge(orders[["order_id", "branch_id", "cabang", "date", "hour", "hari", "subtotal", "net_sales"]], on="order_id")
    items["net_line"] = items.line_revenue * items.net_sales / items.subtotal.where(items.subtotal > 0, np.nan)
    items["net_line"] = items.net_line.fillna(0)
    branches = pd.read_csv(DATA / "branches.csv")
    areas = pd.read_csv(DATA / "areas.csv")
    fb = pd.read_csv(DATA / "feedback.csv")
    fb = fb.merge(orders[["order_id", "branch_id", "cabang", "date", "is_delayed"]], on="order_id")
    ing = pd.read_csv(DATA / "ingredients.csv")
    inv = pd.read_csv(DATA / "inventory.csv", parse_dates=["date"]).merge(ing[["item_id", "item_name", "unit_cost"]], on="item_id")
    inv["cabang"] = inv.branch_id.map(SHORT)
    inv["waste_val"] = inv.waste_kg * inv.unit_cost
    inv["used_val"] = inv.used_kg * inv.unit_cost

    dine = orders[(orders.order_type == "Dine-in") & orders.table_duration_min.notna()]
    rows = []
    for r in dine.itertuples():
        s = r.order_datetime
        e = s + pd.Timedelta(minutes=float(r.table_duration_min))
        h = s.floor("h")
        while h < e:
            nxt = h + pd.Timedelta(hours=1)
            ov = (min(e, nxt) - max(s, h)).total_seconds() / 60
            if 10 <= h.hour < 22:
                rows.append((r.order_id, r.branch_id, pd.Timestamp(h.date()), h.hour, ov))
            h = nxt
    occ = pd.DataFrame(rows, columns=["order_id", "branch_id", "date", "hour", "minutes"])
    return Data(orders, items, menu, branches, areas, fb, inv, occ)


@dataclass
class Filtered:
    d0: pd.Timestamp
    d1: pd.Timestamp
    branch_ids: list
    cats: list
    all_cats: bool
    o: pd.DataFrame        # pesanan: tanggal + cabang
    oc: pd.DataFrame       # pesanan: tanggal + cabang + kategori
    it: pd.DataFrame       # item: tanggal + cabang + kategori
    fb: pd.DataFrame
    inv: pd.DataFrame
    occ: pd.DataFrame
    D: Data

    @property
    def n_days(self):
        return int((self.d1 - self.d0).days) + 1

    @property
    def empty(self):
        return len(self.oc) == 0


def apply_filters(D: Data, d0, d1, branch_ids, cats) -> Filtered:
    d0, d1 = pd.Timestamp(d0), pd.Timestamp(d1)
    all_cats = set(cats) == set(D.menu.category.unique())
    o = D.orders[(D.orders.date >= d0) & (D.orders.date <= d1) & D.orders.branch_id.isin(branch_ids)]
    it = D.items[D.items.order_id.isin(o.order_id) & D.items.category.isin(cats)]
    oc = o if all_cats else o[o.order_id.isin(it.order_id)]
    fb = D.fb[D.fb.order_id.isin(oc.order_id)]
    inv = D.inv[(D.inv.date >= d0) & (D.inv.date <= d1) & D.inv.branch_id.isin(branch_ids)]
    occ = D.occ[D.occ.order_id.isin(o.order_id)]
    return Filtered(d0, d1, list(branch_ids), list(cats), all_cats, o, oc, it, fb, inv, occ, D)


# --------------------------------------------------------------------- KPI
def occupancy_pct(F: Filtered):
    tables = F.D.branches[F.D.branches.branch_id.isin(F.branch_ids)].total_tables.sum()
    cap = tables * 12 * 60 * F.n_days
    return F.occ.minutes.sum() / cap * 100 if cap else np.nan


def waste_pct(F: Filtered):
    u = F.inv.used_val.sum()
    return F.inv.waste_val.sum() / u * 100 if u else np.nan


def compute_kpis(F: Filtered) -> dict:
    rev = F.it.net_line.sum()
    fc = F.it.line_food_cost.sum()
    return {
        "revenue": rev,
        "orders": len(F.oc),
        "prep": F.oc.prep_minutes.mean(),
        "delayed": F.oc.is_delayed.mean() * 100 if len(F.oc) else np.nan,
        "occupancy": occupancy_pct(F),
        "margin": (rev - fc) / rev * 100 if rev else np.nan,
        "waste": waste_pct(F),
    }


def kpi_status(key, value):
    """Kembalikan (lolos, teks target) atau None bila KPI hanya informasi."""
    if key not in TARGETS or pd.isna(value):
        return None
    direction, target, text = TARGETS[key]
    ok = value >= target if direction == "up" else value <= target
    if key == "delayed":
        ok = value < target
    return ok, text


# ------------------------------------------------------- insight otomatis
def build_insights(F: Filtered) -> list:
    out = []
    # 1. Margin menu < 25%
    low = (F.it[F.it.is_low_margin].groupby("menu_name")
           .agg(porsi=("qty", "sum"), pendapatan=("net_line", "sum"), margin=("margin_pct", "first"))
           .sort_values("margin"))
    if len(low):
        share = low.pendapatan.sum() / F.it.net_line.sum() * 100
        out.append(dict(level="alert", name="Low Margin Alert",
                        title=f"{len(low)} menu bermargin di bawah 25%",
                        detail="; ".join(f"{n} ({pct(r.margin)}, {thousands(r.porsi)} porsi)" for n, r in low.iterrows())
                               + f". Kontribusi pendapatan {pct(share)}.",
                        action="Naikkan harga, kurangi porsi atau bahan, atau pasangkan dengan paket bermargin tinggi."))
    else:
        out.append(dict(level="ok", name="Low Margin Alert", title="Tidak ada menu bermargin di bawah 25% pada pilihan ini",
                        detail="", action=""))
    # 2. Keterlambatan dapur per cabang dan jam
    g = (F.oc.groupby(["cabang", "hour"]).agg(n=("order_id", "count"), d=("is_delayed", "mean")).reset_index())
    g = g[(g.n >= 10) & (g.d > 0.20)].sort_values("d", ascending=False)
    if len(g):
        top = g.head(3)
        out.append(dict(level="alert", name="Kitchen Delay Alert",
                        title=f"{len(g)} kombinasi cabang-jam dengan keterlambatan di atas 20%",
                        detail="Terburuk: " + "; ".join(f"{r.cabang} pukul {int(r.hour)}.00 ({pct(r.d*100,0)} dari {int(r.n)} pesanan)" for r in top.itertuples()) + ".",
                        action="Tambah staf stasiun grill pada jam tersebut dan siapkan bahan pra-olah."))
    else:
        out.append(dict(level="ok", name="Kitchen Delay Alert", title="Tidak ada jam dengan keterlambatan di atas 20%", detail="", action=""))
    # 3. Stok di bawah level pemesanan ulang (kondisi terakhir pada periode)
    if len(F.inv):
        last = F.inv.date.max()
        cur = F.inv[(F.inv.date == last) & (F.inv.stock_end_kg < F.inv.reorder_level_kg)]
        short_events = int((F.inv.shortfall_kg > 0).sum())
        if len(cur):
            names = cur.groupby("item_name").cabang.apply(lambda s: ", ".join(sorted(s))).head(5)
            out.append(dict(level="alert", name="Low Stock Alert",
                            title=f"{len(cur)} bahan di bawah level pemesanan ulang pada {last.strftime('%d/%m/%Y')}",
                            detail="; ".join(f"{k} ({v})" for k, v in names.items()) + f". Kejadian stok kurang pada periode: {short_events}.",
                            action="Pesan ulang ke pemasok dan percepat pengiriman."))
        else:
            out.append(dict(level="ok", name="Low Stock Alert", title="Semua bahan di atas level pemesanan ulang pada hari terakhir",
                            detail=f"Kejadian stok kurang pada periode: {short_events}.", action=""))
    # 4. Pemborosan > 8%
    if len(F.inv):
        w = F.inv.groupby("item_name").agg(w=("waste_val", "sum"), u=("used_val", "sum"))
        w["p"] = w.w / w.u * 100
        hi = w[w.p > 8].sort_values("p", ascending=False)
        if len(hi):
            out.append(dict(level="alert", name="High Waste Alert", title=f"{len(hi)} bahan dengan pemborosan di atas 8%",
                            detail="; ".join(f"{k} ({pct(r.p)})" for k, r in hi.iterrows()) + f". Nilai terbuang total {idr(F.inv.waste_val.sum())}.",
                            action="Kurangi jumlah pemesanan, atur ulang par level, dan terapkan FIFO."))
        else:
            out.append(dict(level="ok", name="High Waste Alert", title="Tidak ada bahan dengan pemborosan di atas 8%", detail="", action=""))
    return out


# ------------------------------------------------------------------ grafik
def style(fig, title=None, height=380, legend_top=False):
    fig.update_layout(
        title=dict(text=title, x=0, xanchor="left", font=dict(family=FONT_HEAD, size=17, color=BRAND["neutral"])) if title else None,
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=dict(family=FONT_BODY, size=12, color=BRAND["neutral"]),
        height=height, margin=dict(l=50, r=55, t=60 if title else 20, b=45),
        hoverlabel=dict(bgcolor="#FFFFFF", font=dict(family=FONT_BODY, color=BRAND["neutral"])),
        separators=",.",  # format Indonesia: koma desimal, titik ribuan
    )
    if legend_top:
        fig.update_layout(legend=dict(orientation="h", y=1.12, x=0))
    fig.update_xaxes(gridcolor=BRAND["grid"], zeroline=False, linecolor=BRAND["muted"])
    fig.update_yaxes(gridcolor=BRAND["grid"], zeroline=False, linecolor=BRAND["muted"])
    fig.update_traces(cliponaxis=False, selector=dict(type="bar"))
    return fig


def empty_fig(msg="Tidak ada data untuk pilihan filter ini"):
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=14, color=BRAND["muted"]))
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    return style(fig, height=300)


HARI_PENDEK = {0: "Sen", 1: "Sel", 2: "Rab", 3: "Kam", 4: "Jum", 5: "Sab", 6: "Min"}
TARGET_SHORT = {"prep": "≤ 10 menit", "delayed": "< 10%", "occupancy": "≥ 25%", "margin": "≥ 56%", "waste": "≤ 2,5%"}


def tgl_id(d):
    """Label tanggal Indonesia, mis. 'Sab, 04 Okt'."""
    d = pd.Timestamp(d)
    return f"{HARI_PENDEK[d.dayofweek]}, {d.day:02d} {BULAN[d.month]}"


def id_date_axis(fig, dates):
    """Ganti label sumbu tanggal Plotly (bawaan bahasa Inggris) dengan format Indonesia, satu label per 7 hari."""
    ds = pd.to_datetime(pd.Series(sorted(pd.unique(pd.Series(dates))))).reset_index(drop=True)
    if ds.empty:
        return fig
    step = 1 if len(ds) <= 10 else 7
    ticks = ds.iloc[::step]
    fig.update_xaxes(tickvals=ticks, ticktext=[f"{d.day} {BULAN[d.month]}" for d in ticks])
    return fig


def fig_rev_trend(F):
    d = F.it.groupby(["date", "cabang"]).net_line.sum().reset_index()
    if d.empty: return empty_fig()
    fig = go.Figure()
    for c in [x for x in BR_COLOR if x in d.cabang.unique()]:
        s = d[d.cabang == c]
        fig.add_trace(go.Scatter(x=s.date, y=s.net_line / 1e6, name=c, mode="lines",
                                 line=dict(color=BR_COLOR[c], dash=BR_DASH[c], width=2.4), customdata=[tgl_id(x) for x in s.date],
                                 hovertemplate="%{customdata}<br>Rp%{y:.1f} juta<extra>" + c + "</extra>"))
    fig.update_yaxes(title="Pendapatan bersih (juta Rp)")
    id_date_axis(fig, d.date)
    return style(fig, "Tren pendapatan harian per cabang", legend_top=True)


def fig_rev_category(F):
    d = F.it.groupby("category").net_line.sum().sort_values().reset_index()
    if d.empty: return empty_fig()
    fig = go.Figure(go.Bar(y=d.category, x=d.net_line / 1e6, orientation="h", marker_color=BRAND["muted"],
                           text=[f"Rp{v:.0f} jt" for v in d.net_line / 1e6], textposition="outside",
                           hovertemplate="%{y}<br>Rp%{x:.1f} juta<extra></extra>"))
    fig.update_xaxes(title="Pendapatan bersih (juta Rp)", range=[0, d.net_line.max() / 1e6 * 1.3])
    return style(fig, "Pendapatan per kategori menu", height=340)


def fig_order_mix(F):
    d = F.oc.groupby(["cabang", "order_type"]).size().reset_index(name="n")
    if d.empty: return empty_fig()
    fig = px.bar(d, x="cabang", y="n", color="order_type", barmode="group", color_discrete_map=MIX_COLOR,
                 category_orders={"order_type": list(MIX_COLOR), "cabang": list(BR_COLOR)},
                 labels={"n": "Jumlah pesanan", "cabang": "", "order_type": "Jenis"}, text="n")
    fig.update_traces(textposition="outside", texttemplate="%{y:,.0f}", textfont_size=10)
    fig.update_layout(legend_title_text="")
    return style(fig, "Jenis pesanan per cabang", legend_top=True)


def fig_origin_map(F):
    g = (F.o.merge(F.D.areas, on="area_id").groupby(["area_name", "latitude", "longitude", "area_type"])
         .agg(pesanan=("order_id", "count"), pendapatan=("net_sales", "sum")).reset_index())
    loc = g[g.area_type == "Kecamatan Padang"].copy()
    if loc.empty: return empty_fig()
    loc["pendapatan_juta"] = (loc.pendapatan / 1e6).round(1)
    fig = px.scatter_map(loc, lat="latitude", lon="longitude", size="pesanan", color="pendapatan_juta", hover_name="area_name",
                         hover_data={"pesanan": True, "pendapatan_juta": True, "latitude": False, "longitude": False},
                         color_continuous_scale=[[0, "#F3D9C4"], [1, BRAND["primary"]]], size_max=36, zoom=10.2,
                         center=dict(lat=-0.93, lon=100.40), map_style="open-street-map",
                         labels={"pendapatan_juta": "Pendapatan (juta Rp)"})
    b = F.D.branches[F.D.branches.branch_id.isin(F.branch_ids)]
    fig.add_trace(go.Scattermap(lat=b.latitude, lon=b.longitude, mode="markers+text", name="Cabang",
                                marker=dict(size=14, color=BRAND["neutral"]), text=b.branch_name.str.replace("SutanGrill ", ""),
                                textposition="top right"))
    fig.update_layout(paper_bgcolor="#FFFFFF", height=470, margin=dict(l=0, r=0, t=10, b=0),
                      legend=dict(orientation="h", y=0.02, x=0.01, bgcolor="rgba(250,246,240,.85)"))
    return fig


def fig_rating(F):
    d = F.fb.copy()
    if d.empty: return empty_fig()
    d["status"] = np.where(d.is_delayed, "Terlambat", "Tepat waktu")
    g = d.groupby(["cabang", "status"]).rating.mean().reset_index()
    fig = px.bar(g, x="cabang", y="rating", color="status", barmode="group",
                 color_discrete_map={"Tepat waktu": BRAND["muted"], "Terlambat": BRAND["primary"]},
                 labels={"rating": "Rating rata-rata", "cabang": "", "status": ""}, text=g.rating.round(2))
    fig.update_yaxes(range=[1, 5]); fig.update_traces(texttemplate="%{y:.2f}")
    fig.update_layout(legend_title_text="")
    return style(fig, "Rating pelanggan: pesanan terlambat vs tepat waktu", legend_top=True)


def fig_prep_hist(F):
    x = F.oc.prep_minutes.dropna()
    if x.empty: return empty_fig()
    counts, edges = np.histogram(x, bins=np.arange(0, max(x.max(), 20) + 1, 1))
    c = (edges[:-1] + edges[1:]) / 2
    fig = go.Figure(go.Bar(x=c, y=counts, marker_color=[BRAND["primary"] if v > LATE_MIN else BRAND["muted"] for v in c],
                           hovertemplate="%{x:.0f} menit: %{y} pesanan<extra></extra>"))
    fig.add_vline(x=LATE_MIN, line_dash="dash", line_color=BRAND["neutral"],
                  annotation_text=f"Batas {LATE_MIN} menit: {pct((x>LATE_MIN).mean()*100)} terlambat", annotation_position="top right")
    fig.update_xaxes(title="Waktu persiapan (menit)"); fig.update_yaxes(title="Jumlah pesanan")
    return style(fig, "Sebaran waktu persiapan pesanan")


def fig_station_box(F):
    if F.it.empty: return empty_fig()
    order = F.it.groupby("station").item_prep_min.median().sort_values(ascending=False).index.tolist()
    fig = go.Figure()
    for s in order:
        fig.add_trace(go.Box(y=F.it[F.it.station == s].item_prep_min, name=s, boxpoints="outliers",
                             marker_color=BRAND["primary"] if s == order[0] else BRAND["muted"],
                             line=dict(color=BRAND["neutral"]), showlegend=False))
    fig.add_hline(y=LATE_MIN, line_dash="dash", line_color=BRAND["neutral"])
    fig.update_yaxes(title="Waktu persiapan item (menit)")
    return style(fig, "Waktu persiapan per stasiun dapur")


def fig_delay_branch(F):
    g = F.oc.groupby("cabang").is_delayed.mean().mul(100).reset_index(name="p")
    if g.empty: return empty_fig()
    fig = go.Figure(go.Bar(x=g.cabang, y=g.p, marker_color=[BRAND["primary"] if v >= 10 else BRAND["muted"] for v in g.p],
                           text=[pct(v) for v in g.p], textposition="outside"))
    fig.add_hline(y=10, line_dash="dash", line_color=BRAND["neutral"], line_width=1.4)
    fig.update_yaxes(title="% pesanan terlambat", range=[0, max(30, g.p.max() * 1.25)])
    return style(fig, "Pesanan terlambat per cabang")


def fig_waste(F):
    if F.inv.empty: return empty_fig()
    g = F.inv.groupby("item_name").agg(w=("waste_val", "sum"), u=("used_val", "sum"))
    g["p"] = g.w / g.u * 100
    g = g.sort_values("p")
    fig = go.Figure(go.Bar(y=g.index, x=g.p, orientation="h", marker_color=[BRAND["primary"] if v > 8 else BRAND["muted"] for v in g.p],
                           text=[pct(v) for v in g.p], textposition="outside",
                           customdata=g.w, hovertemplate="%{y}<br>Pemborosan %{x:.1f}%<br>Nilai Rp%{customdata:,.0f}<extra></extra>"))
    fig.add_vline(x=8, line_dash="dash", line_color=BRAND["neutral"])
    fig.update_xaxes(title="Pemborosan (% nilai pemakaian)", range=[0, max(10, g.p.max() * 1.25)])
    return style(fig, "Pemborosan per bahan (garis = ambang 8%)", height=430)


def fig_stockout(F):
    if F.inv.empty: return empty_fig()
    g = F.inv[F.inv.shortfall_kg > 0].groupby("item_name").size().reindex(F.inv.item_name.unique(), fill_value=0).sort_values()
    fig = go.Figure(go.Bar(y=g.index, x=g.values, orientation="h", marker_color=BRAND["secondary"], text=g.values, textposition="outside",
                           hovertemplate="%{y}: %{x} hari-bahan stok kurang<extra></extra>"))
    fig.update_xaxes(title="Jumlah hari-bahan stok kurang", range=[0, max(5, g.max() * 1.25)])
    return style(fig, "Kejadian stok tidak mencukupi", height=430)


def fig_stock_level(F, item_name):
    d = F.inv[F.inv.item_name == item_name].groupby("date").agg(stock=("stock_end_kg", "sum"), reorder=("reorder_level_kg", "sum"),
                                                                 used=("used_kg", "sum")).reset_index()
    if d.empty: return empty_fig()
    fig = go.Figure()
    lab = [tgl_id(x) for x in d.date]
    fig.add_trace(go.Scatter(x=d.date, y=d.stock, name="Stok akhir (kg)", mode="lines", line=dict(color=BRAND["neutral"], width=2.4),
                             customdata=lab, hovertemplate="%{customdata}<br>Stok akhir %{y:.2f} kg<extra></extra>"))
    fig.add_trace(go.Scatter(x=d.date, y=d.reorder, name="Level pesan ulang (kg)", mode="lines",
                             line=dict(color=BRAND["primary"], dash="dash", width=2),
                             customdata=lab, hovertemplate="%{customdata}<br>Level pesan ulang %{y:.2f} kg<extra></extra>"))
    fig.add_trace(go.Bar(x=d.date, y=d.used, name="Pemakaian harian (kg)", marker_color=BRAND["grid"], opacity=.9,
                         customdata=lab, hovertemplate="%{customdata}<br>Pemakaian %{y:.2f} kg<extra></extra>"))
    fig.update_yaxes(title="kg"); fig.update_xaxes(title="Tanggal")
    id_date_axis(fig, d.date)
    return style(fig, f"Stok {item_name} (jumlah cabang terpilih)", legend_top=True)


def fig_margin_bar(F):
    m = F.D.menu[F.D.menu.category.isin(F.cats)].sort_values("margin_pct")
    if m.empty: return empty_fig()
    fig = go.Figure(go.Bar(y=m.menu_name, x=m.margin_pct, orientation="h",
                           marker_color=[BRAND["primary"] if v else BRAND["muted"] for v in m.is_low_margin],
                           text=[pct(v) for v in m.margin_pct], textposition="outside",
                           hovertemplate="%{y}<br>Margin %{x:.1f}%<extra></extra>"))
    fig.add_vline(x=25, line_dash="dash", line_color=BRAND["neutral"], annotation_text="batas 25%", annotation_position="bottom right")
    fig.update_xaxes(title="Margin kotor per porsi (%)", range=[0, 85])
    return style(fig, "Margin per menu (merah = di bawah 25%)", height=max(380, 22 * len(m) + 100))


def fig_price_margin(F):
    u = F.it.groupby("menu_id").qty.sum().rename("porsi")
    m = F.D.menu[F.D.menu.category.isin(F.cats)].merge(u, on="menu_id", how="left").fillna({"porsi": 0})
    if m.empty: return empty_fig()
    fig = go.Figure(go.Scatter(x=m.price / 1000, y=m.margin_pct, mode="markers", text=m.menu_name,
                               marker=dict(size=np.sqrt(m.porsi) * 1.1 + 8, color=[BRAND["primary"] if v else BRAND["muted"] for v in m.is_low_margin],
                                           line=dict(color=BRAND["neutral"], width=.6), opacity=.88),
                               customdata=np.c_[m.porsi],
                               hovertemplate="%{text}<br>Harga Rp%{x:.0f}rb<br>Margin %{y:.1f}%<br>%{customdata[0]:.0f} porsi<extra></extra>"))
    fig.add_hline(y=25, line_dash="dash", line_color=BRAND["neutral"])
    fig.update_xaxes(title="Harga jual (ribu Rp)"); fig.update_yaxes(title="Margin kotor (%)")
    return style(fig, "Harga vs margin (ukuran = porsi terjual)", height=420)


def fig_cat_profit(F):
    g = F.it.groupby("category").agg(rev=("net_line", "sum"), fc=("line_food_cost", "sum")).reset_index()
    if g.empty: return empty_fig()
    g["gp"] = g.rev - g.fc
    fig = go.Figure()
    for col, name, color in [("rev", "Pendapatan bersih", BRAND["muted"]), ("fc", "Food cost", BRAND["secondary"]), ("gp", "Laba kotor", BRAND["success"])]:
        fig.add_trace(go.Bar(x=g.category, y=g[col] / 1e6, name=name, marker_color=color,
                             hovertemplate="%{x}<br>" + name + ": Rp%{y:.1f} juta<extra></extra>"))
    fig.update_layout(barmode="group"); fig.update_yaxes(title="juta Rp")
    return style(fig, "Pendapatan, food cost, dan laba kotor per kategori", legend_top=True)


def fig_top_profit(F, n=10):
    g = F.it.groupby("menu_name").agg(rev=("net_line", "sum"), fc=("line_food_cost", "sum"))
    if g.empty: return empty_fig()
    g["gp"] = (g.rev - g.fc) / 1e6
    g = g.sort_values("gp").tail(n)
    fig = go.Figure(go.Bar(y=g.index, x=g.gp, orientation="h", marker_color=BRAND["muted"],
                           text=[f"Rp{v:.1f} jt" for v in g.gp], textposition="outside"))
    fig.update_xaxes(title="Laba kotor (juta Rp)", range=[0, g.gp.max() * 1.3])
    return style(fig, f"{n} menu penyumbang laba kotor terbesar", height=420)


def fig_table_duration(F):
    d = F.oc[(F.oc.order_type == "Dine-in") & F.oc.table_duration_min.notna()]
    if d.empty: return empty_fig()
    fig = go.Figure()
    for p_ in sorted(d.party_size.unique()):
        fig.add_trace(go.Box(y=d[d.party_size == p_].table_duration_min, name=f"{p_} orang", marker_color=BRAND["muted"],
                             line=dict(color=BRAND["neutral"]), showlegend=False))
    fig.update_yaxes(title="Lama duduk (menit)")
    return style(fig, "Lama pemakaian meja menurut jumlah tamu")


def fig_table_use(F):
    d = F.oc[F.oc.order_type == "Dine-in"].groupby(["table_id"]).size().reset_index(name="n")
    if d.empty: return empty_fig()
    d["cabang"] = d.table_id.str[:3].map(SHORT)
    d = d.sort_values("n", ascending=False)
    fig = px.bar(d, x="table_id", y="n", color="cabang", color_discrete_map=BR_COLOR, pattern_shape="cabang",
                 pattern_shape_map=BR_PATTERN, category_orders={"cabang": list(BR_COLOR)},
                 labels={"n": "Jumlah pesanan dine-in", "table_id": "Meja", "cabang": "Cabang"})
    fig.update_traces(marker_pattern=dict(fillmode="overlay", fgcolor="#FFFFFF", size=6, solidity=.3))
    return style(fig, "Pemakaian tiap meja", legend_top=True)


# ------------------------------------------- komponen ringkasan (Overview)
BULAN = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mei", 6: "Jun", 7: "Jul", 8: "Agu", 9: "Sep", 10: "Okt", 11: "Nov", 12: "Des"}
BR_PATTERN = {"Khatib Sulaiman": "", "Limau Manis": "/", "Pondok": "."}
MIX_COLOR = {"Dine-in": BRAND["neutral"], "Takeaway": BRAND["muted"], "Delivery": BRAND["secondary"]}  # maroon disimpan untuk "masalah"


def daily_series(F: Filtered) -> pd.DataFrame:
    """Seri harian untuk sparkline kartu KPI (pendapatan, pesanan, waktu persiapan, % terlambat)."""
    days = pd.date_range(F.d0, F.d1, freq="D")
    rev = F.it.groupby("date").net_line.sum()
    g = F.oc.groupby("date").agg(orders=("order_id", "count"), prep=("prep_minutes", "mean"), delayed=("is_delayed", "mean"))
    out = pd.DataFrame(index=days)
    out["revenue"] = rev.reindex(days).fillna(0)
    out["orders"] = g.orders.reindex(days).fillna(0)
    out["prep"] = g.prep.reindex(days)
    out["delayed"] = g.delayed.reindex(days) * 100
    return out


def recent_change(s: pd.Series, n=7):
    """Perubahan rata-rata n hari terakhir terhadap n hari sebelumnya (%), None bila data kurang."""
    s = s.dropna()
    if len(s) < 2 * n:
        return None
    a, b = s.iloc[-2 * n:-n].mean(), s.iloc[-n:].mean()
    return (b - a) / a * 100 if a else None


def order_mix(F: Filtered) -> pd.DataFrame:
    g = F.oc.groupby("order_type").agg(n=("order_id", "count"), rev=("net_sales", "sum"))
    g = g.reindex([t for t in ["Dine-in", "Takeaway", "Delivery"] if t in g.index])
    g["share"] = g.n / g.n.sum() * 100
    g["avg"] = g.rev / g.n
    return g


def fig_order_donut(F):
    g = order_mix(F)
    if g.empty: return empty_fig()
    fig = go.Figure(go.Pie(labels=g.index, values=g.n, hole=.66, sort=False, direction="clockwise",
                           marker=dict(colors=[MIX_COLOR[t] for t in g.index], line=dict(color="#FFFFFF", width=3)),
                           texttemplate="%{percent:.0%}", textposition="outside",
                           textfont=dict(size=12, color=BRAND["neutral"]),
                           hovertemplate="%{label}<br>%{value:,.0f} pesanan (%{percent:.1%})<extra></extra>"))
    fig.add_annotation(text=f"<b>{thousands(g.n.sum())}</b><br><span style='font-size:11px'>pesanan</span>",
                       showarrow=False, font=dict(size=20, family=FONT_BODY, color=BRAND["neutral"]))
    fig = style(fig, height=250)
    fig.update_layout(showlegend=False, margin=dict(l=30, r=30, t=24, b=24), separators=",.")
    return fig


def week_buckets(F: Filtered, dates: pd.Series) -> pd.Series:
    """Nomor minggu relatif terhadap awal filter (blok 7 hari)."""
    return ((dates - F.d0).dt.days // 7).astype(int)


def week_labels(F: Filtered) -> dict:
    out = {}
    days = pd.Series(pd.date_range(F.d0, F.d1, freq="D"))
    for w, grp in days.groupby((days - F.d0).dt.days // 7):
        a, b = grp.min(), grp.max()
        lab = (f"{a.day} {BULAN[a.month]}" if a == b
               else f"{a.day}-{b.day} {BULAN[b.month]}" if a.month == b.month
               else f"{a.day} {BULAN[a.month]}-{b.day} {BULAN[b.month]}")
        if len(grp) < 7:
            lab += f" ({len(grp)} hari)"
        out[int(w)] = lab
    return out


def fig_weekly_branch(F, metric="Pendapatan"):
    if metric == "Pendapatan":
        d = F.it.assign(w=week_buckets(F, F.it.date)).groupby(["w", "cabang"]).net_line.sum().div(1e6).reset_index(name="v")
        ytitle, hov = "Pendapatan bersih (juta Rp)", "Rp%{y:.1f} juta"
    else:
        d = F.oc.assign(w=week_buckets(F, F.oc.date)).groupby(["w", "cabang"]).size().reset_index(name="v")
        ytitle, hov = "Jumlah pesanan", "%{y:,.0f} pesanan"
    if d.empty: return empty_fig()
    d["minggu"] = d.w.map(week_labels(F))
    fig = go.Figure()
    for c in [x for x in BR_COLOR if x in d.cabang.unique()]:
        s = d[d.cabang == c]
        fig.add_trace(go.Bar(x=s.minggu, y=s.v, name=c,
                             marker=dict(color=BR_COLOR[c], pattern=dict(shape=BR_PATTERN[c], fillmode="overlay", fgcolor="#FFFFFF", size=6, solidity=.3)),
                             text=[f"{v:.0f}" for v in s.v], textposition="outside", textfont=dict(size=10),
                             hovertemplate="%{x}<br>" + hov + "<extra>" + c + "</extra>"))
    fig.update_layout(barmode="group", bargap=.28, bargroupgap=.08, separators=",.")
    fig.update_yaxes(title=ytitle, range=[0, d.v.max() * 1.18])
    fig.update_xaxes(title="Minggu (blok 7 hari dari awal filter)")
    return style(fig, height=340, legend_top=True)


def menu_priority(F: Filtered, sort="Margin terendah", n=8) -> pd.DataFrame:
    """Menu dengan margin, porsi, laba, progres terhadap target margin 56%, dan status tindakan."""
    u = F.it.groupby("menu_name").agg(porsi=("qty", "sum"), rev=("net_line", "sum"), fc=("line_food_cost", "sum"))
    m = F.D.menu[F.D.menu.category.isin(F.cats)].set_index("menu_name")[["category", "margin_pct"]].join(u, how="inner")
    if m.empty:
        return m
    m["laba"] = m.rev - m.fc
    m["progress"] = (m.margin_pct / TARGETS["margin"][1] * 100).clip(upper=100)
    m["status"] = np.select([m.margin_pct < 25, m.margin_pct < TARGETS["margin"][1]], ["Perlu tindakan", "Pantau"], "Aman")
    col, asc = {"Margin terendah": ("margin_pct", True), "Porsi terbanyak": ("porsi", False), "Laba terbesar": ("laba", False)}[sort]
    return m.sort_values(col, ascending=asc).head(n)


def kpi_progress(K: dict) -> list:
    """Capaian lima target KPI (0-100% dari target). KPI 'makin kecil makin baik': capaian = target / nilai."""
    spec = [("Ketepatan waktu", 100 - K["delayed"], 90.0, "up", "target ≥ 90% tepat waktu"),
            ("Okupansi meja", K["occupancy"], TARGETS["occupancy"][1], "up", "target ≥ 25%"),
            ("Profit margin", K["margin"], TARGETS["margin"][1], "up", "target ≥ 56%"),
            ("Pemborosan", K["waste"], TARGETS["waste"][1], "down", "target ≤ 2,5%"),
            ("Waktu persiapan", K["prep"], TARGETS["prep"][1], "down", "target ≤ 10 menit")]
    rows = []
    for name, v, t, direction, note in spec:
        if pd.isna(v) or (direction == "down" and v <= 0):
            prog, ok = np.nan, False
        else:
            prog = min(100.0, v / t * 100 if direction == "up" else t / v * 100)
            ok = v >= t if direction == "up" else v <= t
        rows.append(dict(name=name, value=v, target=t, progress=prog, ok=ok, note=note,
                         unit=" mnt" if name == "Waktu persiapan" else "%"))
    return rows


def fig_to_frame(fig) -> pd.DataFrame:
    """Ubah data trace Plotly menjadi tabel panjang untuk diunduh dari menu titik tiga kartu."""
    rows = []
    for tr in fig.data:
        name = getattr(tr, "name", None) or tr.type
        if tr.type == "heatmap" and tr.z is not None:
            z = np.asarray(tr.z, dtype=float)
            xs = list(tr.x) if tr.x is not None else list(range(z.shape[1]))
            ys = list(tr.y) if tr.y is not None else list(range(z.shape[0]))
            rows += [dict(seri=name, x=xs[j], y=ys[i], nilai=z[i, j]) for i in range(z.shape[0]) for j in range(z.shape[1])]
        elif tr.type == "barpolar":
            rows += [dict(seri=name, jam=t, nilai=v) for t, v in zip(tr.theta, tr.r)]
        elif tr.type == "scatterpolar":
            continue  # garis target, bukan data
        elif tr.type == "pie":
            rows += [dict(seri=name, x=lab, y=v) for lab, v in zip(tr.labels, tr.values)]
        elif tr.type in ("scattermap", "scattermapbox"):
            rows += [dict(seri=name, lat=a, lon=b) for a, b in zip(tr.lat, tr.lon)]
        elif getattr(tr, "x", None) is not None and getattr(tr, "y", None) is not None:
            rows += [dict(seri=name, x=x, y=y) for x, y in zip(tr.x, tr.y)]
        elif getattr(tr, "y", None) is not None:
            rows += [dict(seri=name, y=y) for y in tr.y]
    return pd.DataFrame(rows)


# ------------------------------------------------ modul Alerts (tabel rinci)
def alert_delay_table(F: Filtered) -> pd.DataFrame:
    g = F.oc.groupby(["cabang", "hour"]).agg(pesanan=("order_id", "count"), terlambat=("is_delayed", "mean")).reset_index()
    g["terlambat"] = g.terlambat * 100
    return g[(g.pesanan >= 10) & (g.terlambat > 20)].sort_values("terlambat", ascending=False)


def alert_stock_table(F: Filtered) -> pd.DataFrame:
    if F.inv.empty:
        return pd.DataFrame()
    last = F.inv.date.max()
    cur = F.inv[(F.inv.date == last) & (F.inv.stock_end_kg < F.inv.reorder_level_kg)]
    out = cur[["item_name", "cabang", "stock_end_kg", "reorder_level_kg"]].copy()
    out["kurang_kg"] = out.reorder_level_kg - out.stock_end_kg
    return out.sort_values("kurang_kg", ascending=False)


def alert_waste_table(F: Filtered) -> pd.DataFrame:
    if F.inv.empty:
        return pd.DataFrame()
    w = F.inv.groupby("item_name").agg(terbuang=("waste_val", "sum"), dipakai=("used_val", "sum"), kg=("waste_kg", "sum"))
    w["persen"] = w.terbuang / w.dipakai * 100
    return w.sort_values("persen", ascending=False).reset_index()


# ------------------------------------------------------ modul Customers
def fig_rating_dist(F):
    if F.fb.empty: return empty_fig()
    c = F.fb.rating.value_counts().reindex([1, 2, 3, 4, 5], fill_value=0)
    share = c / c.sum() * 100
    fig = go.Figure(go.Bar(x=[f"{i} bintang" for i in c.index], y=c.values,
                           marker_color=[BRAND["primary"] if i <= 2 else BRAND["muted"] if i == 3 else BRAND["neutral"] for i in c.index],
                           text=[f"{v:.0f}%" for v in share], textposition="outside",
                           hovertemplate="%{x}: %{y} ulasan<extra></extra>"))
    fig.update_yaxes(title="Jumlah ulasan", range=[0, c.max() * 1.2]); fig.update_xaxes(title="Rating")
    return style(fig, height=330)


PREP_BINS = [0, 10, 15, 20, 999]
PREP_LABELS = ["< 10 mnt", "10-15 mnt", "15-20 mnt", "> 20 mnt"]


def fig_rating_by_prep(F):
    d = F.fb.merge(F.oc[["order_id", "prep_minutes"]], on="order_id")
    if d.empty: return empty_fig()
    d["kelompok"] = pd.cut(d.prep_minutes, PREP_BINS, labels=PREP_LABELS, right=False)
    g = d.groupby("kelompok", observed=False).agg(r=("rating", "mean"), n=("rating", "count")).reset_index()
    fig = go.Figure(go.Bar(x=g.kelompok.astype(str), y=g.r,
                           marker_color=[BRAND["muted"], BRAND["muted"], BRAND["primary"], BRAND["primary"]],
                           text=[f"{v:.2f}".replace(".", ",") if n else "-" for v, n in zip(g.r, g.n)], textposition="outside",
                           customdata=g.n, hovertemplate="%{x}<br>Rating rata-rata %{y:.2f}<br>%{customdata} ulasan<extra></extra>"))
    fig.update_yaxes(title="Rating rata-rata (1-5)", range=[1, 5.3]); fig.update_xaxes(title="Waktu persiapan pesanan")
    return style(fig, height=330)


def fig_top_areas(F, n=10):
    g = F.o.merge(F.D.areas, on="area_id").groupby("area_name").agg(n=("order_id", "count")).n.sort_values().tail(n)
    if g.empty: return empty_fig()
    fig = go.Figure(go.Bar(y=g.index, x=g.values, orientation="h", marker_color=BRAND["muted"], text=[thousands(v) for v in g.values],
                           textposition="outside", hovertemplate="%{y}: %{x} pesanan<extra></extra>"))
    fig.update_xaxes(title="Jumlah pesanan", range=[0, g.max() * 1.2])
    return style(fig, height=380)


def fig_payment(F):
    g = F.oc.payment_method.value_counts().sort_values()
    if g.empty: return empty_fig()
    share = g / g.sum() * 100
    fig = go.Figure(go.Bar(y=g.index, x=g.values, orientation="h",
                           marker_color=[BRAND["grid"] if i == "Tidak diketahui" else BRAND["neutral"] for i in g.index],
                           text=[f"{thousands(v)} ({pct(s, 0)})" for v, s in zip(g.values, share)], textposition="outside",
                           hovertemplate="%{y}: %{x} pesanan<extra></extra>"))
    fig.update_xaxes(title="Jumlah pesanan", range=[0, g.max() * 1.35])
    return style(fig, height=330)


def top_comments(F, sort="Paling sering", n=8) -> pd.DataFrame:
    d = F.fb[F.fb.comment.notna() & (F.fb.comment.astype(str).str.strip() != "")]
    g = d.groupby("comment").agg(jumlah=("rating", "count"), rating=("rating", "mean"))
    if sort == "Rating terendah":
        return g.sort_values(["rating", "jumlah"], ascending=[True, False]).head(n)
    return g.sort_values("jumlah", ascending=False).head(n)


# -------------------------------------------------------- modul Branches
def branch_scorecard(F: Filtered) -> pd.DataFrame:
    rows = []
    for bid in F.branch_ids:
        sub = apply_filters(F.D, F.d0, F.d1, [bid], F.cats)
        if sub.empty:
            continue
        k = compute_kpis(sub)
        rows.append(dict(cabang=SHORT[bid], pendapatan=k["revenue"], pesanan=k["orders"],
                         aov=sub.oc.net_sales.mean(), margin=k["margin"], prep=k["prep"], terlambat=k["delayed"],
                         rating=sub.fb.rating.mean(), okupansi=k["occupancy"], pemborosan=k["waste"]))
    return pd.DataFrame(rows)


def fig_branch_weekday(F):
    d = F.oc.groupby(["cabang", "hari", "date"]).size().groupby(["cabang", "hari"]).mean().reset_index(name="n")
    if d.empty: return empty_fig()
    fig = go.Figure()
    for c in [x for x in BR_COLOR if x in d.cabang.unique()]:
        s = d[d.cabang == c].set_index("hari").reindex(HARI_URUT)
        fig.add_trace(go.Scatter(x=s.index, y=s.n, name=c, mode="lines+markers",
                                 line=dict(color=BR_COLOR[c], dash=BR_DASH[c], width=2.4), marker=dict(size=7),
                                 hovertemplate="%{x}<br>%{y:.1f} pesanan/hari<extra>" + c + "</extra>"))
    fig.update_yaxes(title="Rata-rata pesanan per hari"); fig.update_xaxes(title="Hari")
    return style(fig, height=360, legend_top=True)


def fig_branch_hour(F):
    d = F.oc.groupby(["cabang", "hour"]).size().div(F.n_days).reset_index(name="n")
    if d.empty: return empty_fig()
    fig = go.Figure()
    for x0 in (12, 18):
        fig.add_vrect(x0=x0 - .5, x1=x0 + 1.5, fillcolor=BRAND["grid"], opacity=.45, line_width=0, layer="below")
    for c in [x for x in BR_COLOR if x in d.cabang.unique()]:
        s = d[d.cabang == c]
        fig.add_trace(go.Scatter(x=s.hour, y=s.n, name=c, mode="lines",
                                 line=dict(color=BR_COLOR[c], dash=BR_DASH[c], width=2.4),
                                 hovertemplate="Pukul %{x}.00<br>%{y:.1f} pesanan/hari<extra>" + c + "</extra>"))
    fig.update_yaxes(title="Rata-rata pesanan per hari"); fig.update_xaxes(title="Jam (area abu = jam sibuk)", dtick=1)
    return style(fig, height=360, legend_top=True)


def fig_branch_aov(F):
    g = F.oc.groupby(["cabang", "order_type"]).net_sales.mean().div(1000).reset_index(name="v")
    if g.empty: return empty_fig()
    fig = go.Figure()
    for t in [x for x in MIX_COLOR if x in g.order_type.unique()]:
        s = g[g.order_type == t]
        fig.add_trace(go.Bar(x=s.cabang, y=s.v, name=t, marker_color=MIX_COLOR[t], text=[f"{v:.0f}" for v in s.v],
                             textposition="outside", hovertemplate="%{x}<br>" + t + ": Rp%{y:.0f} ribu<extra></extra>"))
    fig.update_layout(barmode="group"); fig.update_yaxes(title="Nilai pesanan rata-rata (ribu Rp)", range=[0, g.v.max() * 1.2])
    return style(fig, height=360, legend_top=True)


# ----------------------------------------- grafik jam lingkar (pengganti heatmap)
JAM = list(range(10, 22))                       # jam operasional 10.00-21.59
JAM_LABEL = [f"{h:02d}.00" for h in JAM]


def clock_fig(values, colors, hover, center_top, center_mid, center_bot, ref=None, ref_label="", rmax=None, suffix=""):
    """Diagram jam dinding: satu batang per jam, 12.00 di atas, searah jarum jam.
    values: Series berindeks jam (10-21). ref: lingkaran putus-putus untuk target."""
    r = values.reindex(JAM).fillna(0)
    fig = go.Figure(go.Barpolar(theta=JAM_LABEL, r=r.values, marker=dict(color=colors, line=dict(color="#FFFFFF", width=2)),
                                customdata=np.c_[r.values], hovertemplate="Pukul %{theta}<br>" + hover + "<extra></extra>",
                                name="nilai", showlegend=False))
    if ref is not None:
        fig.add_trace(go.Scatterpolar(theta=JAM_LABEL + JAM_LABEL[:1], r=[ref] * 13, mode="lines", name=ref_label,
                                      line=dict(color=BRAND["neutral"], dash="dash", width=1.4), hoverinfo="skip"))
    top = rmax if rmax is not None else max(float(r.max()), ref or 0) * 1.08 or 1
    fig.update_layout(
        polar=dict(hole=.34, bgcolor="#FFFFFF",
                   angularaxis=dict(type="category", categoryorder="array", categoryarray=JAM_LABEL,
                                    direction="clockwise", rotation=150, tickfont=dict(size=11, color=BRAND["neutral"]),
                                    gridcolor=BRAND["grid"], linecolor=BRAND["grid"]),
                   radialaxis=dict(range=[0, top], showline=False, gridcolor=BRAND["grid"], showticklabels=False,
                                   nticks=4, ticksuffix=suffix)),  # nilai lewat hover + angka di tengah
        showlegend=ref is not None, legend=dict(orientation="h", y=-0.06, x=.5, xanchor="center"),
        annotations=[dict(text=f"<span style='font-size:10px;color:#6B655C'>{center_top}</span><br><b>{center_mid}</b><br>"
                               f"<span style='font-size:10px;color:#6B655C'>{center_bot}</span>",
                          x=.5, y=.5 if ref is None else .53, xref="paper", yref="paper", showarrow=False,
                          font=dict(size=17, family=FONT_BODY, color=BRAND["neutral"]))])
    fig = style(fig, height=440)
    fig.update_layout(margin=dict(l=30, r=30, t=30, b=30 if ref is None else 50), separators=",.")
    return fig


def _scale_colors(v):
    """Warna berurutan krem -> emas -> maroon sesuai nilai relatif (untuk jumlah pesanan)."""
    hi = v.max() or 1
    out = []
    for x in v:
        t = x / hi
        out.append("#F0C9A5" if t < .45 else BRAND["secondary"] if t < .8 else BRAND["primary"])
    return out


def fig_orders_clock(F, mode="Semua hari"):
    d = F.oc
    if mode == "Hari kerja":
        d = d[~d.is_weekend]
    elif mode == "Akhir pekan":
        d = d[d.is_weekend]
    if d.empty: return empty_fig("Tidak ada pesanan pada pilihan hari ini")
    n_days = d.date.nunique()
    v = d.groupby("hour").size().reindex(JAM, fill_value=0) / n_days
    pk = v.idxmax()
    return clock_fig(v, _scale_colors(v.reindex(JAM).fillna(0)), "%{r:.1f} pesanan per hari",
                     "jam tersibuk", f"{pk:02d}.00", f"{num(v.max())} pesanan/hari")


def fig_delay_clock(F, cabang="Semua cabang"):
    d = F.oc if cabang == "Semua cabang" else F.oc[F.oc.cabang == cabang]
    if d.empty: return empty_fig()
    g = d.groupby("hour").agg(p=("is_delayed", "mean"), n=("order_id", "count")).reindex(JAM)
    v = (g.p * 100).fillna(0)
    cols = [BRAND["primary"] if x > 20 else BRAND["secondary"] if x >= 10 else BRAND["muted"] for x in v]
    return clock_fig(v, cols, "%{r:.1f}% pesanan terlambat", "terlambat", pct(d.is_delayed.mean() * 100),
                     "rata-rata", ref=10, ref_label="target < 10%", rmax=max(40, v.max() * 1.1), suffix="%")


def fig_occ_clock(F, cabang="Semua cabang"):
    if F.occ.empty: return empty_fig()
    inv = {v: k for k, v in SHORT.items()}
    ids = F.branch_ids if cabang == "Semua cabang" else [inv[cabang]]
    occ = F.occ[F.occ.branch_id.isin(ids)]
    tables = F.D.branches[F.D.branches.branch_id.isin(ids)].total_tables.sum()
    cap = tables * 60 * F.n_days
    v = (occ.groupby("hour").minutes.sum().reindex(JAM, fill_value=0) / cap * 100) if cap else pd.Series(0, index=JAM)
    cols = [BRAND["success"] if x >= 25 else BRAND["muted"] for x in v]
    avg = occ.minutes.sum() / (tables * 12 * 60 * F.n_days) * 100 if tables else np.nan
    return clock_fig(v, cols, "Okupansi %{r:.1f}%", "okupansi", pct(avg), "rata-rata harian",
                     ref=25, ref_label="target 25%", rmax=max(45, v.max() * 1.1), suffix="%")


# ------------------------------------------------------------ tema gelap untuk grafik Plotly
DARK = dict(ink="#F2ECE3", text2="#B9AFA3", line="#3A3234", card="#221D1E", series="#D8CEC1", fill="#4A4143")
_COLOR_PATHS = ("marker.color", "marker.colors", "marker.line.color", "line.color", "fillcolor", "textfont.color")


def dark_swap(c):
    """Petakan warna yang hilang di latar gelap: charcoal -> krem muda, putih -> warna kartu, garis kisi -> abu gelap."""
    if isinstance(c, str):
        u = c.upper()
        if u == BRAND["neutral"].upper():
            return DARK["series"]
        if u in ("#FFFFFF", "#FFF", "WHITE"):
            return DARK["card"]
        if u == BRAND["grid"].upper():
            return DARK["fill"]
        return c
    if isinstance(c, (list, tuple, np.ndarray)):
        return [dark_swap(x) for x in c]
    return c


def _get(obj, path):
    for part in path.split("."):
        try:
            obj = obj[part]
        except (KeyError, ValueError, TypeError, AttributeError):
            return None
        if obj is None:
            return None
    return obj


def _set(obj, path, val):
    d = val
    for part in reversed(path.split(".")):
        d = {part: d}
    try:
        obj.update(d)
    except (ValueError, TypeError):
        pass


def theme_fig(fig):
    """Ubah grafik (dibuat untuk tema terang) agar terbaca di tema gelap. Data tidak berubah, hanya warna."""
    k = DARK
    for tr in fig.data:
        for path in _COLOR_PATHS:
            val = _get(tr, path)
            if val is None:
                continue
            new = dark_swap(val)
            if (list(new) if isinstance(new, (list, tuple)) else new) != (list(val) if isinstance(val, (list, tuple, np.ndarray)) else val):
                _set(tr, path, new)
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color=k["ink"]), title_font_color=k["ink"],
                      legend=dict(font=dict(color=k["ink"]), bgcolor="rgba(0,0,0,0)"),
                      hoverlabel=dict(bgcolor=k["card"], bordercolor=k["line"], font=dict(color=k["ink"])))
    axis = dict(gridcolor=k["line"], linecolor=k["text2"], zerolinecolor=k["line"],
                tickfont=dict(color=k["text2"]), title=dict(font=dict(color=k["text2"])))
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    if any(t.type in ("barpolar", "scatterpolar") for t in fig.data):
        fig.update_layout(polar=dict(bgcolor=k["card"],
                                     angularaxis=dict(gridcolor=k["line"], linecolor=k["line"], tickfont=dict(color=k["ink"])),
                                     radialaxis=dict(gridcolor=k["line"])))
    for sh in fig.layout.shapes or ():
        if sh.line is not None and isinstance(sh.line.color, str) and sh.line.color.upper() == BRAND["neutral"].upper():
            sh.line.color = k["text2"]
        if isinstance(sh.fillcolor, str) and sh.fillcolor.upper() == BRAND["grid"].upper():
            sh.fillcolor = k["fill"]
    for an in fig.layout.annotations or ():
        if an.font.color in (None, BRAND["neutral"]):
            an.font.color = k["ink"]
        if an.text:
            an.text = an.text.replace("#6B655C", k["text2"])
    if fig.layout.coloraxis.colorbar is not None:
        fig.update_coloraxes(colorbar=dict(tickfont=dict(color=k["text2"]), title=dict(font=dict(color=k["text2"]))))
    if any(t.type in ("scattermap", "scattermapbox") for t in fig.data):
        fig.update_layout(map_style="carto-darkmatter")
    return fig
