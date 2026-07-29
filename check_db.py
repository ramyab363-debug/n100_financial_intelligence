import sqlite3
import pandas as pd

conn = sqlite3.connect("nifty100.db")

print("Financial ratios IDs:")
print(pd.read_sql(
    "SELECT DISTINCT company_id FROM financial_ratios LIMIT 10",
    conn
))

print("\nMarket cap IDs:")
print(pd.read_sql(
    "SELECT DISTINCT company_id FROM market_cap LIMIT 10",
    conn
))

conn.close()