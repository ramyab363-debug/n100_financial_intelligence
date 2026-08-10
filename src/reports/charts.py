import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]

DB_PATH = BASE_DIR / "nifty100.db"

CHART_DIR = BASE_DIR / "reports" / "charts"
CHART_DIR.mkdir(parents=True, exist_ok=True)


def load_company_history(company_id):

    conn = sqlite3.connect(DB_PATH)

    query = """
    SELECT
        p.year,
        p.sales,
        p.net_profit,

        fr.return_on_equity_pct,

        c.roce_percentage

    FROM profitandloss p

    LEFT JOIN financial_ratios fr
        ON p.company_id = fr.company_id
        AND p.year = fr.year

    LEFT JOIN companies c
        ON p.company_id = c.id

    WHERE p.company_id = ?

    ORDER BY p.year
    """

    df = pd.read_sql(query, conn, params=(company_id,))

    conn.close()

    return df


def revenue_chart(company_id):

    df = load_company_history(company_id)

    plt.figure(figsize=(6,3))

    plt.bar(df["year"], df["sales"])

    plt.xticks(rotation=45)

    plt.title("Revenue Trend")

    plt.tight_layout()

    path = CHART_DIR / f"{company_id}_revenue.png"

    plt.savefig(path)

    plt.close()

    return path


def profit_chart(company_id):

    df = load_company_history(company_id)

    plt.figure(figsize=(6,3))

    plt.bar(df["year"], df["net_profit"])

    plt.xticks(rotation=45)

    plt.title("Net Profit")

    plt.tight_layout()

    path = CHART_DIR / f"{company_id}_profit.png"

    plt.savefig(path)

    plt.close()

    return path


def roe_roce_chart(company_id):

    df = load_company_history(company_id)

    plt.figure(figsize=(6,3))

    plt.plot(
        df["year"],
        df["return_on_equity_pct"],
        marker="o",
        label="ROE"
    )

    plt.plot(
        df["year"],
        df["roce_percentage"],
        marker="o",
        label="ROCE"
    )

    plt.legend()

    plt.xticks(rotation=45)

    plt.title("ROE vs ROCE")

    plt.tight_layout()

    path = CHART_DIR / f"{company_id}_roe.png"

    plt.savefig(path)

    plt.close()

    return path


if __name__ == "__main__":

    revenue_chart("ABB")

    profit_chart("ABB")

    roe_roce_chart("ABB")

    print("Charts Generated")