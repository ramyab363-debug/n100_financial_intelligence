import sqlite3
from pathlib import Path

import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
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

OUTPUT_DIR = BASE_DIR / "reports" / "portfolio"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PDF_PATH = OUTPUT_DIR / "portfolio_summary.pdf"


# ============================================================
# HELPERS
# ============================================================

def fmt(value, suffix="", decimals=2):

    if pd.isna(value):
        return "N/A"

    try:
        return f"{float(value):,.{decimals}f}{suffix}"
    except (ValueError, TypeError):
        return "N/A"


def fmt_cr(value):

    if pd.isna(value):
        return "N/A"

    try:
        return f"₹ {float(value):,.0f} Cr"
    except (ValueError, TypeError):
        return "N/A"


def trend_arrow(current, previous):

    if pd.isna(current) or pd.isna(previous):
        return "→"

    try:

        current = float(current)
        previous = float(previous)

        if previous == 0:
            return "→"

        change_pct = ((current - previous) / abs(previous)) * 100

        if change_pct > 2:
            return "↑"

        elif change_pct < -2:
            return "↓"

        return "→"

    except (ValueError, TypeError, ZeroDivisionError):
        return "→"


# ============================================================
# LOAD COMPANY MASTER
# ============================================================

def load_companies():

    conn = sqlite3.connect(DB_PATH)

    query = """
    SELECT
        c.id AS company_id,
        c.company_name,
        c.roce_percentage,

        s.broad_sector,
        s.market_cap_category

    FROM companies c

    LEFT JOIN sectors s
        ON c.id = s.company_id

    ORDER BY c.id
    """

    df = pd.read_sql(query, conn)

    conn.close()

    # Remove duplicate sector records if any
    df = (
        df
        .drop_duplicates(subset="company_id")
        .reset_index(drop=True)
    )

    return df


# ============================================================
# LOAD LATEST FINANCIAL DATA
# ============================================================

def load_financial_data():

    conn = sqlite3.connect(DB_PATH)

    # --------------------------------------------------------
    # Financial Ratios
    # --------------------------------------------------------

    ratio_query = """
    SELECT
        company_id,
        year,
        return_on_equity_pct,
        debt_to_equity,
        free_cash_flow_cr
    FROM financial_ratios
    """

    ratios = pd.read_sql(
        ratio_query,
        conn
    )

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

    pnl = pd.read_sql(
        pnl_query,
        conn
    )

    conn.close()

    # --------------------------------------------------------
    # Latest ratio
    # --------------------------------------------------------

    if not ratios.empty:

        ratios = ratios.sort_values(
            ["company_id", "year"]
        )

        latest_ratios = (
            ratios
            .drop_duplicates(
                subset="company_id",
                keep="last"
            )
        )

        # Previous ratio for trend
        ratio_sorted = ratios.copy()

        ratio_sorted["previous_roe"] = (
            ratio_sorted
            .groupby("company_id")[
                "return_on_equity_pct"
            ]
            .shift(1)
        )

        ratio_sorted["previous_de"] = (
            ratio_sorted
            .groupby("company_id")[
                "debt_to_equity"
            ]
            .shift(1)
        )

        ratio_sorted["previous_fcf"] = (
            ratio_sorted
            .groupby("company_id")[
                "free_cash_flow_cr"
            ]
            .shift(1)
        )

        latest_ratio_trends = (
            ratio_sorted
            .drop_duplicates(
                subset="company_id",
                keep="last"
            )
        )

    else:

        latest_ratios = pd.DataFrame()

        latest_ratio_trends = pd.DataFrame()

    # --------------------------------------------------------
    # Latest P&L
    # --------------------------------------------------------

    if not pnl.empty:

        pnl = pnl.sort_values(
            ["company_id", "year"]
        )

        latest_pnl = (
            pnl
            .drop_duplicates(
                subset="company_id",
                keep="last"
            )
        )

        # Previous P&L values
        pnl_sorted = pnl.copy()

        pnl_sorted["previous_sales"] = (
            pnl_sorted
            .groupby("company_id")[
                "sales"
            ]
            .shift(1)
        )

        pnl_sorted["previous_net_profit"] = (
            pnl_sorted
            .groupby("company_id")[
                "net_profit"
            ]
            .shift(1)
        )

        latest_pnl_trends = (
            pnl_sorted
            .drop_duplicates(
                subset="company_id",
                keep="last"
            )
        )

    else:

        latest_pnl = pd.DataFrame()

        latest_pnl_trends = pd.DataFrame()

    return (
        latest_ratios,
        latest_ratio_trends,
        latest_pnl,
        latest_pnl_trends,
    )


