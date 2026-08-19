import pandas as pd
import streamlit as st

from src.dashboard.utils.db import get_company_list, get_company_profile

st.title("🏢 Company Profile")


# ============================================================
# COMPANY SELECTION
# ============================================================

companies = get_company_list()

if companies.empty:
    st.error("No companies found.")
    st.stop()


selected = st.selectbox("Select Company", companies["company_name"].tolist())


company_id = companies.loc[companies["company_name"] == selected, "id"].iloc[0]


# ============================================================
# LOAD PROFILE
# ============================================================

df = get_company_profile(company_id)


if df.empty:
    st.warning("Company data not available.")
    st.stop()


row = df.iloc[0]


# ============================================================
# COMPANY HEADER
# ============================================================

st.header(row["company_name"])


sector = row.get("broad_sector")

if pd.isna(sector):
    sector = "N/A"


st.write(f"**Sector:** {sector}")


# ============================================================
# KPI CARDS
# ============================================================

col1, col2, col3 = st.columns(3)


roe = row.get("return_on_equity_pct")

if pd.isna(roe):
    roe_display = "N/A"
else:
    roe_display = f"{float(roe):.2f}%"


col1.metric("ROE", roe_display)


fcf = row.get("free_cash_flow_cr")

if pd.isna(fcf):
    fcf_display = "N/A"
else:
    fcf_display = f"₹ {float(fcf):,.0f} Cr"


col2.metric("Free Cash Flow", fcf_display)


npm = row.get("net_profit_margin_pct")

if pd.isna(npm):
    npm_display = "N/A"
else:
    npm_display = f"{float(npm):.2f}%"


col3.metric("Net Profit Margin", npm_display)


col4, col5, col6 = st.columns(3)


de = row.get("debt_to_equity")

if pd.isna(de):
    de_display = "N/A"
else:
    de_display = f"{float(de):.2f}"


col4.metric("Debt / Equity", de_display)


roce = row.get("roce_percentage")

if pd.isna(roce):
    roce_display = "N/A"
else:
    roce_display = f"{float(roce):.2f}%"


col5.metric("ROCE", roce_display)


cagr = row.get("compounded_sales_growth")

if pd.isna(cagr):
    cagr_display = "N/A"
else:
    cagr_display = f"{float(cagr):.2f}%"


col6.metric("Revenue CAGR", cagr_display)


st.divider()


# ============================================================
# COMPANY INFORMATION
# ============================================================

st.subheader("🏢 Company Information")


website = row.get("website")

if pd.isna(website) or str(website).strip() == "":
    website = "Not available"


nse = row.get("nse_profile")

if pd.isna(nse) or str(nse).strip() == "":
    nse = "Not available"


bse = row.get("bse_profile")

if pd.isna(bse) or str(bse).strip() == "":
    bse = "Not available"


sub_sector = row.get("sub_sector")

if pd.isna(sub_sector):
    sub_sector = "N/A"


info = {
    "Company": row["company_name"],
    "Sector": sector,
    "Sub-sector": sub_sector,
    "ROCE": roce_display,
    "Website": website,
    "NSE Profile": nse,
    "BSE Profile": bse,
}


st.table(info)


# ============================================================
# ABOUT COMPANY
# ============================================================

st.subheader("📝 About Company")


about = row.get("about_company")


if pd.isna(about) or str(about).strip() == "":
    st.info("Company description is not available in the database.")
else:
    st.write(about)


# ============================================================
# ADDITIONAL ANALYSIS
# ============================================================

st.subheader("📊 Growth Metrics")


profit_cagr = row.get("compounded_profit_growth")
stock_cagr = row.get("stock_price_cagr")


if pd.isna(profit_cagr):
    profit_cagr_display = "N/A"
else:
    profit_cagr_display = f"{float(profit_cagr):.2f}%"


if pd.isna(stock_cagr):
    stock_cagr_display = "N/A"
else:
    stock_cagr_display = f"{float(stock_cagr):.2f}%"


g1, g2 = st.columns(2)


g1.metric("Profit CAGR", profit_cagr_display)


g2.metric("Stock Price CAGR", stock_cagr_display)


# ============================================================
# COMPANY LINKS
# ============================================================

st.subheader("🔗 Company Links")


if website != "Not available":
    st.link_button("🌐 Company Website", website)


if nse != "Not available":
    st.link_button("📈 NSE Profile", nse)


if bse != "Not available":
    st.link_button("📊 BSE Profile", bse)
