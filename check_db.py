import sqlite3

import requests
from fastapi import APIRouter, HTTPException

router = APIRouter()

DB_PATH = "nifty100.db"


@router.get("/{ticker}/documents")
def get_company_documents(ticker: str):
    """Return annual report links with URL validity status."""

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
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
            raise HTTPException(
                status_code=404,
                detail=f"Company '{ticker}' not found",
            )

        rows = conn.execute(
            """
            SELECT
                year,
                annual_report
            FROM documents
            WHERE UPPER(company_id) = UPPER(?)
            ORDER BY year DESC
            """,
            (ticker,),
        ).fetchall()

        reports = []

        for row in rows:
            url = row["annual_report"]

            is_valid = False

            if url:
                try:
                    response = requests.head(
                        url,
                        timeout=5,
                        allow_redirects=True,
                    )

                    is_valid = response.status_code < 400

                except requests.RequestException:
                    is_valid = False

            reports.append(
                {
                    "year": row["year"],
                    "annual_report": url,
                    "is_url_valid": is_valid,
                }
            )

        return {
            "ticker": ticker.upper(),
            "company_name": company["company_name"],
            "count": len(reports),
            "reports": reports,
        }

    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Database error: {exc}",
        )

    finally:
        conn.close()