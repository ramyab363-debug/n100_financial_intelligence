from pathlib import Path
import sqlite3
import pandas as pd
import streamlit as st


# Always point to project database
BASE_DIR = Path(__file__).resolve().parents[3]
DB_PATH = BASE_DIR / "nifty100.db"


def run_query(query, params=None):

    conn = sqlite3.connect(DB_PATH)

    try:
        if params:
            df = pd.read_sql(query, conn, params=params)
        else:
            df = pd.read_sql(query, conn)

    finally:
        conn.close()

    return df



@st.cache_data(ttl=600)
def get_home_data():

    query = """
    SELECT
        c.company_name,
        a.compounded_sales_growth,

        fr.return_on_equity_pct,
        fr.debt_to_equity,
        fr.free_cash_flow_cr,
        fr.operating_profit_margin_pct,
        fr.year,

        mc.pe_ratio,
        mc.pb_ratio,
        mc.market_cap_crore,

        s.broad_sector

    FROM financial_ratios fr

    LEFT JOIN companies c
        ON fr.company_id = c.id

    LEFT JOIN analysis a
       ON fr.company_id = a.company_id
       AND a.id = (
    SELECT MAX(id)
    FROM analysis
    WHERE company_id = fr.company_id
)   

    LEFT JOIN market_cap mc
        ON fr.company_id = mc.company_id

    LEFT JOIN sectors s
        ON fr.company_id = s.company_id
    """

    return run_query(query)



@st.cache_data(ttl=600)
@st.cache_data(ttl=600)
def get_company_list():

    query = """
    SELECT
        id,
        company_name

    FROM companies

    ORDER BY company_name
    """

    return run_query(query)

@st.cache_data(ttl=600)
def get_company_profile(company_id):

    query = """
    SELECT
        c.company_name,
        c.about_company,
        c.website,

        s.broad_sector,

        fr.return_on_equity_pct,
        fr.net_profit_margin_pct,
        fr.debt_to_equity,
        fr.free_cash_flow_cr

    FROM companies c

    LEFT JOIN financial_ratios fr
        ON c.id = fr.company_id

    LEFT JOIN sectors s
        ON c.id = s.company_id

    WHERE c.id = ?
    """


    return run_query(query, (company_id,))

@st.cache_data(ttl=600)
def get_peers(group_name):

    conn = sqlite3.connect(DB_PATH)

    df = pd.read_sql(
        """
        SELECT
            pg.peer_group_name,
            pg.company_id,
            pg.is_benchmark,
            c.company_name
        FROM peer_groups pg

        LEFT JOIN companies c
        ON pg.company_id = c.id

        WHERE pg.peer_group_name = ?

        """,
        conn,
        params=(group_name,)
    )

    conn.close()

    return df

@st.cache_data(ttl=600)
def get_company_trends(company_id):

    query = """
    SELECT
        year,
        sales,
        net_profit

    FROM profitandloss

    WHERE company_id = ?

    ORDER BY year
    """

    return run_query(query, (company_id,))

@st.cache_data(ttl=600)
def get_sector_analysis():

    query = """
    SELECT
        c.company_name,
        s.broad_sector,
        mc.market_cap_crore,
        fr.return_on_equity_pct,
        pnl.sales

    FROM companies c

    LEFT JOIN sectors s
    ON c.id = s.company_id

    LEFT JOIN market_cap mc
    ON c.id = mc.company_id

    LEFT JOIN financial_ratios fr
    ON c.id = fr.company_id

    LEFT JOIN profitandloss pnl
    ON c.id = pnl.company_id

    """

    return run_query(query)

@st.cache_data(ttl=600)
def get_capital_data():

    query = """
    SELECT
        c.company_name,
        mc.market_cap_crore,
        fr.return_on_equity_pct,
        fr.debt_to_equity,
        fr.free_cash_flow_cr

    FROM companies c

    LEFT JOIN financial_ratios fr
        ON c.id = fr.company_id

    LEFT JOIN market_cap mc
        ON c.id = mc.company_id

    """

    return run_query(query)

@st.cache_data(ttl=600)
def get_reports(company_id):

    query = """
    SELECT
        year,
        annual_report

    FROM documents

    WHERE company_id = ?

    ORDER BY year DESC
    """

    return run_query(query, (company_id,))