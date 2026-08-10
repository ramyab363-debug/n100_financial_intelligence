import sqlite3
import re
from pathlib import Path

import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

DB_PATH = BASE_DIR / "nifty100.db"

REPORT_DIR = BASE_DIR / "reports" / "sector"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# HELPERS
# ============================================================

def safe_filename(name):
    """
    Convert sector name into a safe filename.
    """
    name = str(name).strip()
    name = re.sub(r'[\\/*?:"<>|]', "", name)
    name = name.replace(" ", "_")

    return name


def fmt_number(value, decimals=2):
    """
    Safely format numeric values.
    """
    if pd.isna(value):
        return "N/A"

    try:
        return f"{float(value):,.{decimals}f}"
    except (ValueError, TypeError):
        return "N/A"


def fmt_currency(value):
    """
    Format financial values in crore.
    """
    if pd.isna(value):
        return "N/A"

    try:
        return f"₹ {float(value):,.0f}"
    except (ValueError, TypeError):
        return "N/A"


# ============================================================
# LOAD DATA
# ============================================================

def load_data():

    conn = sqlite3.connect(DB_PATH)

    # --------------------------------------------------------
    # Sector / Company master
    # --------------------------------------------------------

    sector_query = """
    SELECT
        s.company_id,
        s.broad_sector,
        s.sub_sector,
        s.market_cap_category,
        c.company_name,
        c.roce_percentage
    FROM sectors s

    LEFT JOIN companies c
        ON s.company_id = c.id
    """

    sector_df = pd.read_sql(sector_query, conn)

    # --------------------------------------------------------
    # Financial ratios
    # --------------------------------------------------------

    ratio_query = """
    SELECT
        company_id,
        year,
        return_on_equity_pct,
        debt_to_equity
    FROM financial_ratios
    """

    ratio_df = pd.read_sql(ratio_query, conn)

    # --------------------------------------------------------
    # Profit & Loss
    # --------------------------------------------------------

    pnl_query = """
    SELECT
        company_id,
        year,
        sales,
        net_profit
    FROM profitandloss
    """

    pnl_df = pd.read_sql(pnl_query, conn)

    conn.close()

    # --------------------------------------------------------
    # Latest financial ratio per company
    # --------------------------------------------------------

    if not ratio_df.empty:

        ratio_df = ratio_df.sort_values(
            ["company_id", "year"]
        )

        ratio_df = (
            ratio_df
            .drop_duplicates(
                subset="company_id",
                keep="last"
            )
            .reset_index(drop=True)
        )

    # --------------------------------------------------------
    # Latest P&L per company
    # --------------------------------------------------------

    if not pnl_df.empty:

        pnl_df = pnl_df.sort_values(
            ["company_id", "year"]
        )

        pnl_df = (
            pnl_df
            .drop_duplicates(
                subset="company_id",
                keep="last"
            )
            .reset_index(drop=True)
        )

    # --------------------------------------------------------
    # Merge everything
    # --------------------------------------------------------

    df = sector_df.merge(
        ratio_df[
            [
                "company_id",
                "return_on_equity_pct",
                "debt_to_equity",
            ]
        ],
        on="company_id",
        how="left",
    )

    df = df.merge(
        pnl_df[
            [
                "company_id",
                "sales",
                "net_profit",
            ]
        ],
        on="company_id",
        how="left",
    )

    # --------------------------------------------------------
    # Remove duplicate company rows
    # --------------------------------------------------------

    df = (
        df
        .sort_values("company_id")
        .drop_duplicates(
            subset="company_id",
            keep="last"
        )
        .reset_index(drop=True)
    )

    return df


# ============================================================
# STYLES
# ============================================================

