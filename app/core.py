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
HEAT = [[0, "#FBF3E8"], [0.35, "#F0C9A5"], [0.65, BRAND["secondary"]], [1, BRAND["primary"]]]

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


def fig_rev_trend(F):
    d = F.it.groupby(["date", "cabang"]).net_line.sum().reset_index()
    if d.empty: return empty_fig()
    fig = go.Figure()
    for c in [x for x in BR_COLOR if x in d.cabang.unique()]:
        s = d[d.cabang == c]
        fig.add_trace(go.Scatter(x=s.date, y=s.net_line / 1e6, name=c, mode="lines",
                                 line=dict(color=BR_COLOR[c], dash=BR_DASH[c], width=2.4),
                                 hovertemplate="%{x|%a, %d %b}<br>Rp%{y:.1f} juta<extra>" + c + "</extra>"))
    fig.update_yaxes(title="Pendapatan bersih (juta Rp)")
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
    cols = {"Dine-in": BRAND["neutral"], "Takeaway": BRAND["muted"], "Delivery": "#C9B79C"}
    fig = px.bar(d, x="cabang", y="n", color="order_type", barmode="group", color_discrete_map=cols,
                 labels={"n": "Jumlah pesanan", "cabang": "", "order_type": "Jenis"})
    fig.update_layout(legend_title_text="")
    return style(fig, "Jenis pesanan per cabang", legend_top=True)


def fig_orders_heat(F):
    p = F.oc.pivot_table(index="hour", columns="hari", values="order_id", aggfunc="count").reindex(columns=HARI_URUT)
    if p.empty: return empty_fig()
    fig = go.Figure(go.Heatmap(z=p.values, x=p.columns, y=p.index, colorscale=HEAT, texttemplate="%{z:.0f}",
                               colorbar=dict(title="Pesanan"), hovertemplate="%{x}, pukul %{y}.00<br>%{z} pesanan<extra></extra>"))
    fig.update_yaxes(title="Jam", autorange="reversed", dtick=1)
    return style(fig, "Jumlah pesanan per jam dan hari", height=460)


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


def fig_delay_heat(F):
    p = F.oc.pivot_table(index="hour", columns="hari", values="is_delayed", aggfunc="mean").reindex(columns=HARI_URUT) * 100
    if p.empty: return empty_fig()
    fig = go.Figure(go.Heatmap(z=p.values, x=p.columns, y=p.index, colorscale=HEAT, zmin=0, zmax=max(40, np.nanmax(p.values)),
                               texttemplate="%{z:.0f}", colorbar=dict(title="% terlambat"),
                               hovertemplate="%{x}, pukul %{y}.00<br>%{z:.1f}% terlambat<extra></extra>"))
    fig.update_yaxes(title="Jam", autorange="reversed", dtick=1)
    return style(fig, "Persentase pesanan terlambat per jam dan hari", height=460)


def fig_delay_branch(F):
    g = F.oc.groupby("cabang").is_delayed.mean().mul(100).reset_index(name="p")
    if g.empty: return empty_fig()
    fig = go.Figure(go.Bar(x=g.cabang, y=g.p, marker_color=[BRAND["primary"] if v >= 10 else BRAND["muted"] for v in g.p],
                           text=[pct(v) for v in g.p], textposition="outside"))
    fig.add_hline(y=10, line_dash="dash", line_color=BRAND["neutral"], annotation_text="target < 10%")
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
    fig.add_trace(go.Scatter(x=d.date, y=d.stock, name="Stok akhir (kg)", mode="lines", line=dict(color=BRAND["neutral"], width=2.4)))
    fig.add_trace(go.Scatter(x=d.date, y=d.reorder, name="Level pesan ulang (kg)", mode="lines",
                             line=dict(color=BRAND["primary"], dash="dash", width=2)))
    fig.add_trace(go.Bar(x=d.date, y=d.used, name="Pemakaian harian (kg)", marker_color=BRAND["grid"], opacity=.9))
    fig.update_yaxes(title="kg")
    return style(fig, f"Stok {item_name} (jumlah cabang terpilih)", legend_top=True)


def fig_margin_bar(F):
    m = F.D.menu[F.D.menu.category.isin(F.cats)].sort_values("margin_pct")
    if m.empty: return empty_fig()
    fig = go.Figure(go.Bar(y=m.menu_name, x=m.margin_pct, orientation="h",
                           marker_color=[BRAND["primary"] if v else BRAND["muted"] for v in m.is_low_margin],
                           text=[pct(v) for v in m.margin_pct], textposition="outside",
                           hovertemplate="%{y}<br>Margin %{x:.1f}%<extra></extra>"))
    fig.add_vline(x=25, line_dash="dash", line_color=BRAND["neutral"], annotation_text="25%")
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


def fig_occ_heat(F):
    if F.occ.empty: return empty_fig()
    cap = F.D.branches.set_index("branch_id").total_tables * 60 * F.n_days
    p = F.occ.groupby(["branch_id", "hour"]).minutes.sum().unstack(0)
    p = p.div(cap.reindex(p.columns), axis=1) * 100
    p.columns = [SHORT[c] for c in p.columns]
    fig = go.Figure(go.Heatmap(z=p.T.values, x=p.index, y=p.columns, colorscale=HEAT, texttemplate="%{z:.0f}",
                               colorbar=dict(title="Okupansi %"), hovertemplate="%{y}, pukul %{x}.00<br>%{z:.1f}%<extra></extra>"))
    fig.update_xaxes(title="Jam", dtick=1)
    return style(fig, "Okupansi meja per jam dan cabang", height=300)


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
    fig = px.bar(d, x="table_id", y="n", color="cabang", color_discrete_map=BR_COLOR,
                 labels={"n": "Jumlah pesanan dine-in", "table_id": "Meja", "cabang": "Cabang"})
    return style(fig, "Pemakaian tiap meja", legend_top=True)
