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
        cf.company_id,
        cf.year,

        s.broad_sector,

        cf.operating_activity,
        cf.investing_activity,
        cf.financing_activity,
        cf.net_cash_flow,

        pl.sales,
        pl.operating_profit,
        pl.net_profit,

        bs.borrowings

    FROM cashflow cf

    LEFT JOIN profitandloss pl
        ON cf.company_id = pl.company_id
        AND cf.year = pl.year

    LEFT JOIN balancesheet bs
        ON cf.company_id = bs.company_id
        AND cf.year = bs.year

    LEFT JOIN sectors s
        ON cf.company_id = s.company_id
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df


def main():

    df = load_data()

    numeric_cols = [
        "operating_activity",
        "investing_activity",
        "financing_activity",
        "net_cash_flow",
        "sales",
        "operating_profit",
        "net_profit",
        "borrowings",
    ]

    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.sort_values(["company_id", "year"])

    results = []
    distress = []

    for company, grp in df.groupby("company_id"):

        latest = grp.iloc[-1]

        # ---------------------------------
        # CFO Quality
        # ---------------------------------

        ratio = (
            latest["operating_activity"] / latest["net_profit"]
            if pd.notna(latest["net_profit"]) and latest["net_profit"] != 0
            else None
        )

        if ratio is None:
            label = "N/A"
        elif ratio > 1:
            label = "High Quality"
        elif ratio >= 0.5:
            label = "Moderate"
        else:
            label = "Accrual Risk"

        # ---------------------------------
        # CapEx Intensity
        # ---------------------------------

        capex = abs(latest["investing_activity"])

        if pd.notna(latest["sales"]) and latest["sales"] != 0:
            capex_pct = capex / latest["sales"] * 100
        else:
            capex_pct = None

        if capex_pct is None:
            capex_label = "N/A"
        elif capex_pct < 3:
            capex_label = "Asset Light"
        elif capex_pct <= 8:
            capex_label = "Moderate"
        else:
            capex_label = "Capital Intensive"

        # ---------------------------------
        # FCF Conversion
        # ---------------------------------

        fcf = latest["operating_activity"] + latest["investing_activity"]

        if pd.notna(latest["operating_activity"]) and latest["operating_activity"] != 0:
            fcf_conversion = round((fcf / latest["operating_activity"]) * 100, 2)
        else:
            fcf_conversion = None

        # ---------------------------------
        # Distress Flag
        # ---------------------------------

        distress_flag = (
            latest["operating_activity"] < 0 and latest["financing_activity"] > 0
        )

        # ---------------------------------
        # Deleveraging
        # ---------------------------------

        deleveraging = False

        if len(grp) >= 2:
            deleveraging = (
                latest["financing_activity"] < 0
                and latest["borrowings"] < grp.iloc[-2]["borrowings"]
            )

        # ---------------------------------
        # Capital Allocation
        # ---------------------------------

        if (
            latest["operating_activity"] >= 0
            and latest["investing_activity"] < 0
            and latest["financing_activity"] < 0
        ):
            allocation = "Reinvestor"

        elif latest["operating_activity"] < 0 and latest["financing_activity"] > 0:
            allocation = "Distress Signal"

        elif latest["operating_activity"] >= 0 and latest["financing_activity"] > 0:
            allocation = "Growth Funded"

        else:
            allocation = "Mixed"

        results.append(
            {
                "company_id": company,
                "sector": latest["broad_sector"],
                "cfo_quality_score": round(ratio, 2) if ratio is not None else None,
                "cfo_quality_label": label,
                "capex_intensity_pct": (
                    round(capex_pct, 2) if capex_pct is not None else None
                ),
                "capex_label": capex_label,
                "fcf_cagr_5yr": None,
                "fcf_conversion_pct": fcf_conversion,
                "distress_flag": distress_flag,
                "deleveraging_flag": deleveraging,
                "capital_allocation_label": allocation,
            }
        )

        if distress_flag:
            distress.append(
                {
                    "company_id": company,
                    "CFO": latest["operating_activity"],
                    "CFF": latest["financing_activity"],
                    "latest_net_profit": latest["net_profit"],
                }
            )

    pd.DataFrame(results).to_excel(OUTPUT / "cashflow_intelligence.xlsx", index=False)

    pd.DataFrame(distress).to_csv(OUTPUT / "distress_alerts.csv", index=False)

    print("✅ cashflow_intelligence.xlsx generated")
    print("✅ distress_alerts.csv generated")


if __name__ == "__main__":
    main()
