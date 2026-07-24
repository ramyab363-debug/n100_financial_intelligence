import sqlite3
import pandas as pd

DB_PATH = "nifty100.db"


def load_peer_dataset():

    conn = sqlite3.connect(DB_PATH)

    query = """
    SELECT

        fr.company_id,
        fr.year,

        c.company_name,

        pg.peer_group_name,
        pg.is_benchmark,

        fr.return_on_equity_pct,
        c.roce_percentage,
        fr.net_profit_margin_pct,
        fr.debt_to_equity,
        fr.free_cash_flow_cr,
        fr.earnings_per_share,
        fr.interest_coverage,
        fr.asset_turnover

    FROM financial_ratios fr

    LEFT JOIN companies c
        ON fr.company_id = c.id

    LEFT JOIN peer_groups pg
        ON fr.company_id = pg.company_id
    """

    df = pd.read_sql(query, conn)
    df["peer_group_name"] = df["peer_group_name"].fillna("No Peer Group")

    conn.close()

    return df
def percentile_rank(series):

    return series.rank(pct=True) * 100

def compute_peer_percentiles(df):

    metrics = [
        "return_on_equity_pct",
        "roce_percentage",
        "net_profit_margin_pct",
        "debt_to_equity",
        "free_cash_flow_cr",
        "earnings_per_share",
        "interest_coverage",
        "asset_turnover",
    ]

    result = df.copy()

    for metric in metrics:

        if metric == "debt_to_equity":

            result[f"{metric}_percentile"] = (
                100
                - result.groupby("peer_group_name")[metric]
                .transform(percentile_rank)
            )

        else:

            result[f"{metric}_percentile"] = (
                result.groupby("peer_group_name")[metric]
                .transform(percentile_rank)
            )

    return result


def save_peer_percentiles(df):

    conn = sqlite3.connect(DB_PATH)

    df.to_sql(
        "peer_percentiles",
        conn,
        if_exists="replace",
        index=False
    )

    conn.close()

    print("peer_percentiles table created successfully.")

if __name__ == "__main__":

    df = load_peer_dataset()

    df = compute_peer_percentiles(df)

    print(df.head())

    save_peer_percentiles(df)

    print()

    print(df.columns.tolist())
    print(df[["company_name", "peer_group_name"]].head())