import os
import sqlite3

import matplotlib.pyplot as plt
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from src.analytics.cashflow_kpis import free_cash_flow

# ---------------------------------------------------------
# PATHS
# ---------------------------------------------------------

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

DB_CANDIDATES = [
    os.path.join(PROJECT_ROOT, "nifty100.db"),
    os.path.join(PROJECT_ROOT, "data", "nifty100.db"),
]

OUTPUT_DIR = os.path.join(PROJECT_ROOT, "output")
REPORTS_DIR = os.path.join(PROJECT_ROOT, "reports")

CLUSTER_OUTPUT = os.path.join(OUTPUT_DIR, "cluster_labels.csv")

ELBOW_OUTPUT = os.path.join(REPORTS_DIR, "elbow_plot.png")


# ---------------------------------------------------------
# DATABASE
# ---------------------------------------------------------


def get_db_path():
    """Return the first available SQLite database path."""

    for path in DB_CANDIDATES:
        if os.path.exists(path):
            return path

    raise FileNotFoundError(
        "nifty100.db was not found in the project root or data/ directory."
    )


def load_data():
    """Load company, sector, ratio, P&L and cash-flow data."""

    db_path = get_db_path()
    conn = sqlite3.connect(db_path)

    companies = pd.read_sql(
        """
        SELECT
            id AS company_id,
            company_name
        FROM companies
        """,
        conn,
    )

    sectors = pd.read_sql(
        """
        SELECT
            company_id,
            broad_sector
        FROM sectors
        """,
        conn,
    )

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

    cashflow = pd.read_sql(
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

    return companies, sectors, ratios, pnl, cashflow


# ---------------------------------------------------------
# LATEST YEAR RATIOS
# ---------------------------------------------------------


def get_latest_ratios(ratios):
    """Return the latest available ratio record for each company."""

    ratios = ratios.sort_values(["company_id", "year"])

    latest = ratios.groupby("company_id", as_index=False).tail(1).copy()

    return latest[
        [
            "company_id",
            "return_on_equity_pct",
            "debt_to_equity",
            "operating_profit_margin_pct",
        ]
    ]


# ---------------------------------------------------------
# CAGR
# ---------------------------------------------------------


def calculate_cagr(start, end, years):
    """Calculate CAGR for positive starting and ending values."""

    if pd.isna(start) or pd.isna(end):
        return None

    if years <= 0 or start <= 0 or end <= 0:
        return None

    return ((end / start) ** (1 / years) - 1) * 100


def calculate_5yr_cagr(group, value_column):
    """Calculate five-year CAGR from annual financial observations."""

    group = group.copy()

    # Extract 4-digit year from values such as:
    # Mar 2024
    # Dec 2022
    # Mar 2016 9m
    # Mar 2023 15
    group["year_num"] = group["year"].astype(str).str.extract(r"(\d{4})", expand=False)

    group["year_num"] = pd.to_numeric(
        group["year_num"],
        errors="coerce",
    )

    group[value_column] = pd.to_numeric(
        group[value_column],
        errors="coerce",
    )

    # Remove TTM / invalid years / missing values
    group = group.dropna(subset=["year_num", value_column])

    # TTM does not contain a normal calendar/fiscal year,
    # so it is naturally excluded because it has no 4-digit year.
    if group.empty:
        return None

    # Prefer normal annual observations.
    # If duplicate years exist, keep the first valid observation.
    group = group.sort_values("year_num").drop_duplicates(
        subset=["year_num"],
        keep="first",
    )

    if len(group) < 2:
        return None

    latest_year = int(group["year_num"].max())
    target_year = latest_year - 5

    # Find the observation at or before the target year.
    historical = group[group["year_num"] <= target_year]

    if historical.empty:
        return None

    start_row = historical.iloc[-1]

    # Latest observation
    latest_rows = group[group["year_num"] == latest_year]

    end_row = latest_rows.iloc[-1]

    start_value = start_row[value_column]
    end_value = end_row[value_column]

    # CAGR requires positive starting and ending values.
    if start_value <= 0 or end_value <= 0:
        return None

    actual_years = latest_year - int(start_row["year_num"])

    if actual_years <= 0:
        return None

    return calculate_cagr(
        start_value,
        end_value,
        actual_years,
    )


def build_cagr_features(pnl, cashflow):
    """Build five-year revenue and free-cash-flow CAGR features."""

    # -----------------------------
    # Revenue CAGR
    # -----------------------------
    revenue_results = []

    for company_id, group in pnl.groupby("company_id"):
        cagr = calculate_5yr_cagr(
            group,
            "sales",
        )

        revenue_results.append(
            {
                "company_id": company_id,
                "revenue_cagr_5yr": cagr,
            }
        )

    revenue_cagr = pd.DataFrame(revenue_results)

    # -----------------------------
    # Free Cash Flow
    # FCF = CFO + CFI
    # -----------------------------
    cashflow = cashflow.copy()

    cashflow["free_cash_flow"] = cashflow.apply(
        lambda row: free_cash_flow(
            row["operating_activity"],
            row["investing_activity"],
        ),
        axis=1,
    )

    # -----------------------------
    # FCF CAGR
    # -----------------------------
    fcf_results = []

    for company_id, group in cashflow.groupby("company_id"):
        cagr = calculate_5yr_cagr(
            group,
            "free_cash_flow",
        )

        fcf_results.append(
            {
                "company_id": company_id,
                "fcf_cagr_5yr": cagr,
            }
        )

    fcf_cagr = pd.DataFrame(fcf_results)

    return revenue_cagr, fcf_cagr


# ---------------------------------------------------------
# SECTOR MEDIAN IMPUTATION
# ---------------------------------------------------------


def impute_sector_medians(df, feature_columns):
    """Fill missing feature values using broad-sector medians."""

    for column in feature_columns:

        sector_medians = df.groupby("broad_sector")[column].transform("median")

        df[column] = df[column].fillna(sector_medians)

        # Final fallback if an entire sector has no value
        df[column] = df[column].fillna(df[column].median())

    return df


# ---------------------------------------------------------
# ELBOW
# ---------------------------------------------------------


def generate_elbow_plot(X_scaled):
    """Generate and save KMeans elbow plot for k=2 through k=10."""

    k_values = range(2, 11)
    inertias = []

    for k in k_values:

        model = KMeans(
            n_clusters=k,
            random_state=42,
            n_init=10,
        )

        model.fit(X_scaled)

        inertias.append(model.inertia_)

    os.makedirs(REPORTS_DIR, exist_ok=True)

    plt.figure(figsize=(9, 6))

    plt.plot(
        list(k_values),
        inertias,
        marker="o",
    )

    plt.axvline(
        x=5,
        linestyle="--",
        label="Selected k = 5",
    )

    plt.xlabel("Number of Clusters (k)")
    plt.ylabel("Inertia")
    plt.title("KMeans Elbow Plot")

    plt.xticks(list(k_values))
    plt.legend()
    plt.grid(alpha=0.3)

    plt.tight_layout()

    plt.savefig(
        ELBOW_OUTPUT,
        dpi=150,
        bbox_inches="tight",
    )

    plt.close()

    print(f"Elbow plot saved: {ELBOW_OUTPUT}")


# ---------------------------------------------------------
# CLUSTER NAMING
# ---------------------------------------------------------


def assign_cluster_names(cluster_profile):
    """Assign descriptive names based on cluster financial profiles."""

    profile = cluster_profile.copy()

    # Overall score based on relative ranking of the five features.
    #
    # Higher ROE, revenue CAGR, FCF CAGR and OPM are positive.
    # Lower D/E is positive.

    profile["roe_rank"] = profile["return_on_equity_pct"].rank()

    profile["revenue_rank"] = profile["revenue_cagr_5yr"].rank()

    profile["fcf_rank"] = profile["fcf_cagr_5yr"].rank()

    profile["opm_rank"] = profile["operating_profit_margin_pct"].rank()

    profile["de_rank"] = profile["debt_to_equity"].rank(ascending=False)

    profile["quality_score"] = (
        profile["roe_rank"]
        + profile["revenue_rank"]
        + profile["fcf_rank"]
        + profile["opm_rank"]
        + profile["de_rank"]
    )

    profile = profile.sort_values("quality_score")

    cluster_ids = list(profile.index)

    names = [
        "High-Quality Compounders",
        "Emerging Growth",
        "Defensive Dividend Payers",
        "Value Cyclicals",
        "Distressed or Turnaround",
    ]

    mapping = {}

    for cluster_id, name in zip(
        cluster_ids,
        names,
    ):
        mapping[cluster_id] = name

    return mapping


# ---------------------------------------------------------
# MAIN CLUSTERING
# ---------------------------------------------------------


def run_clustering():
    """Run the complete Day 36 KMeans clustering pipeline."""

    print("=" * 60)
    print("N100 FINANCIAL INTELLIGENCE")
    print("DAY 36 - KMEANS CLUSTERING")
    print("=" * 60)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(REPORTS_DIR, exist_ok=True)

    # Load data
    (
        companies,
        sectors,
        ratios,
        pnl,
        cashflow,
    ) = load_data()

    print(f"Companies loaded: {len(companies)}")

    # Latest financial ratios
    latest_ratios = get_latest_ratios(ratios)

    # CAGR features
    revenue_cagr, fcf_cagr = build_cagr_features(
        pnl,
        cashflow,
    )

    # Combine
    df = companies.merge(
        sectors,
        on="company_id",
        how="left",
    )

    df = df.merge(
        latest_ratios,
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

    feature_columns = [
        "return_on_equity_pct",
        "debt_to_equity",
        "revenue_cagr_5yr",
        "fcf_cagr_5yr",
        "operating_profit_margin_pct",
    ]

    print("\nMissing values BEFORE imputation:")

    print(df[feature_columns].isna().sum())

    # Sector-median imputation
    df = impute_sector_medians(
        df,
        feature_columns,
    )

    print("\nMissing values AFTER imputation:")

    print(df[feature_columns].isna().sum())

    # Final fallback check
    if df[feature_columns].isna().any().any():
        raise ValueError("Missing values still exist after imputation.")

    # StandardScaler
    scaler = StandardScaler()

    X_scaled = scaler.fit_transform(df[feature_columns])

    print("\nFeatures scaled using StandardScaler.")

    # Elbow plot
    generate_elbow_plot(X_scaled)

    # KMeans
    kmeans = KMeans(
        n_clusters=5,
        random_state=42,
        n_init=10,
    )

    df["cluster_id"] = kmeans.fit_predict(X_scaled)

    # Distance from centroid
    distances = kmeans.transform(X_scaled)

    df["distance_from_centroid"] = [
        distances[i, cluster_id] for i, cluster_id in enumerate(df["cluster_id"])
    ]

    # Cluster profile
    cluster_profile = df.groupby("cluster_id")[feature_columns].mean()

    cluster_names = assign_cluster_names(cluster_profile)

    df["cluster_name"] = df["cluster_id"].map(cluster_names)

    # Sort output
    output = df[
        [
            "company_id",
            "cluster_id",
            "cluster_name",
            "distance_from_centroid",
        ]
    ].sort_values(["cluster_id", "company_id"])

    output.to_csv(
        CLUSTER_OUTPUT,
        index=False,
    )

    # Print summary
    print("\nCluster distribution:")

    print(output["cluster_name"].value_counts())

    print("\nCluster names:")

    for cluster_id, name in cluster_names.items():
        print(f"Cluster {cluster_id}: {name}")

    print(f"\nCluster labels saved: " f"{CLUSTER_OUTPUT}")

    print(f"Total companies clustered: " f"{len(output)}")

    print("=" * 60)
    print("DAY 36 COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    run_clustering()
