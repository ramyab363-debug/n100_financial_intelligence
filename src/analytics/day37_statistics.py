import os
import sqlite3

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

DB_PATH = "nifty100.db"

OUTPUT_DIR = "reports"

HEATMAP_PATH = "reports/correlation_heatmap.png"


# ============================================================
# 10 KPIs REQUIRED FOR DAY 37
# ============================================================

KPIS = [
    "net_profit_margin_pct",
    "operating_profit_margin_pct",
    "return_on_equity_pct",
    "debt_to_equity",
    "interest_coverage",
    "asset_turnover",
    "free_cash_flow_cr",
    "capex_cr",
    "earnings_per_share",
    "dividend_payout_ratio_pct",
]


def extract_year(series):
    """Extract year from values such as 'Mar 2024'."""

    return pd.to_numeric(
        series.astype(str).str.extract(
            r"(\d{4})",
            expand=False,
        ),
        errors="coerce",
    )


# ============================================================
# LOAD LATEST YEAR DATA
# ============================================================


def load_latest_data():

    conn = sqlite3.connect(DB_PATH)

    df = pd.read_sql(
        """
        SELECT
            company_id,
            year,
            net_profit_margin_pct,
            operating_profit_margin_pct,
            return_on_equity_pct,
            debt_to_equity,
            interest_coverage,
            asset_turnover,
            free_cash_flow_cr,
            capex_cr,
            earnings_per_share,
            dividend_payout_ratio_pct
        FROM financial_ratios
        """,
        conn,
    )

    conn.close()

    # --------------------------------------------------------
    # Extract numerical year
    # --------------------------------------------------------

    df["year_num"] = extract_year(df["year"])

    # --------------------------------------------------------
    # Remove rows without a usable year
    # --------------------------------------------------------

    df = df.dropna(subset=["year_num"])

    # --------------------------------------------------------
    # Latest available year per company
    # --------------------------------------------------------

    df = df.sort_values(["company_id", "year_num"]).groupby("company_id").tail(1).copy()

    return df


# ============================================================
# CORRELATION HEATMAP
# ============================================================


def generate_correlation_heatmap():

    print("\n" + "=" * 70)
    print("DAY 37 - CORRELATION MATRIX")
    print("=" * 70)

    df = load_latest_data()

    print(f"\nCompanies used: {len(df)}")

    print(
        f"Latest observations: "
        f"{df['year_num'].min():.0f} - "
        f"{df['year_num'].max():.0f}"
    )

    # --------------------------------------------------------
    # Select KPI columns
    # --------------------------------------------------------

    kpi_data = df[KPIS].copy()

    # Convert all KPIs to numeric
    for column in KPIS:

        kpi_data[column] = pd.to_numeric(
            kpi_data[column],
            errors="coerce",
        )

    print("\nMissing values:")
    print(kpi_data.isna().sum())

    # --------------------------------------------------------
    # Pearson correlation
    # --------------------------------------------------------

    correlation = kpi_data.corr(method="pearson")

    print("\nPearson Correlation Matrix:")
    print(correlation.round(2))

    # --------------------------------------------------------
    # Create output directory
    # --------------------------------------------------------

    os.makedirs(
        OUTPUT_DIR,
        exist_ok=True,
    )

    # --------------------------------------------------------
    # Heatmap
    # --------------------------------------------------------

    plt.figure(figsize=(14, 11))

    sns.heatmap(
        correlation,
        annot=True,
        fmt=".2f",
        cmap="coolwarm",
        center=0,
        linewidths=0.5,
        square=True,
    )

    plt.title("Pearson Correlation Matrix — Latest Year")

    plt.xticks(
        rotation=45,
        ha="right",
    )

    plt.yticks(
        rotation=0,
    )

    plt.tight_layout()

    plt.savefig(
        HEATMAP_PATH,
        dpi=300,
        bbox_inches="tight",
    )

    plt.close()

    print(f"\nHeatmap saved: " f"{os.path.abspath(HEATMAP_PATH)}")


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    generate_correlation_heatmap()

    print("\n" + "=" * 70)

    print("CORRELATION HEATMAP COMPLETE")

    print("=" * 70)
