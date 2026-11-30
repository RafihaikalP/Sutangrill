"""build_notebook.py - menyusun notebooks/02_visualisasi_sutangrill.ipynb dari sel-sel di bawah."""
import nbformat as nbf
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip("\n")))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip("\n")))

md("""
# SutanGrill - Notebook Visualisasi Data
**Mata kuliah:** Visualisasi Data (DIF61143) | **Data:** `data/clean/` (1-31 Oktober 2026, 3 cabang di Padang)

Notebook ini menjawab pertanyaan bisnis PB-01 sampai PB-12 (Bab I.5) dengan 2 visualisasi kualitatif,
8 visualisasi kuantitatif, dan 1 visualisasi geografis. Warna mengikuti design token SutanGrill
(`src/brand.py`): **maroon dan emas hanya dipakai untuk menyorot**, sedangkan warna dasar grafik adalah abu hangat.

| Kode | Jenis | Visualisasi | Menjawab |
|---|---|---|---|
| K1 | Kualitatif | Word cloud ulasan pelanggan | PB-12 |
| K2 | Kualitatif | Diagram alur proses pesanan (berisi data) | PB-04 |
| V1 | Kuantitatif | Histogram dan KDE waktu persiapan | PB-04 |
| V2 | Kuantitatif | Box plot waktu persiapan per stasiun | PB-05 |
| V3 | Kuantitatif | Jam lingkar persentase pesanan terlambat per jam, per cabang | PB-03, PB-04 |
| V4 | Kuantitatif | Bar chart margin per menu | PB-09 |
| V5 | Kuantitatif | Scatter plot harga vs margin | PB-10 |
| V6 | Kuantitatif | Line chart pendapatan harian per cabang (Plotly) | PB-01, PB-02 |
| V7 | Kuantitatif | Bar chart pemborosan dan stok tidak cukup | PB-07, PB-08 |
| V8 | Kuantitatif | Jam lingkar okupansi meja per jam, per cabang | PB-06 |
| G1 | Geografis | Peta asal pelanggan (Plotly) | PB-11 |
""")

code('''
import sys, warnings
warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from scipy.stats import gaussian_kde
from IPython.display import Markdown, display

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
from brand import BRAND

DATA, FIG = ROOT / "data" / "clean", ROOT / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

mpl.rcParams.update({
    "figure.facecolor": BRAND["bg"], "axes.facecolor": BRAND["bg"], "savefig.facecolor": BRAND["bg"],
    "axes.edgecolor": BRAND["muted"], "axes.labelcolor": BRAND["neutral"], "text.color": BRAND["neutral"],
    "xtick.color": BRAND["neutral"], "ytick.color": BRAND["neutral"],
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": BRAND["grid"], "grid.linewidth": 0.8, "axes.axisbelow": True,
    "font.size": 11, "axes.titlesize": 14, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "figure.dpi": 110,
})
# Font brand (Fraunces / Plus Jakarta Sans) dipakai di dashboard web; di notebook memakai font bawaan Matplotlib.

def idr(x):  return "Rp" + f"{x:,.0f}".replace(",", ".")
def pct(x, d=1): return f"{x:.{d}f}%".replace(".", ",")
def num(x, d=1): return f"{x:.{d}f}".replace(".", ",")
def save(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=200, bbox_inches="tight")
    print("tersimpan:", f"reports/figures/{name}.png")
def insight(text): display(Markdown(text))

JAM = list(range(10, 22))  # jam operasional 10.00-21.59

def jam_lingkar(ax, values, colors, ref, ref_label, big, small, title, rmax, label_min=None):
    """Diagram jam dinding: 12.00 di atas, searah jarum jam, satu batang per jam (dipakai V3 dan V8)."""
    v = values.reindex(JAM).fillna(0)
    hole = rmax * 0.42
    th = np.deg2rad([((h - 12) % 12) * 30 for h in JAM])
    ax.set_theta_zero_location("N"); ax.set_theta_direction(-1)
    ax.bar(th, v.values, width=np.deg2rad(26), bottom=hole, color=colors, edgecolor="#FFFFFF", linewidth=1.5, zorder=3)
    ring = np.linspace(0, 2 * np.pi, 240)
    ax.plot(ring, [hole + ref] * len(ring), ls="--", lw=1.3, color=BRAND["neutral"], zorder=4)
    for t, h, x in zip(th, JAM, v.values):
        if label_min is not None and x >= label_min:
            ax.text(t, hole + x + rmax * 0.07, pct(x, 0), ha="center", va="center", fontsize=8.5, fontweight="bold", zorder=5)
    ax.set_xticks(th); ax.set_xticklabels([f"{h:02d}.00" for h in JAM], fontsize=8.5)
    ax.set_yticks([]); ax.set_ylim(0, hole + rmax * 1.12)
    ax.spines["polar"].set_visible(False); ax.grid(color=BRAND["grid"], lw=0.8)
    ax.set_facecolor("#FFFFFF")
    ax.text(0, 0, big, ha="center", va="center", fontsize=15, fontweight="bold", zorder=6)
    ax.text(np.pi, hole * 0.38, small, ha="center", va="center", fontsize=8, color="#6B655C", zorder=6)
    ax.set_title(title, loc="center", fontsize=12, pad=14)
''')

