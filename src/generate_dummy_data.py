import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
import random

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw"
PROCESSED = BASE / "data" / "processed"

np.random.seed(7)
random.seed(7)

ISLANDS = ["Oahu", "Maui", "Hawaii", "Kauai"]
CHAINS = ["Local Grocer A", "Club Chain B", "Retailer C"]
CATEGORIES = ["Fresh Produce", "Dairy", "Meat", "Seafood", "Deli", "Bakery"]

def make_vendors(n=28):
    vendor_types = ["Local", "Mainland"]
    rows = []
    for i in range(1, n+1):
        vt = random.choice(vendor_types)
        island = random.choice(ISLANDS) if vt == "Local" else "Mainland"
        rows.append({
            "vendor_id": f"V{i:03d}",
            "vendor_name": f"{'HFA' if vt=='Local' else 'Mainland'} Supplier {i:02d}",
            "vendor_type": vt,
            "primary_location": island,
            "lead_time_days": int(np.clip(np.random.normal(4 if vt=='Mainland' else 1.5, 1.0), 0.5, 10)),
            "min_order_value": int(np.clip(np.random.normal(800 if vt=='Mainland' else 250, 150), 50, 3000)),
            "payment_terms": random.choice(["Net 14", "Net 30", "Net 45"]),
        })
    return pd.DataFrame(rows)

def make_stores(n=60):
    rows=[]
    for i in range(1, n+1):
        island = random.choices(ISLANDS, weights=[0.55,0.18,0.15,0.12])[0]
        rows.append({
            "store_id": f"S{i:03d}",
            "store_name": f"Store {i:03d}",
            "chain": random.choices(CHAINS, weights=[0.45,0.35,0.20])[0],
            "island": island,
            "delivery_window": random.choice(["AM", "Midday", "PM"]),
        })
    return pd.DataFrame(rows)

def make_skus(n=240, vendors=None):
    rows=[]
    for i in range(1, n+1):
        cat = random.choices(CATEGORIES, weights=[0.22,0.18,0.18,0.12,0.15,0.15])[0]
        vend = vendors.sample(1).iloc[0]
        shelf_life = int(np.clip(np.random.normal(9 if cat in ["Dairy","Meat","Seafood"] else 14, 4), 3, 30))
        base_cost = float(np.clip(np.random.lognormal(mean=1.7, sigma=0.55), 1.2, 45))
        rows.append({
            "sku": f"SKU{i:04d}",
            "description": f"{cat} Item {i:04d}",
            "category": cat,
            "vendor_id": vend["vendor_id"],
            "vendor_name": vend["vendor_name"],
            "uom": random.choice(["CS", "EA", "LB"]),
            "shelf_life_days": shelf_life,
            "base_cost": round(base_cost, 2),
            "case_pack": int(random.choice([1, 6, 8, 10, 12, 24])),
        })
    return pd.DataFrame(rows)

def make_promos(start_date, days, stores):
    rows=[]
    mechanics = ["Price Reduction", "BOGO", "Display", "Ad Feature"]
    for _ in range(55):
        chain = random.choice(CHAINS)
        cat = random.choice(CATEGORIES)
        st = start_date + timedelta(days=int(np.random.randint(0, days-7)))
        en = st + timedelta(days=int(np.random.randint(5, 10)))
        rows.append({
            "promo_id": f"P{random.randint(10000,99999)}",
            "chain": chain,
            "category": cat,
            "mechanic": random.choice(mechanics),
            "discount_pct": round(float(np.clip(np.random.normal(12, 6), 3, 35)),1),
            "start_date": st.date().isoformat(),
            "end_date": en.date().isoformat(),
            "forecast_uplift_pct": round(float(np.clip(np.random.normal(18, 10), 5, 55)),1),
        })
    return pd.DataFrame(rows)

