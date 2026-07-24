import sqlite3
import pandas as pd
import os
from openpyxl import load_workbook
from openpyxl.styles import PatternFill, Font, Alignment


DB_PATH = "nifty100.db"



def load_peer_data():

    conn = sqlite3.connect(DB_PATH)

    df = pd.read_sql(
        "SELECT * FROM peer_percentiles",
        conn
    )

    conn.close()


    # Keep latest year for each company
    df = (
        df.sort_values("year")
          .groupby("company_id", as_index=False)
          .tail(1)
          .reset_index(drop=True)
    )


    return df




def export_peer_report(df):

    os.makedirs(
        "output",
        exist_ok=True
    )

    output_file = "output/peer_comparison.xlsx"


    with pd.ExcelWriter(
        output_file,
        engine="openpyxl"
    ) as writer:


        groups = (
            df["peer_group_name"]
            .dropna()
            .unique()
        )


        for group in sorted(groups):

            sheet = df[
                df["peer_group_name"] == group
            ]


            sheet.to_excel(
                writer,
                sheet_name=group[:31],
                index=False
            )


    print(
        f"Saved -> {output_file}"
    )





def format_excel(file):

    wb = load_workbook(file)


    for ws in wb:


        # Freeze first row
        ws.freeze_panes = "A2"


        # Header formatting
        for cell in ws[1]:

            cell.font = Font(
                bold=True
            )

            cell.alignment = Alignment(
                horizontal="center"
            )



        # Auto column width
        for column in ws.columns:


            max_length = 0

            column_letter = (
                column[0]
                .column_letter
            )


            for cell in column:

                if cell.value:

                    max_length = max(
                        max_length,
                        len(str(cell.value))
                    )


            ws.column_dimensions[
                column_letter
            ].width = max_length + 3



        # Enable filter
        ws.auto_filter.ref = ws.dimensions



    wb.save(file)


    print(
        "Excel formatting completed"
    )






def highlight_benchmark(file):

    wb = load_workbook(file)


    for ws in wb:


        benchmark_col = None


        # Find benchmark column
        for cell in ws[1]:

            if cell.value == "is_benchmark":

                benchmark_col = cell.column
                break



        if benchmark_col:


            for row in ws.iter_rows(
                min_row=2
            ):


                value = row[
                    benchmark_col - 1
                ].value



                if value == 1:


                    for cell in row:

                        cell.fill = PatternFill(
                            start_color="FFD966",
                            end_color="FFD966",
                            fill_type="solid"
                        )



    wb.save(file)


    print(
        "🏆 Benchmark highlighting completed"
    )

def add_median_row(file):

    wb = load_workbook(file)

    for ws in wb:

        max_row = ws.max_row
        max_col = ws.max_column


        median_values = []

        for col in range(1, max_col + 1):

            values = []

            for row in range(2, max_row + 1):

                value = ws.cell(
                    row=row,
                    column=col
                ).value

                if isinstance(value, (int, float)):

                    values.append(value)


            if values:

                median_values.append(
                    sum(values) / len(values)
                )

            else:

                median_values.append("Peer Median")


        ws.append(median_values)


        for cell in ws[max_row + 1]:

            cell.font = Font(
                bold=True
            )


    wb.save(file)

    print("📊 Median row added")    



if __name__ == "__main__":


    print(
        "🚀 Peer report started!"
    )


    df = load_peer_data()


    print(
        "Rows:",
        len(df)
    )


    print(
        df.head()
    )


    export_peer_report(df)



    format_excel(
        "output/peer_comparison.xlsx"
    )



    highlight_benchmark(
        "output/peer_comparison.xlsx"
    )    


    add_median_row(
    "output/peer_comparison.xlsx"
)    
    
    print(
        "✅ Done!"
    )
