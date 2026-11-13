"""Join PM2.5, weather and fire features; add calendar columns."""
from pathlib import Path
import numpy as np, pandas as pd, yaml
from dips import implausible_dips

cfg = yaml.safe_load(open("config.yaml"))

pm = pd.read_parquet("data/interim/pm25_daily.parquet")
met = pd.read_parquet("data/interim/met_daily.parquet")
fx = pd.read_parquet("data/interim/fire_features.parquet")

df = pm.merge(met, on=["station", "date"], how="inner")
n_pm_met = len(df)
bad = implausible_dips(df, cfg["pm25"]["implausible_dip"])      # monitor faults: short near-zero runs, no rain
if bad:
    print("implausible dips removed:", [(st, dt.date().isoformat()) for st, dt in bad])
    df = df[~df.set_index(["station", "date"]).index.isin(bad)]
df = df.merge(fx, on=["station", "date"], how="left")
fire_n = [c for c in fx.columns if c.endswith("_n")]
df["season"] = np.where(df.date.dt.month >= 5, df.date.dt.year, df.date.dt.year - 1)   # May-April year
df["day_of_season"] = (df.date - pd.to_datetime(df.season.astype(str) + "-10-01")).dt.days
df["weekday"] = df.date.dt.dayofweek
df["smog_season"] = df.date.dt.month.isin([10, 11, 12, 1])
df["log_pm25"] = np.log(df.pm25_mean)

out = Path("data/processed"); out.mkdir(parents=True, exist_ok=True)
df.to_parquet(out / "station_day.parquet", index=False)
df.to_csv(out / "station_day.csv", index=False)
log = {"pm25_station_days": len(pm), "met_station_days": len(met), "fire_feature_station_days": len(fx),
       "pm25_days_without_weather_dropped": len(pm) - n_pm_met, "implausible_dips_removed": len(bad), "merged_station_days": len(df),
       "merged_days_missing_fire_features": int(df[fire_n].isna().any(axis=1).sum()),
       "smog_season_days": int(df.smog_season.sum()),
       "smog_season_days_complete_fire_features": int((df.smog_season & df[fire_n].notna().all(axis=1)).sum()),
       "columns": df.shape[1], "seasons": ",".join(map(str, sorted(df.season.unique())))}
pd.Series(log).to_csv("data/interim/log_merge.csv")
print(df.shape); print(pd.Series(log).to_string())
print(df.groupby(["station", "season"]).size().unstack(0))
