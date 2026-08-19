import math
import sqlite3

from fastapi import APIRouter

router = APIRouter()

DB_PATH = "nifty100.db"


@router.get("/stats")
def get_portfolio_stats():
    """Return P10 to P90 percentile statistics for 10 core KPIs."""

    conn = sqlite3.connect(DB_PATH)

    metrics = [
        "return_on_equity_pct",
        "roce_percentage",
        "net_profit_margin_pct",
        "debt_to_equity",
        "free_cash_flow_cr",
        "earnings_per_share",
        "interest_coverage",
        "asset_turnover",
        "operating_profit_margin_pct",
        "capex_cr",
    ]

    result = {}

    try:
        for metric in metrics:

            # ROCE is stored in companies table
            if metric == "roce_percentage":
                query = """
                    SELECT roce_percentage
                    FROM companies
                    WHERE roce_percentage IS NOT NULL
                """
            else:
                query = f"""
                    SELECT {metric}
                    FROM financial_ratios
                    WHERE {metric} IS NOT NULL
                """

            rows = conn.execute(query).fetchall()

            # Convert values to numbers
            values = []

            for row in rows:
                try:
                    value = float(row[0])

                    if math.isfinite(value):
                        values.append(value)

                except (TypeError, ValueError):
                    continue

            values.sort()

            if not values:
                result[metric] = {
                    "P10": None,
                    "P20": None,
                    "P30": None,
                    "P40": None,
                    "P50": None,
                    "P60": None,
                    "P70": None,
                    "P80": None,
                    "P90": None,
                }
                continue

            def percentile(percent, values=values):
                """Calculate percentile using linear interpolation."""

                position = (len(values) - 1) * percent

                lower = int(position)

                upper = min(
                    lower + 1,
                    len(values) - 1,
                )

                fraction = position - lower

                return round(
                    values[lower] + (values[upper] - values[lower]) * fraction,
                    4,
                )

            result[metric] = {
                "P10": percentile(0.10),
                "P20": percentile(0.20),
                "P30": percentile(0.30),
                "P40": percentile(0.40),
                "P50": percentile(0.50),
                "P60": percentile(0.60),
                "P70": percentile(0.70),
                "P80": percentile(0.80),
                "P90": percentile(0.90),
            }

    finally:
        conn.close()

    return {
        "count": len(metrics),
        "metrics": metrics,
        "percentiles": result,
    }
