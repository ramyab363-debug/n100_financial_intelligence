import logging
import sqlite3
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from src.api.router import (
    companies,
    documents,
    health,
    peers,
    portfolio,
    screener,
    sectors,
    valuation,
)

# ============================================================
# CONFIGURATION
# ============================================================

DB_PATH = "nifty100.db"

VERSION = "1.0.0"

START_TIME = time.time()


# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


# ============================================================
# DATABASE CONNECTION
# ============================================================


def get_db_connection():
    """Return a SQLite database connection."""
    return sqlite3.connect(DB_PATH)


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="N100 Financial Intelligence API",
    description="FastAPI backend for the N100 Financial Intelligence Platform.",
    version=VERSION,
)
app.include_router(
    health.router,
    prefix="/api/v1",
)

app.include_router(
    companies.router,
    prefix="/api/v1/companies",
)

app.include_router(
    screener.router,
    prefix="/api/v1/screener",
)

app.include_router(
    sectors.router,
    prefix="/api/v1/sectors",
)

app.include_router(
    peers.router,
    prefix="/api/v1/peers",
)

app.include_router(
    valuation.router,
    prefix="/api/v1",
)

app.include_router(
    portfolio.router,
    prefix="/api/v1/portfolio",
)

app.include_router(
    documents.router,
    prefix="/api/v1/companies",
    tags=["Documents"],
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# REQUEST LOGGING MIDDLEWARE
# ============================================================


@app.middleware("http")
async def request_logging_middleware(
    request: Request,
    call_next,
):
    """Log request method, path, and response time."""

    start_time = time.time()

    response = await call_next(request)

    elapsed = time.time() - start_time

    logger.info(
        "%s %s -> %s | %.4f sec",
        request.method,
        request.url.path,
        response.status_code,
        elapsed,
    )

    return response


# ============================================================
# HEALTH ENDPOINT
# ============================================================


@app.get("/api/v1/health")
def health_check():
    """Return API health status and database row counts."""

    tables = [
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

    db_row_counts = {}

    conn = get_db_connection()

    try:
        for table in tables:

            cursor = conn.execute(f"SELECT COUNT(*) FROM {table}")

            count = cursor.fetchone()[0]

            db_row_counts[table] = count

    finally:
        conn.close()

    uptime = time.time() - START_TIME

    return {
        "status": "ok",
        "db_row_counts": db_row_counts,
        "uptime_seconds": round(uptime, 2),
        "version": VERSION,
    }


# ============================================================
# ROOT ENDPOINT
# ============================================================


@app.get("/")
def root():
    """Return basic API information."""

    return {
        "name": "N100 Financial Intelligence API",
        "version": VERSION,
        "docs": "/docs",
        "health": "/api/v1/health",
    }
