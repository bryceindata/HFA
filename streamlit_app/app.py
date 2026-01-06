import pandas as pd
import streamlit as st
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="HFA Buyer II Executive Dashboard", layout="wide")

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data" / "processed"

@st.cache_data
def load(name: str) -> pd.DataFrame:
    p = DATA / name
    if not p.exists():
        return pd.DataFrame()
    return pd.read_csv(p)

st.title("HFA Buyer II — Executive Dashboard (Dummy Data)")
st.caption("Service levels, OTIF, spoilage exposure, cost variance, promo readiness — designed for perishable distribution.")

kpi = load("kpi_daily.csv")
po = load("purchase_orders.csv")
ship = load("shipments.csv")
inv = load("inventory_daily.csv")
promo = load("promotions.csv")
stores = load("stores.csv")
vendors = load("vendors.csv")

if kpi.empty:
    st.warning("No processed data found. Run `python src/generate_dummy_data.py` from the repo root first.")
    st.stop()

# Filters
col1, col2, col3, col4 = st.columns([1.2, 1, 1, 1])
with col1:
    date_min = pd.to_datetime(kpi["date"]).min()
    date_max = pd.to_datetime(kpi["date"]).max()
    date_range = st.date_input("Date range", value=(date_max - pd.Timedelta(days=30), date_max), min_value=date_min.date(), max_value=date_max.date())
with col2:
    island = st.selectbox("Island", ["All"] + sorted(kpi["island"].unique().tolist()))
with col3:
    category = st.selectbox("Category", ["All"] + sorted(kpi["category"].unique().tolist()))
with col4:
    chain = st.selectbox("Customer chain", ["All"] + sorted(stores["chain"].unique().tolist()))

start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])

f = kpi.copy()
f["date"] = pd.to_datetime(f["date"])
f = f[(f["date"] >= start) & (f["date"] <= end)]
if island != "All":
    f = f[f["island"] == island]
if category != "All":
    f = f[f["category"] == category]
if chain != "All":
    # keep only rows tied to stores in chain
    chain_store_ids = set(stores.loc[stores["chain"] == chain, "store_id"].astype(str))
    f = f[f["store_id"].astype(str).isin(chain_store_ids)]

# Top KPIs
def kpi_card(label, value, fmt="{:,.2f}", help_text=None):
    st.metric(label, fmt.format(value) if value == value else "—", help=help_text)

m1, m2, m3, m4, m5, m6 = st.columns(6)
with m1:
    kpi_card("Fill Rate", f["fill_rate"].mean(), "{:.1%}", "Units delivered ÷ units requested")
with m2:
    kpi_card("OTIF", f["otif"].mean(), "{:.1%}", "On-time AND in-full shipment rate")
with m3:
    kpi_card("Near-Expiry $", f["near_expiry_value"].sum(), "${:,.0f}", "Inventory value within expiry risk window")
with m4:
    kpi_card("Spoilage $ (proxy)", f["spoilage_value"].sum(), "${:,.0f}", "Synthetic shrink/spoilage proxy")
with m5:
    kpi_card("PPV $", f["ppv_value"].sum(), "${:,.0f}", "Purchase price variance impact")
with m6:
    kpi_card("Promo Forecast MAPE", f["promo_mape"].mean(), "{:.1%}", "Mean absolute percent error during promos")

st.divider()

tab1, tab2, tab3, tab4 = st.tabs(["Service + OTIF", "Inventory Risk", "Cost + Vendors", "Promotions"])

