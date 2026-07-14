import sqlite3
import pandas as pd
import os

RAW_PATH = "Data/raw"
DB_PATH = "nifty100.db"

SPECIAL_FILES = [
    "companies.xlsx",
    "analysis.xlsx",
    "balancesheet.xlsx",
    "cashflow.xlsx",
    "documents.xlsx",
    "profitandloss.xlsx",
    "prosandcons.xlsx"
]

conn = sqlite3.connect(DB_PATH)

excel_files = [
    f for f in os.listdir(RAW_PATH)
    if f.endswith(".xlsx")
]

for file in excel_files:

    path = os.path.join(RAW_PATH, file)

    if file.lower() in SPECIAL_FILES:
        df = pd.read_excel(path, header=1)
    else:
        df = pd.read_excel(path)

    df.columns = (
        df.columns
        .str.lower()
        .str.strip()
        .str.replace(" ", "_")
    )

    table_name = os.path.splitext(file)[0]

    df.to_sql(
        table_name,
        conn,
        if_exists="replace",
        index=False
    )

    print(f"✅ Loaded {table_name}")

conn.commit()
conn.close()

print("\n🎉 SQLite Database Created Successfully!")