import sqlite3
import os


def generate_ratio_edge_cases():
    conn = sqlite3.connect("nifty100.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT
        company_name,
        roce_percentage,
        roe_percentage
    FROM companies
    """)

    rows = cursor.fetchall()

    os.makedirs("output", exist_ok=True)

    with open("output/ratio_edge_cases.log", "w") as f:
        f.write("=== Ratio Edge Cases ===\n\n")

        for company, roce, roe in rows:

            if roce is not None and abs(roce) > 80:
                f.write(
                    f"{company}: High ROCE ({roce}) -> Possible data source issue\n"
                )

            if roe is not None and abs(roe) > 80:
                f.write(
                    f"{company}: High ROE ({roe}) -> Possible data source issue\n"
                )

    conn.close()
    print("ratio_edge_cases.log generated!")

if __name__ == "__main__":
    generate_ratio_edge_cases()