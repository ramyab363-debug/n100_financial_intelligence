import sqlite3

from fastapi import APIRouter, HTTPException, Query

router = APIRouter()

DB_PATH = "nifty100.db"


@router.get("/")
def get_companies(
    sector: str | None = Query(default=None),
    market_cap_category: str | None = Query(default=None),
    search: str | None = Query(default=None),
):
    """Return all companies with optional filters."""

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    query = """
        SELECT
            c.id,
            c.company_name,
            s.broad_sector,
            s.sub_sector,
            c.roe_percentage AS roe_pct,
            c.roce_percentage AS roce_pct,
            s.market_cap_category
        FROM companies c
        LEFT JOIN sectors s
            ON c.id = s.company_id
        WHERE 1 = 1
    """

    params = []

    # Sector filter
    if sector:
        query += """
            AND LOWER(s.broad_sector) = LOWER(?)
        """
        params.append(sector)

    # Market-cap filter
    if market_cap_category:
        query += """
            AND LOWER(s.market_cap_category) = LOWER(?)
        """
        params.append(market_cap_category)

    # Search by ticker or company name
    if search:
        query += """
            AND (
                LOWER(c.id) LIKE LOWER(?)
                OR LOWER(c.company_name) LIKE LOWER(?)
            )
        """

        search_value = f"%{search}%"

        params.extend(
            [
                search_value,
                search_value,
            ]
        )

    query += """
        ORDER BY c.company_name
    """

    rows = conn.execute(
        query,
        params,
    ).fetchall()

    conn.close()

    return {
        "count": len(rows),
        "companies": [dict(row) for row in rows],
    }


@router.get("/{ticker}")
def get_company_profile(ticker: str):
    """Return full company profile with latest KPIs and sector data."""

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # --------------------------------------------------
    # Company profile + sector
    # --------------------------------------------------

    query = """
        SELECT
            c.id,
            c.company_logo,
            c.company_name,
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
            s.index_weight_pct,
            s.market_cap_category
        FROM companies c
        LEFT JOIN sectors s
            ON c.id = s.company_id
        WHERE UPPER(c.id) = UPPER(?)
        LIMIT 1
    """

    company = conn.execute(
        query,
        (ticker,),
    ).fetchone()

    if company is None:
        conn.close()

        from fastapi import HTTPException

        raise HTTPException(
            status_code=404,
            detail=f"Company '{ticker}' not found",
        )

    company_data = dict(company)

    # --------------------------------------------------
    # Latest financial ratios
    # --------------------------------------------------

    ratios = conn.execute(
        """
        SELECT
            year,
            net_profit_margin_pct,
            operating_profit_margin_pct,
            return_on_equity_pct,
            debt_to_equity,
            interest_coverage,
            asset_turnover,
            free_cash_flow_cr,
            capex_cr,
            earnings_per_share,
            book_value_per_share,
            dividend_payout_ratio_pct,
            total_debt_cr,
            cash_from_operations_cr
        FROM financial_ratios
        WHERE UPPER(company_id) = UPPER(?)
        ORDER BY year DESC
        LIMIT 1
        """,
        (ticker,),
    ).fetchone()

    # --------------------------------------------------
    # Latest P&L
    # --------------------------------------------------

    pnl = conn.execute(
        """
        SELECT *
        FROM profitandloss
        WHERE UPPER(company_id) = UPPER(?)
        ORDER BY year DESC
        LIMIT 1
        """,
        (ticker,),
    ).fetchone()

    # --------------------------------------------------
    # Latest balance sheet
    # --------------------------------------------------

    balance_sheet = conn.execute(
        """
        SELECT *
        FROM balancesheet
        WHERE UPPER(company_id) = UPPER(?)
        ORDER BY year DESC
        LIMIT 1
        """,
        (ticker,),
    ).fetchone()

    # --------------------------------------------------
    # Latest cash flow
    # --------------------------------------------------

    cashflow = conn.execute(
        """
        SELECT *
        FROM cashflow
        WHERE UPPER(company_id) = UPPER(?)
        ORDER BY year DESC
        LIMIT 1
        """,
        (ticker,),
    ).fetchone()

    conn.close()

    return {
        "company": company_data,
        "latest_kpis": (dict(ratios) if ratios else {}),
        "latest_profit_and_loss": (dict(pnl) if pnl else {}),
        "latest_balance_sheet": (dict(balance_sheet) if balance_sheet else {}),
        "latest_cashflow": (dict(cashflow) if cashflow else {}),
    }


