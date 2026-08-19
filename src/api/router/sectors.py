import sqlite3

from fastapi import APIRouter, HTTPException

router = APIRouter()

DB_PATH = "nifty100.db"


@router.get("/")
def get_sectors():
    """Return sector statistics for all sectors."""

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
        query = """
            SELECT
                s.broad_sector AS sector,
                COUNT(DISTINCT s.company_id) AS company_count,
                ROUND(
                    (
                        SELECT AVG(fr.return_on_equity_pct)
                        FROM financial_ratios fr
                        WHERE fr.company_id IN (
                            SELECT s2.company_id
                            FROM sectors s2
                            WHERE s2.broad_sector = s.broad_sector
                        )
                    ),
                    2
                ) AS median_roe,
                ROUND(
                    (
                        SELECT AVG(fr.debt_to_equity)
                        FROM financial_ratios fr
                        WHERE fr.company_id IN (
                            SELECT s2.company_id
                            FROM sectors s2
                            WHERE s2.broad_sector = s.broad_sector
                        )
                    ),
                    2
                ) AS median_de
            FROM sectors s
            GROUP BY s.broad_sector
            ORDER BY s.broad_sector
        """

        rows = conn.execute(query).fetchall()

        return {
            "count": len(rows),
            "sectors": [dict(row) for row in rows],
        }

    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Database error: {exc}",
        )

    finally:
        conn.close()


@router.get("/{sector}/companies")
def get_sector_companies(sector: str):
    """Return companies belonging to a sector with latest KPIs."""

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
        sector_check = conn.execute(
            """
            SELECT DISTINCT broad_sector
            FROM sectors
            WHERE LOWER(broad_sector) = LOWER(?)
            """,
            (sector,),
        ).fetchone()

        if sector_check is None:
            raise HTTPException(
                status_code=404,
                detail=f"Sector '{sector}' not found",
            )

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
                fr.net_profit_margin_pct,
                fr.operating_profit_margin_pct,
                fr.free_cash_flow_cr,
                fr.year
            FROM companies c

            INNER JOIN sectors s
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

            WHERE LOWER(s.broad_sector) = LOWER(?)

            ORDER BY c.company_name
        """

        rows = conn.execute(
            query,
            (sector,),
        ).fetchall()

        return {
            "sector": sector_check["broad_sector"],
            "count": len(rows),
            "companies": [dict(row) for row in rows],
        }

    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Database error: {exc}",
        )

    finally:
        conn.close()
