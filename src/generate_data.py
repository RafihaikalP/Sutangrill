"""
generate_data.py
Membuat dataset sintetis SutanGrill (Modern Minang Steak & Rice Bowl, fast-casual),
3 cabang di Padang, 1-31 Oktober 2026.
Hasil: data/raw/*.csv (sengaja mengandung data kotor untuk latihan pembersihan).

Jalankan: python src/generate_data.py
"""
import numpy as np
import pandas as pd
from pathlib import Path

SEED = 61143
rng = np.random.default_rng(SEED)

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

START = pd.Timestamp("2026-10-01")
N_DAYS = 31

# ------------------------------------------------------------------ branches
branches = pd.DataFrame({
    "branch_id": ["B01", "B02", "B03"],
    "branch_name": ["SutanGrill Khatib Sulaiman", "SutanGrill Limau Manis", "SutanGrill Pondok"],
    "city": ["Padang"] * 3,
    # koordinat pendekatan; ganti jika kamu menetapkan titik gerai fiktif yang lain
    "latitude": [-0.9190, -0.9145, -0.9580],
    "longitude": [100.3615, 100.4608, 100.3530],
    "total_tables": [8, 8, 6],
    "open_time": ["10:00"] * 3,
    "close_time": ["22:00"] * 3,
})

# -------------------------------------------------------------------- tables
tbl = []
for b, n in zip(branches.branch_id, branches.total_tables):
    for i in range(1, n + 1):
        zone = str(rng.choice(["Indoor", "Outdoor", "Komunal"], p=[.55, .25, .20]))
        cap = 8 if zone == "Komunal" else int(rng.choice([2, 4, 4, 6]))
        tbl.append([f"{b}-T{i:02d}", b, zone, cap])
tables = pd.DataFrame(tbl, columns=["table_id", "branch_id", "zone", "capacity"])

# --------------------------------------------------------------------- areas
# koordinat pendekatan titik kecamatan di Kota Padang + beberapa kota asal wisatawan
areas_rows = [
    ("A01", "Padang Barat", -0.9500, 100.3560, "Kecamatan Padang"),
    ("A02", "Padang Timur", -0.9470, 100.3750, "Kecamatan Padang"),
    ("A03", "Padang Utara", -0.9150, 100.3600, "Kecamatan Padang"),
    ("A04", "Padang Selatan", -0.9850, 100.3750, "Kecamatan Padang"),
    ("A05", "Nanggalo", -0.9000, 100.3750, "Kecamatan Padang"),
    ("A06", "Kuranji", -0.9100, 100.3950, "Kecamatan Padang"),
    ("A07", "Pauh", -0.9300, 100.4300, "Kecamatan Padang"),
    ("A08", "Lubuk Begalung", -0.9700, 100.3900, "Kecamatan Padang"),
    ("A09", "Lubuk Kilangan", -0.9800, 100.4300, "Kecamatan Padang"),
    ("A10", "Koto Tangah", -0.8700, 100.3500, "Kecamatan Padang"),
    ("A11", "Bungus Teluk Kabung", -1.0400, 100.4000, "Kecamatan Padang"),
    ("A12", "Bukittinggi", -0.3055, 100.3692, "Luar Kota"),
    ("A13", "Pekanbaru", 0.5071, 101.4478, "Luar Kota"),
    ("A14", "Jakarta", -6.2088, 106.8456, "Luar Kota"),
    ("A15", "Kuala Lumpur", 3.1390, 101.6869, "Luar Kota"),
]
areas = pd.DataFrame(areas_rows, columns=["area_id", "area_name", "latitude", "longitude", "area_type"])
LOCAL = [f"A{i:02d}" for i in range(1, 12)]
OUTSIDE = ["A12", "A13", "A14", "A15"]
OUT_W = np.array([.35, .30, .25, .10])
# bobot asal pelanggan (kecamatan) per cabang, urut A01..A11
AREA_W = {
    "B01": np.array([.14, .10, .24, .06, .14, .08, .03, .04, .02, .13, .02]),   # Khatib Sulaiman: pekerja kantor
    "B02": np.array([.03, .08, .06, .02, .05, .20, .32, .04, .08, .10, .02]),   # Limau Manis: mahasiswa
    "B03": np.array([.28, .14, .06, .16, .04, .04, .02, .18, .04, .02, .02]),   # Pondok: kawasan kuliner kota
}
for k in AREA_W:
    AREA_W[k] = AREA_W[k] / AREA_W[k].sum()
