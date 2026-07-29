print("🔥 FILE LOADED")
import sqlite3
import pandas as pd

DB_PATH = "nifty100.db"


def load_data():
    
  
    conn = sqlite3.connect(DB_PATH)

    query = """
    SELECT

        fr.company_id,

        fr.year,

        c.company_name,

        s.broad_sector,

        fr.free_cash_flow_cr,

        mc.market_cap_crore,

        mc.pe_ratio,

        mc.pb_ratio,

        mc.ev_ebitda

    FROM financial_ratios fr

    LEFT JOIN market_cap mc
        ON fr.company_id = mc.company_id
        AND fr.year = mc.year

    LEFT JOIN companies c
        ON fr.company_id = c.id

    LEFT JOIN sectors s
        ON fr.company_id = s.company_id
    """

    print(
    pd.read_sql("""
    SELECT company_id, year, pe_ratio
    FROM market_cap
    WHERE company_id='ABB'
    LIMIT 10
    """, sqlite3.connect(DB_PATH))
)

    df = pd.read_sql(query, conn)

    conn.close()

    print(df.head())
    print(df[["company_id","year","pe_ratio"]].head(20))

    return df


def main():

    print("🚀 valuation main started")


    df = load_data()
    numeric_cols = [
        "pe_ratio",
        "pb_ratio",
        "ev_ebitda",
        "market_cap_crore",
        "free_cash_flow_cr"
]

    for col in numeric_cols:
     df[col] = pd.to_numeric(df[col], errors="coerce")


    # Keep latest year
    df = (
        df.sort_values("year")
          .groupby("company_id")
          .tail(1)
          .reset_index(drop=True)
    )

    # -----------------------
    # FCF Yield
    # -----------------------

    df["FCF_yield_pct"] = (
        df["free_cash_flow_cr"]
        /
        df["market_cap_crore"]
    ) * 100

    # -----------------------
    # Sector Median PE
    # -----------------------

    sector_pe = (

        df.groupby("broad_sector")["pe_ratio"]

        .median()

        .rename("5yr_median_PE")
    )

    df = df.merge(

        sector_pe,

        on="broad_sector"

    )

    # -----------------------
    # PE vs Sector Median
    # -----------------------

    df["PE_vs_sector_median_pct"] = (

        df["pe_ratio"]

        /

        df["5yr_median_PE"]

    ) * 100

       # -----------------------
    # Flag
    # -----------------------

    def classify(row):

        pe = row["pe_ratio"]
        median = row["5yr_median_PE"]

        if pd.isna(pe) or pd.isna(median):
            return "N/A"

        if pe > median * 1.5:
            return "Caution"

        elif pe < median * 0.7:
            return "Discount"

        else:
            return "Fair"


    df["flag"] = df.apply(
        classify,
        axis=1
    )


    # -----------------------
    # Final Output
    # -----------------------

    output = df[
        [
            "company_id",
            "company_name",
            "broad_sector",
            "pe_ratio",
            "pb_ratio",
            "ev_ebitda",
            "FCF_yield_pct",
            "5yr_median_PE",
            "PE_vs_sector_median_pct",
            "flag"
        ]
    ]


    output.columns = [
        "company_id",
        "company_name",
        "sector",
        "P/E",
        "P/B",
        "EV/EBITDA",
        "FCF_yield_pct",
        "5yr_median_PE",
        "PE_vs_sector_median_pct",
        "flag"
    ]


    output.to_excel(
        "output/valuation_summary.xlsx",
        index=False
    )


    output[
        output["flag"].isin(["Caution", "Discount"])
    ].to_csv(
        "output/valuation_flags.csv",
        index=False
    )


    print("✅ valuation_summary.xlsx generated")
    print("✅ valuation_flags.csv generated")

    print("🔥 reached bottom")


if __name__ == "__main__":
    print("🔥 calling main")
    main()

    