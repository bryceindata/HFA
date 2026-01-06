import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data" / "processed"
OUT = BASE / "reports"

def load(name): return pd.read_csv(DATA/name)

def main():
    OUT.mkdir(parents=True, exist_ok=True)

    inv = load("inventory_daily.csv")
    po = load("purchase_orders.csv")
    ship = load("shipments.csv")
    counts = load("warehouse_counts.csv")

    checks = []

    # Negative / impossible checks
    checks.append(("inventory_negative_on_hand", int((inv["on_hand"] < 0).sum())))
    checks.append(("inventory_negative_dos", int((inv["days_of_supply"] < 0).sum())))
    checks.append(("po_negative_qty", int((po["order_qty"] <= 0).sum())))
    checks.append(("ship_received_gt_ordered", int((ship["received_qty"] > ship["ordered_qty"]).sum())))
    checks.append(("counts_abs_variance_gt_60", int((counts["variance"].abs() > 60).sum())))

    df = pd.DataFrame(checks, columns=["check_name","issues_found"])
    df.to_csv(OUT/"data_quality_checks.csv", index=False)

    # Exception samples
    ex = ship[(ship["late"]==1) | (ship["short"]==1)].copy()
    ex = ex.sort_values("date", ascending=False).head(200)
    ex.to_csv(OUT/"exceptions_shipments.csv", index=False)

    print("Wrote reports/data_quality_checks.csv and reports/exceptions_shipments.csv")

if __name__ == "__main__":
    main()