def generate():
    RAW.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)

    vendors = make_vendors()
    stores = make_stores()
    skus = make_skus(vendors=vendors)

    # horizon
    end = datetime.today().date()
    start = end - timedelta(days=120)
    dates = pd.date_range(start, end, freq="D")

    promos = make_promos(datetime.combine(start, datetime.min.time()), len(dates), stores)

    # purchase orders + shipments
    po_rows=[]
    ship_rows=[]
    inv_rows=[]
    kpi_rows=[]
    count_rows=[]
    delivery_rows=[]

    # baselines
    island_demand_factor = {"Oahu": 1.0, "Maui": 0.55, "Hawaii": 0.50, "Kauai": 0.40}

    # precompute store x sku assignment
    store_skus = {}
    for s in stores["store_id"]:
        # each store carries subset
        store_skus[s] = skus.sample(int(np.random.randint(60, 110)))["sku"].tolist()

    for d in dates:
        day = d.date()
        # inventory snapshot per island/sku
        for island in ISLANDS:
            island_skus = skus.sample(120, replace=False)
            for _, r in island_skus.iterrows():
                # build synthetic on-hand with seasonality
                season = 1.0 + 0.12*np.sin((d.dayofyear/365)*2*np.pi)
                on_hand = int(np.clip(np.random.normal(140*island_demand_factor[island]*season, 45), 0, 800))
                dos = float(np.clip(np.random.normal(6.5, 2.5), 0.5, 20))
                near_expiry_units = int(np.clip(np.random.normal(on_hand*0.08, 6), 0, on_hand))
                near_expiry_value = near_expiry_units * r["base_cost"] * (1.0 if r["uom"]!="LB" else 0.8)
                inv_rows.append({
                    "date": day.isoformat(),
                    "island": island,
                    "sku": r["sku"],
                    "category": r["category"],
                    "on_hand": on_hand,
                    "days_of_supply": round(dos,2),
                    "near_expiry_units": near_expiry_units,
                    "near_expiry_value": round(float(near_expiry_value),2),
                })

        # cycle counts / warehouse counts (subset)
        counted = skus.sample(40, replace=False)
        for _, r in counted.iterrows():
            system_qty = int(np.clip(np.random.normal(160, 50), 0, 900))
            variance = int(np.clip(np.random.normal(0, 8), -60, 60))
            physical_qty = max(0, system_qty + variance)
            count_rows.append({
                "date": day.isoformat(),
                "sku": r["sku"],
                "category": r["category"],
                "system_qty": system_qty,
                "physical_qty": physical_qty,
                "variance": physical_qty - system_qty,
                "variance_reason_guess": random.choice(["Receiving error","Shrink","Mis-pick","Data entry","Damaged","Unknown"]),
            })

        # per store daily deliveries + KPIs
        for _, s in stores.iterrows():
            island = s["island"]
            cat = random.choice(CATEGORIES)
            fill_rate = float(np.clip(np.random.normal(0.962, 0.03), 0.70, 1.0))
            late = float(np.clip(np.random.normal(0.08 if island!="Oahu" else 0.05, 0.05), 0.0, 0.40))
            short = float(np.clip(np.random.normal(0.06, 0.05), 0.0, 0.50))
            otif = float(np.clip(1 - (late + short)/1.6, 0.25, 1.0))

            near_expiry_value = float(np.clip(np.random.normal(220*island_demand_factor[island], 140), 0, 1800))
            spoilage_value = float(np.clip(np.random.normal(65*island_demand_factor[island], 55), 0, 900))
            ppv_value = float(np.random.normal(18, 60))  # can be negative/positive
            promo_mape = float(np.clip(np.random.normal(0.18, 0.10), 0.02, 0.75))

            kpi_rows.append({
                "date": day.isoformat(),
                "store_id": s["store_id"],
                "island": island,
                "category": cat,
                "fill_rate": fill_rate,
                "late_rate": late,
                "short_rate": short,
                "otif": otif,
                "near_expiry_value": round(near_expiry_value,2),
                "spoilage_value": round(spoilage_value,2),
                "ppv_value": round(ppv_value,2),
                "promo_mape": promo_mape,
            })

            # deliveries table (more operational)
            requested_units = int(np.clip(np.random.normal(520*island_demand_factor[island], 160), 40, 1400))
            delivered_units = int(requested_units * fill_rate)
            delivery_rows.append({
                "date": day.isoformat(),
                "store_id": s["store_id"],
                "island": island,
                "chain": s["chain"],
                "category": cat,
                "requested_units": requested_units,
                "delivered_units": delivered_units,
                "delivery_window": s["delivery_window"],
            })

        # POs (subset daily)
        for _ in range(22):
            sku = skus.sample(1).iloc[0]
            vend = sku["vendor_id"]
            island = random.choice(ISLANDS)
            qty = int(np.clip(np.random.normal(120, 80), 6, 900))
            unit_cost = float(np.clip(np.random.normal(sku["base_cost"], sku["base_cost"]*0.06), 0.5, 60))
            po_id = f"PO{day.strftime('%y%m%d')}-{random.randint(1000,9999)}"
            order_date = day
            lead = int(vendors.loc[vendors["vendor_id"]==vend, "lead_time_days"].iloc[0])
            expected = order_date + timedelta(days=lead)
            status = random.choices(["Open","Received","Partial","Canceled"], weights=[0.28,0.62,0.08,0.02])[0]
            po_rows.append({
                "po_id": po_id,
                "order_date": order_date.isoformat(),
                "expected_date": expected.isoformat(),
                "vendor_id": vend,
                "vendor_name": sku["vendor_name"],
                "sku": sku["sku"],
                "category": sku["category"],
                "island": island,
                "order_qty": qty,
                "unit_cost": round(unit_cost,2),
                "extended_cost": round(unit_cost*qty,2),
                "status": status
            })

            # shipment event (when received)
            received_date = expected + timedelta(days=int(np.clip(np.random.normal(0.3, 1.1), -2, 4)))
            late_flag = received_date > expected
            short_flag = random.random() < 0.08
            recv_qty = qty - int(qty*np.random.uniform(0.03, 0.22)) if short_flag else qty
            otif_flag = (not late_flag) and (not short_flag)

            # PPV vs base
            ppv = (unit_cost - float(sku["base_cost"])) * recv_qty

            ship_rows.append({
                "shipment_id": f"SH{random.randint(100000,999999)}",
                "po_id": po_id,
                "date": received_date.isoformat(),
                "expected_date": expected.isoformat(),
                "vendor_id": vend,
                "vendor_name": sku["vendor_name"],
                "sku": sku["sku"],
                "category": sku["category"],
                "island": island,
                "ordered_qty": qty,
                "received_qty": recv_qty,
                "unit_cost": round(unit_cost,2),
                "extended_cost": round(unit_cost*recv_qty,2),
                "late": int(late_flag),
                "short": int(short_flag),
                "otif": int(otif_flag),
                "ppv_value": round(float(ppv),2),
            })

    # Save
    vendors.to_csv(PROCESSED/"vendors.csv", index=False)
    stores.to_csv(PROCESSED/"stores.csv", index=False)
    skus.to_csv(PROCESSED/"skus.csv", index=False)
    pd.DataFrame(po_rows).to_csv(PROCESSED/"purchase_orders.csv", index=False)
    pd.DataFrame(ship_rows).to_csv(PROCESSED/"shipments.csv", index=False)
    pd.DataFrame(inv_rows).to_csv(PROCESSED/"inventory_daily.csv", index=False)
    pd.DataFrame(kpi_rows).to_csv(PROCESSED/"kpi_daily.csv", index=False)
    pd.DataFrame(count_rows).to_csv(PROCESSED/"warehouse_counts.csv", index=False)
    pd.DataFrame(delivery_rows).to_csv(PROCESSED/"deliveries.csv", index=False)
    promos.to_csv(PROCESSED/"promotions.csv", index=False)

    # also drop a couple into raw to show pipeline style
    vendors.to_csv(RAW/"vendors_raw.csv", index=False)
    skus.to_csv(RAW/"skus_raw.csv", index=False)

    print("Generated dummy data in data/processed/")

if __name__ == "__main__":
    generate()
