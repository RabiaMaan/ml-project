"""Exploratory data analysis of the merged station-day table and the cropland fire set.

Coverage and gaps per station, missing values, target distribution (raw vs log), seasonal cycle,
daily time series, monthly fire counts and a fire map, correlation matrix of the model inputs,
fire exposure against PM2.5 in Lahore, transport-wind direction in November, and the weekday effect.
Writes figures and tables to results/eda/ with an index in results/eda/EDA.md.
"""
from pathlib import Path
import numpy as np, pandas as pd, yaml
from scipy import stats
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

cfg = yaml.safe_load(open("config.yaml")); LVL = cfg.get("transport_wind_level", "925")
out = Path("results/eda"); out.mkdir(parents=True, exist_ok=True)
COL = {"Lahore": "#2a78d6", "Islamabad": "#eb6834", "Peshawar": "#1baf7a", "Karachi": "#eda100"}
SEQ = ["#bcd3f2", "#5f9ae0", "#1f4f9c"]                       # one hue, light -> dark, for terciles
plt.rcParams.update({"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "font.size": 9, "legend.frameon": False})

df = pd.read_parquet("data/processed/station_day.parquet")
fires = pd.read_parquet("data/interim/fires_crop.parquet")
smog = df[df.smog_season]
md = ["# Exploratory data analysis", "",
      f"Merged table: {len(df):,} station-days, {df.shape[1]} columns, {df.date.min():%Y-%m-%d} to {df.date.max():%Y-%m-%d}.",
      f"Smog-season (Oct-Jan) rows: {len(smog):,}. Cropland fires in the box: {len(fires):,}.", ""]


def table(t, **kw):
    return t.to_markdown(**kw) + "\n"


# 1. Coverage and gaps ---------------------------------------------------------------------------
cov = df.groupby(["station", "season"]).agg(days=("date", "size"), smog_days=("smog_season", "sum"),
                                            pm25_mean=("pm25_mean", "mean"), pm25_median=("pm25_mean", "median"),
                                            pm25_max=("pm25_mean", "max")).round(1)
cov.to_csv(out / "coverage_by_station_season.csv")
gaps = []
for st, g in df.groupby("station"):
    have = pd.DatetimeIndex(g.date.sort_values())
    allday = pd.date_range(cfg["period"]["start"], cfg["period"]["end"])
    missing = allday.difference(have)
    runs = (pd.Series(missing).diff() != pd.Timedelta(days=1)).cumsum()
    longest = pd.Series(missing).groupby(runs.values).agg(["min", "max", "size"]).sort_values("size").iloc[-1] \
        if len(missing) else pd.Series({"min": pd.NaT, "max": pd.NaT, "size": 0})
    gaps.append({"station": st, "days_in_period": len(allday), "days_present": len(have), "days_missing": len(missing),
                 "longest_gap_days": int(longest["size"]), "longest_gap_start": longest["min"], "longest_gap_end": longest["max"]})
gaps = pd.DataFrame(gaps).set_index("station"); gaps.to_csv(out / "record_gaps.csv")
md += ["## 1. Coverage", "Station-days per season (season = May-April year, labelled by its starting year).", table(cov),
       "Record gaps against the full study period (monitor outages and days failing the 18-hour rule).", table(gaps)]

# 2. Missing values ------------------------------------------------------------------------------
key = [c for c in df.columns if not c.startswith("fire_")]
fire_n = [c for c in df.columns if c.startswith("fire_") and c.endswith("_n")]
miss = pd.DataFrame({"non_null": df[key].notna().sum(), "missing_pct": (100 * df[key].isna().mean()).round(2)})
miss.loc[f"fire_* ({len(fire_n)} count columns, any missing)"] = [int(df[fire_n].notna().all(axis=1).sum()),
                                                                  round(100 * df[fire_n].isna().any(axis=1).mean(), 2)]
miss.to_csv(out / "missing_values.csv")
md += ["## 2. Missing values", "Fire features are missing only when the transport wind is missing on a lag day.",
       table(miss)]

# 3. Target distribution -------------------------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
for st, c in COL.items():
    x = df[df.station == st].pm25_mean
    axes[0].hist(x, bins=np.arange(0, 650, 10), histtype="step", lw=1.5, color=c, label=st)
    axes[1].hist(np.log(x), bins=40, histtype="step", lw=1.5, color=c, label=st)
axes[0].set(xlabel="daily mean PM2.5 (µg/m³)", ylabel="station-days", title="Raw scale: right-skewed")
axes[1].set(xlabel="log PM2.5", title="Log scale: close to symmetric")
axes[0].legend(); plt.tight_layout(); plt.savefig(out / "fig_pm25_distribution.png"); plt.close()
sk = df.groupby("station").pm25_mean.agg(mean="mean", median="median", std="std", skew_raw=stats.skew,
                                        skew_log=lambda x: stats.skew(np.log(x))).round(2)
sk.to_csv(out / "target_skewness.csv")
md += ["## 3. Target distribution", "![](fig_pm25_distribution.png)",
       "Skewness of the daily mean on the raw and log scales (the log target is used for all regressions).", table(sk)]

# 4. Seasonal cycle and daily series -------------------------------------------------------------
mon = df.groupby(["station", df.date.dt.month]).pm25_mean.mean().unstack(0).round(1)
mon.index.name = "month"; mon.to_csv(out / "monthly_mean_pm25.csv")
fig, ax = plt.subplots(figsize=(7, 3.4))
ax.axvspan(9.5, 12.5, color="#000000", alpha=0.06, lw=0); ax.axvspan(0.5, 1.5, color="#000000", alpha=0.06, lw=0)
for st, c in COL.items():
    ax.plot(mon.index, mon[st], "-o", ms=3, lw=2, color=c, label=st)
ax.set(xticks=range(1, 13), xlabel="month", ylabel="mean PM2.5 (µg/m³)", title="Seasonal cycle (shaded: Oct-Jan smog season)")
ax.legend(); plt.tight_layout(); plt.savefig(out / "fig_seasonal_cycle.png"); plt.close()

fig, axes = plt.subplots(4, 1, figsize=(11, 8), sharex=True, sharey=True)
for ax, (st, c) in zip(axes, COL.items()):
    g = df[df.station == st].set_index("date").pm25_mean.reindex(pd.date_range(cfg["period"]["start"], cfg["period"]["end"]))
    ax.plot(g.index, g.values, lw=0.7, color=c); ax.set_title(st, fontsize=9, loc="left"); ax.set_ylabel("µg/m³")
plt.tight_layout(); plt.savefig(out / "fig_pm25_daily_series.png"); plt.close()
md += ["## 4. Seasonal cycle and daily series", "![](fig_seasonal_cycle.png)", table(mon), "![](fig_pm25_daily_series.png)"]

# 5. Fires: monthly counts and map ---------------------------------------------------------------
fm = fires.groupby(fires.date.dt.to_period("M")).size()
fig, ax = plt.subplots(figsize=(11, 3.2))
ax.bar(fm.index.to_timestamp(), fm.values, width=25, color="#2a78d6", lw=0)
ax.set(ylabel="cropland fire detections", title="VIIRS cropland fires per month in the study box")
plt.tight_layout(); plt.savefig(out / "fig_fires_monthly.png"); plt.close()
ft = fires.assign(year=fires.date.dt.year, month=fires.date.dt.month)
ft = ft[ft.month.isin([4, 5, 10, 11])].groupby(["year", "month"]).size().unstack("month").fillna(0).astype(int)
ft.to_csv(out / "fires_by_burning_month.csv")
on = fires[fires.date.dt.month.isin([10, 11])]
fig, ax = plt.subplots(figsize=(7, 6.5))
h = ax.hist2d(on.longitude, on.latitude, bins=[np.arange(66, 79.01, 0.2), np.arange(22, 37.01, 0.2)],
              cmap="Blues", cmin=1)
for st, c in cfg["stations"].items():
    ax.plot(c["lon"], c["lat"], "o", ms=7, mfc="#eb6834", mec="white", mew=1.2); ax.annotate(st, (c["lon"], c["lat"]), xytext=(5, 5), textcoords="offset points", fontsize=8)
    for r in cfg["fires"]["rings_km"]:
        th = np.linspace(0, 2 * np.pi, 200)
        ax.plot(c["lon"] + r / (111 * np.cos(np.radians(c["lat"]))) * np.cos(th), c["lat"] + r / 111 * np.sin(th), "-", lw=0.6, color="#52514e")
ax.set(xlabel="longitude", ylabel="latitude", title="Oct-Nov cropland fires per 0.2° cell, all years; rings 50/150/300 km")
ax.grid(False); plt.colorbar(h[3], ax=ax, label="detections"); plt.tight_layout(); plt.savefig(out / "fig_fire_map_oct_nov.png"); plt.close()
md += ["## 5. Fires", "![](fig_fires_monthly.png)",
       "Cropland fire detections in the main burning months (April-May wheat, October-November rice).", table(ft),
       "![](fig_fire_map_oct_nov.png)"]

# 6. Correlation matrix of model inputs (smog season) --------------------------------------------
cols = ["log_pm25", "blh_mean", "blh_min", "t2m", "rh", "rain_mm", "ws10", f"ws{LVL}", "day_of_season",
        "fire_up_r50_l0_w45_n", "fire_up_r150_l0_w45_n", "fire_up_r300_l0_w45_n", "fire_up_r300_l1_w45_n",
        "fire_down_r300_l0_w45_n", "fire_all_r300_l0_w45_n"]
C = smog[cols].copy()
for c in cols:
    if c.startswith("fire_"):
        C[c] = np.log1p(C[c])
C.columns = [c.replace("fire_", "").replace("_w45_n", "") for c in cols]
corr = C.corr(method="spearman").round(2); corr.to_csv(out / "correlation_matrix_spearman.csv")
fig, ax = plt.subplots(figsize=(8.5, 7.5))
im = ax.imshow(corr.values, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(corr))); ax.set_xticklabels(corr.columns, rotation=60, ha="right", fontsize=8)
ax.set_yticks(range(len(corr))); ax.set_yticklabels(corr.columns, fontsize=8); ax.grid(False)
for i in range(len(corr)):
    for j in range(len(corr)):
        ax.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center", fontsize=6.5,
                color="white" if abs(corr.values[i, j]) > 0.6 else "#0b0b0b")
