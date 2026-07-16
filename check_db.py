import sqlite3

conn = sqlite3.connect("nifty100.db")
cur = conn.cursor()

cur.execute("SELECT COUNT(*) FROM financial_ratios")
print(cur.fetchone()[0])

conn.close()