OUT_SHARE = {"B01": .02, "B02": .01, "B03": .09}

# ---------------------------------------------------------------------- menu
menu_rows = [
    # id, nama, kategori, station, harga, food_cost, rata2 persiapan (menit), sd
    ["M01", "Sirloin Steak Sutan 200g", "Steak", "Grill", 65000, 29000, 10, 2],
    ["M02", "Tenderloin Steak 200g", "Steak", "Grill", 89000, 42000, 10.5, 2],
    ["M03", "Ribeye Steak 250g", "Steak", "Grill", 99000, 49000, 11, 2],
    ["M04", "Wagyu Steak MB5 150g", "Steak", "Grill", 145000, 112000, 12, 2.5],
    ["M05", "Steak Saus Rendang", "Steak", "Grill", 75000, 33000, 10.5, 2],
    ["M06", "Steak Sambal Ijo", "Steak", "Grill", 69000, 30000, 10, 2],
    ["M07", "Chicken Grill Sambal Matah Bowl", "Rice Bowl", "Grill", 32000, 12500, 7, 1.5],
    ["M08", "Beef Slice Black Pepper Bowl", "Rice Bowl", "Grill", 38000, 16500, 7, 1.5],
    ["M09", "Rendang Beef Bowl", "Rice Bowl", "Kitchen", 42000, 19000, 6, 1.2],
    ["M10", "Udang Bakar Balado Bowl", "Rice Bowl", "Grill", 45000, 35000, 8.5, 1.8],
    ["M11", "Ikan Bakar Bowl", "Rice Bowl", "Grill", 38000, 24000, 8, 1.6],
    ["M12", "Salmon Grill Bowl", "Rice Bowl", "Grill", 58000, 45000, 8.5, 1.8],
    ["M13", "Telur Balado Bowl", "Rice Bowl", "Kitchen", 25000, 8500, 5, 1],
    ["M14", "Kentang Goreng", "Sides", "Fry", 20000, 6000, 4, 1],
    ["M15", "Perkedel Kentang", "Sides", "Fry", 15000, 4500, 4, 1],
    ["M16", "Sayur Daun Singkong", "Sides", "Kitchen", 12000, 3500, 3, .8],
    ["M17", "Salad Segar", "Sides", "Cold", 18000, 6500, 3, .8],
    ["M18", "Kerupuk Jangek", "Sides", "Fry", 10000, 3000, 2, .5],
    ["M19", "Sambal Ijo Extra", "Sides", "Kitchen", 5000, 1500, 1, .3],
    ["M20", "Teh Talua", "Beverage", "Bar", 18000, 5500, 3, .6],
    ["M21", "Es Kopi Susu Aren", "Beverage", "Bar", 22000, 7500, 2.5, .5],
    ["M22", "Teh Tarik Dingin", "Beverage", "Bar", 18000, 5000, 2.5, .5],
    ["M23", "Es Jeruk", "Beverage", "Bar", 15000, 4000, 2, .4],
    ["M24", "Air Mineral", "Beverage", "Bar", 8000, 2000, 1, .2],
    ["M25", "Es Cendol", "Dessert", "Cold", 18000, 6500, 3, .6],
    ["M26", "Pisang Bakar Keju Cokelat", "Dessert", "Grill", 20000, 7000, 5, 1],
]
menu = pd.DataFrame(menu_rows, columns=["menu_id", "menu_name", "category", "station",
                                        "price", "food_cost", "prep_mean_min", "prep_sd_min"])