# ============================================================
# LOAD CAPITAL ALLOCATION
# ============================================================

def load_capital_allocation():

    file = BASE_DIR / "output" / "cashflow_intelligence.xlsx"

    if not file.exists():
        return pd.DataFrame(
            columns=[
                "company_id",
                "capital_allocation_label",
            ]
        )

    try:

        df = pd.read_excel(file)

        required = [
            "company_id",
            "capital_allocation_label",
        ]

        available = [
            col for col in required
            if col in df.columns
        ]

        if len(available) < 2:
            return pd.DataFrame(
                columns=required
            )

        return (
            df[required]
            .drop_duplicates(
                subset="company_id"
            )
        )

    except Exception:

        return pd.DataFrame(
            columns=[
                "company_id",
                "capital_allocation_label",
            ]
        )


# ============================================================
# BUILD MASTER DATASET
# ============================================================

def build_dataset():

    companies = load_companies()

    (
        latest_ratios,
        ratio_trends,
        latest_pnl,
        pnl_trends,
    ) = load_financial_data()

    capital = load_capital_allocation()

    # --------------------------------------------------------
    # Merge ratios
    # --------------------------------------------------------

    df = companies.merge(
        latest_ratios[
            [
                "company_id",
                "return_on_equity_pct",
                "debt_to_equity",
                "free_cash_flow_cr",
            ]
        ],
        on="company_id",
        how="left",
    )

    # --------------------------------------------------------
    # Merge P&L
    # --------------------------------------------------------

    df = df.merge(
        latest_pnl[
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
    # Merge trends
    # --------------------------------------------------------

    df = df.merge(
        ratio_trends[
            [
                "company_id",
                "previous_roe",
                "previous_de",
                "previous_fcf",
            ]
        ],
        on="company_id",
        how="left",
    )

    df = df.merge(
        pnl_trends[
            [
                "company_id",
                "previous_sales",
                "previous_net_profit",
            ]
        ],
        on="company_id",
        how="left",
    )

    # --------------------------------------------------------
    # Capital allocation
    # --------------------------------------------------------

    df = df.merge(
        capital,
        on="company_id",
        how="left",
    )

    # --------------------------------------------------------
    # Sort alphabetically by ticker
    # --------------------------------------------------------

    df = (
        df
        .sort_values("company_id")
        .reset_index(drop=True)
    )

    return df


# ============================================================
# PDF STYLES
# ============================================================

def get_styles():

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="PortfolioTitle",
            parent=styles["Title"],
            fontSize=22,
            leading=26,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#0B1F3A"),
            spaceAfter=8,
        )
    )

    styles.add(
        ParagraphStyle(
            name="CompanyTitle",
            parent=styles["Heading1"],
            fontSize=20,
            leading=24,
            textColor=colors.HexColor("#0B1F3A"),
            spaceAfter=5,
        )
    )

    styles.add(
        ParagraphStyle(
            name="Section",
            parent=styles["Heading2"],
            fontSize=13,
            leading=16,
            textColor=colors.HexColor("#0B1F3A"),
            spaceBefore=8,
            spaceAfter=8,
        )
    )

    styles.add(
        ParagraphStyle(
            name="Small",
            parent=styles["BodyText"],
            fontSize=8,
            leading=10,
        )
    )

    return styles


