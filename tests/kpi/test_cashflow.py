from src.analytics.cashflow_kpis import (
    capex_intensity,
    capital_allocation_pattern,
    cfo_quality_score,
    fcf_conversion,
    free_cash_flow,
)


def test_fcf():
    assert free_cash_flow(100, -20) == 80


def test_cfo_quality_high():
    assert cfo_quality_score(120, 100) == "High Quality"


def test_cfo_quality_moderate():
    assert cfo_quality_score(70, 100) == "Moderate"


def test_cfo_quality_low():
    assert cfo_quality_score(20, 100) == "Accrual Risk"


def test_pat_zero():
    assert cfo_quality_score(100, 0) is None


def test_capex_asset_light():
    assert capex_intensity(-20, 1000) == "Asset Light"


def test_capex_moderate():
    assert capex_intensity(-60, 1000) == "Moderate"


def test_capex_high():
    assert capex_intensity(-120, 1000) == "Capital Intensive"


def test_fcf_conversion():
    assert fcf_conversion(80, 100) == 80.0


def test_operating_profit_zero():
    assert fcf_conversion(100, 0) is None


def test_pattern():
    assert capital_allocation_pattern(100, -20, -50) == "Reinvestor"
