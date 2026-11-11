"""Join PM2.5, weather and fire features; add calendar columns."""
from pathlib import Path
import numpy as np, pandas as pd

pm = pd.read_parquet("data/interim/pm25_daily.parquet")
met = pd.read_parquet("data/interim/met_daily.parquet")
fx = pd.read_parquet("data/interim/fire_features.parquet")

df = pm.merge(met, on=["station", "date"], how="inner").merge(fx, on=["station", "date"], how="left")
df["season"] = np.where(df.date.dt.month >= 5, df.date.dt.year, df.date.dt.year - 1)   # May-April year
df["day_of_season"] = (df.date - pd.to_datetime(df.season.astype(str) + "-10-01")).dt.days
df["weekday"] = df.date.dt.dayofweek
df["smog_season"] = df.date.dt.month.isin([10, 11, 12, 1])
df["log_pm25"] = np.log(df.pm25_mean)

out = Path("data/processed"); out.mkdir(parents=True, exist_ok=True)
df.to_parquet(out / "station_day.parquet", index=False)
df.to_csv(out / "station_day.csv", index=False)
print(df.shape)
print(df.groupby(["station", "season"]).size().unstack(0))
