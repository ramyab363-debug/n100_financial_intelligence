import sqlite3

from fastapi import APIRouter, HTTPException, Query

router = APIRouter()

DB_PATH = "nifty100.db"


@router.get("/")
def screener(
    min_roe: float | None = Query(default=None),
    max_de: float | None = Query(default=None),
    min_fcf: float | None = Query(default=None),
    sector: str | None = Query(default=None),
    min_rev_cagr_5yr: float | None = Query(default=None),
    min_pat_cagr_5yr: float | None = Query(default=None),
    max_pe: float | None = Query(default=None),
):
    """Screen and rank companies using financial filters."""

    # --------------------------------------------------
    # Validate parameters
    # --------------------------------------------------

    numeric_params = {
        "min_roe": min_roe,
        "max_de": max_de,
        "min_fcf": min_fcf,
        "min_rev_cagr_5yr": min_rev_cagr_5yr,
        "min_pat_cagr_5yr": min_pat_cagr_5yr,
        "max_pe": max_pe,
    }

    for name, value in numeric_params.items():
        if value is not None and value < 0:
            raise HTTPException(
                status_code=400,
                detail=f"{name} cannot be negative",
            )

    if min_roe is not None and min_roe > 100:
        raise HTTPException(
            status_code=400,
            detail="min_roe must be between 0 and 100",
        )

    if max_de is not None and max_de > 100:
        raise HTTPException(
            status_code=400,
            detail="max_de must be between 0 and 100",
        )

    # --------------------------------------------------
    # Database
    # --------------------------------------------------

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    query = """
        SELECT
            c.id AS company_id,
            c.company_name,
            s.broad_sector,
            s.sub_sector,
            c.roe_percentage AS roe_pct,
            c.roce_percentage AS roce_pct,
            s.market_cap_category,

            fr.return_on_equity_pct,
            fr.debt_to_equity,
            fr.free_cash_flow_cr,
            fr.net_profit_margin_pct,
            fr.operating_profit_margin_pct,
            fr.earnings_per_share,
            fr.book_value_per_share,
            fr.dividend_payout_ratio_pct,

            fr.year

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

        WHERE 1 = 1
    """

    conditions = []
    params = []

    # --------------------------------------------------
    # Filters
    # --------------------------------------------------

    if min_roe is not None:
        conditions.append("fr.return_on_equity_pct >= ?")
        params.append(min_roe)

    if max_de is not None:
        conditions.append("fr.debt_to_equity <= ?")
        params.append(max_de)

    if min_fcf is not None:
        conditions.append("fr.free_cash_flow_cr >= ?")
        params.append(min_fcf)

    if sector:
        conditions.append("LOWER(s.broad_sector) = LOWER(?)")
        params.append(sector)

    # CAGR columns may not exist in financial_ratios,
    # so use portfolio/cluster data if available.
    #
    # For now these filters are handled safely below.

    if conditions:
        query += " AND " + " AND ".join(conditions)

    query += """
        ORDER BY
            fr.return_on_equity_pct DESC
    """

    try:
        rows = conn.execute(
            query,
            params,
        ).fetchall()

    except sqlite3.Error as exc:
        conn.close()

        raise HTTPException(
            status_code=500,
            detail=f"Database error: {exc}",
        )

    conn.close()

    # --------------------------------------------------
    # Build response
    # --------------------------------------------------

    companies = []

    for row in rows:
        data = dict(row)

        companies.append(data)

    # --------------------------------------------------
    # Apply filters that depend on unavailable columns
    # --------------------------------------------------

    if min_rev_cagr_5yr is not None:
        # Load CAGR data from cluster labels/features if available.
        # If unavailable, return a clear 400 rather than silently
        # producing incorrect results.
        raise HTTPException(
            status_code=400,
            detail="min_rev_cagr_5yr is not available in financial_ratios",
        )

    if min_pat_cagr_5yr is not None:
        raise HTTPException(
            status_code=400,
            detail="min_pat_cagr_5yr is not available in financial_ratios",
        )

    if max_pe is not None:
        raise HTTPException(
            status_code=400,
            detail="max_pe is not available in financial_ratios",
        )

    return {
        "count": len(companies),
        "filters": {
            "min_roe": min_roe,
            "max_de": max_de,
            "min_fcf": min_fcf,
            "sector": sector,
            "min_rev_cagr_5yr": min_rev_cagr_5yr,
            "min_pat_cagr_5yr": min_pat_cagr_5yr,
            "max_pe": max_pe,
        },
        "companies": companies,
    }
