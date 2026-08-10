import sqlite3
import pandas as pd
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

DB_PATH = BASE_DIR / "nifty100.db"

OUTPUT = BASE_DIR / "output"

OUTPUT.mkdir(exist_ok=True)

conn = sqlite3.connect(DB_PATH)

df = pd.read_sql(
    "SELECT * FROM analysis",
    conn
)

conn.close()

pattern = r"(\d+)\s*Years?.*?(-?\d+\.?\d*)%"

parsed = []

failures = []

metrics = [
    "compounded_sales_growth",
    "compounded_profit_growth",
    "stock_price_cagr",
    "roe"
]

for _, row in df.iterrows():

    for metric in metrics:

               text = str(row[metric]).strip()

    match = re.search(r"(\d+)\s*Years?.*?(-?\d+\.?\d*)%", text)

    if match:

            period = int(match.group(1))
            value = float(match.group(2))

    else:

            match = re.search(r"TTM:?\s*(-?\d+\.?\d*)%", text)

            if match:

                period = 0      # TTM
                value = float(match.group(1))

            else:

                match = re.search(r"Last Year:?\s*(-?\d+\.?\d*)%", text)

                if match:

                    period = 1
                    value = float(match.group(1))

                else:

                    failures.append({
                        "company_id": row["company_id"],
                        "metric_type": metric,
                        "raw_text": text
                    })

                    continue

    parsed.append({
            "company_id": row["company_id"],
            "metric_type": metric,
            "period_years": period,
            "value_pct": value
        })
parsed_df = pd.DataFrame(parsed)

failure_df = pd.DataFrame(failures)

parsed_df.to_csv(
    OUTPUT / "analysis_parsed.csv",
    index=False
)

failure_df.to_csv(
    OUTPUT / "parse_failures.csv",
    index=False
)

print("Parsed:", len(parsed_df))

print("Failures:", len(failure_df))


if __name__ == "__main__":
    print("Running NLP Parser...")     