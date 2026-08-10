import sqlite3
import pandas as pd
import traceback
from pathlib import Path

def fmt(value, decimals=0, prefix="", suffix=""):

    if pd.isna(value):
        return "N/A"

    if decimals == 0:
        return f"{prefix}{value:,.0f}{suffix}"

    return f"{prefix}{value:.{decimals}f}{suffix}"

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Image,
    PageBreak,
)

from src.reports.charts import (
    revenue_chart,
    profit_chart,
    roe_roce_chart,
)

from src.reports.pdf_utils import create_kpi_cards


# ----------------------------------------------------
# Paths
# ----------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]

DB_PATH = BASE_DIR / "nifty100.db"

OUTPUT = BASE_DIR / "output"

REPORT_DIR = BASE_DIR / "reports" / "tearsheets"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ----------------------------------------------------
# Company Loader
# ----------------------------------------------------

# ----------------------------------------------------
# Load All Company IDs
# ----------------------------------------------------
def load_company(company_id):

    conn = sqlite3.connect(DB_PATH)

    query = """
    SELECT

        c.id,
        c.company_name,

        c.roce_percentage,
        c.roe_percentage,

        fr.return_on_equity_pct,
        fr.debt_to_equity,
        fr.free_cash_flow_cr,

        p.sales,
        p.net_profit,

        b.borrowings,
        b.reserves,
        b.total_assets,

        cf.operating_activity,
        cf.investing_activity,
        cf.financing_activity

    FROM companies c

    LEFT JOIN financial_ratios fr
        ON c.id = fr.company_id

    LEFT JOIN profitandloss p
        ON fr.company_id = p.company_id
        AND fr.year = p.year

    LEFT JOIN balancesheet b
        ON fr.company_id = b.company_id
        AND fr.year = b.year

    LEFT JOIN cashflow cf
        ON fr.company_id = cf.company_id
        AND fr.year = cf.year

    WHERE c.id = ?

    ORDER BY fr.year DESC

    LIMIT 1
    """

    df = pd.read_sql(query, conn, params=(company_id,))

    conn.close()

    return df


def load_all_companies():

    conn = sqlite3.connect(DB_PATH)

    query = """
    SELECT id
    FROM companies
    ORDER BY id
    """

    companies = pd.read_sql(query, conn)

    conn.close()

    return companies["id"].tolist()

# ----------------------------------------------------
# Pros / Cons
# ----------------------------------------------------

def load_pros_cons(company_id):

    file = OUTPUT / "pros_cons_generated.csv"

    if not file.exists():
        return [], []

    df = pd.read_csv(file)

    df = df[df.company_id == company_id]

    pros = (
        df[df["type"] == "Pro"]["text"]
        .tolist()
    )

    cons = (
        df[df["type"] == "Con"]["text"]
        .tolist()
    )

    return pros, cons


# ----------------------------------------------------
# Capital Allocation
# ----------------------------------------------------

def load_capital_allocation(company_id):

    file = OUTPUT / "cashflow_intelligence.xlsx"

    if not file.exists():
        return "Unknown"

    df = pd.read_excel(file)

    row = df[df.company_id == company_id]

    if row.empty:
        return "Unknown"

    return row.iloc[0]["capital_allocation_label"]

# ----------------------------------------------------
# Create Tearsheet
# ----------------------------------------------------