M = menu.set_index("menu_id")

MAINS = [f"M{i:02d}" for i in range(1, 14)]
MAIN_W = np.array([.07, .04, .04, .02, .07, .06, .14, .12, .13, .06, .05, .04, .08]); MAIN_W /= MAIN_W.sum()
SIDES = [f"M{i:02d}" for i in range(14, 20)]
SIDE_W = np.array([.26, .20, .14, .12, .16, .12])
DRINKS = [f"M{i:02d}" for i in range(20, 25)]
DRINK_W = np.array([.22, .22, .20, .20, .16])
DESSERTS = ["M25", "M26"]
DESS_W = np.array([.6, .4])

# ------------------------------------------------------------------- orders
PEAK = {12, 13, 18, 19}
HOURS = np.arange(10, 22)
HOUR_W = np.array([.03, .09, .17, .14, .06, .04, .05, .08, .14, .11, .06, .03]); HOUR_W /= HOUR_W.sum()
BASE = {"B01": 55, "B02": 42, "B03": 34}
# pengali hari: indeks Senin=0 ... Minggu=6
DOW_MULT = {
    "B01": {0: 1.0, 1: 1.0, 2: 1.0, 3: 1.0, 4: 1.15, 5: 1.35, 6: 1.25},
    "B02": {0: 1.15, 1: 1.15, 2: 1.15, 3: 1.1, 4: 1.0, 5: .75, 6: .70},    # mahasiswa: ramai hari kuliah
    "B03": {0: .85, 1: .85, 2: .9, 3: .95, 4: 1.3, 5: 1.8, 6: 1.6},        # kawasan kuliner: akhir pekan
}
BR_FACTOR = {"B01": 1.00, "B02": 1.12, "B03": 1.05}   # B02: dapur paling kekurangan staf
PAYMENTS = ["Tunai", "QRIS", "Kartu Debit", "Kartu Kredit", "E-Wallet"]
PAY_W = [.14, .46, .10, .04, .26]
PARTY = [1, 2, 3, 4, 5, 6]
PARTY_W = [.30, .32, .14, .15, .05, .04]
DISC_P = {"B01": [.80, .08, .08, .04], "B02": [.62, .06, .10, .22], "B03": [.82, .08, .06, .04]}
DISC_V = [0, .05, .10, .20]    # diskon 20% = promo mahasiswa (terutama Limau Manis)
OTYPE_P = {"B01": [.52, .20, .28], "B02": [.58, .22, .20], "B03": [.62, .18, .20]}

tbl_by_branch = {b: tables[tables.branch_id == b].table_id.tolist() for b in branches.branch_id}


def pick_area(branch):
    if rng.random() < OUT_SHARE[branch]:
        return str(rng.choice(OUTSIDE, p=OUT_W))
    return str(rng.choice(LOCAL, p=AREA_W[branch]))


