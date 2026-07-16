import pytest
from src.analytics.ratios import (
    net_profit_margin,
    operating_profit_margin,
    return_on_equity,
    return_on_capital_employed,
    return_on_assets,
    debt_to_equity,
    interest_coverage,
    net_debt,
    asset_turnover,
    high_leverage_flag,
    icr_label,
    icr_warning,
)


def test_net_profit_margin():
    assert net_profit_margin(100, 1000) == 10.00


def test_net_profit_margin_zero_sales():
    assert net_profit_margin(100, 0) is None


def test_operating_profit_margin():
    assert operating_profit_margin(200, 1000) == 20.00


def test_return_on_equity():
    assert return_on_equity(100, 400, 600) == 10.00


def test_return_on_equity_negative_equity():
    assert return_on_equity(100, -400, 300) is None


def test_return_on_capital_employed():
    assert return_on_capital_employed(150, 400, 400, 200) == 15.00


def test_return_on_assets():
    assert return_on_assets(100, 1000) == 10.00


def test_debt_to_equity_debt_free():
    assert debt_to_equity(0, 500, 500) == 0


def test_interest_coverage():
    assert interest_coverage(200, 50, 25) == 10.00


def test_interest_coverage_zero_interest():
    assert interest_coverage(200, 50, 0) is None


def test_net_debt():
    assert net_debt(500, 200) == 300


def test_asset_turnover():
    assert asset_turnover(1000, 500) == 2.00

    def test_high_leverage_flag():
     assert high_leverage_flag(6.2, "Technology") is True


def test_high_leverage_financials():
    assert high_leverage_flag(6.2, "Financials") is False


def test_icr_label():
    assert icr_label(0) == "Debt Free"


def test_icr_warning():
    assert icr_warning(1.2) is True


def test_icr_safe():
    assert icr_warning(3.5) is False