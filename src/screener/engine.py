import sqlite3
import pandas as pd
import yaml

from src.screener.scoring import calculate_composite_score

from openpyxl import load_workbook
from openpyxl.styles import PatternFill


DB_PATH = "nifty100.db"


def load_config(path="config/screener_config.yaml"):

    with open(path, "r") as f:
        return yaml.safe_load(f)



def load_dataset():

    conn = sqlite3.connect(DB_PATH)

    query = """

    SELECT

        fr.*,

        mc.market_cap_crore,
        mc.pe_ratio,
        mc.pb_ratio,
        mc.dividend_yield_pct,

        c.company_name,
        c.roce_percentage,

        s.broad_sector,

        pnl.sales,
        pnl.net_profit,

        a.compounded_sales_growth,
        a.compounded_profit_growth


    FROM financial_ratios fr


    LEFT JOIN market_cap mc
        ON fr.company_id = mc.company_id


    LEFT JOIN companies c
        ON fr.company_id = c.id


    LEFT JOIN sectors s
        ON fr.company_id = s.company_id


    LEFT JOIN profitandloss pnl
        ON fr.company_id = pnl.company_id
       AND fr.year = pnl.year


    LEFT JOIN analysis a
        ON fr.company_id = a.company_id

    """


    df = pd.read_sql(query, conn)
    print("\nANALYSIS CHECK")
    print(df[
   [
"company_name",
"compounded_sales_growth",
"compounded_profit_growth"
]
].head(20))
    conn.close()


    # Convert numeric columns

    numeric_columns = [

        "market_cap_crore",
        "pe_ratio",
        "pb_ratio",
        "dividend_yield_pct",
        "compounded_sales_growth",
        "compounded_profit_growth"

    ]


    for col in numeric_columns:

        df[col] = (
            df[col]
            .astype(str)
            .str.replace(",", "", regex=False)
            .str.replace("%", "", regex=False)
        )


        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )


    # Keep latest year

    df = (
        df.sort_values("year")
        .groupby("company_id")
        .tail(1)
        .reset_index(drop=True)
    )


    print("\nMissing Values Check:")

    print(
        df[
            [
                "return_on_equity_pct",
                "debt_to_equity",
                "free_cash_flow_cr",
                "compounded_sales_growth",
                "pe_ratio",
                "pb_ratio",
                "dividend_yield_pct"
            ]
        ].isna().sum()
    )


    df = calculate_composite_score(df)


    return df




def apply_filters(df, filters):

    result = df.copy()


    mapping = {

        "roe_min": ("return_on_equity_pct", ">="),

        "de_max": ("debt_to_equity", "<="),

        "fcf_min": ("free_cash_flow_cr", ">="),

        "opm_min": ("operating_profit_margin_pct", ">="),

        "market_cap_min": ("market_cap_crore", ">="),

        "sales_min": ("sales", ">="),

        "pe_max": ("pe_ratio", "<="),

        "pb_max": ("pb_ratio", "<="),

        "dividend_yield_min": ("dividend_yield_pct", ">="),

        "dividend_payout_max": (
            "dividend_payout_ratio_pct",
            "<="
        ),

        "asset_turnover_min": (
            "asset_turnover",
            ">="
        ),

        "icr_min": (
            "interest_coverage",
            ">="
        ),

        "revenue_cagr_5yr_min": (
            "compounded_sales_growth",
            ">="
        ),

        "pat_cagr_5yr_min": (
            "compounded_profit_growth",
            ">="
        ),

        "net_profit_min": (
            "net_profit",
            ">="
        )

    }


    for key, value in filters.items():


        # Financial sector skip D/E

        if key == "de_max":

            result = result[
                (result["broad_sector"] == "Financials")
                |
                (result["debt_to_equity"] <= value)
            ]

            continue



        # Debt free companies pass ICR

        if key == "icr_min":

            result = result[
                result["interest_coverage"].isna()
                |
                (result["interest_coverage"] >= value)
            ]

            continue



        if key not in mapping:
            continue



        column, operator = mapping[key]


        if column not in result.columns:
            continue



        if operator == ">=":

            result = result[
                result[column] >= value
            ]

        else:

            result = result[
                result[column] <= value
            ]


    return result




def run_preset(df, config, preset_name):


    result = apply_filters(
        df,
        config[preset_name]
    )


    print(
        f"\n===== {preset_name.upper()} ====="
    )

    print(
        "Companies:",
        len(result)
    )


    if not result.empty:

        print(

            result[

                [
                    "company_name",
                    "return_on_equity_pct",
                    "debt_to_equity",
                    "composite_quality_score"
                ]

            ].head()

        )


    return result





def export_to_excel(results):


    output_file = "output/screener_output.xlsx"


    with pd.ExcelWriter(
        output_file,
        engine="openpyxl"
    ) as writer:


        for preset, df in results.items():


            df = df.sort_values(
                "composite_quality_score",
                ascending=False
            )


            df.to_excel(

                writer,

                sheet_name=preset[:31],

                index=False

            )



    wb = load_workbook(output_file)



    header_fill = PatternFill(

        start_color="4F81BD",

        end_color="4F81BD",

        fill_type="solid"

    )


    for ws in wb:


        ws.freeze_panes = "A2"


        for cell in ws[1]:

            cell.fill = header_fill



    wb.save(output_file)


    print(
        "\nExcel exported ->",
        output_file
    )





if __name__ == "__main__":

    print("🚀 Screener Engine Started")

    config = load_config()

    df = load_dataset()   # <-- df is created here


    print("\nDEBUG DATA:")
    print(
        df[
            [
                "company_name",
                "return_on_equity_pct",
                "debt_to_equity",
                "free_cash_flow_cr",
                "compounded_sales_growth",
                "compounded_profit_growth",
                "pe_ratio",
                "pb_ratio",
                "dividend_yield_pct"
            ]
        ].head(20)
    )


    print(
        "Total Companies:",
        df["company_id"].nunique()
    )


    presets = [
        "quality_compounder",
        "value_pick",
        "growth_accelerator",
        "dividend_champion",
        "debt_free_bluechip",
        "turnaround_watch"
    ]


    results = {}

    for preset in presets:
        results[preset] = run_preset(
            df,
            config,
            preset
        )


    export_to_excel(results)

    print("\n✅ Sprint 3 Screener Completed")