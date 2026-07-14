import pandas as pd


class DataValidator:

    @staticmethod
    def check_primary_key(df, column, table):

        if column not in df.columns:
            return pd.DataFrame()

        duplicates = df[df.duplicated(subset=[column], keep=False)]

        if duplicates.empty:
            print(f"✅ {table}: DQ-01 Passed")
            return pd.DataFrame()

        duplicates["table"] = table
        duplicates["severity"] = "CRITICAL"
        duplicates["rule"] = "DQ-01 Primary Key Duplicate"

        return duplicates

    @staticmethod
    def check_company_year(df, table):

        if not {"company_id", "year"}.issubset(df.columns):
            return pd.DataFrame()

        duplicates = df[df.duplicated(
            subset=["company_id", "year"],
            keep=False
        )]

        if duplicates.empty:
            print(f"✅ {table}: DQ-02 Passed")
            return pd.DataFrame()

        duplicates["table"] = table
        duplicates["severity"] = "CRITICAL"
        duplicates["rule"] = "DQ-02 Duplicate company_id + year"

        return duplicates

    @staticmethod
    def check_missing(df, table):

        missing = df[df.isnull().any(axis=1)]

        if missing.empty:
            print(f"✅ {table}: No Missing Values")
            return pd.DataFrame()

        missing["table"] = table
        missing["severity"] = "WARNING"
        missing["rule"] = "Missing Values"

        return missing

    @staticmethod
    def check_duplicate_rows(df, table):

        duplicates = df[df.duplicated(keep=False)]

        if duplicates.empty:
            print(f"✅ {table}: No Duplicate Rows")
            return pd.DataFrame()

        duplicates["table"] = table
        duplicates["severity"] = "WARNING"
        duplicates["rule"] = "Duplicate Row"

        return duplicates