md("## 1. Memuat dan Menggabungkan Data")
code('''
orders = pd.read_csv(DATA / "orders.csv", parse_dates=["order_datetime"])
items  = pd.read_csv(DATA / "order_items.csv")
menu   = pd.read_csv(DATA / "menu_cost.csv")
br     = pd.read_csv(DATA / "branches.csv")
areas  = pd.read_csv(DATA / "areas.csv")
fb     = pd.read_csv(DATA / "feedback.csv")
inv    = pd.read_csv(DATA / "inventory.csv")
ing    = pd.read_csv(DATA / "ingredients.csv")

SHORT = {"B01": "Khatib Sulaiman", "B02": "Limau Manis", "B03": "Pondok"}
HARI = {"Monday": "Senin", "Tuesday": "Selasa", "Wednesday": "Rabu", "Thursday": "Kamis",
        "Friday": "Jumat", "Saturday": "Sabtu", "Sunday": "Minggu"}
HARI_URUT = list(HARI.values())
orders["cabang"] = orders.branch_id.map(SHORT)
orders["hari"] = orders.day_name.map(HARI)
orders["date"] = pd.to_datetime(orders["date"])
it = items.merge(menu[["menu_id", "menu_name", "category", "station", "margin_pct", "is_low_margin"]], on="menu_id")
it = it.merge(orders[["order_id", "branch_id", "cabang", "order_datetime"]], on="order_id")
fbo = fb.merge(orders[["order_id", "is_delayed", "prep_minutes", "cabang"]], on="order_id")
print(f"orders {len(orders):,} | order_items {len(items):,} | inventory {len(inv):,} | feedback {len(fb):,}")
''')

# ------------------------------------------------------------------ K1
md("""
## 2. Visualisasi Kualitatif
### K1. Word Cloud Ulasan Pelanggan
**Pertanyaan bisnis (PB-12):** apa pujian dan keluhan utama pelanggan, dan apakah keluhan berkaitan dengan keterlambatan?  

**Alasan memilih word cloud:** data ulasan berupa teks bebas sehingga tidak dapat dihitung langsung. Word cloud memberi gambaran cepat tema dominan.
Ulasan dipisah menjadi dua panel (rating 4-5 dan rating 1-3) dengan **judul yang menjelaskan isinya**, sehingga tidak bergantung pada warna saja.
""")
code('''
from wordcloud import WordCloud
STOP = {"dan", "yang", "di", "untuk", "dengan", "dari", "ini", "itu", "saat", "pada", "juga", "ke", "nya", "sudah", "agak", "fast", "casual", "ukuran", "pesanan", "makan", "menu"}
txt = fb.dropna(subset=["comment"])
praise = " ".join(txt[txt.rating >= 4].comment)
compl  = " ".join(txt[txt.rating <= 3].comment)

def cloud(text, colors):
    pick = lambda *a, **k: colors[np.random.randint(len(colors))]
    return WordCloud(width=900, height=520, background_color=BRAND["bg"], stopwords=STOP, collocations=False,
                     color_func=pick, max_words=60, random_state=7, prefer_horizontal=0.9).generate(text)

np.random.seed(7)
fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
for ax, text, cols, ttl in [
    (axes[0], praise, [BRAND["success"], BRAND["neutral"], "#4F8A5F"], f"Pujian (rating 4-5), n={int((txt.rating>=4).sum())}"),
    (axes[1], compl,  [BRAND["primary"], BRAND["neutral"], "#B8453F"],  f"Keluhan (rating 1-3), n={int((txt.rating<=3).sum())}")]:
    ax.imshow(cloud(text, cols), interpolation="bilinear"); ax.axis("off"); ax.set_title(ttl, loc="left")
fig.suptitle("Apa yang dipuji dan dikeluhkan pelanggan SutanGrill", x=0.01, ha="left", fontsize=15, fontweight="bold")
plt.tight_layout(); save(fig, "K1_wordcloud_ulasan"); plt.show()
''')
code('''
top_c = txt[txt.rating <= 3].comment.value_counts().head(5)
slow_kw = txt[txt.rating <= 3].comment.str.contains("lama|antre|menunggu|dingin|kewalahan|antrean|ramai", case=False).mean() * 100
rt_d, rt_o = fbo[fbo.is_delayed].rating.mean(), fbo[~fbo.is_delayed].rating.mean()
insight(f"""
**Insight:** {pct(slow_kw,0)} ulasan berating 1-3 membahas kecepatan layanan (lama, antre, dingin, dapur kewalahan).
Rating rata-rata pesanan terlambat **{num(rt_d,2)}** dibanding **{num(rt_o,2)}** pada pesanan tepat waktu.
Pujian berpusat pada rasa (rendang, sambal ijo, teh talua) dan harga yang bersahabat.

**Aksi:** prioritaskan perbaikan kecepatan dapur pada jam sibuk; pertahankan cita rasa Minang sebagai pembeda.

Keluhan terbanyak: {"; ".join(f'"{k}" ({v}x)' for k, v in top_c.items())}.
""")
''')

