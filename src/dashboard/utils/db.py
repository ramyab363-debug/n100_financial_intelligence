import sqlite3

import pandas as pd
import streamlit as st

# ============================================================
# DATABASE CONFIGURATION
# ============================================================

DB_PATH = "nifty100.db"


# ============================================================
# DATABASE CONNECTION
# ============================================================


def get_connection():
    """Create and return a SQLite database connection."""
    return sqlite3.connect(DB_PATH)


# ============================================================
# HOME PAGE
# ============================================================


@st.cache_data
def get_home_data():
    """Return company financial data used by the Home dashboard."""

    conn = get_connection()

    query = """
        SELECT
            c.company_name,
            c.roe_percentage,
            c.roce_percentage,

            s.broad_sector,
            s.sub_sector,
            s.market_cap_category,

            fr.return_on_equity_pct,
            fr.debt_to_equity,
            fr.free_cash_flow_cr,
            fr.net_profit_margin_pct,
            fr.operating_profit_margin_pct,
            fr.earnings_per_share,
            fr.book_value_per_share,
            fr.dividend_payout_ratio_pct,
            fr.year,

            mc.market_cap_crore,
            mc.pe_ratio,
            mc.pb_ratio,
            mc.dividend_yield_pct

        FROM companies c

        LEFT JOIN sectors s
            ON c.id = s.company_id

        LEFT JOIN financial_ratios fr
            ON fr.id = (
                SELECT fr2.id
                FROM financial_ratios fr2
                WHERE fr2.company_id = c.id
                ORDER BY
                    CAST(substr(fr2.year, -4) AS INTEGER) DESC,
                    fr2.id DESC
                LIMIT 1
            )

        LEFT JOIN market_cap mc
            ON mc.id = (
                SELECT mc2.id
                FROM market_cap mc2
                WHERE mc2.company_id = c.id
                ORDER BY mc2.id DESC
                LIMIT 1
            )

        ORDER BY c.company_name
    """

    try:
        df = pd.read_sql_query(query, conn)

        # CAGR is not stored in the current database.
        # Add an empty column so the Home page can safely
        # display N/A.
        if "compounded_sales_growth" not in df.columns:
            df["compounded_sales_growth"] = pd.NA

        return df

    finally:
        conn.close()


# ============================================================
# COMPANY LIST
# ============================================================


@st.cache_data
def get_company_list():
    """Return all companies for dropdown selection."""

    conn = get_connection()

    query = """
        SELECT
            id,
            company_name
        FROM companies
        ORDER BY company_name
    """

    try:
        return pd.read_sql_query(query, conn)

    finally:
        conn.close()


# ============================================================
# COMPANY PROFILE
# ============================================================


@st.cache_data
def get_company_profile(company_id):
    """Return complete company profile and latest financial data."""

    conn = get_connection()

    query = """
        SELECT
            c.id,
            c.company_name,
            c.company_logo,
            c.chart_link,
            c.about_company,
            c.website,
            c.nse_profile,
            c.bse_profile,
            c.face_value,
            c.book_value,
            c.roce_percentage,
            c.roe_percentage,

            s.broad_sector,
            s.sub_sector,
            s.market_cap_category,

            fr.return_on_equity_pct,
            fr.debt_to_equity,
            fr.free_cash_flow_cr,
            fr.net_profit_margin_pct,
            fr.operating_profit_margin_pct,
            fr.earnings_per_share,
            fr.book_value_per_share,
            fr.dividend_payout_ratio_pct,
            fr.year,

            mc.market_cap_crore,
            mc.pe_ratio,
            mc.pb_ratio,
            mc.dividend_yield_pct,

            a.compounded_sales_growth,
            a.compounded_profit_growth,
            a.stock_price_cagr

        FROM companies c

        LEFT JOIN sectors s
            ON c.id = s.company_id

        LEFT JOIN financial_ratios fr
            ON fr.id = (
                SELECT fr2.id
                FROM financial_ratios fr2
                WHERE fr2.company_id = c.id
                ORDER BY
                    fr2.year DESC,
                    fr2.id DESC
                LIMIT 1
            )

        LEFT JOIN market_cap mc
            ON mc.id = (
                SELECT mc2.id
                FROM market_cap mc2
                WHERE mc2.company_id = c.id
                ORDER BY
                    mc2.year DESC,
                    mc2.id DESC
                LIMIT 1
            )

        LEFT JOIN analysis a
            ON a.id = (
                SELECT a2.id
                FROM analysis a2
                WHERE a2.company_id = c.id
                ORDER BY a2.id DESC
                LIMIT 1
            )

        WHERE c.id = ?
    """

    try:
        return pd.read_sql_query(query, conn, params=(company_id,))

    finally:
        conn.close()


# ============================================================
# PEER COMPARISON
# ============================================================


