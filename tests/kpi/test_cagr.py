from src.analytics.cagr import (
    calculate_cagr,
    calculate_cagr_with_data,
)


def test_normal_cagr():
    value, flag = calculate_cagr(100, 200, 5)

    assert flag is None
    assert value > 0


def test_turnaround():
    value, flag = calculate_cagr(-100, 200, 5)

    assert value is None
    assert flag == "TURNAROUND"


def test_decline_to_loss():
    value, flag = calculate_cagr(200, -100, 5)

    assert value is None
    assert flag == "DECLINE_TO_LOSS"


def test_both_negative():
    value, flag = calculate_cagr(-100, -50, 5)

    assert value is None
    assert flag == "BOTH_NEGATIVE"


def test_zero_base():
    value, flag = calculate_cagr(0, 200, 5)

    assert value is None
    assert flag == "ZERO_BASE"


def test_invalid_period():
    value, flag = calculate_cagr(100, 200, 0)

    assert value is None
    assert flag == "INVALID_PERIOD"

def test_insufficient_data():
    value, flag = calculate_cagr_with_data([100, 120], 5)

    assert value is None
    assert flag == "INSUFFICIENT"


def test_five_year_data():
    value, flag = calculate_cagr_with_data(
        [100, 120, 140, 160, 180, 200], 5
    )

    assert flag is None
    assert value > 0


def test_three_year_data():
    value, flag = calculate_cagr_with_data(
        [100, 130, 160, 190], 3
    )

    assert flag is None    