import streamlit as st
import plotly.express as px

from src.dashboard.utils.db import get_sector_analysis


st.title("🏢 Sector Analysis")


df = get_sector_analysis()


df = df.dropna(
    subset=[
        "broad_sector",
        "sales",
        "return_on_equity_pct",
        "market_cap_crore"
    ]
)


sector = st.selectbox(
    "Select Sector",
    ["All"] + sorted(df["broad_sector"].unique())
)


if sector != "All":

    df = df[
        df["broad_sector"] == sector
    ]


fig = px.scatter(
    df,
    x="sales",
    y="return_on_equity_pct",
    size="market_cap_crore",
    color="broad_sector",
    hover_name="company_name",
    title="Revenue vs ROE"
)


st.plotly_chart(
    fig,
    use_container_width=True
)


st.subheader("Sector Data")

st.dataframe(
    df,
    use_container_width=True
)