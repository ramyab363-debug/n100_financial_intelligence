import sqlite3
import pandas as pd

from src.analytics.ratios import (
    net_profit_margin,
    operating_profit_margin,
    return_on_equity,
    debt_to_equity,
    interest_coverage,
    asset_turnover,
)

from src.analytics.cashflow_kpis import free_cash_flow


DB_PATH = "nifty100.db"


def load_tables():
    conn = sqlite3.connect(DB_PATH)

    pnl = pd.read_sql("SELECT * FROM profitandloss", conn)
    bs = pd.read_sql("SELECT * FROM balancesheet", conn)
    cf = pd.read_sql("SELECT * FROM cashflow", conn)

    conn.close()

    return pnl, bs, cf

def build_ratio_dataset():

    pnl, bs, cf = load_tables()

    df = pnl.merge(
        bs,
        on=["company_id", "year"],
        suffixes=("_pnl", "_bs")
    )

    df = df.merge(
        cf,
        on=["company_id", "year"],
        suffixes=("", "_cf")
    )

    return df

import pandas as pd
import sqlite3
import os


def generate_capital_allocation_csv():
    conn = sqlite3.connect("nifty100.db")

    query = """
    SELECT
        company_id,
        year,
        operating_activity,
        investing_activity,
        financing_activity
    FROM cashflow
    """

    df = pd.read_sql(query, conn)
    conn.close()

    def sign(x):
        return "+" if x >= 0 else "-"

    patterns = {
        ("+", "-", "-"): "Reinvestor",
        ("+", "+", "-"): "Liquidating Assets",
        ("-", "+", "+"): "Distress Signal",
        ("-", "-", "+"): "Growth Funded by Debt",
        ("+", "+", "+"): "Cash Accumulator",
        ("-", "-", "-"): "Pre-Revenue",
        ("+", "-", "+"): "Mixed",
        ("+", "-", "-"): "Shareholder Returns",
    }

    labels = []

    for _, row in df.iterrows():

        cfo = sign(row["operating_activity"])
        cfi = sign(row["investing_activity"])
        cff = sign(row["financing_activity"])

        label = patterns.get((cfo, cfi, cff), "Other")

        labels.append(label)

    df["cfo_sign"] = df["operating_activity"].apply(sign)
    df["cfi_sign"] = df["investing_activity"].apply(sign)
    df["cff_sign"] = df["financing_activity"].apply(sign)
    df["pattern_label"] = labels

    os.makedirs("output", exist_ok=True)

    df[
        [
            "company_id",
            "year",
            "cfo_sign",
            "cfi_sign",
            "cff_sign",
            "pattern_label",
        ]
    ].to_csv(
        "output/capital_allocation.csv",
        index=False,
    )

    print("capital_allocation.csv generated!")

if __name__ == "__main__":
    build_ratio_dataset()
    generate_capital_allocation_csv()    