# ============================================================
# KPI TABLE
# ============================================================

def create_kpi_table(row):

    roe_arrow = trend_arrow(
        row["return_on_equity_pct"],
        row["previous_roe"]
    )

    roce = row["roce_percentage"]

    de_arrow = trend_arrow(
        row["debt_to_equity"],
        row["previous_de"]
    )

    sales_arrow = trend_arrow(
        row["sales"],
        row["previous_sales"]
    )

    profit_arrow = trend_arrow(
        row["net_profit"],
        row["previous_net_profit"]
    )

    fcf_arrow = trend_arrow(
        row["free_cash_flow_cr"],
        row["previous_fcf"]
    )

    data = [
        [
            "ROE",
            "ROCE",
            "Debt / Equity",
        ],
        [
            fmt(
                row["return_on_equity_pct"],
                "%"
            )
            + f" {roe_arrow}",

            fmt(
                roce,
                "%"
            ),

            fmt(
                row["debt_to_equity"]
            )
            + f" {de_arrow}",
        ],
        [
            "Sales",
            "Net Profit",
            "Free Cash Flow",
        ],
        [
            fmt_cr(row["sales"])
            + f" {sales_arrow}",

            fmt_cr(row["net_profit"])
            + f" {profit_arrow}",

            fmt_cr(row["free_cash_flow_cr"])
            + f" {fcf_arrow}",
        ],
    ]

    table = Table(
        data,
        colWidths=[
            170,
            170,
            170,
        ],
    )

    table.setStyle(
        TableStyle(
            [
                # First KPI header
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

                # Second KPI header
                (
                    "BACKGROUND",
                    (0, 2),
                    (-1, 2),
                    colors.HexColor("#0B1F3A"),
                ),
                (
                    "TEXTCOLOR",
                    (0, 2),
                    (-1, 2),
                    colors.white,
                ),

                (
                    "FONTNAME",
                    (0, 0),
                    (-1, -1),
                    "Helvetica-Bold",
                ),

                (
                    "ALIGN",
                    (0, 0),
                    (-1, -1),
                    "CENTER",
                ),

                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "MIDDLE",
                ),

                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.grey,
                ),

                (
                    "BACKGROUND",
                    (0, 1),
                    (-1, 1),
                    colors.HexColor("#F1F5F9"),
                ),

                (
                    "BACKGROUND",
                    (0, 3),
                    (-1, 3),
                    colors.HexColor("#F1F5F9"),
                ),

                (
                    "FONTSIZE",
                    (0, 0),
                    (-1, -1),
                    10,
                ),

                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    10,
                ),

                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    10,
                ),
            ]
        )
    )

    return table


# ============================================================
# COMPANY PAGE
# ============================================================