with tab1:
    c1, c2 = st.columns(2)
    trend = f.groupby("date", as_index=False).agg(
        fill_rate=("fill_rate","mean"),
        otif=("otif","mean"),
        late_rate=("late_rate","mean"),
        short_rate=("short_rate","mean"),
    )
    with c1:
        fig = px.line(trend, x="date", y=["fill_rate","otif"], markers=True)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig2 = px.line(trend, x="date", y=["late_rate","short_rate"], markers=True)
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Exception Queue (Actionable)")
    ex = f.copy()
    ex["issue"] = ex.apply(lambda r: "Late" if r["late_rate"]>0.15 else ("Short" if r["short_rate"]>0.10 else ("Low Fill" if r["fill_rate"]<0.92 else "OK")), axis=1)
    ex = ex[ex["issue"]!="OK"].sort_values(["date","issue"], ascending=[False, True]).head(50)
    st.dataframe(ex[["date","island","store_id","category","issue","fill_rate","otif","late_rate","short_rate"]], use_container_width=True)

with tab2:
    st.subheader("Near-Expiry Exposure")
    invf = inv.copy()
    invf["date"] = pd.to_datetime(invf["date"])
    invf = invf[(invf["date"]>=start) & (invf["date"]<=end)]
    if island != "All":
        invf = invf[invf["island"] == island]
    if category != "All":
        invf = invf[invf["category"] == category]

    bysku = invf.groupby(["sku","category"], as_index=False).agg(
        on_hand=("on_hand","mean"),
        near_expiry_units=("near_expiry_units","sum"),
        near_expiry_value=("near_expiry_value","sum"),
        dos=("days_of_supply","mean"),
    ).sort_values("near_expiry_value", ascending=False).head(25)

    c1, c2 = st.columns([1.1, 1])
    with c1:
        fig = px.bar(bysku, x="sku", y="near_expiry_value")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = px.scatter(bysku, x="dos", y="near_expiry_value", hover_data=["sku","category","on_hand"])
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Inventory Detail (Top Risk)")
    st.dataframe(bysku, use_container_width=True)

with tab3:
    st.subheader("Cost Variance + Supplier Performance")
    if ship.empty or vendors.empty:
        st.info("Shipments or vendor table missing.")
    else:
        shipf = ship.copy()
        shipf["date"] = pd.to_datetime(shipf["date"])
        shipf = shipf[(shipf["date"]>=start) & (shipf["date"]<=end)]
        if island != "All":
            shipf = shipf[shipf["island"] == island]
        if category != "All":
            shipf = shipf[shipf["category"] == category]

        vendor_score = shipf.groupby(["vendor_id","vendor_name"], as_index=False).agg(
            otif=("otif","mean"),
            late_rate=("late","mean"),
            short_rate=("short","mean"),
            ppv_value=("ppv_value","sum"),
            spend=("extended_cost","sum"),
        ).sort_values(["otif","ppv_value"], ascending=[True, False])

        c1, c2 = st.columns(2)
        with c1:
            fig = px.scatter(vendor_score, x="spend", y="otif", size="spend", hover_data=["vendor_name","ppv_value","late_rate","short_rate"])
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            fig = px.bar(vendor_score.head(12), x="vendor_name", y="ppv_value")
            st.plotly_chart(fig, use_container_width=True)

        st.subheader("Supplier Scorecard (Top 25)")
        st.dataframe(vendor_score.head(25), use_container_width=True)

with tab4:
    st.subheader("Promo Readiness + Forecast Accuracy")
    if promo.empty:
        st.info("No promo table found.")
    else:
        pf = promo.copy()
        pf["start_date"] = pd.to_datetime(pf["start_date"])
        pf["end_date"] = pd.to_datetime(pf["end_date"])
        if category != "All":
            pf = pf[pf["category"] == category]
        if chain != "All":
            pf = pf[pf["chain"] == chain]

        upcoming = pf[pf["start_date"] >= start].sort_values("start_date").head(15)
        st.write("Upcoming promos (within selected window):")
        st.dataframe(upcoming[["chain","category","mechanic","discount_pct","start_date","end_date","forecast_uplift_pct"]], use_container_width=True)

        # promo MAPE trend from KPI table
        ptrend = f.groupby("date", as_index=False).agg(promo_mape=("promo_mape","mean"))
        fig = px.line(ptrend, x="date", y="promo_mape", markers=True)
        st.plotly_chart(fig, use_container_width=True)
