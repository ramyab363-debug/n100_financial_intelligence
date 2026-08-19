import sqlite3

from fastapi import APIRouter, HTTPException

router = APIRouter()

DB_PATH = "nifty100.db"


@router.get("/market-cap/{ticker}")
def get_market_cap_history(ticker: str):
    """Return historical valuation multiples for a company."""

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # Check company exists
    company = conn.execute(
        """
        SELECT id, company_name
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

    # Get market-cap / valuation history
    rows = conn.execute(
        """
        SELECT
            year,
            market_cap_crore,
            enterprise_value_crore,
            pe_ratio,
            pb_ratio,
            ev_ebitda,
            dividend_yield_pct
        FROM market_cap
        WHERE UPPER(company_id) = UPPER(?)
        AND year BETWEEN 2019 AND 2024
        ORDER BY year
        """,
        (ticker,),
    ).fetchall()

    conn.close()

    return {
        "ticker": ticker.upper(),
        "company_name": company["company_name"],
        "count": len(rows),
        "history": [dict(row) for row in rows],
    }