def get_styles():

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="SectorTitle",
            parent=styles["Title"],
            fontSize=22,
            leading=26,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#0B1F3A"),
            spaceAfter=15,
        )
    )

    styles.add(
        ParagraphStyle(
            name="SectionTitle",
            parent=styles["Heading2"],
            fontSize=14,
            leading=18,
            textColor=colors.HexColor("#0B1F3A"),
            spaceBefore=8,
            spaceAfter=8,
        )
    )

    styles.add(
        ParagraphStyle(
            name="SmallText",
            parent=styles["BodyText"],
            fontSize=8,
            leading=10,
        )
    )

    styles.add(
        ParagraphStyle(
            name="TableText",
            parent=styles["BodyText"],
            fontSize=7.5,
            leading=9,
        )
    )

    return styles


# ============================================================
# SECTOR SUMMARY
# ============================================================

def create_summary_table(sector_df, styles):

    median_roe = sector_df[
        "return_on_equity_pct"
    ].median()

    median_roce = sector_df[
        "roce_percentage"
    ].median()

    median_de = sector_df[
        "debt_to_equity"
    ].median()

    median_sales = sector_df[
        "sales"
    ].median()

    median_profit = sector_df[
        "net_profit"
    ].median()

    summary_data = [
        [
            "Metric",
            "Sector Median",
        ],
        [
            "Companies",
            str(len(sector_df)),
        ],
        [
            "Median ROE",
            (
                "N/A"
                if pd.isna(median_roe)
                else f"{median_roe:.2f}%"
            ),
        ],
        [
            "Median ROCE",
            (
                "N/A"
                if pd.isna(median_roce)
                else f"{median_roce:.2f}%"
            ),
        ],
        [
            "Median Debt / Equity",
            (
                "N/A"
                if pd.isna(median_de)
                else f"{median_de:.2f}"
            ),
        ],
        [
            "Median Sales",
            fmt_currency(median_sales),
        ],
        [
            "Median Net Profit",
            fmt_currency(median_profit),
        ],
    ]

    table = Table(
        summary_data,
        colWidths=[220, 180],
    )

    table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#0B1F3A"),
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white,
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold",
                ),
                (
                    "FONTNAME",
                    (0, 1),
                    (0, -1),
                    "Helvetica-Bold",
                ),
                (
                    "BACKGROUND",
                    (0, 1),
                    (0, -1),
                    colors.HexColor("#EAF0F6"),
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.grey,
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "MIDDLE",
                ),
                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    8,
                ),
                (
                    "RIGHTPADDING",
                    (0, 0),
                    (-1, -1),
                    8,
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    7,
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    7,
                ),
            ]
        )
    )

    return table


# ============================================================
# COMPANY TABLE
# ============================================================

def create_company_table(sector_df, styles):

    headers = [
        "Company",
        "Sub Sector",
        "Market Cap",
        "ROE",
        "ROCE",
        "Debt / Equity",
        "Sales",
        "Net Profit",
    ]

    data = [headers]

    for _, row in sector_df.iterrows():

        company_name = (
            "N/A"
            if pd.isna(row["company_name"])
            else str(row["company_name"]).replace("\n", " ")
        )

        sub_sector = (
            "N/A"
            if pd.isna(row["sub_sector"])
            else str(row["sub_sector"]).replace("\n", " ")
        )

        market_cap = (
            "N/A"
            if pd.isna(row["market_cap_category"])
            else str(row["market_cap_category"])
        )

        roe = (
            "N/A"
            if pd.isna(row["return_on_equity_pct"])
            else f"{row['return_on_equity_pct']:.2f}%"
        )

        roce = (
            "N/A"
            if pd.isna(row["roce_percentage"])
            else f"{row['roce_percentage']:.2f}%"
        )

        debt_equity = (
            "N/A"
            if pd.isna(row["debt_to_equity"])
            else f"{row['debt_to_equity']:.2f}"
        )

        sales = fmt_currency(row["sales"])

        profit = fmt_currency(row["net_profit"])

        data.append(
            [
                Paragraph(company_name, styles["TableText"]),
                Paragraph(sub_sector, styles["TableText"]),
                Paragraph(market_cap, styles["TableText"]),
                Paragraph(roe, styles["TableText"]),
                Paragraph(roce, styles["TableText"]),
                Paragraph(debt_equity, styles["TableText"]),
                Paragraph(sales, styles["TableText"]),
                Paragraph(profit, styles["TableText"]),
            ]
        )

    table = Table(
        data,
        repeatRows=1,
        colWidths=[
            115,
            95,
            70,
            48,
            48,
            65,
            75,
            75,
        ],
    )

    table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#0B1F3A"),
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white,
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold",
                ),
                (
                    "FONTSIZE",
                    (0, 0),
                    (-1, 0),
                    8,
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.35,
                    colors.grey,
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP",
                ),
                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    4,
                ),
                (
                    "RIGHTPADDING",
                    (0, 0),
                    (-1, -1),
                    4,
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    5,
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    5,
                ),
            ]
        )
    )

    # Alternating rows
    for row_num in range(1, len(data)):

        if row_num % 2 == 0:

            table.setStyle(
                TableStyle(
                    [
                        (
                            "BACKGROUND",
                            (0, row_num),
                            (-1, row_num),
                            colors.HexColor("#F5F7FA"),
                        )
                    ]
                )
            )

    return table