@router.get("/{ticker}/pl")
def get_company_pl(
    ticker: str,
    from_year: str | None = None,
    to_year: str | None = None,
):
    """Return P&L history for a company with optional year filters."""

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # --------------------------------------------------
    # Check company exists
    # --------------------------------------------------

    company = conn.execute(
        """
        SELECT id
        FROM companies
        WHERE UPPER(id) = UPPER(?)
        """,
        (ticker,),
    ).fetchone()

    if company is None:
        conn.close()

        raise HTTPException(
            status_code=404,
            detail=f"Company '{ticker}' not found",
        )

    # --------------------------------------------------
    # Base query
    # --------------------------------------------------

    query = """
        SELECT *
        FROM profitandloss
        WHERE UPPER(company_id) = UPPER(?)
    """

    params = [ticker]

    # --------------------------------------------------
    # From year filter
    # --------------------------------------------------

    if from_year:
        query += """
            AND CAST(
                substr(year, -4)
                AS INTEGER
            ) >= ?
        """

        params.append(int(from_year[:4]))

    # --------------------------------------------------
    # To year filter
    # --------------------------------------------------

    if to_year:
        query += """
            AND CAST(
                substr(year, -4)
                AS INTEGER
            ) <= ?
        """

        params.append(int(to_year[:4]))

    # --------------------------------------------------
    # Sort results
    # --------------------------------------------------

    query += """
        ORDER BY year
    """

    # --------------------------------------------------
    # Execute query
    # --------------------------------------------------

    rows = conn.execute(
        query,
        params,
    ).fetchall()

    conn.close()

    # --------------------------------------------------
    # Response
    # --------------------------------------------------

    return {
        "ticker": ticker.upper(),
        "count": len(rows),
        "history": [dict(row) for row in rows],
    }


@router.get("/{ticker}/bs")
def get_company_balance_sheet(
    ticker: str,
    from_year: str | None = None,
    to_year: str | None = None,
):
    """Return balance sheet history for a company."""

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # Check company exists
    company = conn.execute(
        """
        SELECT id
        FROM companies
        WHERE UPPER(id) = UPPER(?)
        """,
        (ticker,),
    ).fetchone()

    if company is None:
        conn.close()

        raise HTTPException(
            status_code=404,
            detail=f"Company '{ticker}' not found",
        )

    query = """
        SELECT *
        FROM balancesheet
        WHERE UPPER(company_id) = UPPER(?)
    """

    params = [ticker]

    # From year
    if from_year:
        query += """
            AND CAST(
                substr(year, -4)
                AS INTEGER
            ) >= ?
        """

        params.append(int(from_year[:4]))

    # To year
    if to_year:
        query += """
            AND CAST(
                substr(year, -4)
                AS INTEGER
            ) <= ?
        """

        params.append(int(to_year[:4]))

    query += """
        ORDER BY year
    """

    rows = conn.execute(
        query,
        params,
    ).fetchall()

    conn.close()

    return {
        "ticker": ticker.upper(),
        "count": len(rows),
        "history": [dict(row) for row in rows],
    }


@router.get("/{ticker}/cashflow")
def get_company_cashflow(
    ticker: str,
    from_year: str | None = None,
    to_year: str | None = None,
):
    """Return cash flow history for a company."""

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    company = conn.execute(
        """
        SELECT id
        FROM companies
        WHERE UPPER(id) = UPPER(?)
        """,
        (ticker,),
    ).fetchone()

    if company is None:
        conn.close()
        raise HTTPException(
            status_code=404,
            detail=f"Company '{ticker}' not found",
        )

    query = """
        SELECT *
        FROM cashflow
        WHERE UPPER(company_id) = UPPER(?)
    """

    params = [ticker]

    if from_year:
        query += """
            AND CAST(substr(year, -4) AS INTEGER) >= ?
        """
        params.append(int(from_year[:4]))

    if to_year:
        query += """
            AND CAST(substr(year, -4) AS INTEGER) <= ?
        """
        params.append(int(to_year[:4]))

    query += " ORDER BY year"

    rows = conn.execute(query, params).fetchall()
    conn.close()

    return {
        "ticker": ticker.upper(),
        "count": len(rows),
        "history": [dict(row) for row in rows],
    }


@router.get("/{ticker}/ratios")
def get_company_ratios(
    ticker: str,
    year: str | None = None,
):
    """Return computed financial ratios for a company."""

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    company = conn.execute(
        """
        SELECT id
        FROM companies
        WHERE UPPER(id) = UPPER(?)
        """,
        (ticker,),
    ).fetchone()

    if company is None:
        conn.close()
        raise HTTPException(
            status_code=404,
            detail=f"Company '{ticker}' not found",
        )

    query = """
        SELECT *
        FROM financial_ratios
        WHERE UPPER(company_id) = UPPER(?)
    """

    params = [ticker]

    if year:
        query += """
            AND CAST(substr(year, -4) AS INTEGER) = ?
        """
        params.append(int(year[:4]))

    query += " ORDER BY year"

    rows = conn.execute(query, params).fetchall()
    conn.close()

    return {
        "ticker": ticker.upper(),
        "count": len(rows),
        "history": [dict(row) for row in rows],
    }


