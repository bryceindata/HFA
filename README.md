# HFA Buyer II — Executive-Ready Portfolio Repo (Perishables + Logistics)

This repo is a **portfolio-grade** project designed to demonstrate Buyer II excellence in a high-volume, perishable-food distribution environment (Hawaiʻi). It includes **dummy data**, repeatable analytics, and an **executive dashboard** focused on decisions that matter day-to-day:

- **What should we order today?** (replenishment signals)
- **What will arrive when?** (delivery cadence + PO tracking)
- **Where are we leaking margin?** (spoilage, cost variance, OTIF)
- **Are promotions supported?** (promo forecasts + supply readiness)
- **Which vendors are performing?** (supplier scorecards + audits)

---

## What’s Inside

### 1) Executive KPI Dashboard (Streamlit)
A simple, fast dashboard your leadership team can use:
- Service level / Fill rate
- OTIF (On-Time In-Full) and late/short shipments
- Spoilage / shrink proxy + near-expiry exposure
- Inventory turns + days of supply
- Purchase price variance (PPV) and cost variance
- Promo forecast accuracy + uplift readiness

Run it locally:
```bash
cd streamlit_app
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

### 2) Buyer II “Daily Cadence” Toolkit (Docs)
- Daily delivery planning checklist (multi-island)
- Inventory discrepancy triage SOP
- Vendor scorecard + corrective action template
- Promo readiness workflow with analyst collaboration points

### 3) Analytics + Data Engineering (Python)
- Reproducible dummy-data generator
- Data quality checks (missing, negative on-hand, impossible lead time, etc.)
- PO tracking + exception flags
- Forecast vs actual analysis for promos

---

## Quick Start (One Command)
Generate fresh dummy data (recommended):
```bash
python src/generate_dummy_data.py
```

Then launch the dashboard:
```bash
cd streamlit_app
pip install -r requirements.txt
streamlit run app.py
```

---

## Data Model (High-Level)

**Vendors** → **Products/SKUs** → **Purchase Orders (POs)** → **Shipments/Receipts** → **Inventory** → **Deliveries to Stores**  
Plus: **Warehouse counts** for discrepancy analysis and **Promotions** for demand spikes.

---

## Executive Story (How this demonstrates Buyer II excellence)

✅ **Operational excellence under pressure**: daily delivery planner + exception queue  
✅ **Inventory accuracy**: discrepancy workflows + cycle-count variance analysis  
✅ **Negotiation + vendor performance**: scorecards, OTIF, PPV, corrective actions  
✅ **Cross-functional communication**: ops manager views per island + promo readiness  
✅ **Excel fluency**: includes a ready-to-use Excel workbook template for buyers  
✅ **Compliance mindset**: audit artifacts + simple compliance checklist

---

## Notes
- All data is **synthetic** and safe to share publicly.
- This project is intentionally designed to be **credible but readable** for executives.

