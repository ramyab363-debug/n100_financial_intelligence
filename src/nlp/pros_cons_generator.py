import sqlite3
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "nifty100.db"

OUTPUT = BASE_DIR / "output"
OUTPUT.mkdir(exist_ok=True)


def load_data():

    conn = sqlite3.connect(DB_PATH)

    query = """
    SELECT
        fr.company_id,
        c.company_name,

        fr.return_on_equity_pct,
        fr.operating_profit_margin_pct,
        fr.debt_to_equity,
        fr.free_cash_flow_cr,
        fr.interest_coverage,

        mc.dividend_yield_pct,

        a.compounded_sales_growth,

        c.roce_percentage

    FROM financial_ratios fr

    LEFT JOIN companies c
        ON fr.company_id = c.id

    LEFT JOIN market_cap mc
        ON fr.company_id = mc.company_id
        AND fr.year = mc.year

    LEFT JOIN analysis a
        ON fr.company_id = a.company_id
    """

    df = pd.read_sql(query, conn)

    conn.close()

    return df


def main():

    df = load_data()

    # Keep latest record for each company
    df = df.groupby("company_id").last().reset_index()

    numeric_cols = [
        "return_on_equity_pct",
        "operating_profit_margin_pct",
        "debt_to_equity",
        "free_cash_flow_cr",
        "interest_coverage",
        "dividend_yield_pct",
        "roce_percentage",
    ]

    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["sales_cagr"] = df["compounded_sales_growth"].str.extract(r"(-?\d+\.?\d*)%")[0]

    df["sales_cagr"] = pd.to_numeric(df["sales_cagr"], errors="coerce")

    print(df.head())
    print()
    print(df.dtypes)

    # -----------------------------
    # Generate Pros & Cons
    # -----------------------------
    results = []

    for _, row in df.iterrows():

        if pd.notna(row["return_on_equity_pct"]) and row["return_on_equity_pct"] > 20:
            results.append(
                {
                    "company_id": row["company_id"],
                    "type": "Pro",
                    "rule_id": "P01",
                    "text": "Consistently high return on equity demonstrates efficient capital utilization.",
                    "confidence_pct": 90,
                }
            )

        if pd.notna(row["debt_to_equity"]) and row["debt_to_equity"] == 0:
            results.append(
                {
                    "company_id": row["company_id"],
                    "type": "Pro",
                    "rule_id": "P02",
                    "text": "Debt-free balance sheet provides financial flexibility.",
                    "confidence_pct": 95,
                }
            )

        if pd.notna(row["free_cash_flow_cr"]) and row["free_cash_flow_cr"] > 0:
            results.append(
                {
                    "company_id": row["company_id"],
                    "type": "Pro",
                    "rule_id": "P03",
                    "text": "Positive free cash flow supports healthy business fundamentals.",
                    "confidence_pct": 85,
                }
            )

        if pd.notna(row["debt_to_equity"]) and row["debt_to_equity"] > 2:
            results.append(
                {
                    "company_id": row["company_id"],
                    "type": "Con",
                    "rule_id": "C01",
                    "text": "Debt-to-equity ratio is elevated and requires monitoring.",
                    "confidence_pct": 90,
                }
            )

        if pd.notna(row["free_cash_flow_cr"]) and row["free_cash_flow_cr"] < 0:
            results.append(
                {
                    "company_id": row["company_id"],
                    "type": "Con",
                    "rule_id": "C02",
                    "text": "Negative free cash flow may indicate cash generation concerns.",
                    "confidence_pct": 85,
                }
            )

        if pd.notna(row["roce_percentage"]) and row["roce_percentage"] < 10:
            results.append(
                {
                    "company_id": row["company_id"],
                    "type": "Con",
                    "rule_id": "C03",
                    "text": "Low ROCE suggests inefficient capital utilization.",
                    "confidence_pct": 80,
                }
            )

    pros_cons_df = pd.DataFrame(results)

    # -----------------------------
    # Ensure every company has at least one Pro and one Con
    # -----------------------------
    all_companies = df["company_id"].unique()

    for company in all_companies:

        company_rows = pros_cons_df[pros_cons_df["company_id"] == company]

        # Add default Pro if missing
        if "Pro" not in company_rows["type"].values:
            pros_cons_df.loc[len(pros_cons_df)] = {
                "company_id": company,
                "type": "Pro",
                "rule_id": "P99",
                "text": "Company demonstrates stable operating performance.",
                "confidence_pct": 65,
            }

        # Add default Con if missing
        if "Con" not in company_rows["type"].values:
            pros_cons_df.loc[len(pros_cons_df)] = {
                "company_id": company,
                "type": "Con",
                "rule_id": "C99",
                "text": "Further financial monitoring is recommended.",
                "confidence_pct": 65,
            }

    # -----------------------------
    # Verify counts AFTER adding defaults
    # -----------------------------
    print("\nPros/Cons Count by Company:\n")

    print(pros_cons_df.groupby(["company_id", "type"]).size().unstack(fill_value=0))

    # -----------------------------
    # Save Output
    # -----------------------------
    pros_cons_df.to_csv(OUTPUT / "pros_cons_generated.csv", index=False)

    print(f"\nGenerated {len(pros_cons_df)} Pros & Cons")
    print(pros_cons_df.head())


if __name__ == "__main__":
    main()
