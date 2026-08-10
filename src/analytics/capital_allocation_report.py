import sqlite3
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "nifty100.db"

OUTPUT = BASE_DIR / "output"
OUTPUT.mkdir(exist_ok=True)


def load_data():

    conn = sqlite3.connect(DB_PATH)

    query = """
    SELECT
        cf.company_id,
        cf.year,

        cf.operating_activity,
        cf.investing_activity,
        cf.financing_activity

    FROM cashflow cf

    ORDER BY company_id, year
    """

    df = pd.read_sql(query, conn)

    conn.close()

    return df


def classify(cfo, cfi, cff):

    if cfo >= 0 and cfi < 0 and cff < 0:
        return "Reinvestor"

    elif cfo < 0 and cff > 0:
        return "Distress Signal"

    elif cfo >= 0 and cff > 0:
        return "Growth Funded"

    else:
        return "Mixed"


def main():

    df = load_data()

    # -----------------------------------
    # Capital Allocation Classification
    # -----------------------------------

    df["capital_allocation"] = df.apply(
        lambda x: classify(
            x["operating_activity"],
            x["investing_activity"],
            x["financing_activity"]
        ),
        axis=1
    )

    # -----------------------------------
    # Latest Record for Every Company
    # -----------------------------------

    latest_df = (
        df.sort_values("year")
          .groupby("company_id")
          .last()
          .reset_index()
    )

    summary = (
        latest_df["capital_allocation"]
        .value_counts()
        .reset_index()
    )

    summary.columns = [
        "Capital Allocation Pattern",
        "Company Count"
    ]

    summary.to_csv(
        OUTPUT / "capital_allocation_summary.csv",
        index=False
    )

    print("\n========== Distribution Summary ==========\n")
    print(summary)

    # -----------------------------------
    # Pattern Changes
    # -----------------------------------

    changes = []

    for company, grp in df.groupby("company_id"):

        grp = grp.sort_values("year")

        first_pattern = grp.iloc[0]["capital_allocation"]

        current_pattern = grp.iloc[-1]["capital_allocation"]

        if first_pattern != current_pattern:

            changes.append({

                "company_id": company,

                "previous_pattern": first_pattern,

                "current_pattern": current_pattern

            })

    changes_df = pd.DataFrame(changes)

    changes_df.to_csv(
        OUTPUT / "pattern_changes.csv",
        index=False
    )

    print()
    print(f"Companies Changed Pattern : {len(changes_df)}")
    print("pattern_changes.csv generated")
    print("capital_allocation_summary.csv generated")


if __name__ == "__main__":
    main()