import streamlit as st

from src.screener.engine import (
    load_dataset,
    load_config,
    run_preset
)

st.title("🔍 N100 Stock Screener")

# Load data once
df = load_dataset()
config = load_config()

presets = {
    "Quality Compounder": "quality_compounder",
    "Value Pick": "value_pick",
    "Growth Accelerator": "growth_accelerator",
    "Dividend Champion": "dividend_champion",
    "Debt Free Bluechip": "debt_free_bluechip",
    "Turnaround Watch": "turnaround_watch",
}

selected = st.selectbox(
    "Choose Preset",
    list(presets.keys())
)

st.write("Selected Preset:", presets[selected])


result = run_preset(
    df,
    config,
    presets[selected]
)

st.write("Companies Found:", len(result))

if result.empty:
    st.warning("No companies matched this preset.")
    st.stop()

# Sort by score
result = result.sort_values(
    "composite_quality_score",
    ascending=False
)

# KPI Cards
c1, c2, c3 = st.columns(3)

c1.metric(
    "Companies",
    len(result)
)

c2.metric(
    "Average ROE",
    f"{result['return_on_equity_pct'].mean():.2f}%"
)

c3.metric(
    "Average Score",
    f"{result['composite_quality_score'].mean():.2f}"
)

st.divider()

# Search
search = st.text_input("🔎 Search Company")

if search:
    result = result[
        result["company_name"].str.contains(
            search,
            case=False,
            na=False
        )
    ]

# Columns to display
display_cols = [
    "company_name",
    "broad_sector",
    "return_on_equity_pct",
    "debt_to_equity",
    "pe_ratio",
    "pb_ratio",
    "market_cap_crore",
    "composite_quality_score",
]

display_cols = [c for c in display_cols if c in result.columns]

st.dataframe(
    result[display_cols],
    use_container_width=True,
    hide_index=True,
)

# Download CSV
csv = result.to_csv(index=False)

st.download_button(
    "📥 Download Results",
    csv,
    file_name="screener_results.csv",
    mime="text/csv",
)

if result.empty:
    st.warning(
        "No companies match current filters. Try relaxing the criteria."
    )