order_rows, item_rows = [], []
for b in branches.branch_id:
    for d in range(N_DAYS):
        date = START + pd.Timedelta(days=d)
        dow = date.dayofweek
        n = rng.poisson(BASE[b] * DOW_MULT[b][dow])
        hrs = rng.choice(HOURS, size=n, p=HOUR_W)
        mins = rng.integers(0, 60, size=n)
        for h, m in zip(hrs, mins):
            ts = date + pd.Timedelta(hours=int(h), minutes=int(m))
            otype = str(rng.choice(["Dine-in", "Takeaway", "Delivery"], p=OTYPE_P[b]))
            if otype == "Dine-in":
                party = int(rng.choice(PARTY, p=PARTY_W))
            else:
                party = int(rng.choice([1, 2, 3], p=[.65, .28, .07]))
            lines = {}

            def add(mid, q=1):
                lines[mid] = lines.get(mid, 0) + q

            for mid in rng.choice(MAINS, size=party, p=MAIN_W):
                add(str(mid))
            for _ in range(rng.binomial(party, .4)):
                add(str(rng.choice(SIDES, p=SIDE_W)))
            for _ in range(rng.binomial(party, .85)):
                add(str(rng.choice(DRINKS, p=DRINK_W)))
            for _ in range(rng.binomial(party, .15)):
                add(str(rng.choice(DESSERTS, p=DESS_W)))

            load = (1.25 if h in PEAK else 1.0) * (1.05 if dow >= 5 else 1.0) \
                   * BR_FACTOR[b] * (1.06 if party >= 4 else 1.0)
            preps, subtotal = [], 0
            tmp = len(order_rows)
            for mid, q in lines.items():
                t = max(1.0, rng.normal(M.at[mid, "prep_mean_min"], M.at[mid, "prep_sd_min"]) * load)
                preps.append(t)
                subtotal += q * M.at[mid, "price"]
                item_rows.append([tmp, mid, q, int(M.at[mid, "price"]), round(t, 1)])
            prep = round(max(preps), 1)

            disc_rate = float(rng.choice(DISC_V, p=DISC_P[b]))
            discount = int(round(subtotal * disc_rate, -2))
            tax = int(round((subtotal - discount) * .10, -2))
            dur = None
            table = None
            if otype == "Dine-in":
                table = str(rng.choice(tbl_by_branch[b]))
                dur = int(np.clip(rng.normal(28 + 4 * party, 9), 15, 90))
            order_rows.append(dict(
                _tmp=tmp, branch_id=b, order_datetime=ts, order_type=otype, table_id=table,
                party_size=party, area_id=pick_area(b),
                payment_method=str(rng.choice(PAYMENTS, p=PAY_W)),
                subtotal=int(subtotal), discount=discount, tax=tax,
                total=int(subtotal - discount + tax), prep_minutes=prep, table_duration_min=dur))

orders = pd.DataFrame(order_rows).sort_values("order_datetime", kind="stable").reset_index(drop=True)
orders["order_id"] = [f"ORD-{i:06d}" for i in range(1, len(orders) + 1)]
id_map = dict(zip(orders["_tmp"], orders["order_id"]))
orders = orders.drop(columns="_tmp")
orders = orders[["order_id", "branch_id", "order_datetime", "order_type", "table_id", "party_size",
                 "area_id", "payment_method", "subtotal", "discount", "tax", "total",
                 "prep_minutes", "table_duration_min"]]

items = pd.DataFrame(item_rows, columns=["_tmp", "menu_id", "qty", "unit_price", "item_prep_min"])
items["order_id"] = items["_tmp"].map(id_map)
items = items.sort_values(["order_id", "menu_id"], kind="stable").reset_index(drop=True)
items["line_id"] = [f"LN-{i:07d}" for i in range(1, len(items) + 1)]
items = items[["line_id", "order_id", "menu_id", "qty", "unit_price", "item_prep_min"]]

# ----------------------------------------------------------------- feedback
POS = ["Steak-nya empuk dengan saus rendang yang kaya rempah", "Sambal ijo-nya nendang, cocok dengan nasi hangat",
       "Rice bowl cepat disajikan dan porsinya pas", "Teh talua-nya wangi dan tidak amis",
       "Tempat bersih dan nyaman untuk makan siang", "Harga bersahabat untuk mahasiswa",
       "Aroma panggangan arangnya terasa", "Pelayan ramah dan cepat tanggap",
       "Rendang beef bowl-nya empuk dan bumbunya meresap"]
SLOW = ["Pesanan jam makan siang terlalu lama", "Antre panjang dan menunggu hampir 25 menit",
        "Rice bowl datang sudah agak dingin", "Dapur kewalahan saat ramai",
        "Nomor antrean sempat terlewat"]
PRICE = ["Wagyu-nya mahal untuk ukuran fast casual", "Harga sebanding dengan porsi",
         "Promo mahasiswa sangat membantu"]
