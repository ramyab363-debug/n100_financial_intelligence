import pandas as pd


def normalize(series):
    """
    Min-Max normalize a pandas Series to 0-100.
    """

    series = series.fillna(0)

    minimum = series.min()
    maximum = series.max()

    if maximum == minimum:
        return pd.Series(50, index=series.index)

    return ((series - minimum) / (maximum - minimum)) * 100


def inverse_normalize(series):
    """
    Lower values are better (e.g. Debt to Equity).
    """

    return 100 - normalize(series)


def calculate_composite_score(df):

    data = df.copy()

    # -----------------------
    # Profitability (35%)
    # -----------------------

    roe = normalize(data["return_on_equity_pct"])
    roce = normalize(data["roce_percentage"])
    npm = normalize(data["net_profit_margin_pct"])

    profitability = (
        roe * 0.15 +
        roce * 0.10 +
        npm * 0.10
    )

    # -----------------------
    # Cash Quality (30%)
    # -----------------------

    fcf = normalize(data["free_cash_flow_cr"])
    cfo = normalize(data["cash_from_operations_cr"])

    cash_quality = (
        fcf * 0.20 +
        cfo * 0.10
    )

    # -----------------------
    # Growth (20%)
    # -----------------------

    eps = normalize(data["earnings_per_share"])
    asset = normalize(data["asset_turnover"])

    growth = (
        eps * 0.10 +
        asset * 0.10
    )

    # -----------------------
    # Leverage (15%)
    # -----------------------

    de = inverse_normalize(data["debt_to_equity"])
    icr = normalize(data["interest_coverage"])

    leverage = (
        de * 0.10 +
        icr * 0.05
    )

    data["composite_quality_score"] = (
        profitability +
        cash_quality +
        growth +
        leverage
    ).round(2)

    return data