@st.cache_data
def get_peers(group):
    """Return companies belonging to the selected peer group."""

    conn = get_connection()

    query = """
        SELECT
            pg.company_id,
            c.company_name,

            pg.peer_group_name AS peer_group,

            fr.return_on_equity_pct AS ROE,
            fr.debt_to_equity AS debt_to_equity,
            fr.free_cash_flow_cr AS FCF,
            fr.net_profit_margin_pct AS net_profit_margin,

            mc.pe_ratio,
            mc.pb_ratio,
            mc.dividend_yield_pct,
            mc.market_cap_crore,

            CASE
                WHEN pg.is_benchmark = 1 THEN 1
                ELSE 0
            END AS is_benchmark

        FROM peer_groups pg

        INNER JOIN companies c
            ON c.id = pg.company_id

        LEFT JOIN financial_ratios fr
            ON fr.id = (
                SELECT fr2.id
                FROM financial_ratios fr2
                WHERE fr2.company_id = c.id
                ORDER BY
                    CAST(substr(fr2.year, -4) AS INTEGER) DESC,
                    fr2.id DESC
                LIMIT 1
            )

        LEFT JOIN market_cap mc
            ON mc.id = (
                SELECT mc2.id
                FROM market_cap mc2
                WHERE mc2.company_id = c.id
                ORDER BY mc2.id DESC
                LIMIT 1
            )

        WHERE pg.peer_group_name = ?

        ORDER BY c.company_name
    """

    try:
        return pd.read_sql_query(query, conn, params=(group,))

    finally:
        conn.close()


# ============================================================
# COMPANY TRENDS
# ============================================================


@st.cache_data
def get_company_trends(company_id):
    """Return historical revenue and profit data."""

    conn = get_connection()

    query = """
        SELECT
            p.year,
            p.sales,
            p.net_profit

        FROM profitandloss p

        WHERE p.company_id = ?

        ORDER BY
            CAST(substr(p.year, -4) AS INTEGER)
    """

    try:
        return pd.read_sql_query(query, conn, params=(company_id,))

    finally:
        conn.close()


# ============================================================
# SECTOR ANALYSIS
# ============================================================


@st.cache_data
def get_sector_analysis():
    """Return company-level data used for sector analysis."""

    conn = get_connection()

    query = """
        SELECT
            c.company_name,

            s.broad_sector,
            s.sub_sector,

            fr.return_on_equity_pct,
            fr.free_cash_flow_cr,

            mc.market_cap_crore,

            p.sales,
            p.net_profit

        FROM companies c

        LEFT JOIN sectors s
            ON c.id = s.company_id

        LEFT JOIN financial_ratios fr
            ON fr.id = (
                SELECT fr2.id
                FROM financial_ratios fr2
                WHERE fr2.company_id = c.id
                ORDER BY
                    CAST(substr(fr2.year, -4) AS INTEGER) DESC,
                    fr2.id DESC
                LIMIT 1
            )

        LEFT JOIN market_cap mc
            ON mc.id = (
                SELECT mc2.id
                FROM market_cap mc2
                WHERE mc2.company_id = c.id
                ORDER BY mc2.id DESC
                LIMIT 1
            )

        LEFT JOIN profitandloss p
            ON p.id = (
                SELECT p2.id
                FROM profitandloss p2
                WHERE p2.company_id = c.id
                ORDER BY
                    CAST(substr(p2.year, -4) AS INTEGER) DESC,
                    p2.id DESC
                LIMIT 1
            )

        ORDER BY c.company_name
    """

    try:
        return pd.read_sql_query(query, conn)

    finally:
        conn.close()


# ============================================================
# CAPITAL ALLOCATION
# ============================================================


@st.cache_data
def get_capital_data():
    """Return financial data used for capital allocation analysis."""

    conn = get_connection()

    query = """
        SELECT
            c.company_name,

            fr.return_on_equity_pct,
            fr.debt_to_equity,
            fr.free_cash_flow_cr,

            mc.market_cap_crore

        FROM companies c

        LEFT JOIN financial_ratios fr
            ON fr.id = (
                SELECT fr2.id
                FROM financial_ratios fr2
                WHERE fr2.company_id = c.id
                ORDER BY
                    CAST(substr(fr2.year, -4) AS INTEGER) DESC,
                    fr2.id DESC
                LIMIT 1
            )

        LEFT JOIN market_cap mc
            ON mc.id = (
                SELECT mc2.id
                FROM market_cap mc2
                WHERE mc2.company_id = c.id
                ORDER BY mc2.id DESC
                LIMIT 1
            )

        ORDER BY c.company_name
    """

    try:
        return pd.read_sql_query(query, conn)

    finally:
        conn.close()


# ============================================================
# ANNUAL REPORTS
# ============================================================


@st.cache_data
def get_reports(company_id):
    """Return available annual reports for a company."""

    conn = get_connection()

    query = """
        SELECT
            year,
            annual_report

        FROM documents

        WHERE company_id = ?

        ORDER BY
            CAST(substr(year, -4) AS INTEGER) DESC
    """

    try:
        return pd.read_sql_query(query, conn, params=(company_id,))

    finally:
        conn.close()
