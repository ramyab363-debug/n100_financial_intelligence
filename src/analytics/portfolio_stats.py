import os
import sqlite3

import pandas as pd

DB_PATH = "nifty100.db"
OUTPUT_PATH = "output/portfolio_stats.csv"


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
    "book_value_per_share",
    "dividend_payout_ratio_pct",
    "total_debt_cr",
    "cash_from_operations_cr",
]


def extract_year(series):
    """Extract year from values such as 'Mar 2024'."""

    return pd.to_numeric(
        series.astype(str).str.extract(r"(\d{4})", expand=False),
        errors="coerce",
    )


def load_latest_data():
    """Load the latest financial year for each company."""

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
            book_value_per_share,
            dividend_payout_ratio_pct,
            total_debt_cr,
            cash_from_operations_cr
        FROM financial_ratios
        """,
        conn,
    )

    conn.close()

    df["year_num"] = extract_year(df["year"])

    df = df.dropna(subset=["year_num"])

    # Keep latest year for every company
    df = df.sort_values(["company_id", "year_num"]).groupby("company_id").tail(1).copy()

    return df


def generate_portfolio_stats():

    print("\n" + "=" * 70)
    print("DAY 37 - PORTFOLIO STATISTICS")
    print("=" * 70)

    df = load_latest_data()

    print(f"\nCompanies analysed: {len(df)}")

    stats = []

    for metric in KPIS:

        values = pd.to_numeric(
            df[metric],
            errors="coerce",
        ).dropna()

        if values.empty:
            continue

        stats.append(
            {
                "kpi": metric,
                "P10": values.quantile(0.10),
                "P25": values.quantile(0.25),
                "P50": values.quantile(0.50),
                "P75": values.quantile(0.75),
                "P90": values.quantile(0.90),
                "Mean": values.mean(),
                "Std": values.std(),
            }
        )

    stats_df = pd.DataFrame(stats)

    # Round numerical values
    numeric_columns = [
        "P10",
        "P25",
        "P50",
        "P75",
        "P90",
        "Mean",
        "Std",
    ]

    stats_df[numeric_columns] = stats_df[numeric_columns].round(2)

    os.makedirs(
        "output",
        exist_ok=True,
    )

    stats_df.to_csv(
        OUTPUT_PATH,
        index=False,
    )

    print("\n" + "=" * 70)
    print("PORTFOLIO STATISTICS")
    print("=" * 70)

    print(stats_df.to_string(index=False))

    print(f"\nSaved: " f"{os.path.abspath(OUTPUT_PATH)}")

    print("\n" + "=" * 70)
    print("PORTFOLIO STATISTICS COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    generate_portfolio_stats()
