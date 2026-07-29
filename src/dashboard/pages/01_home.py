import streamlit as st
import plotly.express as px
import pandas as pd

from src.dashboard.utils.db import get_home_data



st.title("📈 Nifty 100 Financial Intelligence")

df = get_home_data()


# Convert numeric columns
df["compounded_sales_growth"] = pd.to_numeric(
    df["compounded_sales_growth"],
    errors="coerce"
)

total_companies = df["company_name"].nunique()

# Latest available year
df["year_num"] = (
    df["year"]
    .astype(str)
    .str.extract(r'(\d{4})')
    .astype(float)
)

latest = df["year_num"].max()

df = df[df["year_num"] == latest]
# ==========================
# KPI CARDS
# ==========================

c1, c2, c3, c4, c5, c6 = st.columns(6)

c1.metric(
    "Average ROE",
    f"{df['return_on_equity_pct'].mean():.2f}%"
)

c2.metric(
    "Median P/E",
    f"{df['pe_ratio'].median():.2f}"
)

c3.metric(
    "Median D/E",
    f"{df['debt_to_equity'].median():.2f}"
)

c4.metric(
    "Companies",
    total_companies
)

c5.metric(
    "Median Revenue CAGR 5yr",
    "N/A"
    if df["compounded_sales_growth"].isna().all()
    else f"{df['compounded_sales_growth'].median():.2f}%"
)

c6.metric(
    "Debt-Free Companies",
    int((df["debt_to_equity"] == 0).sum())
    
)

st.divider()

# ==========================
# DONUT CHART
# ==========================

sector = (
    df.groupby("broad_sector")
      .size()
      .reset_index(name="Companies")
)

fig = px.pie(
    sector,
    names="broad_sector",
    values="Companies",
    hole=0.55,
    title="Sector Distribution"
)

st.plotly_chart(fig, use_container_width=True)

st.divider()

st.subheader("🏆 Top 5 Quality Companies")

quality = df.copy()

quality["quality_score"] = (
    quality["return_on_equity_pct"].fillna(0)
    -
    (quality["debt_to_equity"].fillna(0) * 10)
)

top5 = (
    quality.sort_values(
        "quality_score",
        ascending=False
    )
    [
        [
            "company_name",
            "return_on_equity_pct",
            "debt_to_equity",
            "quality_score"
        ]
    ]
    .head(5)
)

top5.columns = [
    "Company",
    "ROE (%)",
    "Debt/Equity",
    "Quality Score"
]

st.dataframe(
    top5,
    use_container_width=True,
    hide_index=True
)


