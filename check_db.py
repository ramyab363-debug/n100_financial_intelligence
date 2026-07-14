import sqlite3

conn = sqlite3.connect("nifty100.db")
cursor = conn.cursor()

cursor.execute("PRAGMA table_info(stock_prices);")

for row in cursor.fetchall():
    print(row[1])

conn.close()