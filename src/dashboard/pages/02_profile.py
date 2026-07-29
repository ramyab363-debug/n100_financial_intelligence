import streamlit as st

from src.dashboard.utils.db import (
    get_company_list,
    get_company_profile
)


st.title("🏢 Company Profile")


companies = get_company_list()


if companies.empty:
    st.error("No companies found.")
    st.stop()


selected = st.selectbox(
    "Select Company",
    companies["company_name"].tolist()
)


company_id = companies.loc[
    companies["company_name"] == selected,
    "id"
].iloc[0]


df = get_company_profile(company_id)


if df.empty:
    st.warning("Company data not available.")
    st.stop()


row = df.iloc[0]


st.header(row["company_name"])


st.write(
    f"**Sector:** {row.get('broad_sector','N/A')}"
)


col1, col2, col3, col4, col5, col6 = st.columns(6)


col1.metric(
    "ROE",
    f"{row.get('return_on_equity_pct',0):.2f}%"
)


col2.metric(
    "Free Cash Flow",
    f"₹ {row.get('free_cash_flow_cr',0):,.0f} Cr"
)

col3.metric(
    "Net Profit Margin",
    f"{row.get('net_profit_margin_pct',0):.2f}%"
)


col4.metric(
    "Debt / Equity",
    f"{row.get('debt_to_equity',0):.2f}"
)


col5.metric(
    "ROCE",
    f"{row.get('roce_percentage',0):.2f}%"
)

cagr = row.get("compounded_sales_growth")

if cagr is None:
    cagr = "N/A"
else:
    cagr = f"{float(cagr):.2f}%"


col6.metric(
    "Revenue CAGR",
    cagr
)

st.divider()

st.subheader("Company Information")

info = {
    "Company": row["company_name"],
    "Sector": row.get("broad_sector","N/A"),
    "ROCE": row.get("roce_percentage","N/A"),
    "Website": row.get("website","N/A")
}

st.table(info)


st.subheader("About Company")


st.write(
    row.get(
        "about_company",
        "Information not available."
    )
)