def create_tearsheet(company_id):

    company = load_company(company_id)

    if company.empty:
        print("Company not found.")
        return

    row = company.iloc[0]

    pros, cons = load_pros_cons(company_id)

    capital_label = load_capital_allocation(company_id)

    pdf_path = REPORT_DIR / f"{company_id}_tearsheet.pdf"

    doc = SimpleDocTemplate(str(pdf_path))

    styles = getSampleStyleSheet()

    story = []

    # ---------------------------------------------
    # Header
    # ---------------------------------------------

    story.append(
    Paragraph(
        f"""
        <font size='22' color='darkblue'>
        <b>{row['company_name']}</b>
        </font>
        """,
        styles["Title"]
    )
)

    story.append(
        Paragraph(
            "<font color='grey'>Equity Research Tearsheet</font>",
            styles["Normal"]
        )
    )

    story.append(Spacer(1,10))
    # ---------------------------------------------
    # KPI Cards
    # ---------------------------------------------

    kpis = {
    "return_on_equity_pct": fmt(row["return_on_equity_pct"], 2, suffix="%"),
    "roce_percentage": fmt(row["roce_percentage"], 2, suffix="%"),
    "debt_to_equity": fmt(row["debt_to_equity"], 2),
    "free_cash_flow_cr": fmt(row["free_cash_flow_cr"], 0, "₹ ", " Cr"),
    "sales": fmt(row["sales"], 0, "₹ ", " Cr"),
    "net_profit": fmt(row["net_profit"], 0, "₹ ", " Cr"),
}

    story.append(create_kpi_cards(kpis))
    story.append(Spacer(1, 10))

    # ---------------------------------------------
    # Generate Charts
    # ---------------------------------------------

    revenue = revenue_chart(company_id)

    profit = profit_chart(company_id)

    roe = roe_roce_chart(company_id)

    # ---------------------------------------------
    # Revenue Chart
    # ---------------------------------------------

    story.append(
        Paragraph(
            "<b>Revenue Trend</b>",
            styles["Heading2"]
        )
    )

    story.append(
        Image(str(revenue), width=360, height=180)
    )

    story.append(Spacer(1, 8))

    # ---------------------------------------------
    # Profit Chart
    # ---------------------------------------------

    story.append(
        Paragraph(
            "<b>Net Profit Trend</b>",
            styles["Heading2"]
        )
    )

    story.append(
        Image(str(profit), width=360, height=180)
    )

    story.append(Spacer(1, 8))

    # ---------------------------------------------
    # ROE Chart
    # ---------------------------------------------

    story.append(
        Paragraph(
            "<b>ROE vs ROCE</b>",
            styles["Heading2"]
        )
    )

    story.append(
        Image(str(roe), width=360, height=180)
    )

    story.append(PageBreak())

    # =============================================
    # PAGE 2
    # =============================================

    story.append(
        Paragraph(
            "<b>Financial Summary</b>",
            styles["Heading1"]
        )
    )

    story.append(Spacer(1, 10))

    # -----------------------------------------
    # Balance Sheet
    # -----------------------------------------

    story.append(
        Paragraph(
            "<b>Balance Sheet Snapshot</b>",
            styles["Heading2"]
        )
    )

    story.append(
        Paragraph(
            f"""
            <b>Total Assets :</b> {fmt(row["total_assets"], 0, "₹ ", " Cr")}<br/>
            <b>Reserves :</b> {fmt(row["reserves"], 0, "₹ ", " Cr")}<br/>
            <b>Borrowings :</b> {fmt(row["borrowings"], 0, "₹ ", " Cr")}
            """,
            styles["BodyText"]
        )
    )

    story.append(Spacer(1,8))

    # -----------------------------------------
    # Cash Flow
    # -----------------------------------------

    story.append(
        Paragraph(
            "<b>Cash Flow Snapshot</b>",
            styles["Heading2"]
        )
    )

    story.append(
        Paragraph(
            f"""
            <b>Operating Cash Flow :</b> {fmt(row["operating_activity"], 0, "₹ ", " Cr")}<br/>
            <b>Investing Cash Flow :</b> {fmt(row["investing_activity"], 0, "₹ ", " Cr")}<br/>
            <b>Financing Cash Flow :</b> {fmt(row["financing_activity"], 0, "₹ ", " Cr")}
            """,
            styles["BodyText"]
        )
    )

    story.append(Spacer(1,8))

    # -----------------------------------------
    # Capital Allocation
    # -----------------------------------------

    story.append(
        Paragraph(
            "<b>Capital Allocation Pattern</b>",
            styles["Heading2"]
        )
    )

    story.append(
        Paragraph(
            f"<font color='darkgreen'><b>{capital_label}</b></font>",
            styles["BodyText"]
        )
    )

    story.append(Spacer(1,10))

    # -----------------------------------------
    # Pros
    # -----------------------------------------

    story.append(
        Paragraph(
            "<b>Pros</b>",
            styles["Heading2"]
        )
    )

    if len(pros) == 0:

        story.append(
            Paragraph(
                "• No major strengths identified.",
                styles["BodyText"]
            )
        )

    else:

        for p in pros:

            story.append(
                Paragraph(
                    f"✓ {p}",
                    styles["BodyText"]
                )
            )

    story.append(Spacer(1,15))

    # -----------------------------------------
    # Cons
    # -----------------------------------------

    story.append(
        Paragraph(
            "<b>Cons</b>",
            styles["Heading2"]
        )
    )

    if len(cons) == 0:

        story.append(
            Paragraph(
                "• No major weaknesses identified.",
                styles["BodyText"]
            )
        )

    else:

        for c in cons:

            story.append(
                Paragraph(
                    f"⚠ {c}",
                    styles["BodyText"]
                )
            )

    story.append(Spacer(1,20))    

    # =============================================
    # Build PDF
    # =============================================
    story.append(Spacer(1,12))

    story.append(
        Paragraph(
            "<font size='8' color='grey'>Generated by N100 Financial Intelligence Platform</font>",
            styles["Normal"]
    )
)
    doc.build(story)

    return pdf_path
# ----------------------------------------------------
# Main
# ----------------------------------------------------

def main():

    companies = load_all_companies()

    total = len(companies)

    success = 0

    failed = 0

    print("\n====================================")
    print(f"Generating {total} Company Tearsheets")
    print("====================================\n")

    for i, company in enumerate(companies, start=1):

        print(f"[{i}/{total}] {company} ... ", end="")

        try:

            create_tearsheet(company)

            success += 1

            print("✓")



        except Exception as e:

           failed += 1
           print("✗")

           print(f"\n❌ Failed: {company}")
           print(f"Error Type : {type(e).__name__}")
           print(f"Error      : {e}")

    print("\n====================================")
    print("Generation Completed")
    print("====================================")
    print(f"Generated : {success}")
    print(f"Failed    : {failed}")
    print(f"Saved To  : {REPORT_DIR}")


if __name__ == "__main__":

    main()    