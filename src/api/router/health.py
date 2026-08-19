import sqlite3
import time

from fastapi import APIRouter

router = APIRouter()

DB_PATH = "nifty100.db"

START_TIME = time.time()

TABLES = [
    "companies",
    "profitandloss",
    "balancesheet",
    "cashflow",
    "financial_ratios",
    "market_cap",
    "peer_groups",
    "peer_percentiles",
    "sectors",
    "documents",
]


@router.get("/health")
def health_check():
    """Return API health status and database row counts."""

    conn = sqlite3.connect(DB_PATH)

    db_row_counts = {}

    for table in TABLES:
        cursor = conn.execute(f"SELECT COUNT(*) FROM {table}")
        db_row_counts[table] = cursor.fetchone()[0]

    conn.close()

    return {
        "status": "ok",
        "db_row_counts": db_row_counts,
        "uptime_seconds": round(
            time.time() - START_TIME,
            2,
        ),
        "version": "1.0.0",
    }