plt.colorbar(im, ax=ax, shrink=0.8, label="Spearman correlation"); ax.set_title("Smog-season inputs (fire counts as log1p)")
plt.tight_layout(); plt.savefig(out / "fig_correlation_matrix.png"); plt.close()
md += ["## 6. Correlations among model inputs (smog season, Spearman)", "![](fig_correlation_matrix.png)",
       "Note the shared seasonality: fires, boundary layer and day_of_season move together.", table(corr)]

# 7. Fire exposure vs PM2.5 in Lahore, by boundary-layer tercile ---------------------------------
L = smog[smog.station == "Lahore"].copy()
L["x"] = np.log1p(L["fire_up_r300_l1_w45_n"]); L["terc"] = pd.qcut(L.blh_min.rank(method="first"), 3, labels=["low BLH", "mid BLH", "high BLH"])
fig, ax = plt.subplots(figsize=(6.5, 4.2))
for (t, g), c in zip(L.groupby("terc", observed=True), SEQ[::-1]):
    ax.scatter(g.x, g.log_pm25, s=9, color=c, alpha=0.7, label=f"{t} (n={len(g)})", lw=0)
    b = g.groupby(pd.cut(g.x, [-0.1, 0.5, 2, 4, 6, 10]), observed=True).log_pm25.mean()
    ax.plot([i.mid for i in b.index], b.values, "-", lw=2, color=c)
