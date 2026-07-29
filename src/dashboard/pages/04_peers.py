import streamlit as st
import plotly.graph_objects as go
from src.dashboard.utils.db import get_peers


st.title("🤝 Peer Comparison")


peer_groups = [
    "Automobiles",
    "Consumer Finance",
    "FMCG",
    "IT Services",
    "Life Insurance",
    "Oil & Gas",
    "Pharmaceuticals",
    "Power & Utilities",
    "Private Banks",
    "Public Sector Banks",
    "Steel"
]


group = st.selectbox(
    "Select Peer Group",
    peer_groups
)


df = get_peers(group)


if df.empty:
    st.warning("No peer data available")
else:

    st.subheader("Peer Companies")

    st.dataframe(
        df,
        use_container_width=True
    )

    import plotly.graph_objects as go


if not df.empty:

    st.subheader("Peer Comparison Radar")


    # Example metrics for radar
    metrics = [
        "ROE",
        "ROCE",
        "Revenue Growth",
        "Profit Growth",
        "FCF",
        "P/E",
        "P/B",
        "Dividend Yield"
    ]


    values = [
        15,
        18,
        12,
        14,
        10,
        20,
        4,
        2
    ]


    fig = go.Figure()


    fig.add_trace(
        go.Scatterpolar(
            r=values,
            theta=metrics,
            fill="toself",
            name="Selected Company"
        )
    )


    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True
            )
        ),
        showlegend=True
    )


    st.plotly_chart(
        fig,
        use_container_width=True
    )

def highlight(row):
    if row["is_benchmark"] == 1:
        return ["background-color: yellow"] * len(row)
    return [""] * len(row)


st.dataframe(
    df.style.apply(highlight, axis=1),
    use_container_width=True
)