import streamlit as st
import pandas as pd

from src.dashboard.utils.db import (
    get_company_list,
    get_reports
)


st.title("📄 Annual Reports")


companies = get_company_list()


company = st.selectbox(
    "Search Company",
    companies["company_name"]
)


company_id = companies[
    companies["company_name"] == company
]["id"].iloc[0]


reports = get_reports(company_id)


if reports.empty:

    st.error(
        "🔴 Report unavailable"
    )

else:

    st.subheader(
        f"{company} - Available Reports"
    )


    for _, row in reports.iterrows():

        year = row["year"]
        url = row["annual_report"]


        st.write(
            f"📅 {year}"
        )


        if pd.isna(url) or url == "":

            st.error(
                "Report unavailable"
            )

        else:

            st.link_button(
                "Open Annual Report PDF",
                url
            )