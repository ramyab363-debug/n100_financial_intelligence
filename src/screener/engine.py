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

        pnl.sales

    FROM financial_ratios fr

    LEFT JOIN market_cap mc
        ON fr.company_id = mc.company_id
       AND fr.year = mc.year

    LEFT JOIN companies c
        ON fr.company_id = c.id

    LEFT JOIN sectors s
    ON fr.company_id = s.company_id    

    LEFT JOIN profitandloss pnl
        ON fr.company_id = pnl.company_id
       AND fr.year = pnl.year
    """

    df = pd.read_sql(query, conn)
    conn.close()

    # Keep only the latest year for each company
    df = (
        df.sort_values("year")
          .groupby("company_id")
          .tail(1)
          .reset_index(drop=True)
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
        "dividend_payout_max": ("dividend_payout_ratio_pct", "<="),
        "asset_turnover_min": ("asset_turnover", ">="),
        "icr_min": ("interest_coverage", ">="),
    }

    for key, value in filters.items():
        # Skip D/E filter for Financial sector companies
        if key == "de_max":

            result = result[
                (result["broad_sector"] == "Financials") |
                (result["debt_to_equity"] <= value)
            ]

            continue
                # Debt Free companies pass any ICR minimum
        if key == "icr_min":

            result = result[
                (result["interest_coverage"].isna()) |
                (result["interest_coverage"] >= value)
            ]

            continue

        if key not in mapping:
            continue

        column, operator = mapping[key]

        if column not in result.columns:
            continue

        if operator == ">=":
            result = result[result[column] >= value]
        else:
            result = result[result[column] <= value]

    return result

def run_preset(df, config, preset_name):

    result = apply_filters(
        df,
        config[preset_name]
    )

    print(f"\n===== {preset_name.upper()} =====")
    print("Companies:", len(result))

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

    with pd.ExcelWriter(output_file, engine="openpyxl") as writer:

        for preset, df in results.items():
            print(f"\n{preset}")
            print(df.columns.tolist())


            df = df.sort_values(
                "composite_quality_score",
                ascending=False
            )

            df.to_excel(
                writer,
                sheet_name=preset[:31],
                index=False
            )

    # Open workbook again to apply formatting
    wb = load_workbook(output_file)

    header_fill = PatternFill(
        start_color="4F81BD",
        end_color="4F81BD",
        fill_type="solid"
    )

    for sheet in wb.sheetnames:
        ws = wb[sheet]

        ws.freeze_panes = "A2"

        for cell in ws[1]:
            cell.fill = header_fill

    wb.save(output_file)

    print(f"\nExcel exported -> {output_file}")

if __name__ == "__main__":

    config = load_config()

    df = load_dataset()

    print("Total Companies:", df["company_id"].nunique())

    presets = [
        "quality_compounder",
        "value_pick",
        "growth_accelerator",
        "dividend_champion",
        "debt_free_bluechip",
        "turnaround_watch",
    ]

    results = {}

    for preset in presets:
     results[preset] = run_preset(df, config, preset)
    export_to_excel(results) 