# ------------------------------------------------------------------ K2
md("""
### K2. Diagram Alur Proses Pesanan hingga Umpan Balik
**Pertanyaan bisnis (PB-04):** di tahap mana proses pesanan menjadi hambatan?  

**Alasan:** diagram alur memperlihatkan urutan proses dan lokasi masalah. Setiap kotak diberi angka dari data agar diagram bukan sekadar ilustrasi;
tahap yang bermasalah diberi **garis tebal maroon dan label "HAMBATAN"** (tidak hanya warna).
""")
code('''
n = len(orders)
mix = orders.order_type.value_counts(normalize=True) * 100
pay = orders.payment_method.value_counts(normalize=True) * 100
st = it.drop_duplicates("line_id").station.value_counts(normalize=True) * 100
steps = [
    ("1. Pesanan masuk",   f"{n:,}".replace(",", ".") + " pesanan\\nDine-in " + pct(mix['Dine-in'],0) + "\\nTakeaway " + pct(mix['Takeaway'],0) + "\\nDelivery " + pct(mix['Delivery'],0), False),
    ("2. Pencatatan kasir", "Subtotal, diskon,\\npajak 10%\\nRata-rata nilai\\nRp" + f"{orders.net_sales.mean():,.0f}".replace(",", "."), False),
    ("3. Tiket ke dapur",  "Grill " + pct(st.get('Grill',0),0) + " item\\nBar " + pct(st.get('Bar',0),0) + "\\nFry/Kitchen/Cold\\n" + pct(100-st.get('Grill',0)-st.get('Bar',0),0), False),
    ("4. Persiapan",       "Median " + num(orders.prep_minutes.median()) + " menit\\n" + pct(orders.is_delayed.mean()*100,1) + " pesanan\\nlebih dari 15 menit\\n(jam sibuk " + pct(orders[orders.is_peak].is_delayed.mean()*100,1) + ")", True),
    ("5. Penyajian & bayar","QRIS " + pct(pay.get('QRIS',0),0) + "\\nE-Wallet " + pct(pay.get('E-Wallet',0),0) + "\\nTunai " + pct(pay.get('Tunai',0),0), False),
    ("6. Umpan balik",     "Rating rata-rata\\n" + num(fb.rating.mean(),2) + " (n=" + str(len(fb)) + ")\\nTerlambat: " + num(fbo[fbo.is_delayed].rating.mean(),2), False),
]
fig, ax = plt.subplots(figsize=(14, 3.9)); ax.axis("off"); ax.set_xlim(0, 14); ax.set_ylim(0, 3.9)
w, h, gap = 1.95, 2.55, 0.33
for i, (ttl, body, bad) in enumerate(steps):
    x = 0.15 + i * (w + gap)
    ax.add_patch(FancyBboxPatch((x, 0.55), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                 fc="#FFFFFF", ec=BRAND["primary"] if bad else BRAND["neutral"], lw=3.2 if bad else 1.4))
    ax.text(x + w/2, 2.78, ttl, ha="center", va="center", fontweight="bold", fontsize=10.5,
            color=BRAND["primary"] if bad else BRAND["neutral"])
    ax.text(x + w/2, 1.72, body, ha="center", va="center", fontsize=9.3, linespacing=1.35)
    if bad:
        ax.text(x + w/2, 0.28, "HAMBATAN", ha="center", fontsize=10, fontweight="bold", color=BRAND["primary"])
    if i < len(steps) - 1:
        ax.annotate("", xy=(x + w + gap - 0.03, 1.82), xytext=(x + w + 0.03, 1.82),
                    arrowprops=dict(arrowstyle="-|>", color=BRAND["neutral"], lw=1.6))
ax.set_title("Alur pesanan SutanGrill: hambatan ada pada tahap persiapan di dapur", loc="left", pad=4)
save(fig, "K2_alur_proses_pesanan"); plt.show()
''')
code('''
insight(f"""
**Insight:** tahap 1-3 dan 5 berjalan stabil, sedangkan tahap **persiapan** menjadi hambatan: {pct(orders.is_delayed.mean()*100)} pesanan melewati 15 menit
dan angkanya naik menjadi {pct(orders[orders.is_peak].is_delayed.mean()*100)} pada jam sibuk. Dampaknya terlihat pada tahap umpan balik (rating lebih rendah untuk pesanan terlambat).

**Aksi:** fokuskan perbaikan pada stasiun grill dan jadwal staf jam sibuk (lihat V2 dan V3).
""")
''')

# ------------------------------------------------------------------ V1
md("""
## 3. Visualisasi Kuantitatif
### V1. Histogram dan KDE Waktu Persiapan
**Pertanyaan bisnis (PB-04):** seberapa sering pesanan melewati batas 15 menit?  
**Alasan:** histogram dipilih karena `prep_minutes` adalah variabel numerik kontinu dan yang ditanyakan adalah bentuk sebarannya;
KDE memperhalus bentuk, garis ambang memudahkan membaca porsi yang terlambat.
""")
code('''
x = orders.prep_minutes.dropna()
counts, edges = np.histogram(x, bins=np.arange(0, x.max() + 1, 1))
centers = (edges[:-1] + edges[1:]) / 2
fig, ax = plt.subplots(figsize=(10, 5))
ax.bar(centers, counts, width=0.92, color=[BRAND["primary"] if c > 15 else BRAND["muted"] for c in centers])
kde = gaussian_kde(x); xs = np.linspace(0, x.max(), 300)
ax.plot(xs, kde(xs) * len(x), color=BRAND["neutral"], lw=2)
ax.axvline(15, color=BRAND["neutral"], ls="--", lw=1.6)
ax.text(15.4, counts.max() * 0.92, f"Batas 15 menit\\n{pct(orders.is_delayed.mean()*100)} pesanan melewati batas", va="top", fontweight="bold")
ax.set_xlabel("Waktu persiapan per pesanan (menit)"); ax.set_ylabel("Jumlah pesanan")
ax.set_title("Sebagian besar pesanan selesai di bawah 15 menit, tetapi ekor kanan panjang")
plt.tight_layout(); save(fig, "V1_histogram_waktu_persiapan"); plt.show()
''')
code('''
insight(f"""
**Insight:** median waktu persiapan **{num(x.median())} menit**, persentil ke-95 **{num(x.quantile(.95))} menit**; sebaran miring ke kanan.
**{pct(orders.is_delayed.mean()*100)}** pesanan ({str(int(orders.is_delayed.sum())).replace(",", ".")} pesanan) melewati 15 menit, di atas target di bawah 10%.

**Aksi:** target operasional cukup ditetapkan pada persentil ke-90 agar fokus pada ekor sebaran, bukan rata-rata.
""")
''')