@router.get("/{ticker}/tearsheet")
def get_company_tearsheet(ticker: str):
    """Return the pre-generated company tearsheet PDF."""

    import os

    from fastapi.responses import FileResponse

    pdf_path = os.path.join(
        "reports",
        "tearsheets",
        f"{ticker.upper()}_tearsheet.pdf",
    )

    if not os.path.exists(pdf_path):
        raise HTTPException(
            status_code=404,
            detail=f"Tearsheet for '{ticker}' not found",
        )

    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"{ticker.upper()}_tearsheet.pdf",
    )


@router.get("/{ticker}/peers/compare")
def compare_company_with_peers(ticker: str):
    """Return radar comparison data for a company and its peer group."""

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # --------------------------------------------------
    # Find company and peer group
    # --------------------------------------------------

    company = conn.execute(
        """
        SELECT
            company_id,
            peer_group_name,
            is_benchmark
        FROM peer_percentiles
        WHERE UPPER(company_id) = UPPER(?)
        ORDER BY year DESC
        LIMIT 1
        """,
        (ticker,),
    ).fetchone()

    if company is None:
        conn.close()
        raise HTTPException(
            status_code=404,
            detail=f"Company '{ticker}' not found in peer data",
        )

    peer_group = company["peer_group_name"]

    # --------------------------------------------------
    # Get latest year for this peer group
    # --------------------------------------------------

    latest_year = conn.execute(
        """
        SELECT MAX(year)
        FROM peer_percentiles
        WHERE peer_group_name = ?
        """,
        (peer_group,),
    ).fetchone()[0]

    # --------------------------------------------------
    # Company data
    # --------------------------------------------------

    company_row = conn.execute(
        """
        SELECT
            company_id,
            company_name,
            peer_group_name,
            is_benchmark,
            return_on_equity_pct,
            roce_percentage,
            net_profit_margin_pct,
            debt_to_equity,
            free_cash_flow_cr,
            earnings_per_share,
            interest_coverage,
            asset_turnover
        FROM peer_percentiles
        WHERE UPPER(company_id) = UPPER(?)
        AND peer_group_name = ?
        AND year = ?
        LIMIT 1
        """,
        (ticker, peer_group, latest_year),
    ).fetchone()

    # --------------------------------------------------
    # Peer group average
    # --------------------------------------------------

    peer_average = conn.execute(
        """
        SELECT
            AVG(return_on_equity_pct) AS return_on_equity_pct,
            AVG(roce_percentage) AS roce_percentage,
            AVG(net_profit_margin_pct) AS net_profit_margin_pct,
            AVG(debt_to_equity) AS debt_to_equity,
            AVG(free_cash_flow_cr) AS free_cash_flow_cr,
            AVG(earnings_per_share) AS earnings_per_share,
            AVG(interest_coverage) AS interest_coverage,
            AVG(asset_turnover) AS asset_turnover
        FROM peer_percentiles
        WHERE peer_group_name = ?
        AND year = ?
        """,
        (peer_group, latest_year),
    ).fetchone()

    # --------------------------------------------------
    # Benchmark company
    # --------------------------------------------------

    benchmark = conn.execute(
        """
        SELECT
            company_id,
            company_name,
            return_on_equity_pct,
            roce_percentage,
            net_profit_margin_pct,
            debt_to_equity,
            free_cash_flow_cr,
            earnings_per_share,
            interest_coverage,
            asset_turnover
        FROM peer_percentiles
        WHERE peer_group_name = ?
        AND year = ?
        AND is_benchmark = 1
        LIMIT 1
        """,
        (peer_group, latest_year),
    ).fetchone()

    conn.close()

    # --------------------------------------------------
    # Radar axes
    # --------------------------------------------------

    axes = [
        "return_on_equity_pct",
        "roce_percentage",
        "net_profit_margin_pct",
        "debt_to_equity",
        "free_cash_flow_cr",
        "earnings_per_share",
        "interest_coverage",
        "asset_turnover",
    ]

    return {
        "ticker": ticker.upper(),
        "peer_group": peer_group,
        "year": latest_year,
        "axes": axes,
        "company": (dict(company_row) if company_row else {}),
        "peer_group_average": (dict(peer_average) if peer_average else {}),
        "benchmark": (dict(benchmark) if benchmark else {}),
    }
