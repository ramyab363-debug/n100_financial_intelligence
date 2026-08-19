import os
import sqlite3

import pandas as pd

DB_PATH = "nifty100.db"
OUTPUT_PATH = "output/outlier_report.csv"


# ============================================================
# KPIs FOR OUTLIER DETECTION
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


# ============================================================
# EXTRACT YEAR
# ============================================================


def extract_year(series):
    """Extract numerical year from values like 'Mar 2024'."""

    return pd.to_numeric(
        series.astype(str).str.extract(
            r"(\d{4})",
            expand=False,
        ),
        errors="coerce",
    )


# ============================================================
# LOAD DATA
# ============================================================


def load_data():

    conn = sqlite3.connect(DB_PATH)

    ratios = pd.read_sql(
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

    sectors = pd.read_sql(
        """
        SELECT
            company_id,
            broad_sector,
            sub_sector
        FROM sectors
        """,
        conn,
    )

    conn.close()

    return ratios, sectors


# ============================================================
# LATEST YEAR PER COMPANY
# ============================================================


def get_latest_data():

    ratios, sectors = load_data()

    ratios["year_num"] = extract_year(ratios["year"])

    ratios = ratios.dropna(subset=["year_num"])

    # Latest available financial year
    ratios = (
        ratios.sort_values(["company_id", "year_num"])
        .groupby("company_id")
        .tail(1)
        .copy()
    )

    # Add sector information
    df = ratios.merge(
        sectors,
        on="company_id",
        how="left",
    )

    return df


# ============================================================
# CALCULATE Z-SCORES
# ============================================================


def calculate_z_scores(df):

    df = df.copy()

    zscore_columns = []

    for metric in KPIS:

        zscore_column = f"{metric}_zscore"

        zscore_columns.append(zscore_column)

        # Convert metric to numeric
        df[metric] = pd.to_numeric(
            df[metric],
            errors="coerce",
        )

        # Mean within broad sector
        sector_mean = df.groupby("broad_sector")[metric].transform("mean")

        # Standard deviation within broad sector
        sector_std = df.groupby("broad_sector")[metric].transform("std")

        # Z-score
        df[zscore_column] = (df[metric] - sector_mean) / sector_std

    return df, zscore_columns


# ============================================================
# FLAG OUTLIERS
# ============================================================


def flag_outliers(df, zscore_columns):

    df = df.copy()

    # Maximum absolute Z-score across all KPIs
    df["max_abs_zscore"] = df[zscore_columns].abs().max(axis=1)

    # Flag if ANY KPI has |Z| > 3
    df["is_outlier"] = df["max_abs_zscore"] > 3

    # Identify which metrics caused the flag
    def get_outlier_metrics(row):

        metrics = []

        for metric in KPIS:

            z_column = f"{metric}_zscore"

            value = row[z_column]

            if pd.notna(value) and abs(value) > 3:
                metrics.append(metric)

        return ", ".join(metrics)

    df["outlier_metrics"] = df.apply(
        get_outlier_metrics,
        axis=1,
    )

    return df


# ============================================================
# GENERATE REPORT
# ============================================================


def generate_outlier_report():

    print("\n" + "=" * 70)
    print("DAY 37 - OUTLIER DETECTION")
    print("=" * 70)

    df = get_latest_data()

    print(f"\nCompanies analysed: {len(df)}")

    print("\nSector distribution:")

    print(df["broad_sector"].value_counts())

    # Calculate Z-scores
    df, zscore_columns = calculate_z_scores(df)

    # Flag outliers
    df = flag_outliers(
        df,
        zscore_columns,
    )

    # --------------------------------------------------------
    # Keep only outliers
    # --------------------------------------------------------

    outliers = df[df["is_outlier"]].copy()

    # --------------------------------------------------------
    # Columns for final report
    # --------------------------------------------------------

    output_columns = [
        "company_id",
        "year",
        "broad_sector",
        "sub_sector",
    ]

    output_columns += KPIS

    output_columns += zscore_columns

    output_columns += [
        "max_abs_zscore",
        "is_outlier",
        "outlier_metrics",
    ]

    outliers = outliers[output_columns]

    # Sort strongest outliers first
    outliers = outliers.sort_values(
        "max_abs_zscore",
        ascending=False,
    )

    # --------------------------------------------------------
    # Save
    # --------------------------------------------------------

    os.makedirs(
        "output",
        exist_ok=True,
    )

    outliers.to_csv(
        OUTPUT_PATH,
        index=False,
    )

    print(f"\nOutliers detected: " f"{len(outliers)}")

    print("\nTop outliers:")

    if len(outliers) > 0:

        print(
            outliers[
                [
                    "company_id",
                    "broad_sector",
                    "max_abs_zscore",
                    "outlier_metrics",
                ]
            ]
            .head(20)
            .to_string(index=False)
        )

    else:

        print("No companies exceeded " "|Z-score| > 3.")

    print(f"\nSaved: " f"{os.path.abspath(OUTPUT_PATH)}")

    print("\n" + "=" * 70)

    print("OUTLIER DETECTION COMPLETE")

    print("=" * 70)


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    generate_outlier_report()
