import pytest

from src.etl.normalizer import normalize_ticker, normalize_year

# ---------------------------
# normalize_year tests (20)
# ---------------------------


@pytest.mark.parametrize(
    "input_year, expected",
    [
        (2024, "2024"),
        ("2024", "2024"),
        ("FY2024", "2024"),
        ("FY 2024", "2024"),
        ("2024-01-01", "2024"),
        ("2023/24", "2023"),
        ("FY2022", "2022"),
        (" 2021 ", "2021"),
        ("2020 ", "2020"),
        (2025.0, "2025"),
        ("2019-12-31", "2019"),
        ("FY 2018", "2018"),
        ("2017/18", "2017"),
        ("2016", "2016"),
        ("abcd", "abcd"),
        ("FYabcd", "abcd"),
        ("20", "20"),
        ("", ""),
        (None, None),
        (" 2026 ", "2026"),
    ],
)
def test_normalize_year(input_year, expected):
    assert normalize_year(input_year) == expected


# ---------------------------
# normalize_ticker tests (15)
# ---------------------------


@pytest.mark.parametrize(
    "input_ticker, expected",
    [
        ("RELIANCE.NS", "RELIANCE.NS"),
        ("reliance", "RELIANCE"),
        (" TCS ", "TCS"),
        ("INFY.NS", "INFY.NS"),
        ("hdfcbank.ns", "HDFCBANK.NS"),
        ("ITC", "ITC"),
        ("ITC.NS", "ITC.NS"),
        ("  SBIN.NS  ", "SBIN.NS"),
        (None, None),
        ("", ""),
        ("ABC@123", "ABC@123"),
        ("abc-def", "ABC-DEF"),
        ("axis_bank", "AXIS_BANK"),
        ("maruti.ns", "MARUTI.NS"),
        ("adani enterprises", "ADANI ENTERPRISES"),
    ],
)
def test_normalize_ticker(input_ticker, expected):
    assert normalize_ticker(input_ticker) == expected
