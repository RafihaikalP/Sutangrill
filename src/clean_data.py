"""
clean_data.py
Membersihkan data/raw -> data/clean, menambah metrik turunan, dan menulis log pembersihan
(reports/cleaning_log.csv) untuk Bab IV.4 laporan.

Jalankan: python src/clean_data.py
"""
import re
import numpy as np
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW, CLEAN, REP = ROOT / "data" / "raw", ROOT / "data" / "clean", ROOT / "reports"
CLEAN.mkdir(parents=True, exist_ok=True)
REP.mkdir(parents=True, exist_ok=True)

LATE_MIN = 15          # batas pesanan terlambat (menit)
OUTLIER_MIN = 60       # prep_minutes di atas ini dianggap tidak wajar

orders = pd.read_csv(RAW / "orders.csv")
items = pd.read_csv(RAW / "order_items.csv")
menu = pd.read_csv(RAW / "menu_cost.csv")
log = []

# 1. duplikat
n_dup = int(orders.duplicated().sum())
n_before = len(orders)
orders = orders.drop_duplicates().reset_index(drop=True)
log.append(["Data duplikat", n_dup, "drop_duplicates()",
            "Baris identik menggandakan pendapatan dan jumlah pesanan", int(orders.duplicated().sum())])

# 2. nilai kosong
n_null = int(orders.payment_method.isna().sum())
orders["payment_method"] = orders.payment_method.fillna("Tidak diketahui")
log.append(["Nilai kosong (payment_method)", n_null, "Imputasi kategori 'Tidak diketahui'",
            "Transaksi sah dan totalnya valid, sehingga tidak dibuang", int(orders.payment_method.isna().sum())])
n_null_price = int(items.unit_price.isna().sum())
items["unit_price"] = items.unit_price.fillna(items.menu_id.map(menu.set_index("menu_id").price))
log.append(["Nilai kosong (unit_price pada order_items)", n_null_price, "Isi dari harga di menu_cost",
            "Harga resmi menu tersedia pada tabel referensi", int(items.unit_price.isna().sum())])

# 3. tipe data salah / format tanggal tidak konsisten
iso = orders.order_datetime.str.match(r"^\d{4}-\d{2}-\d{2}")
n_fmt_dt = int((~iso).sum())
dt_iso = pd.to_datetime(orders.order_datetime.where(iso), format="%Y-%m-%d %H:%M")
dt_slash = pd.to_datetime(orders.order_datetime.where(~iso), format="%d/%m/%Y %H:%M")
orders["order_datetime"] = dt_iso.fillna(dt_slash)
log.append(["Format tanggal tidak konsisten (order_datetime)", n_fmt_dt,
            "to_datetime dengan dua format (YYYY-MM-DD dan DD/MM/YYYY)",
            "Agar semua nilai bertipe datetime dan urutan waktu benar", int(orders.order_datetime.isna().sum())])

mask_txt = orders.table_duration_min.astype(str).str.contains("menit")
n_txt = int(mask_txt.sum())
orders["table_duration_min"] = pd.to_numeric(
    orders.table_duration_min.astype(str).str.extract(r"(\d+\.?\d*)")[0])
log.append(["Tipe data salah (table_duration_min bertipe teks)", n_txt,
            "Ekstrak angka dengan regex lalu to_numeric", "Kolom durasi harus numerik untuk dihitung",
            int(orders.table_duration_min.dtype == object)])

# 4. format kategori tidak konsisten
canon = {"dinein": "Dine-in", "takeaway": "Takeaway", "delivery": "Delivery"}
key = orders.order_type.str.lower().str.replace(r"[\s_-]", "", regex=True)
new_type = key.map(canon)
n_cat = int((new_type != orders.order_type).sum())
orders["order_type"] = new_type
log.append(["Format tidak konsisten (order_type)", n_cat, "Normalisasi huruf, spasi, dan tanda hubung",
            "Satu kategori tidak boleh terpecah menjadi beberapa label", int((~orders.order_type.isin(canon.values())).sum())])

# 5. outlier
out = orders.prep_minutes > OUTLIER_MIN
n_out = int(out.sum())
med = orders.loc[~out].groupby("branch_id").prep_minutes.median()
orders.loc[out, "prep_minutes"] = orders.loc[out, "branch_id"].map(med)
log.append([f"Outlier tidak wajar (prep_minutes > {OUTLIER_MIN} menit)", n_out,
            "Ganti dengan median prep_minutes per cabang",
            "Nilai 100-240 menit tidak realistis untuk fast-casual (tiket dapur tidak ditutup)", int((orders.prep_minutes > OUTLIER_MIN).sum())])

# integritas referensial
assert items.order_id.isin(orders.order_id).all()

# ------------------------------------------------------------ metrik turunan
menu["margin_pct"] = ((menu.price - menu.food_cost) / menu.price * 100).round(1)
menu["is_low_margin"] = menu.margin_pct < 25

items = items.merge(menu[["menu_id", "food_cost"]], on="menu_id", how="left")
items["line_revenue"] = items.qty * items.unit_price
items["line_food_cost"] = items.qty * items.food_cost
fc = items.groupby("order_id").line_food_cost.sum().rename("food_cost")
orders = orders.merge(fc, on="order_id", how="left")
orders["net_sales"] = orders.subtotal - orders.discount
orders["gross_profit"] = orders.net_sales - orders.food_cost
orders["margin_pct"] = (orders.gross_profit / orders.net_sales * 100).round(2)
orders["is_delayed"] = orders.prep_minutes > LATE_MIN
orders["date"] = orders.order_datetime.dt.date
orders["hour"] = orders.order_datetime.dt.hour
orders["day_name"] = orders.order_datetime.dt.day_name()
orders["is_weekend"] = orders.order_datetime.dt.dayofweek >= 5
orders["is_peak"] = orders.hour.isin([12, 13, 18, 19])

items = items.drop(columns="food_cost")

orders.to_csv(CLEAN / "orders.csv", index=False)
items.to_csv(CLEAN / "order_items.csv", index=False)
menu.to_csv(CLEAN / "menu_cost.csv", index=False)
for f in ["branches", "tables", "areas", "ingredients", "inventory", "feedback"]:
    pd.read_csv(RAW / f"{f}.csv").to_csv(CLEAN / f"{f}.csv", index=False)

pd.DataFrame(log, columns=["masalah", "jumlah_ditemukan", "teknik", "alasan", "jumlah_setelah"]) \
    .to_csv(REP / "cleaning_log.csv", index=False)
print(f"Baris orders: {n_before} -> {len(orders)}")
print(pd.DataFrame(log, columns=["masalah", "ditemukan", "teknik", "alasan", "sisa"])[["masalah", "ditemukan", "sisa"]].to_string(index=False))
