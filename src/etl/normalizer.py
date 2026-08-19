import pandas as pd


def normalize_year(value):
    """
    Convert different year formats into YYYY
    """

    if pd.isna(value):
        return None

    value = str(value)

    # Example: FY2023, 2023-24, 2023
    for char in ["FY", "fy", "-", "/"]:
        value = value.replace(char, "")

    value = value.strip()

    if len(value) >= 4:
        return value[:4]

    return value


def normalize_ticker(value):
    """
    Standardize company ticker format
    """

    if pd.isna(value):
        return None

    return str(value).upper().strip()
