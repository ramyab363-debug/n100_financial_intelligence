def net_profit_margin(net_profit, sales):
    if net_profit is None or sales is None or sales == 0:
        return None
    return round((net_profit / sales) * 100, 2)

def operating_profit_margin(operating_profit, sales):
    if operating_profit is None or sales is None or sales == 0:
        return None
    return round((operating_profit / sales) * 100, 2)


def return_on_equity(net_profit, equity_capital, reserves):
    if net_profit is None or equity_capital is None or reserves is None:
        return None

    equity = equity_capital + reserves

    if equity <= 0:
        return None

    return round((net_profit / equity) * 100, 2)


def return_on_capital_employed(operating_profit, equity_capital, reserves, borrowings):
    if (
        operating_profit is None
        or equity_capital is None
        or reserves is None
        or borrowings is None
    ):
        return None

    capital = equity_capital + reserves + borrowings

    if capital <= 0:
        return None

    return round((operating_profit / capital) * 100, 2)

def return_on_assets(net_profit, total_assets):
    if net_profit is None or total_assets is None:
        return None

    if total_assets == 0:
        return None

    return round((net_profit / total_assets) * 100, 2)

def debt_to_equity(borrowings, equity_capital, reserves):
    if borrowings is None or equity_capital is None or reserves is None:
        return None

    equity = equity_capital + reserves

    if borrowings == 0:
        return 0

    if equity <= 0:
        return None

    return round(borrowings / equity, 2)


def interest_coverage(operating_profit, other_income, interest):
    if (
        operating_profit is None
        or other_income is None
        or interest is None
    ):
        return None

    if interest == 0:
        return None

    return round((operating_profit + other_income) / interest, 2)

def net_debt(borrowings, investments):
    if borrowings is None or investments is None:
        return None

    return borrowings - investments

def asset_turnover(sales, total_assets):
    if sales is None or total_assets is None:
        return None

    if total_assets == 0:
        return None

    return round(sales / total_assets, 2)

def high_leverage_flag(de_ratio, sector):
    """
    Returns True if D/E > 5 and company is not in Financials.
    """
    if de_ratio is None:
        return False

    if sector is None:
        return False

    return de_ratio > 5 and sector.strip().lower() != "financials"


def icr_label(interest):
    """
    Returns 'Debt Free' when interest expense is zero.
    """
    if interest == 0:
        return "Debt Free"
    return None


def icr_warning(icr):
    """
    Returns True if Interest Coverage Ratio is below 1.5.
    """
    if icr is None:
        return False

    return icr < 1.5

def build_ratio_dataset():
    """
    Build financial ratio dataset for all companies.
    """
    print("Building ratio dataset...")