# ------------------------------------------------------------------ V2
md("""
### V2. Box Plot Waktu Persiapan per Stasiun Dapur
**Pertanyaan bisnis (PB-05):** stasiun mana yang paling lambat dan seberapa bervariasi waktunya?  
**Alasan:** box plot membandingkan sebaran antar kategori sekaligus menampilkan median, kuartil, dan pencilan, lebih informatif daripada bar rata-rata.
""")
code('''
order_st = it.groupby("station").item_prep_min.median().sort_values(ascending=False).index.tolist()
fig, ax = plt.subplots(figsize=(9.5, 5))
pal = {s: (BRAND["primary"] if s == order_st[0] else BRAND["muted"]) for s in order_st}
sns.boxplot(data=it, x="station", y="item_prep_min", order=order_st, palette=pal, hue="station", legend=False,
            linecolor=BRAND["neutral"], fliersize=2.5, width=0.6, ax=ax)
ax.axhline(15, color=BRAND["neutral"], ls="--", lw=1.2); ax.text(len(order_st) - 0.5, 15.4, "batas 15 menit", ha="right", fontsize=9)
ax.set_xlabel("Stasiun dapur"); ax.set_ylabel("Waktu persiapan item (menit)")
ax.set_title(f"Stasiun {order_st[0]} paling lambat dibanding stasiun lain")
plt.tight_layout(); save(fig, "V2_boxplot_stasiun"); plt.show()
''')
code('''
med = it.groupby("station").item_prep_min.median().sort_values(ascending=False)
iqr = it.groupby("station").item_prep_min.agg(lambda s: s.quantile(.75) - s.quantile(.25))
insight(f"""
**Insight:** stasiun **{med.index[0]}** memiliki median {num(med.iloc[0])} menit dan IQR {num(iqr[med.index[0]])} menit,
jauh di atas stasiun {med.index[-1]} (median {num(med.iloc[-1])} menit). Item grill (steak dan bowl panggang) menjadi sumber utama keterlambatan.

**Aksi:** tambah kapasitas atau staf pada stasiun grill dan pra-olah bumbu agar waktu panggang berkurang.
""")
''')

# ------------------------------------------------------------------ V3
md("""
### V3. Jam Lingkar Persentase Pesanan Terlambat per Jam dan Cabang
**Pertanyaan bisnis (PB-03, PB-04):** pada jam berapa dan di cabang mana keterlambatan terjadi?  
**Alasan:** jam operasional bersifat melingkar, sehingga diagram jam dinding (12.00 di atas, searah jarum jam) langsung terbaca sebagai "pukul berapa"
tanpa perlu membaca grid angka seperti heatmap. Tiga panel kecil (satu per cabang) dengan skala sama memudahkan perbandingan antarcabang.
Warna bermakna (maroon > 20%, emas 10-20%, abu < 10%), lingkaran putus-putus adalah target 10%, dan jam di atas 20% diberi label angka
agar tidak hanya bergantung pada warna.
""")
code('''
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
late = orders.groupby(["cabang", "hour"]).agg(p=("is_delayed", "mean"), n=("order_id", "count")).reset_index()
late["p"] *= 100
rmax = max(40, late.p.max() * 1.05)
fig, axes = plt.subplots(1, 3, figsize=(15, 5.6), subplot_kw=dict(projection="polar"))
for ax, c in zip(axes, SHORT.values()):
    v = late[late.cabang == c].set_index("hour").p
    cols = [BRAND["primary"] if x > 20 else BRAND["secondary"] if x >= 10 else BRAND["muted"] for x in v.reindex(JAM).fillna(0)]
    jam_lingkar(ax, v, cols, ref=10, ref_label="target 10%", big=pct(orders[orders.cabang == c].is_delayed.mean() * 100),
                small="terlambat", title=c, rmax=rmax, label_min=20)
fig.legend(handles=[Patch(color=BRAND["primary"], label="> 20% terlambat"), Patch(color=BRAND["secondary"], label="10-20%"),
                    Patch(color=BRAND["muted"], label="< 10%"), Line2D([], [], ls="--", color=BRAND["neutral"], label="target 10%")],
           loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.02))
fig.suptitle("Keterlambatan memuncak pada jam makan siang (12-13) dan makan malam (18-19), terparah di Limau Manis",
             x=0.01, ha="left", fontsize=15, fontweight="bold")
plt.tight_layout(rect=(0, 0.05, 1, 0.97)); save(fig, "V3_jam_lingkar_keterlambatan"); plt.show()
''')
code('''
w_ = late[late.n >= 15].sort_values("p", ascending=False).iloc[0]
hot = late[(late.n >= 10) & (late.p > 20)]
insight(f"""
**Insight:** keterlambatan pada jam sibuk (12-13 dan 18-19) mencapai **{pct(orders[orders.is_peak].is_delayed.mean()*100)}** dibanding
**{pct(orders[~orders.is_peak].is_delayed.mean()*100)}** di luar jam sibuk. Kombinasi terburuk (minimal 15 pesanan): **{w_.cabang} pukul {int(w_.hour)}.00 sebesar {pct(w_.p,0)}**.
Ada {len(hot)} kombinasi cabang-jam di atas 20% (aturan Kitchen Delay Alert), {int((hot.cabang == "Limau Manis").sum())} di antaranya di Limau Manis.

**Aksi:** geser jadwal staf grill ke jam 11.30-14.00 dan 17.30-20.00, dimulai dari cabang dengan batang maroon terbanyak.
""")
''')

