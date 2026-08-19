import os
import shutil
import pandas as pd


RATIO_PATH = "Data/raw/financial_ratios.xlsx"
PNL_PATH = "Data/raw/profitandloss.xlsx"

BACKUP_PATH = "Data/raw/financial_ratios_backup.xlsx"


# --------------------------------------------------
# 1. Create backup
# --------------------------------------------------

if not os.path.exists(BACKUP_PATH):
    shutil.copy2(RATIO_PATH, BACKUP_PATH)
    print("Backup created:", BACKUP_PATH)
else:
    print("Backup already exists. Keeping existing backup.")


# --------------------------------------------------
# 2. Load files
# --------------------------------------------------

ratios = pd.read_excel(RATIO_PATH)
pnl = pd.read_excel(
    PNL_PATH,
    header=1,
)


# --------------------------------------------------
# 3. Normalize column names
# --------------------------------------------------

ratios.columns = (
    ratios.columns
    .str.lower()
    .str.strip()
    .str.replace(" ", "_")
)

pnl.columns = (
    pnl.columns
    .str.lower()
    .str.strip()
    .str.replace(" ", "_")
)


# --------------------------------------------------
# 4. Prepare P&L data
# --------------------------------------------------

pnl["sales"] = pd.to_numeric(
    pnl["sales"],
    errors="coerce",
)

pnl["operating_profit"] = pd.to_numeric(
    pnl["operating_profit"],
    errors="coerce",
)


# --------------------------------------------------
# 5. Calculate correct OPM
# --------------------------------------------------

pnl["correct_opm"] = (
    pnl["operating_profit"]
    / pnl["sales"]
    * 100
)

pnl.loc[
    pnl["sales"] == 0,
    "correct_opm"
] = None


# --------------------------------------------------
# 6. Build lookup
# --------------------------------------------------

opm_lookup = pnl[
    [
        "company_id",
        "year",
        "correct_opm",
    ]
].drop_duplicates(
    subset=["company_id", "year"],
    keep="first",
)


# --------------------------------------------------
# 7. Merge ONLY OPM
# --------------------------------------------------

ratios = ratios.merge(
    opm_lookup,
    on=["company_id", "year"],
    how="left",
)


# --------------------------------------------------
# 8. Replace ONLY the bad OPM column
# --------------------------------------------------

ratios["operating_profit_margin_pct"] = (
    ratios["correct_opm"]
)


ratios = ratios.drop(
    columns=["correct_opm"]
)


# --------------------------------------------------
# 9. Round OPM
# --------------------------------------------------

ratios["operating_profit_margin_pct"] = (
    ratios["operating_profit_margin_pct"]
    .round(2)
)


# --------------------------------------------------
# 10. Save corrected Excel
# --------------------------------------------------

ratios.to_excel(
    RATIO_PATH,
    index=False,
)


print()
print("=" * 60)
print("OPM CORRECTION COMPLETE")
print("=" * 60)

print(
    ratios[
        ratios["company_id"] == "COALINDIA"
    ][
        [
            "company_id",
            "year",
            "operating_profit_margin_pct",
        ]
    ]
    .sort_values("year", ascending=False)
    .head(10)
    .to_string(index=False)
)

print()
print("Original backup:", BACKUP_PATH)
print("Updated file:", RATIO_PATH)