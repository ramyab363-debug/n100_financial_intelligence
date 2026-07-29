import streamlit as st
import plotly.express as px

from src.dashboard.utils.db import (
    get_company_list,
    get_company_trends
)


st.title("📈 Trend Analysis")


companies = get_company_list()


company = st.selectbox(
    "Select Company",
    companies["company_name"]
)


company_id = companies[
    companies["company_name"] == company
]["id"].iloc[0]


df = get_company_trends(company_id)


if df.empty:

    st.warning(
        "No trend data available"
    )

else:

    st.subheader(
        f"{company} - Revenue & Profit Trend"
    )


    fig = px.line(
        df,
        x="year",
        y=["sales","net_profit"],
        markers=True
    )


    st.plotly_chart(
        fig,
        use_container_width=True
    )


    st.dataframe(
        df,
        use_container_width=True
    )