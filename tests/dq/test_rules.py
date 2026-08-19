import pandas as pd

from src.etl.validator import DataValidator


def test_primary_key_duplicate():
    df = pd.DataFrame(
        {
            "id": [1, 1, 2],
            "company_name": ["A", "A", "B"],
        }
    )

    result = DataValidator.check_primary_key(
        df,
        "id",
        "companies",
    )

    assert not result.empty
    assert result["severity"].iloc[0] == "CRITICAL"
    assert result["rule"].iloc[0] == "DQ-01 Primary Key Duplicate"


def test_primary_key_no_duplicate():
    df = pd.DataFrame(
        {
            "id": [1, 2, 3],
            "company_name": ["A", "B", "C"],
        }
    )

    result = DataValidator.check_primary_key(
        df,
        "id",
        "companies",
    )

    assert result.empty


def test_primary_key_missing_column():
    df = pd.DataFrame(
        {
            "company_name": ["A", "B"],
        }
    )

    result = DataValidator.check_primary_key(
        df,
        "id",
        "companies",
    )

    assert result.empty


def test_company_year_duplicate():
    df = pd.DataFrame(
        {
            "company_id": ["TCS", "TCS", "INFY"],
            "year": [2024, 2024, 2024],
        }
    )

    result = DataValidator.check_company_year(
        df,
        "financial_ratios",
    )

    assert not result.empty
    assert result["severity"].iloc[0] == "CRITICAL"
    assert result["rule"].iloc[0] == "DQ-02 Duplicate company_id + year"


def test_company_year_no_duplicate():
    df = pd.DataFrame(
        {
            "company_id": ["TCS", "TCS", "INFY"],
            "year": [2023, 2024, 2024],
        }
    )

    result = DataValidator.check_company_year(
        df,
        "financial_ratios",
    )

    assert result.empty


def test_company_year_missing_columns():
    df = pd.DataFrame(
        {
            "company_id": ["TCS", "INFY"],
        }
    )

    result = DataValidator.check_company_year(
        df,
        "financial_ratios",
    )

    assert result.empty


def test_missing_values_detected():
    df = pd.DataFrame(
        {
            "company_id": ["TCS", "INFY"],
            "year": [2024, None],
        }
    )

    result = DataValidator.check_missing(
        df,
        "financial_ratios",
    )

    assert not result.empty
    assert result["severity"].iloc[0] == "WARNING"
    assert result["rule"].iloc[0] == "Missing Values"


def test_no_missing_values():
    df = pd.DataFrame(
        {
            "company_id": ["TCS", "INFY"],
            "year": [2024, 2024],
        }
    )

    result = DataValidator.check_missing(
        df,
        "financial_ratios",
    )

    assert result.empty


def test_duplicate_rows_detected():
    df = pd.DataFrame(
        {
            "company_id": ["TCS", "TCS", "INFY"],
            "year": [2024, 2024, 2024],
        }
    )

    result = DataValidator.check_duplicate_rows(
        df,
        "financial_ratios",
    )

    assert not result.empty
    assert result["severity"].iloc[0] == "WARNING"
    assert result["rule"].iloc[0] == "Duplicate Row"


def test_no_duplicate_rows():
    df = pd.DataFrame(
        {
            "company_id": ["TCS", "INFY"],
            "year": [2024, 2024],
        }
    )

    result = DataValidator.check_duplicate_rows(
        df,
        "financial_ratios",
    )

    assert result.empty