NEG = ["Meja kurang bersih", "Musik terlalu keras", "Parkir agak sulit",
       "Steak kurang matang dari pesanan"]

fb = []
for r in orders.itertuples():
    p = .30 if r.order_type == "Dine-in" else .12
    if rng.random() > p:
        continue
    score = 4.4 - 0.12 * max(0, r.prep_minutes - 14) + rng.normal(0, .6)
    rating = int(np.clip(round(score), 1, 5))
    if rating <= 2:
        comment = rng.choice(SLOW if r.prep_minutes > 15 else NEG)
    elif rating == 3:
        comment = rng.choice(SLOW + PRICE + NEG)
    else:
        comment = rng.choice(POS + PRICE[1:] * 1)
    if rng.random() < .08:
        comment = None
    fb.append([r.order_id, rating, comment])
feedback = pd.DataFrame(fb, columns=["order_id", "rating", "comment"])
feedback.insert(0, "feedback_id", [f"FB-{i:05d}" for i in range(1, len(feedback) + 1)])

# ---------------------------------------------------------------- inventory
ingredients = pd.DataFrame([
    ["I01", "Sirloin", "kg", 190000, 4, .012], ["I02", "Tenderloin", "kg", 260000, 4, .012],
    ["I03", "Ribeye", "kg", 240000, 4, .012], ["I04", "Wagyu MB5", "kg", 800000, 4, .010],
    ["I05", "Daging Rendang (sapi)", "kg", 130000, 3, .012], ["I06", "Daging Ayam", "kg", 45000, 2, .020],
    ["I07", "Udang", "kg", 120000, 2, .045], ["I08", "Ikan Segar", "kg", 60000, 2, .045],
    ["I09", "Salmon", "kg", 220000, 3, .040], ["I10", "Beras", "kg", 14000, 30, .003],
    ["I11", "Kentang", "kg", 18000, 7, .015], ["I12", "Sayuran Segar", "kg", 25000, 2, .045],
    ["I13", "Telur", "kg", 28000, 10, .010],
], columns=["item_id", "item_name", "unit", "unit_cost", "shelf_life_days", "daily_waste_rate"])

USE = {"M01": ("I01", .20), "M02": ("I02", .20), "M03": ("I03", .25), "M04": ("I04", .15),
       "M05": ("I01", .20), "M06": ("I01", .20), "M07": ("I06", .12), "M08": ("I01", .10),
       "M09": ("I05", .10), "M10": ("I07", .12), "M11": ("I08", .14), "M12": ("I09", .12),
       "M13": ("I13", .08), "M14": ("I11", .20), "M15": ("I11", .12), "M16": ("I12", .10),
       "M17": ("I12", .12)}
RICE_KG = {"M07": .15, "M08": .15, "M09": .15, "M10": .15, "M11": .15, "M12": .15, "M13": .15}

it = items.merge(orders[["order_id", "branch_id", "order_datetime"]], on="order_id")
it["date"] = it["order_datetime"].dt.normalize()
parts = []
a = it[it.menu_id.isin(USE)].copy()
a["item_id"] = a.menu_id.map(lambda m: USE[m][0])
a["kg"] = a.qty * a.menu_id.map(lambda m: USE[m][1])
parts.append(a[["branch_id", "item_id", "date", "kg"]])
r_ = it[it.menu_id.isin(RICE_KG)].copy()
r_["item_id"] = "I10"
r_["kg"] = r_.qty * r_.menu_id.map(RICE_KG)
parts.append(r_[["branch_id", "item_id", "date", "kg"]])
usage = pd.concat(parts).groupby(["branch_id", "item_id", "date"]).kg.sum()