# ============================================================
# CREATE ONE SECTOR REPORT
# ============================================================

def create_sector_report(sector_name, sector_df):

    styles = get_styles()

    filename = (
        safe_filename(sector_name)
        + "_report.pdf"
    )

    pdf_path = REPORT_DIR / filename

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=landscape(A4),
        rightMargin=25,
        leftMargin=25,
        topMargin=25,
        bottomMargin=25,
        title=f"{sector_name} Sector Report",
    )

    story = []

    # --------------------------------------------------------
    # Header
    # --------------------------------------------------------

    story.append(
        Paragraph(
            f"{sector_name} Sector Report",
            styles["SectorTitle"],
        )
    )

    story.append(
        Paragraph(
            f"<b>Companies Covered:</b> {len(sector_df)}",
            styles["BodyText"],
        )
    )

    story.append(Spacer(1, 15))

    # --------------------------------------------------------
    # Sector Summary
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "Sector Summary",
            styles["SectionTitle"],
        )
    )

    story.append(
        create_summary_table(
            sector_df,
            styles,
        )
    )

    story.append(Spacer(1, 20))

    # --------------------------------------------------------
    # Company Table
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "Company-Level Financial Snapshot",
            styles["SectionTitle"],
        )
    )

    story.append(
        create_company_table(
            sector_df,
            styles,
        )
    )

    story.append(Spacer(1, 10))

    story.append(
        Paragraph(
            "Source: N100 Financial Intelligence Platform",
            styles["SmallText"],
        )
    )

    # --------------------------------------------------------
    # Build
    # --------------------------------------------------------

    doc.build(story)

    return pdf_path


# ============================================================
# GENERATE ALL SECTOR REPORTS
# ============================================================

def main():

    print("\n========================================")
    print("      GENERATING SECTOR REPORTS")
    print("========================================")

    df = load_data()

    if df.empty:

        print("No sector data found.")
        return

    sectors = sorted(
        df["broad_sector"]
        .dropna()
        .unique()
    )

    print(f"\nSectors Found : {len(sectors)}")
    print(f"Companies     : {df['company_id'].nunique()}")

    generated = 0
    failed = 0

    for sector in sectors:

        print(
            f"\n[{generated + failed + 1}/{len(sectors)}] "
            f"{sector} ... ",
            end="",
            flush=True,
        )

        try:

            sector_df = df[
                df["broad_sector"] == sector
            ].copy()

            create_sector_report(
                sector,
                sector_df,
            )

            generated += 1

            print("✓")

        except Exception as e:

            failed += 1

            print("✗")

            print(
                f"Error Type : {type(e).__name__}"
            )

            print(
                f"Error      : {e}"
            )

    # --------------------------------------------------------
    # Final Summary
    # --------------------------------------------------------

    print("\n========================================")
    print("      SECTOR REPORT GENERATION DONE")
    print("========================================")

    print(f"Generated : {generated}")
    print(f"Failed    : {failed}")

    print(
        f"Location  : {REPORT_DIR.resolve()}"
    )

    print("========================================")


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()