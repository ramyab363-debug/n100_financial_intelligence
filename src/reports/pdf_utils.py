from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import Table, TableStyle


def create_kpi_cards(row):

    data = [
        ["ROE", f"{row['return_on_equity_pct']}%"],
        ["ROCE", f"{row['roce_percentage']}%"],
        ["Debt/Equity", row["debt_to_equity"]],
        ["Free Cash Flow", row["free_cash_flow_cr"]],
        ["Sales", row["sales"]],
        ["Net Profit", row["net_profit"]],
    ]

    table = Table(data, colWidths=[1.8 * inch, 1.3 * inch])

    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#0B3C5D")),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.white),
                ("BACKGROUND", (1, 0), (1, -1), colors.whitesmoke),
                ("GRID", (0, 0), (-1, -1), 1, colors.grey),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )

    return table
