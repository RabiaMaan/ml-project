"""Extensions promised in the mid-term report, on the same leave-one-season-out folds as the main run.

1. Station-specific models: one ridge and one LightGBM per city, zero-fire share per held-out winter with a
   weekly block-bootstrap interval, and the control-city test (Karachi share below 5 points and at least half
   of the seasonal intervals including zero) re-evaluated on them.
2. Prediction intervals: LightGBM quantile models at 5, 10, 90 and 95%, giving daily 80% and 90% intervals;
   empirical coverage and mean width per city on held-out winters.
3. Error analysis by transport-wind sector: held-out bias and RMSE of the main LightGBM model in eight
   925 hPa wind sectors.
4. Lagged PM2.5 sensitivity: the previous day's observed log PM2.5 added as a feature, with and without fires.
   The zero-fire share is then the same-day effect only, a lower bound, because yesterday's PM2.5 already
   contains smoke from earlier days.

The fire-anomaly and no-calendar variants are in 12_confounding_checks.py.
Hyperparameters are those chosen by 06_models.py for each held-out season; nothing is re-tuned.
Writes results/final/*.csv and results/final/daily_prediction_intervals.parquet.
"""
from pathlib import Path
import numpy as np, pandas as pd, yaml
from sklearn.metrics import mean_squared_error, r2_score
import lightgbm as lgb
from common import load_smog_table, make, tuned_params, WEATHER, CAL, STATIONS, NBOOT

cfg = yaml.safe_load(open("config.yaml")); LVL = cfg.get("transport_wind_level", "925")
out = Path("results/final"); out.mkdir(parents=True, exist_ok=True)
CONTROL_MAX_SHARE, CONTROL_MIN_FRAC_CI0 = 5.0, 0.5                 # same criteria as 10_validity_tests.py

df, FIRE, _ = load_smog_table()
seasons = sorted(df.season.unique())
rng = np.random.default_rng(42)
pd.set_option("display.width", 200)


def block_ci(frame, stat):
    """Weekly block bootstrap of stat(frame) -> (lo, hi)."""
    weeks = frame.week.unique(); groups = {w: g for w, g in frame.groupby("week")}
    vals = [stat(pd.concat([groups[w] for w in rng.choice(weeks, size=len(weeks), replace=True)])) for _ in range(NBOOT)]
    return np.nanpercentile(vals, 2.5), np.nanpercentile(vals, 97.5)


share = lambda g, a="p1", b="p0": 100 * (1 - g[b].sum() / g[a].sum())
rmse = lambda a, b: float(np.sqrt(mean_squared_error(a, b)))

# 1. Station-specific models and the control-city test ---------------------------------------------
print("=== 1. Station-specific models ===")
COLS_ST = WEATHER + ["day_of_season", "weekday"] + FIRE
rows, pooled = [], []
for st in STATIONS:
    sub = df[df.station == st].copy().reset_index(drop=True); y_st = sub.log_pm25.values
    for mname in ("ridge", "lgbm"):
        for s in seasons:
            tr, te = sub.season != s, sub.season == s
            if te.sum() < 15 or tr.sum() < 30:
                continue
            m = make(mname, tuned_params(mname, s)).fit(sub.loc[tr, COLS_ST].values, y_st[tr])
            T = sub[te].copy(); X0 = T[COLS_ST].copy(); X0[FIRE] = 0.0
            T["p1"], T["p0"] = np.exp(m.predict(T[COLS_ST].values)), np.exp(m.predict(X0.values))
            lo, hi = block_ci(T, share)
            rows.append({"model": mname, "station": st, "season": s, "n_days": len(T),
                         "fire_share_pct": round(share(T), 1), "ci_lo": round(lo, 1), "ci_hi": round(hi, 1)})
            pooled.append(T[["station", "p1", "p0"]].assign(model=mname))
ST = pd.DataFrame(rows); ST.to_csv(out / "station_specific_fire_shares.csv", index=False)
POOL = pd.concat(pooled).groupby(["model", "station"]).apply(share)
ctrl = []
for mname in ("lgbm", "ridge"):
    k = ST[(ST.station == "Karachi") & (ST.model == mname)]
    mean_share = float(np.average(k.fire_share_pct, weights=k.n_days)); frac0 = float(((k.ci_lo <= 0) & (k.ci_hi >= 0)).mean())
    ctrl.append({"model": f"station-specific {mname}", "karachi_mean_share_pct": round(mean_share, 2),
                 "karachi_share_all_days_pct": round(float(POOL[(mname, "Karachi")]), 2),
                 "frac_seasons_ci_includes_0": round(frac0, 2),
                 "criterion": f"share < {CONTROL_MAX_SHARE:g} and fraction >= {CONTROL_MIN_FRAC_CI0:g}",
                 "verdict": "PASS" if (mean_share < CONTROL_MAX_SHARE and frac0 >= CONTROL_MIN_FRAC_CI0) else "FAIL"})
pd.DataFrame(ctrl).to_csv(out / "control_city_station_specific_test.csv", index=False)
summ = ST.groupby(["model", "station"]).apply(lambda g: pd.Series({
    "mean_day_weighted": np.average(g.fire_share_pct, weights=g.n_days), "min": g.fire_share_pct.min(), "max": g.fire_share_pct.max()})).round(1)
print(summ.to_string()); print(pd.DataFrame(ctrl).to_string(index=False))

