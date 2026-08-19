import os
import sqlite3

import pandas as pd

DB_PATH = "nifty100.db"
CLUSTER_FILE = "output/cluster_labels.csv"


FEATURES = [
    "return_on_equity_pct",
    "debt_to_equity",
    "revenue_cagr_5yr",
    "fcf_cagr_5yr",
    "operating_profit_margin_pct",
]


def extract_year(series):
    """Extract 4-digit year from values like 'Mar 2024' or 'Dec 2022'."""

    return pd.to_numeric(
        series.astype(str).str.extract(r"(\d{4})", expand=False),
        errors="coerce",
    )


def load_cluster_data():
    """Load cluster assignments and financial features."""

    clusters = pd.read_csv(CLUSTER_FILE)

    conn = sqlite3.connect(DB_PATH)

    ratios = pd.read_sql(
        """
        SELECT
            company_id,
            year,
            return_on_equity_pct,
            debt_to_equity,
            operating_profit_margin_pct
        FROM financial_ratios
        """,
        conn,
    )

    pnl = pd.read_sql(
        """
        SELECT
            company_id,
            year,
            sales
        FROM profitandloss
        """,
        conn,
    )

    cf = pd.read_sql(
        """
        SELECT
            company_id,
            year,
            operating_activity,
            investing_activity
        FROM cashflow
        """,
        conn,
    )

    conn.close()

    # ---------------------------------------------------------
    # Extract usable years
    # ---------------------------------------------------------

    ratios["year_num"] = extract_year(ratios["year"])
    pnl["year_num"] = extract_year(pnl["year"])
    cf["year_num"] = extract_year(cf["year"])

    # ---------------------------------------------------------
    # Latest ratio observation per company
    # ---------------------------------------------------------

    ratios = (
        ratios.dropna(subset=["year_num"])
        .sort_values("year_num")
        .groupby("company_id")
        .tail(1)
    )

    return clusters, ratios, pnl, cf


def calculate_cagr(group, value_column):
    """Calculate 5-year CAGR using actual financial years."""

    group = group.copy()

    group["year_num"] = extract_year(group["year"])

    group[value_column] = pd.to_numeric(
        group[value_column],
        errors="coerce",
    )

    group = group.dropna(subset=["year_num", value_column]).sort_values("year_num")

    # Remove duplicate year observations
    group = group.drop_duplicates(
        subset=["year_num"],
        keep="first",
    )

    if len(group) < 2:
        return None

    latest_year = int(group["year_num"].max())
    target_year = latest_year - 5

    latest_rows = group[group["year_num"] == latest_year]

    historical = group[group["year_num"] <= target_year]

    if latest_rows.empty or historical.empty:
        return None

    start_row = historical.iloc[-1]
    end_row = latest_rows.iloc[-1]

    start = start_row[value_column]
    end = end_row[value_column]

    if start <= 0 or end <= 0:
        return None

    actual_years = int(end_row["year_num"]) - int(start_row["year_num"])

    if actual_years <= 0:
        return None

    return ((end / start) ** (1 / actual_years) - 1) * 100


def build_features():
    """Build latest financial features for each company."""

    clusters, ratios, pnl, cf = load_cluster_data()

    # ---------------------------------------------------------
    # Revenue CAGR
    # ---------------------------------------------------------

    revenue_records = []

    for company_id, group in pnl.groupby("company_id"):

        cagr = calculate_cagr(
            group,
            "sales",
        )

        revenue_records.append(
            {
                "company_id": company_id,
                "revenue_cagr_5yr": cagr,
            }
        )

    revenue_cagr = pd.DataFrame(revenue_records)

    # ---------------------------------------------------------
    # Free Cash Flow
    # FCF = CFO + CFI
    # ---------------------------------------------------------

    cf = cf.copy()

    cf["operating_activity"] = pd.to_numeric(
        cf["operating_activity"],
        errors="coerce",
    )

    cf["investing_activity"] = pd.to_numeric(
        cf["investing_activity"],
        errors="coerce",
    )

    cf["fcf"] = cf["operating_activity"] + cf["investing_activity"]

    # ---------------------------------------------------------
    # FCF CAGR
    # ---------------------------------------------------------

    fcf_records = []

    for company_id, group in cf.groupby("company_id"):

        cagr = calculate_cagr(
            group,
            "fcf",
        )

        fcf_records.append(
            {
                "company_id": company_id,
                "fcf_cagr_5yr": cagr,
            }
        )

    fcf_cagr = pd.DataFrame(fcf_records)

    # ---------------------------------------------------------
    # Merge everything
    # ---------------------------------------------------------

    df = clusters.merge(
        ratios,
        on="company_id",
        how="left",
    )

    df = df.merge(
        revenue_cagr,
        on="company_id",
        how="left",
    )

    df = df.merge(
        fcf_cagr,
        on="company_id",
        how="left",
    )

    return df


def profile_clusters():
    """Generate mean and median statistics for each cluster."""

    df = build_features()

    print("\n" + "=" * 70)
    print("DAY 37 - CLUSTER PROFILING")
    print("=" * 70)

    print("\nCompanies:", len(df))

    print("\nMissing values:")
    print(df[FEATURES].isna().sum())

    print("\nCluster distribution:")

    print(df["cluster_name"].value_counts().sort_index())

    # ---------------------------------------------------------
    # Mean
    # ---------------------------------------------------------

    mean_profile = df.groupby(["cluster_id", "cluster_name"])[FEATURES].mean().round(2)

    # ---------------------------------------------------------
    # Median
    # ---------------------------------------------------------

    median_profile = (
        df.groupby(["cluster_id", "cluster_name"])[FEATURES].median().round(2)
    )

    print("\n" + "=" * 70)
    print("CLUSTER MEAN PROFILE")
    print("=" * 70)

    print(mean_profile)

    print("\n" + "=" * 70)
    print("CLUSTER MEDIAN PROFILE")
    print("=" * 70)

    print(median_profile)

    # ---------------------------------------------------------
    # Save
    # ---------------------------------------------------------

    os.makedirs(
        "output",
        exist_ok=True,
    )

    mean_profile.to_csv("output/cluster_mean_profile.csv")

    median_profile.to_csv("output/cluster_median_profile.csv")

    print(
        "\nSaved:"
        "\noutput/cluster_mean_profile.csv"
        "\noutput/cluster_median_profile.csv"
    )


if __name__ == "__main__":
    profile_clusters()
