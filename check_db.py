import pandas as pd

df = pd.read_excel("data/raw/analysis.xlsx")

print(df.shape)
print(df["company_id"].nunique())
print(df.head())