inv_rows = []
days = pd.date_range(START, periods=N_DAYS)
for b in branches.branch_id:
    for ing in ingredients.itertuples():
        daily = np.array([usage.get((b, ing.item_id, d), 0.0) for d in days])
        avg = daily.mean()
        reorder, par = 1.5 * avg, 5 * avg
        stock, pending = par, []
        for di, d in enumerate(days):
            start = stock
            recv = sum(q for a_, q in pending if a_ == di)
            pending = [x for x in pending if x[0] > di]
            stock += recv
            use = daily[di]
            short = max(0.0, use - stock)
            stock -= (use - short)
            waste = stock * ing.daily_waste_rate * rng.uniform(.5, 1.6)
            stock -= waste
            if stock < reorder and not pending:
                lead = 1 if rng.random() < .7 else int(rng.integers(2, 4))
                pending.append((di + lead, max(0.0, par - stock)))
            inv_rows.append([d.date().isoformat(), b, ing.item_id, round(start, 2), round(recv, 2),
                             round(use - short, 2), round(short, 2), round(waste, 2),
                             round(stock, 2), round(reorder, 2)])
inventory = pd.DataFrame(inv_rows, columns=["date", "branch_id", "item_id", "stock_start_kg",
                                            "received_kg", "used_kg", "shortfall_kg", "waste_kg",
                                            "stock_end_kg", "reorder_level_kg"])
inventory.insert(0, "inv_id", [f"INV-{i:05d}" for i in range(1, len(inventory) + 1)])

# ------------------------------------------------- injeksi data kotor (RAW)
o = orders.copy()
o["order_datetime_str"] = o["order_datetime"].dt.strftime("%Y-%m-%d %H:%M")
idx = rng.choice(o.index, int(len(o) * .03), replace=False)
o.loc[idx, "order_datetime_str"] = o.loc[idx, "order_datetime"].dt.strftime("%d/%m/%Y %H:%M")
o["order_datetime"] = o.pop("order_datetime_str")

variants = {"Dine-in": ["dine in", "DINE-IN", "Dine In"], "Takeaway": ["take away", "TAKEAWAY", "takeaway"],
            "Delivery": ["delivery", "DELIVERY"]}
idx = rng.choice(o.index, int(len(o) * .08), replace=False)
for i in idx:
    o.at[i, "order_type"] = str(rng.choice(variants[o.at[i, "order_type"]]))
o.loc[rng.choice(o.index, int(len(o) * .025), replace=False), "payment_method"] = np.nan
o["table_duration_min"] = o["table_duration_min"].astype(object)
dine = o.index[o.table_duration_min.notna()]
for i in rng.choice(dine, int(len(dine) * .012), replace=False):
    o.at[i, "table_duration_min"] = f"{int(o.at[i, 'table_duration_min'])} menit"
for i in rng.choice(o.index, 6, replace=False):
    o.at[i, "prep_minutes"] = float(rng.integers(100, 241))
dup = o.sample(20, random_state=SEED)
o = pd.concat([o, dup]).sort_values("order_id", kind="stable").reset_index(drop=True)

it_raw = items.copy()
it_raw["unit_price"] = it_raw["unit_price"].astype(float)
it_raw.loc[rng.choice(it_raw.index, int(len(it_raw) * .01), replace=False), "unit_price"] = np.nan

# --------------------------------------------------------------- simpan
branches.to_csv(RAW / "branches.csv", index=False)
tables.to_csv(RAW / "tables.csv", index=False)
areas.to_csv(RAW / "areas.csv", index=False)
menu.to_csv(RAW / "menu_cost.csv", index=False)
ingredients.to_csv(RAW / "ingredients.csv", index=False)
o.to_csv(RAW / "orders.csv", index=False)
it_raw.to_csv(RAW / "order_items.csv", index=False)
inventory.to_csv(RAW / "inventory.csv", index=False)
feedback.to_csv(RAW / "feedback.csv", index=False)

for name, df in [("branches", branches), ("tables", tables), ("areas", areas), ("menu_cost", menu),
                 ("ingredients", ingredients), ("orders", o), ("order_items", it_raw),
                 ("inventory", inventory), ("feedback", feedback)]:
    print(f"{name:12s} {len(df):6d} baris")