# ------------------------------------------------------------------ V4
md("""
### V4. Bar Chart Margin per Menu
**Pertanyaan bisnis (PB-09):** menu mana yang bermargin di bawah 25%?  
**Alasan:** bar horizontal terurut memudahkan membandingkan satu ukuran antar banyak kategori bernama panjang; garis 25% menjadi acuan aturan bisnis.
""")
code('''
rev = items.groupby("menu_id").line_revenue.sum().rename("revenue")
mm = menu.merge(rev, on="menu_id").sort_values("margin_pct")
fig, ax = plt.subplots(figsize=(10, 8))
ax.barh(mm.menu_name, mm.margin_pct, color=[BRAND["primary"] if v else BRAND["muted"] for v in mm.is_low_margin])
ax.axvline(25, color=BRAND["neutral"], ls="--", lw=1.4); ax.text(25.8, len(mm) - 0.6, "ambang 25%", fontsize=9)
for y, v in enumerate(mm.margin_pct): ax.text(v + 0.8, y, pct(v), va="center", fontsize=8.5)
ax.set_xlabel("Margin kotor per porsi (%)"); ax.grid(axis="y", visible=False)
ax.set_title("Tiga menu bermargin di bawah 25%, sisanya jauh di atas")
plt.tight_layout(); save(fig, "V4_bar_margin_menu"); plt.show()
''')
code('''
low = mm[mm.is_low_margin].sort_values("margin_pct")
share = low.revenue.sum() / mm.revenue.sum() * 100
insight(f"""
**Insight:** {len(low)} menu bermargin di bawah 25%: {", ".join(f"{r.menu_name} ({pct(r.margin_pct)})" for r in low.itertuples())}.
Ketiganya menyumbang **{pct(share)}** pendapatan menu, padahal {int((mm.margin_pct > 50).sum())} dari {len(mm)} menu bermargin di atas 50%.

**Aksi:** revisi harga atau porsi menu bermargin rendah, atau jadikan menu tersebut pelengkap paket bermargin tinggi.
""")
''')

# ------------------------------------------------------------------ V5
md("""
### V5. Scatter Plot Harga Jual vs Margin
**Pertanyaan bisnis (PB-10):** apakah menu yang lebih mahal otomatis lebih menguntungkan (margin lebih tinggi)?  
**Alasan:** scatter plot cocok untuk melihat hubungan dua variabel numerik; ukuran titik menunjukkan volume penjualan sehingga prioritas revisi terlihat.
""")
code('''
units = items.groupby("menu_id").qty.sum().rename("units")
sc = menu.merge(units, on="menu_id")
fig, ax = plt.subplots(figsize=(10, 5.8))
ax.scatter(sc.price / 1000, sc.margin_pct, s=sc.units / sc.units.max() * 700 + 30,
           c=[BRAND["primary"] if v else BRAND["muted"] for v in sc.is_low_margin], alpha=.85, edgecolor=BRAND["neutral"], lw=.6)
ax.axhline(25, color=BRAND["neutral"], ls="--", lw=1.2)
OFFS = {"Udang Bakar Balado Bowl": (-150, -4), "Salmon Grill Bowl": (10, -16), "Wagyu Steak MB5 150g": (-60, -20)}
for r in sc[sc.is_low_margin].itertuples():
    ax.annotate(r.menu_name, (r.price / 1000, r.margin_pct), xytext=OFFS.get(r.menu_name, (8, -14)), textcoords="offset points", fontsize=9, fontweight="bold")
ax.set_xlabel("Harga jual (ribu Rupiah)"); ax.set_ylabel("Margin kotor (%)")
ax.set_title("Menu yang lebih mahal cenderung bermargin lebih rendah (ukuran titik = porsi terjual)")
plt.tight_layout(); save(fig, "V5_scatter_harga_margin"); plt.show()
''')
code('''
r_ = sc.price.corr(sc.margin_pct)
insight(f"""
**Insight:** korelasi harga dan margin **negatif ({num(r_,2)})**: menu yang lebih mahal cenderung bermargin lebih rendah. Wagyu Steak adalah menu termahal tetapi bermargin {pct(sc.set_index("menu_name").margin_pct.get("Wagyu Steak MB5 150g"))}
karena biaya bahan bakunya sangat tinggi. Tiga hidangan utama (steak dan rice bowl) terlaris: {", ".join(f"{r.menu_name} ({str(int(r.units)).replace(',', '.')} porsi, margin {pct(r.margin_pct)})" for r in sc[sc.category.isin(["Steak", "Rice Bowl"])].sort_values("units", ascending=False).head(3).itertuples())}.

**Aksi:** jangan menilai menu dari harga jual; gunakan margin dan volume bersama saat menentukan promosi.
""")
''')