def create_company_page(story, row, styles):

    ticker = row["company_id"]

    company_name = (
        "Unknown Company"
        if pd.isna(row["company_name"])
        else str(row["company_name"]).replace("\n", " ")
    )

    sector = (
        "N/A"
        if pd.isna(row["broad_sector"])
        else str(row["broad_sector"])
    )

    market_cap = (
        "N/A"
        if pd.isna(row["market_cap_category"])
        else str(row["market_cap_category"])
    )

    capital_label = (
        "N/A"
        if pd.isna(row["capital_allocation_label"])
        else str(row["capital_allocation_label"])
    )

    # --------------------------------------------------------
    # Company Header
    # --------------------------------------------------------

    story.append(
        Paragraph(
            company_name,
            styles["CompanyTitle"],
        )
    )

    story.append(
        Paragraph(
            f"<b>Ticker:</b> {ticker}",
            styles["BodyText"],
        )
    )

    story.append(
        Paragraph(
            f"<b>Sector:</b> {sector} &nbsp;&nbsp;&nbsp; "
            f"<b>Market Cap:</b> {market_cap}",
            styles["BodyText"],
        )
    )

    story.append(Spacer(1, 18))

    # --------------------------------------------------------
    # KPI Section
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "Top 6 Financial KPIs",
            styles["Section"],
        )
    )

    story.append(
        create_kpi_table(row)
    )

    story.append(Spacer(1, 25))

    # --------------------------------------------------------
    # Capital Allocation
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "Capital Allocation",
            styles["Section"],
        )
    )

    capital_table = Table(
        [
            [
                "Current Pattern",
                capital_label,
            ]
        ],
        colWidths=[180, 330],
    )

    capital_table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (0, 0),
                    colors.HexColor("#0B1F3A"),
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (0, 0),
                    colors.white,
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, -1),
                    "Helvetica-Bold",
                ),
                (
                    "BACKGROUND",
                    (1, 0),
                    (1, 0),
                    colors.HexColor("#E8F5E9"),
                ),
                (
                    "TEXTCOLOR",
                    (1, 0),
                    (1, 0),
                    colors.HexColor("#166534"),
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.grey,
                ),
                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    10,
                ),
                (
                    "RIGHTPADDING",
                    (0, 0),
                    (-1, -1),
                    10,
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    10,
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    10,
                ),
            ]
        )
    )

    story.append(capital_table)

    story.append(Spacer(1, 25))

    # --------------------------------------------------------
    # Trend Legend
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "<b>Trend Legend:</b> "
            "↑ Improved &nbsp;&nbsp; "
            "↓ Declined &nbsp;&nbsp; "
            "→ Flat / unavailable",
            styles["BodyText"],
        )
    )

    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            "N100 Financial Intelligence Platform — "
            "Portfolio Summary",
            styles["Small"],
        )
    )


# ============================================================
# GENERATE PDF
# ============================================================

def generate_portfolio_summary():

    print("\n========================================")
    print("   GENERATING PORTFOLIO SUMMARY PDF")
    print("========================================")

    df = build_dataset()

    if df.empty:

        print("No company data found.")
        return

    print(
        f"Companies found : {df['company_id'].nunique()}"
    )

    styles = get_styles()

    doc = SimpleDocTemplate(
        str(PDF_PATH),
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=35,
        bottomMargin=35,
        title="N100 Portfolio Summary",
    )

    story = []

    # --------------------------------------------------------
    # Cover Page
    # --------------------------------------------------------

    story.append(Spacer(1, 100))

    story.append(
        Paragraph(
            "N100 Financial Intelligence",
            styles["PortfolioTitle"],
        )
    )

    story.append(
        Paragraph(
            "Portfolio Summary",
            styles["PortfolioTitle"],
        )
    )

    story.append(Spacer(1, 30))

    story.append(
        Paragraph(
            f"<b>Total Companies:</b> "
            f"{df['company_id'].nunique()}",
            styles["BodyText"],
        )
    )

    story.append(Spacer(1, 10))

    story.append(
        Paragraph(
            "Company-level financial snapshot "
            "with latest-year KPIs and trend indicators.",
            styles["BodyText"],
        )
    )

    story.append(PageBreak())

    # --------------------------------------------------------
    # One Page Per Company
    # --------------------------------------------------------

    for index, (_, row) in enumerate(
        df.iterrows(),
        start=1
    ):

        print(
            f"[{index}/{len(df)}] "
            f"{row['company_id']}"
        )

        create_company_page(
            story,
            row,
            styles,
        )

        if index < len(df):
            story.append(PageBreak())

    # --------------------------------------------------------
    # Build
    # --------------------------------------------------------

    doc.build(story)

    print("\n========================================")
    print(" PORTFOLIO SUMMARY GENERATED")
    print("========================================")
    print(f"Location : {PDF_PATH}")
    print(f"Exists   : {PDF_PATH.exists()}")
    print("========================================")


# ============================================================
# MAIN
# ============================================================

def main():
    generate_portfolio_summary()


if __name__ == "__main__":
    main()