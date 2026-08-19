import os
import sqlite3

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DB_PATH = "nifty100.db"

METRICS = [
    "return_on_equity_pct",
    "roce_percentage",
    "net_profit_margin_pct",
    "debt_to_equity",
    "free_cash_flow_cr",
    "earnings_per_share",
    "interest_coverage",
    "asset_turnover",
]

LABELS = [
    "ROE",
    "ROCE",
    "NPM",
    "D/E",
    "FCF",
    "EPS",
    "ICR",
    "Asset Turnover",
]


def load_data():

    conn = sqlite3.connect(DB_PATH)

    df = pd.read_sql(
        "SELECT * FROM peer_percentiles",
        conn,
    )

    conn.close()

    df["peer_group_name"] = df["peer_group_name"].fillna("No Peer Group")

    return df


def create_radar_chart(company, peer_avg):

    company_values = company[METRICS].fillna(0).astype(float).tolist()
    peer_values = peer_avg[METRICS].fillna(0).astype(float).tolist()

    num_vars = len(LABELS)

    angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()

    company_values += company_values[:1]
    peer_values += peer_values[:1]
    angles += angles[:1]
    _, ax = plt.subplots(figsize=(8, 8), subplot_kw={"polar": True})

    ax.plot(
        angles,
        company_values,
        linewidth=2,
        label=company["company_name"],
    )

    ax.fill(
        angles,
        company_values,
        alpha=0.25,
    )

    ax.plot(
        angles,
        peer_values,
        linewidth=2,
        linestyle="--",
        label="Peer Average",
    )

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(LABELS)

    plt.title(company["company_name"])

    plt.legend(loc="upper right")

    os.makedirs("reports/radar_charts", exist_ok=True)

    filename = (
        str(company["company_name"])
        .strip()
        .replace("\n", "")
        .replace("\r", "")
        .replace("/", "_")
        .replace("\\", "_")
        .replace(" ", "_")
        + "_radar.png"
    )

    plt.savefig(
        f"reports/radar_charts/{filename}",
        dpi=300,
        bbox_inches="tight",
    )

    plt.close()

    print(f"Saved: {filename}")


if __name__ == "__main__":

    df = load_data()

    df = (
        df.sort_values("year")
        .groupby("company_id", as_index=False)
        .tail(1)
        .reset_index(drop=True)
    )

    peer_df = df[df["peer_group_name"] != "No Peer Group"]

    groups = peer_df.groupby("peer_group_name")

    generated = 0

    for group_name, group in groups:

        peer_avg = group[METRICS].mean()

        for _, company in group.iterrows():

            create_radar_chart(company, peer_avg)
            generated += 1

    print()
    print(f"Generated {generated} radar charts.")
