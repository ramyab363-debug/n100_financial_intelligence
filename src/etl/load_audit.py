import os
import sqlite3
import pandas as pd

DB_PATH = "nifty100.db"
OUTPUT_PATH = "output/load_audit.csv"

conn = sqlite3.connect(DB_PATH)

tables = pd.read_sql(
    "SELECT name FROM sqlite_master WHERE type='table';",
    conn
)

audit = []

for table in tables["name"]:

    count = pd.read_sql(
        f"SELECT COUNT(*) AS rows_loaded FROM {table};",
        conn
    )

    audit.append({
        "table_name": table,
        "rows_loaded": int(count.iloc[0]["rows_loaded"]),
        "status": "SUCCESS"
    })

audit_df = pd.DataFrame(audit)

os.makedirs("output", exist_ok=True)

audit_df.to_csv(
    OUTPUT_PATH,
    index=False
)

print(audit_df)

conn.close()

print("\n✅ load_audit.csv created successfully!")