"""Build data/hub_manifest.csv: what was exported from Bright Hub, from where, and its shape.
Raw files live in data/hub_raw/<export-date>/ (git-ignored). Run: python3 script/hub_manifest.py"""
import hashlib, pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SRC = {
 "pos_orders.csv":            ("/th/hub/uploads/download  · บิล (orders)",            "case study bills.csv"),
 "pos_items.csv":             ("/th/hub/uploads/download  · รายการในบิล (items)",     "case study bill_items.csv"),
 "pos_promos.csv":            ("/th/hub/uploads/download  · โปร / คูปอง / สิทธิ์สมาชิก", "case study promotions.csv"),
 "pos_customers.csv":         ("/th/hub/uploads/download  · ลูกค้า + สมาชิก CRM",      "case study customers.csv"),
 "pos_monthly_summary.csv":   ("/th/hub/uploads/download  · สรุปรายเดือน",            "case study monthly_summary.csv"),
 "mkt_cost_monthly.csv":      ("/th/hub/uploads/download  · ต้นทุนการตลาดรายเดือน",    "case study marketing_ads.csv"),
 "sheet_channels_monthly.csv":("/th/hub/uploads/download  · ช่องทางที่ลูกค้าจอง",       "case study channels.csv"),
 "hub_tracked_links.csv":     ("/th/hub/marketing/links   · ลิงก์ติดตามทั้งหมด (ทั้งหมด)", "NEW"),
 "hub_booking_channels.csv":  ("/th/hub/marketing/channels · ทุกช่องทาง",              "NEW"),
 "hub_signup_heard_from.csv": ("/th/hub/marketing/channels · สมาชิกใหม่รู้จักเราจากไหน", "NEW"),
 "hub_promo_results.csv":     ("/th/hub/marketing/promos  · แต่ละโปร/คูปอง (ทั้งหมด)", "NEW (aggregate of promotions + 30-day follow-up)"),
}
rows = []
for d in sorted((ROOT / "data/hub_raw").iterdir()):
    for f in sorted(d.glob("*.csv")):
        df = pd.read_csv(f)
        dc = next((c for c in ("date", "month", "ym", "เดือน") if c in df.columns), None)
        page, vs = SRC.get(f.name, ("?", "?"))
        rows.append(dict(export_date=d.name, file=f.name, hub_page=page, compare_to=vs, rows=len(df), cols=df.shape[1],
                         date_min=df[dc].min() if dc else "", date_max=df[dc].max() if dc else "",
                         columns="|".join(df.columns), sha256=hashlib.sha256(f.read_bytes()).hexdigest()[:16]))
pd.DataFrame(rows).to_csv(ROOT / "data/hub_manifest.csv", index=False, encoding="utf-8-sig")
print(f"{len(rows)} files -> data/hub_manifest.csv")