# ------------------------------------------------------------------ V6
md("""
### V6. Line Chart Pendapatan Harian per Cabang (Plotly)
**Pertanyaan bisnis (PB-01, PB-02):** bagaimana tren pendapatan harian, dan apa pola tiap cabang?  
**Alasan:** data deret waktu paling jelas pada line chart; Plotly dipilih agar pengguna dapat hover dan zoom. Tiga cabang diberi warna maroon, emas, dan charcoal serta **gaya garis berbeda** agar tetap terbedakan bagi pengguna buta warna.
""")
code('''
daily = orders.groupby(["date", "cabang"]).net_sales.sum().reset_index()
col = {"Khatib Sulaiman": BRAND["primary"], "Limau Manis": BRAND["secondary"], "Pondok": BRAND["neutral"]}
dash = {"Khatib Sulaiman": "solid", "Limau Manis": "dash", "Pondok": "dot"}
fig = go.Figure()
for c in col:
    d = daily[daily.cabang == c]
    fig.add_trace(go.Scatter(x=d.date, y=d.net_sales / 1e6, name=c, mode="lines",
                             line=dict(color=col[c], width=2.4, dash=dash[c]),
                             hovertemplate="%{x|%a, %d %b}<br>Rp%{y:.1f} juta<extra>" + c + "</extra>"))
fig.update_layout(title=dict(text="Pendapatan harian: Pondok naik di akhir pekan, Limau Manis di hari kuliah", x=0, font=dict(size=16)),
                  paper_bgcolor=BRAND["bg"], plot_bgcolor=BRAND["bg"], font=dict(color=BRAND["neutral"]),
                  yaxis=dict(title="Pendapatan bersih (juta Rp)", gridcolor=BRAND["grid"]), xaxis=dict(title="", gridcolor=BRAND["grid"]),
                  legend=dict(orientation="h", y=1.08, x=0), height=460, margin=dict(l=60, r=20, t=80, b=40))
fig.write_html(FIG / "V6_line_pendapatan_harian.html")
try:
    fig.write_image(FIG / "V6_line_pendapatan_harian.png", scale=2); print("PNG tersimpan")
except Exception as e:
    print("PNG tidak dibuat (kaleido/Chrome tidak tersedia); gunakan screenshot dari notebook atau file HTML.")
fig.show()
''')
code('''
orders["akhir_pekan"] = orders.is_weekend
wk = orders.groupby(["cabang", "akhir_pekan", "date"]).net_sales.sum().groupby(["cabang", "akhir_pekan"]).mean().unstack()
ratio = (wk[True] / wk[False]).round(2)
insight(f"""
**Insight:** rasio pendapatan harian akhir pekan terhadap hari kerja: Khatib Sulaiman **{num(ratio['Khatib Sulaiman'],2)}x**,
Limau Manis **{num(ratio['Limau Manis'],2)}x**, Pondok **{num(ratio['Pondok'],2)}x**. Limau Manis (dekat kampus) lebih ramai di hari kuliah,
sedangkan Pondok (kawasan kuliner) melonjak pada akhir pekan.

**Aksi:** sesuaikan jadwal staf dan promosi per cabang; promo mahasiswa di hari kuliah untuk Limau Manis, paket keluarga akhir pekan untuk Pondok.
""")
''')

