import pandas as pd
df = pd.read_csv("reports/route_summary.csv")
print("Columns in CSV:", df.columns.tolist())
print(df.head())
