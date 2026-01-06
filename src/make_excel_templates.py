import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data" / "processed"
OUT = BASE / "reports" / "excel_templates"
OUT.mkdir(parents=True, exist_ok=True)

def main():
    stores = pd.read_csv(DATA/"stores.csv")
    vendors = pd.read_csv(DATA/"vendors.csv")
    skus = pd.read_csv(DATA/"skus.csv")
    pos = pd.read_csv(DATA/"purchase_orders.csv").head(500)

    # Buyer workbook
    file = OUT / "HFA_BuyerII_Workbook_Template.xlsx"
    with pd.ExcelWriter(file, engine="openpyxl") as writer:
        # PO tracker
        pos.to_excel(writer, sheet_name="PO_Tracker", index=False)
        vendors.to_excel(writer, sheet_name="Vendors", index=False)
        skus.to_excel(writer, sheet_name="SKUs", index=False)
        stores.to_excel(writer, sheet_name="Stores", index=False)

        # Empty daily planner (buyer fills)
        planner = pd.DataFrame({
            "date": [],
            "island": [],
            "vendor_id": [],
            "vendor_name": [],
            "sku": [],
            "description": [],
            "order_qty": [],
            "target_dos": [],
            "notes": [],
            "status": [],
        })
        planner.to_excel(writer, sheet_name="Daily_Order_Planner", index=False)

        # Supplier scorecard template
        scorecard = pd.DataFrame({
            "vendor_id": [],
            "vendor_name": [],
            "period_start": [],
            "period_end": [],
            "otif_target": [],
            "otif_actual": [],
            "ppv_$": [],
            "late_rate": [],
            "short_rate": [],
            "issues_observed": [],
            "corrective_actions": [],
            "owner": [],
            "due_date": [],
        })
        scorecard.to_excel(writer, sheet_name="Supplier_Scorecard", index=False)

    print(f"Wrote: {file}")

if __name__ == "__main__":
    main()