# ------------------------------------------------------------------ V7
md("""
### V7. Pemborosan dan Stok Tidak Mencukupi per Bahan
**Pertanyaan bisnis (PB-07, PB-08):** bahan apa yang paling boros dan paling sering kekurangan stok?  
**Alasan:** dua bar chart berdampingan dengan urutan sama memudahkan melihat apakah masalah pemborosan dan kekurangan stok terjadi pada bahan yang sama.
""")
code('''
iv = inv.merge(ing[["item_id", "item_name", "unit_cost"]], on="item_id")
iv["waste_val"], iv["used_val"] = iv.waste_kg * iv.unit_cost, iv.used_kg * iv.unit_cost
g = iv.groupby("item_name").agg(w=("waste_val", "sum"), u=("used_val", "sum"), stockout=("shortfall_kg", lambda s: int((s > 0).sum())))
g["waste_pct"] = g.w / g.u * 100
g = g.sort_values("waste_pct")
fig, axes = plt.subplots(1, 2, figsize=(13, 6), sharey=True)
axes[0].barh(g.index, g.waste_pct, color=[BRAND["primary"] if v > 8 else BRAND["muted"] for v in g.waste_pct])
axes[0].axvline(8, color=BRAND["neutral"], ls="--"); axes[0].set_xlabel("Pemborosan (% nilai pemakaian)"); axes[0].set_title("Pemborosan bahan")
for y, v in enumerate(g.waste_pct): axes[0].text(v + .2, y, pct(v), va="center", fontsize=9)
axes[1].barh(g.index, g.stockout, color=[BRAND["secondary"] if v >= g.stockout.quantile(.75) else BRAND["muted"] for v in g.stockout])
axes[1].set_xlabel("Jumlah hari-bahan dengan stok kurang"); axes[1].set_title("Stok tidak mencukupi")
for y, v in enumerate(g.stockout): axes[1].text(v + .15, y, str(v), va="center", fontsize=9)
for a in axes: a.grid(axis="y", visible=False)
fig.suptitle("Bahan segar paling boros, sedangkan kekurangan stok tersebar pada bahan utama", x=0.01, ha="left", fontsize=15, fontweight="bold")
plt.tight_layout(); save(fig, "V7_pemborosan_stok"); plt.show()
''')
code('''
top_w = g.sort_values("waste_pct", ascending=False).head(3)
top_s = g.sort_values("stockout", ascending=False).head(3)
insight(f"""
**Insight:** pemborosan total **{pct(g.w.sum()/g.u.sum()*100)}** nilai pemakaian ({idr(g.w.sum())} per bulan). Terburuk: {", ".join(f"{i} ({pct(r.waste_pct)})" for i, r in top_w.iterrows())}
(bahan segar berumur simpan pendek). Kekurangan stok terbanyak: {", ".join(f"{i} ({int(r.stockout)} kejadian)" for i, r in top_s.iterrows())}; total {int(g.stockout.sum())} kejadian.

**Aksi:** pesan bahan segar lebih sering dalam jumlah kecil dan naikkan level pemesanan ulang bahan yang sering habis.
""")
''')

# ------------------------------------------------------------------ V8
md("""
### V8. Jam Lingkar Okupansi Meja per Jam dan Cabang
**Pertanyaan bisnis (PB-06):** kapan meja penuh dan kapan menganggur di tiap cabang?  
**Alasan:** okupansi adalah ukuran per jam, sehingga diagram jam dinding memperlihatkan "kapan ramai, kapan sepi" dalam satu pandangan.
Tiga panel per cabang dengan skala sama; batang hijau berarti jam tersebut mencapai target okupansi 25% (lingkaran putus-putus),
dan jam yang mencapai target diberi label angka.
""")
code('''
dine = orders[(orders.order_type == "Dine-in")].dropna(subset=["table_duration_min"])
rows = []
for r in dine.itertuples():
    s = r.order_datetime; e = s + pd.Timedelta(minutes=float(r.table_duration_min)); h = s.floor("h")
    while h < e:
        nxt = h + pd.Timedelta(hours=1)
        ov = (min(e, nxt) - max(s, h)).total_seconds() / 60
        if 10 <= h.hour < 22: rows.append((r.branch_id, h.hour, ov))
        h = nxt
occ = pd.DataFrame(rows, columns=["branch_id", "hour", "m"]).groupby(["branch_id", "hour"]).m.sum().unstack(0)
cap = br.set_index("branch_id").total_tables * 60 * orders.date.nunique()
occ_pct = occ.div(cap, axis=1) * 100
occ_pct.columns = [SHORT[c] for c in occ_pct.columns]
rmax = max(45, occ_pct.max().max() * 1.05)
fig, axes = plt.subplots(1, 3, figsize=(15, 5.6), subplot_kw=dict(projection="polar"))
for ax, c in zip(axes, SHORT.values()):
    v = occ_pct[c]
    cols = [BRAND["success"] if x >= 25 else BRAND["muted"] for x in v.reindex(JAM).fillna(0)]
    jam_lingkar(ax, v, cols, ref=25, ref_label="target 25%", big=pct(v.reindex(JAM).fillna(0).mean()),
                small="rata-rata", title=c, rmax=rmax, label_min=25)
fig.legend(handles=[Patch(color=BRAND["success"], label="mencapai target (>= 25%)"), Patch(color=BRAND["muted"], label="di bawah target"),
                    Line2D([], [], ls="--", color=BRAND["neutral"], label="target 25%")],
           loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.02))
fig.suptitle("Meja hanya ramai saat makan siang dan malam; di luar itu banyak meja kosong",
             x=0.01, ha="left", fontsize=15, fontweight="bold")
plt.tight_layout(rect=(0, 0.05, 1, 0.97)); save(fig, "V8_jam_lingkar_okupansi"); plt.show()
''')
code('''
peak = occ_pct.max().sort_values(ascending=False)
insight(f"""
**Insight:** okupansi puncak per cabang: {", ".join(f"{c} {pct(v,0)} (pukul {int(occ_pct[c].idxmax())}.00)" for c, v in peak.items())}.
Rata-rata okupansi di luar jam puncak (12-13 dan 18-19) hanya {pct(occ_pct.drop(index=[12, 13, 18, 19]).values.mean())}, dan tidak ada cabang yang penuh pada jam puncak; dengan demikian keterlambatan lebih bersumber dari dapur daripada dari jumlah meja.

**Aksi:** dorong pemesanan di jam sepi (promo makan siang awal atau sore) untuk meratakan beban dapur dan meja.
""")
''')

