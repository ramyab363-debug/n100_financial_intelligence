import streamlit as st
import plotly.express as px

from src.dashboard.utils.db import get_capital_data


st.title("🌳 Capital Allocation Map")


df =get_capital_data()


df = df.dropna(
    subset=[
        "company_name",
        "market_cap_crore",
        "return_on_equity_pct"
    ]
)


def classify(row):

    if row["return_on_equity_pct"] >= 25:
        return "High ROE Compounder"

    elif row["debt_to_equity"] <= 0.5:
        return "Debt Free"

    elif row["free_cash_flow_cr"] > 0:
        return "Cash Generator"

    elif row["return_on_equity_pct"] < 10:
        return "Turnaround"

    else:
        return "Balanced"


df["capital_pattern"] = df.apply(
    classify,
    axis=1
)


fig = px.treemap(
    df,
    path=[
        "capital_pattern",
        "company_name"
    ],
    values="market_cap_crore",
    title="Capital Allocation Patterns"
)


st.plotly_chart(
    fig,
    use_container_width=True
)


st.subheader("Companies by Pattern")


pattern = st.selectbox(
    "Select Pattern",
    df["capital_pattern"].unique()
)


st.dataframe(
    df[
        df["capital_pattern"] == pattern
    ][
        [
            "company_name",
            "capital_pattern",
            "market_cap_crore"
        ]
    ],
    use_container_width=True
)