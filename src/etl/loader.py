import os
import pandas as pd

from .normalizer import normalize_year, normalize_ticker
from .validator import DataValidator

RAW_PATH = "Data/raw"
OUTPUT_PATH = "output"

# Excel files that have title in first row
SPECIAL_FILES = [
    "companies.xlsx",
    "analysis.xlsx",
    "balancesheet.xlsx",
    "cashflow.xlsx",
    "documents.xlsx",
    "profitandloss.xlsx",
    "prosandcons.xlsx"
]


def load_excel_file(filename):
    path = os.path.join(RAW_PATH, filename)

    if filename.lower() in SPECIAL_FILES:
        df = pd.read_excel(path, header=1)
    else:
        df = pd.read_excel(path)

    print(f"\n✅ {filename} loaded successfully")
    print(f"Rows: {len(df)}")

    return df


def clean_dataframe(df):
    df.columns = (
        df.columns
        .str.lower()
        .str.strip()
        .str.replace(" ", "_")
    )

    return df


def normalize_dataframe(df):

    if "ticker" in df.columns:
        df["ticker"] = df["ticker"].apply(normalize_ticker)

    if "year" in df.columns:
        df["year"] = df["year"].apply(normalize_year)

    return df


def validate_dataframe(df, filename):

    results = []

    # DQ-01
    if "id" in df.columns:
        results.append(
            DataValidator.check_primary_key(df, "id", filename)
        )

    # DQ-02
    results.append(
        DataValidator.check_company_year(df, filename)
    )

    # Missing values
    results.append(
        DataValidator.check_missing(df, filename)
    )

    # Duplicate rows
    results.append(
        DataValidator.check_duplicate_rows(df, filename)
    )

    failures = pd.concat(
        [r for r in results if not r.empty],
        ignore_index=True
    ) if any(not r.empty for r in results) else pd.DataFrame()

    return failures


if __name__ == "__main__":

    os.makedirs(OUTPUT_PATH, exist_ok=True)

    validation_file = os.path.join(
        OUTPUT_PATH,
        "validation_failures.csv"
    )

    # Remove old validation file
    if os.path.exists(validation_file):
        os.remove(validation_file)

    excel_files = [
        f for f in os.listdir(RAW_PATH)
        if f.endswith(".xlsx")
    ]

    print(f"\nTotal Excel files: {len(excel_files)}")

    for file in excel_files:

        df = load_excel_file(file)

        df = clean_dataframe(df)

        df = normalize_dataframe(df)

        print("Columns:")
        print(df.columns.tolist())

        failures = validate_dataframe(df, file)

        if not failures.empty:

            failures.to_csv(
                validation_file,
                mode="a",
                index=False,
                header=not os.path.exists(validation_file)
            )

    print("\n🎉 Validation Completed!")