# 2. Daily 80% and 90% prediction intervals ----------------------------------------------------------
print("\n=== 2. Quantile prediction intervals ===")
COLS = WEATHER + CAL + FIRE; y = df.log_pm25.values; parts = []
for s in seasons:
    tr, te = df.season != s, df.season == s
    if te.sum() < 30:
        continue
    Xtr, Xte, p = df.loc[tr, COLS].values, df.loc[te, COLS].values, tuned_params("lgbm", s)
    mean_model = make("lgbm", p).fit(Xtr, y[tr])
    smear = float(np.mean(np.exp(y[tr] - mean_model.predict(Xtr))))
    T = df[te][["station", "season", "date", "pm25_mean", "log_pm25", f"wdir_from{LVL}"]].copy()
    T["pred_log"] = mean_model.predict(Xte); T["pred_ugm3"] = np.exp(T.pred_log) * smear
    for alpha, name in ((0.05, "pi90_lo"), (0.10, "pi80_lo"), (0.90, "pi80_hi"), (0.95, "pi90_hi")):
        q = lgb.LGBMRegressor(objective="quantile", alpha=alpha, n_estimators=400, min_child_samples=20, subsample=0.8,
                              colsample_bytree=0.8, random_state=0, verbose=-1, **p).fit(Xtr, y[tr])
        T[name] = np.exp(q.predict(Xte))
    parts.append(T)
PI = pd.concat(parts, ignore_index=True)
for lvl in (80, 90):
    PI[f"in_{lvl}"] = (PI.pm25_mean >= PI[f"pi{lvl}_lo"]) & (PI.pm25_mean <= PI[f"pi{lvl}_hi"])
    PI[f"width_{lvl}"] = PI[f"pi{lvl}_hi"] - PI[f"pi{lvl}_lo"]
PI.to_parquet(out / "daily_prediction_intervals.parquet", index=False)
cov = PI.groupby("station").agg(days=("pm25_mean", "size"), cov_80_pct=("in_80", lambda x: round(100 * x.mean(), 1)),
                                mean_width_80_ugm3=("width_80", lambda x: round(x.mean(), 1)),
                                cov_90_pct=("in_90", lambda x: round(100 * x.mean(), 1)),
                                mean_width_90_ugm3=("width_90", lambda x: round(x.mean(), 1))).reset_index()
cov.to_csv(out / "prediction_interval_coverage.csv", index=False); print(cov.to_string(index=False))

# 3. Error by transport-wind sector --------------------------------------------------------------------
print("\n=== 3. Held-out error by 925 hPa wind sector ===")
names = np.array(["N", "NE", "E", "SE", "S", "SW", "W", "NW"])
PI["wind_sector"] = names[(((PI[f"wdir_from{LVL}"] + 22.5) % 360) // 45).astype(int)]
werr = []
for (st, sec), g in PI.groupby(["station", "wind_sector"]):
    if len(g) >= 5:
        werr.append({"station": st, "wind_sector": sec, "n_days": len(g), "obs_mean_ugm3": round(g.pm25_mean.mean(), 1),
                     "pred_mean_ugm3": round(g.pred_ugm3.mean(), 1), "bias_ugm3": round((g.pm25_mean - g.pred_ugm3).mean(), 1),
                     "rmse_ugm3": round(rmse(g.pm25_mean, g.pred_ugm3), 1), "rmse_log": round(rmse(g.log_pm25, g.pred_log), 3)})
W = pd.DataFrame(werr); W.to_csv(out / "error_analysis_by_wind_sector.csv", index=False)
print(W[W.station == "Lahore"].to_string(index=False))

# 4. Lagged PM2.5 sensitivity -----------------------------------------------------------------------------
print("\n=== 4. Lagged PM2.5 sensitivity ===")
full = pd.read_parquet("data/processed/station_day.parquet")[["station", "date", "log_pm25"]]
prev = full.assign(date=full.date + pd.Timedelta(days=1)).rename(columns={"log_pm25": "prev_log"})
D = df.merge(prev, on=["station", "date"], how="inner").reset_index(drop=True)      # days with an observed previous day
print(f"{len(D)} of {len(df)} smog-season days have an observed previous day")
yl = D.log_pm25.values; base = WEATHER + CAL + ["prev_log"]; lag = []
for mname in ("ridge", "lgbm"):
    R = pd.DataFrame({"station": D.station, "y": yl, "w": np.nan, "f": np.nan, "f0": np.nan})
    for s in seasons:
        tr, te = (D.season != s).values, (D.season == s).values
        if te.sum() < 30:
            continue
        R.loc[te, "w"] = make(mname, tuned_params(mname, s, features="weather")).fit(D.loc[tr, base].values, yl[tr]).predict(D.loc[te, base].values)
        m = make(mname, tuned_params(mname, s)).fit(D.loc[tr, base + FIRE].values, yl[tr])
        X0 = D.loc[te, base + FIRE].copy(); X0[FIRE] = 0.0
        R.loc[te, "f"], R.loc[te, "f0"] = m.predict(D.loc[te, base + FIRE].values), m.predict(X0.values)
    R = R.dropna(subset=["f"]); R["p1"], R["p0"] = np.exp(R.f), np.exp(R.f0)
    for st, g in [("all", R)] + [(st, R[R.station == st]) for st in STATIONS]:
        lag.append({"model": mname, "station": st, "n_days": len(g), "r2_log_lag_only": round(r2_score(g.y, g.w), 3),
                    "r2_log_lag_and_fires": round(r2_score(g.y, g.f), 3), "rmse_log_lag_and_fires": round(rmse(g.y, g.f), 3),
                    "same_day_fire_share_pct": round(share(g), 1)})
LAG = pd.DataFrame(lag); LAG.to_csv(out / "lagged_pm25_sensitivity.csv", index=False); print(LAG.to_string(index=False))
print("\nwrote", sorted(p.name for p in out.iterdir()))
