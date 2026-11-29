"""
baseline.py
Menghitung nilai awal KPI dan bukti masalah operasional (Bab I.1.2 dan I.1.6).
Hasil: reports/baseline_kpi.json dan dicetak ke layar.
"""
import json
import numpy as np
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C = ROOT / "data" / "clean"
o = pd.read_csv(C / "orders.csv", parse_dates=["order_datetime"])
it = pd.read_csv(C / "order_items.csv")
menu = pd.read_csv(C / "menu_cost.csv")
inv = pd.read_csv(C / "inventory.csv")
ing = pd.read_csv(C / "ingredients.csv")
fb = pd.read_csv(C / "feedback.csv")
br = pd.read_csv(C / "branches.csv")

r = {}
r["total_revenue_net"] = int(o.net_sales.sum())
r["total_orders"] = int(len(o))
r["avg_prep_min"] = round(o.prep_minutes.mean(), 1)
r["delayed_pct"] = round(o.is_delayed.mean() * 100, 1)
r["profit_margin_pct"] = round(o.gross_profit.sum() / o.net_sales.sum() * 100, 1)
r["avg_ticket"] = int(o.net_sales.mean())

# okupansi: menit meja terisi / kapasitas menit (12 jam x meja x hari)
dine = o[o.order_type == "Dine-in"].copy()
end_of_day = dine.order_datetime.dt.normalize() + pd.Timedelta(hours=22)
avail = (end_of_day - dine.order_datetime).dt.total_seconds() / 60
dine["occ_min"] = np.minimum(dine.table_duration_min, avail)
cap = br.total_tables.sum() * 12 * 60 * 31
r["occupancy_pct"] = round(dine.occ_min.sum() / cap * 100, 1)
cap_b = br.set_index("branch_id").total_tables * 12 * 60 * 31
r["occupancy_by_branch"] = (dine.groupby("branch_id").occ_min.sum() / cap_b * 100).round(1).to_dict()

# pemborosan
inv = inv.merge(ing[["item_id", "item_name", "unit_cost"]], on="item_id")
inv["waste_val"] = inv.waste_kg * inv.unit_cost
inv["used_val"] = inv.used_kg * inv.unit_cost
r["food_waste_pct_of_usage_value"] = round(inv.waste_val.sum() / inv.used_val.sum() * 100, 1)
r["food_waste_value_idr"] = int(inv.waste_val.sum())
w = inv.groupby("item_name").agg(w=("waste_val", "sum"), u=("used_val", "sum"))
w["pct"] = (w.w / w.u * 100).round(1)
r["waste_pct_by_item_top3"] = w.sort_values("pct", ascending=False).pct.head(3).to_dict()
r["stockout_days_total"] = int((inv.shortfall_kg > 0).sum())
r["stockout_by_item_top3"] = inv[inv.shortfall_kg > 0].groupby("item_name").size().sort_values(ascending=False).head(3).to_dict()

# keterlambatan
r["delayed_pct_peak"] = round(o[o.is_peak].is_delayed.mean() * 100, 1)
r["delayed_pct_offpeak"] = round(o[~o.is_peak].is_delayed.mean() * 100, 1)
r["delayed_pct_by_branch"] = (o.groupby("branch_id").is_delayed.mean() * 100).round(1).to_dict()
r["delayed_pct_weekend"] = round(o[o.is_weekend].is_delayed.mean() * 100, 1)
r["delayed_pct_weekday"] = round(o[~o.is_weekend].is_delayed.mean() * 100, 1)

# margin menu
low = menu[menu.is_low_margin]
r["low_margin_menus"] = low[["menu_name", "margin_pct"]].to_dict("records")
rev_by_menu = it.groupby("menu_id").line_revenue.sum()
r["low_margin_share_of_revenue_pct"] = round(rev_by_menu[low.menu_id].sum() / rev_by_menu.sum() * 100, 1)
r["low_margin_units"] = int(it[it.menu_id.isin(low.menu_id)].qty.sum())

# kepuasan
f = fb.merge(o[["order_id", "is_delayed", "prep_minutes"]], on="order_id")
r["rating_overall"] = round(f.rating.mean(), 2)
r["rating_delayed"] = round(f[f.is_delayed].rating.mean(), 2)
r["rating_ontime"] = round(f[~f.is_delayed].rating.mean(), 2)
r["feedback_n"] = int(len(f))

# pola permintaan
r["revenue_weekend_share_pct"] = round(o[o.is_weekend].net_sales.sum() / o.net_sales.sum() * 100, 1)
by_hour = o.groupby("hour").size()
r["orders_peak_hours_share_pct"] = round(by_hour[[12, 13, 18, 19]].sum() / by_hour.sum() * 100, 1)
r["rows"] = {"orders": len(o), "order_items": len(it), "inventory": len(inv), "feedback": len(fb)}
r["by_branch_revenue"] = o.groupby("branch_id").net_sales.sum().astype(int).to_dict()

(ROOT / "reports" / "baseline_kpi.json").write_text(json.dumps(r, indent=2, ensure_ascii=False, default=str))
print(json.dumps(r, indent=2, ensure_ascii=False, default=str))