# ------------------------------------------------------------------ G1
md("""
## 4. Visualisasi Geografis
### G1. Peta Asal Pelanggan
**Pertanyaan bisnis (PB-11):** dari kecamatan mana pelanggan berasal dan bagaimana sebaran terhadap lokasi cabang?  
**Sumber koordinat:** koordinat pendekatan titik kecamatan di Kota Padang dan lokasi cabang (tabel `areas` dan `branches`); bukan alamat nyata.  
**Jenis peta:** peta titik (bubble) karena data berupa titik pusat kecamatan, bukan poligon wilayah. Ukuran = jumlah pesanan, warna = pendapatan bersih.
Pelanggan dari luar kota (wisatawan) dibahas terpisah agar skala peta tetap terbaca.
""")
code('''
geo = (orders.merge(areas, on="area_id").groupby(["area_id", "area_name", "latitude", "longitude", "area_type"])
       .agg(pesanan=("order_id", "count"), pendapatan=("net_sales", "sum")).reset_index())
loc = geo[geo.area_type == "Kecamatan Padang"].copy()
loc["pendapatan_juta"] = (loc.pendapatan / 1e6).round(1)
fig = px.scatter_map(loc, lat="latitude", lon="longitude", size="pesanan", color="pendapatan_juta", hover_name="area_name",
                     hover_data={"pesanan": True, "pendapatan_juta": True, "latitude": False, "longitude": False},
                     color_continuous_scale=[[0, "#F3D9C4"], [1, BRAND["primary"]]], size_max=40, zoom=10.2,
                     center=dict(lat=-0.93, lon=100.40), map_style="open-street-map",
                     labels={"pendapatan_juta": "Pendapatan (juta Rp)"})
fig.add_trace(go.Scattermap(lat=br.latitude, lon=br.longitude, mode="markers+text", name="Cabang SutanGrill",
                            marker=dict(size=15, color=BRAND["neutral"]), text=br.branch_name.str.replace("SutanGrill ", ""),
                            textposition="top right", textfont=dict(size=13, color=BRAND["neutral"])))
fig.update_layout(title=dict(text="Asal pelanggan per kecamatan di Kota Padang", x=0, font=dict(size=16)),
                  paper_bgcolor=BRAND["bg"], height=560, margin=dict(l=10, r=10, t=60, b=10),
                  legend=dict(orientation="h", y=0.02, x=0.01, bgcolor="rgba(250,246,240,.85)"))
fig.write_html(FIG / "G1_peta_asal_pelanggan.html")
try:
    fig.write_image(FIG / "G1_peta_asal_pelanggan.png", scale=2); print("PNG tersimpan")
except Exception as e:
    print("PNG tidak dibuat (butuh kaleido, Chrome, dan koneksi tile peta); gunakan screenshot dari notebook atau file HTML.")
fig.show()
''')
code('''
top3 = loc.sort_values("pesanan", ascending=False).head(3)
out = geo[geo.area_type == "Luar Kota"].sort_values("pesanan", ascending=False)
by_b = orders.merge(areas, on="area_id").query("area_type == 'Kecamatan Padang'").groupby(["cabang", "area_name"]).size().reset_index(name="n")
best = by_b.sort_values("n", ascending=False).groupby("cabang").head(1).set_index("cabang")
insight(f"""
**Insight:** tiga kecamatan asal pelanggan terbanyak: {", ".join(f"{r.area_name} ({r.pesanan:,} pesanan)".replace(",", ".") for r in top3.itertuples())}.
Kecamatan asal terbesar per cabang: {", ".join(f"{c} dari {r.area_name}" for c, r in best.iterrows())}.
Pelanggan luar kota hanya **{pct(out.pesanan.sum()/geo.pesanan.sum()*100)}** pesanan (terbanyak dari {out.iloc[0].area_name}); **{pct(orders.merge(areas, on="area_id").query("area_type == 'Luar Kota'").cabang.value_counts(normalize=True).iloc[0]*100,0)}** di antaranya dilayani cabang {orders.merge(areas, on="area_id").query("area_type == 'Luar Kota'").cabang.value_counts().index[0]}.

**Aksi:** arahkan promosi digital ke kecamatan sumber pelanggan masing-masing cabang; pertimbangkan cabang atau titik delivery baru di kecamatan padat pelanggan yang jauh dari cabang.
""")
''')

md("""
## 5. Ringkasan Temuan
1. Hambatan utama adalah **keterlambatan dapur pada jam sibuk**, terutama di stasiun grill (V1, V2, V3, K2).
2. **Tiga menu premium bermargin di bawah 25%** dan harga jual tidak menjamin margin (V4, V5).
3. **Pemborosan terkonsentrasi pada bahan segar**, dan kekurangan stok terjadi pada bahan utama (V7).
4. Karakter cabang berbeda: Limau Manis ramai di hari kuliah, Pondok di akhir pekan (V6, G1).
5. Pelanggan yang menunggu lama memberi rating lebih rendah dan mengeluhkan kecepatan (K1).

Seluruh temuan ini menjadi dasar KPI, aturan insight otomatis, dan rancangan dashboard (Bab V sampai VII).
""")

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"] = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}}
out = ROOT / "notebooks" / "02_visualisasi_sutangrill.ipynb"
nbf.write(nb, out)
print("notebook ditulis:", out)