ax.set(xlabel="log(1 + upwind fires, 150-300 km ring, lag 1 day)", ylabel="log PM2.5", title="Lahore smog season: fires vs PM2.5 within boundary-layer terciles")
ax.legend(); plt.tight_layout(); plt.savefig(out / "fig_lahore_fires_vs_pm25.png"); plt.close()
binned = (L.groupby(["terc", pd.cut(L.x, [-0.1, 0.5, 2, 4, 6, 10])], observed=True)
          .agg(days=("date", "size"), pm25=("pm25_mean", "mean")).round(1).unstack("terc"))
binned.index.name = "log1p upwind fires r300 lag1"; binned.to_csv(out / "lahore_pm25_by_fire_and_blh_bins.csv")
md += ["## 7. Lahore: fire exposure against PM2.5 inside boundary-layer terciles", "![](fig_lahore_fires_vs_pm25.png)",
       "Mean PM2.5 (µg/m³) and day counts by fire bin (columns: BLH tercile).", table(binned)]

# 8. Transport wind in November ------------------------------------------------------------------
nov = df[df.date.dt.month == 11]
sec = pd.cut(nov[f"wdir_from{LVL}"], np.arange(-22.5, 360, 45), labels=["N", "NE", "E", "SE", "S", "SW", "W", "NW"], ordered=False)
sec = sec.cat.add_categories("N2") if False else sec
wd = pd.crosstab(nov.station, sec.fillna("N"), normalize="index").mul(100).round(0)
wd.to_csv(out / "november_wind_direction_pct.csv")
md += [f"## 8. November transport-wind direction ({LVL} hPa, % of days by compass sector)", table(wd)]

# 9. Weekday effect ------------------------------------------------------------------------------
wk = smog.groupby(["station", "weekday"]).pm25_mean.mean().unstack(0).round(1); wk.index = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
wk.to_csv(out / "weekday_mean_pm25.csv")
md += ["## 9. Weekday effect (smog season mean PM2.5, µg/m³)", table(wk)]

(out / "EDA.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
