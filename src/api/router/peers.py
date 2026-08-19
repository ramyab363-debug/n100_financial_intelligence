import sqlite3

from fastapi import APIRouter, HTTPException

router = APIRouter()

DB_PATH = "nifty100.db"


@router.get("/{group_name}")
def get_peer_group(group_name: str):
    """Return companies in a peer group with percentile rankings."""

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
        # Check whether peer group exists
        group = conn.execute(
            """
            SELECT DISTINCT peer_group_name
            FROM peer_groups
            WHERE LOWER(peer_group_name) = LOWER(?)
            """,
            (group_name,),
        ).fetchone()

        if group is None:
            raise HTTPException(
                status_code=404,
                detail=f"Peer group '{group_name}' not found",
            )

        # Get peer-group membership
        companies = conn.execute(
            """
            SELECT
                pg.company_id,
                c.company_name,
                pg.is_benchmark
            FROM peer_groups pg
            LEFT JOIN companies c
                ON c.id = pg.company_id
            WHERE LOWER(pg.peer_group_name) = LOWER(?)
            ORDER BY pg.is_benchmark DESC, pg.company_id
            """,
            (group_name,),
        ).fetchall()

        # Get percentile rankings
        percentiles = conn.execute(
            """
            SELECT
                company_id,
                year,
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
                asset_turnover,

                return_on_equity_pct_percentile,
                roce_percentage_percentile,
                net_profit_margin_pct_percentile,
                debt_to_equity_percentile,
                free_cash_flow_cr_percentile,
                earnings_per_share_percentile,
                interest_coverage_percentile,
                asset_turnover_percentile

            FROM peer_percentiles

            WHERE LOWER(peer_group_name) = LOWER(?)

            ORDER BY is_benchmark DESC, company_id
            """,
            (group_name,),
        ).fetchall()

        return {
            "peer_group": group["peer_group_name"],
            "company_count": len(companies),
            "companies": [dict(row) for row in companies],
            "percentile_rankings": [dict(row) for row in percentiles],
        }

    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Database error: {exc}",
        )

    finally:
        conn.close()
