"""Fire-attributable share of smog-season PM2.5 by three estimators, with weekly block bootstrap CIs.

E1 zero-fire counterfactual : model prediction with upwind fire features set to zero vs. with observed fires.
E2 met normalisation        : weather features resampled from the station's own history (fires held at
                              observed values, then at zero), so the share is free of weather variability.
E3 zero-upwind baseline     : model-free. Observed PM2.5 on days with no upwind fires within 150 km (lags 0-1),
                              stratified by blh_min tercile, vs. all days.
Models for E1/E2 are trained leave-one-season-out, so every share is on a season the model never saw.
Writes results/fire_share_three_estimators.csv and results/fire_share_worst20.csv.
"""
from pathlib import Path
import numpy as np, pandas as pd, yaml
from sklearn.linear_model import RidgeCV
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
import lightgbm as lgb

cfg = yaml.safe_load(open("config.yaml"))
LVL = cfg.get("transport_wind_level", "925"); HW = 45
NBOOT, NDRAW, rng = 300, 40, np.random.default_rng(0)
out = Path("results"); out.mkdir(exist_ok=True)

df = pd.read_parquet("data/processed/station_day.parquet")
df = df[df.smog_season].copy()
fire_cols = [c for c in df.columns if c.startswith("fire_")]
df = df.dropna(subset=fire_cols).reset_index(drop=True)
df["wdir_sin"] = np.sin(np.radians(df[f"wdir_from{LVL}"])); df["wdir_cos"] = np.cos(np.radians(df[f"wdir_from{LVL}"]))
for st in cfg["stations"]:
    df[f"st_{st}"] = (df.station == st).astype(int)
WEATHER = ["blh_mean", "blh_min", "t2m", "rh", "rain_mm", "ws10", f"ws{LVL}", "wdir_sin", "wdir_cos"]
CAL = ["day_of_season", "weekday"] + [f"st_{s}" for s in cfg["stations"]]
UP = [c for c in fire_cols if c.startswith("fire_up_") and c.endswith(f"_w{HW}_n")]
UPF = [c for c in fire_cols if c.startswith("fire_up_") and c.endswith(f"_w{HW}_frp")]
FIRE = []
for c in UP + UPF:
    df["log_" + c] = np.log1p(df[c]); FIRE.append("log_" + c)
COLS = WEATHER + CAL + FIRE
df["week"] = df.station + "_" + df.date.dt.strftime("%G-%V")      # station-week blocks for the bootstrap
y = df.log_pm25.values


def make(name):
    if name == "ridge":
        return make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 30)))
    return lgb.LGBMRegressor(n_estimators=600, learning_rate=0.03, num_leaves=15, min_child_samples=20,
                             subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0,
                             random_state=0, verbose=-1)


def block_ci(frame, stat):
    """Weekly block bootstrap of stat(frame) -> (lo, hi)."""
    weeks = frame.week.unique(); groups = {w: g for w, g in frame.groupby("week")}
    vals = []
    for _ in range(NBOOT):
        pick = rng.choice(weeks, size=len(weeks), replace=True)
        vals.append(stat(pd.concat([groups[w] for w in pick])))
    return np.nanpercentile(vals, 2.5), np.nanpercentile(vals, 97.5)


share = lambda g, a, b: 100 * (1 - g[b].sum() / g[a].sum())
rows, worst = [], []
seasons = sorted(df.season.unique())
for mname in ("ridge", "lgbm"):
    for s in seasons:
        tr, te = df.season != s, df.season == s
        if te.sum() < 30:
            continue
        m = make(mname).fit(df.loc[tr, COLS].values, y[tr])
        T = df[te].copy()
        X1 = T[COLS].copy(); X0 = X1.copy(); X0[FIRE] = 0.0
        T["e1_fire"], T["e1_nofire"] = np.exp(m.predict(X1.values)), np.exp(m.predict(X0.values))
        # E2: average predictions over NDRAW weather draws from the same station, all seasons, smog months
        e2f, e2n = np.zeros(len(T)), np.zeros(len(T))
        for st, idx in T.groupby("station").indices.items():
            pool = df.loc[df.station == st, WEATHER].values
            for _ in range(NDRAW):
                draw = pool[rng.integers(0, len(pool), size=len(idx))]
                Xd = X1.iloc[idx].copy(); Xd[WEATHER] = draw
                e2f[idx] += np.exp(m.predict(Xd.values)) / NDRAW
                Xd[FIRE] = 0.0
                e2n[idx] += np.exp(m.predict(Xd.values)) / NDRAW
        T["e2_fire"], T["e2_nofire"] = e2f, e2n
        for st, g in T.groupby("station"):
            for est, a, b in (("E1 zero-fire counterfactual", "e1_fire", "e1_nofire"),
                              ("E2 met normalisation", "e2_fire", "e2_nofire")):
                lo, hi = block_ci(g, lambda h: share(h, a, b))
                rows.append({"estimator": est, "model": mname, "station": st, "season": s, "n_days": len(g),
                             "fire_share_pct": share(g, a, b), "ci_lo": lo, "ci_hi": hi})
            # worst 20 observed days of the season (E1 only)
            w = g.nlargest(min(20, len(g)), "pm25_mean")
            worst.append({"model": mname, "station": st, "season": s, "n_days": len(w),
                          "obs_mean": w.pm25_mean.mean(), "fire_share_pct": share(w, "e1_fire", "e1_nofire")})

# E3: model-free zero-upwind baseline, stratified by blh_min tercile within station-season
near = [c for c in UP if "_r50_" in c or "_r150_" in c]
near = [c for c in near if c.endswith("_l0_w45_n") or c.endswith("_l1_w45_n")]
df["upwind_near"] = df[near].sum(axis=1)


def e3(g):
    g = g.copy(); g["tercile"] = pd.qcut(g.blh_min.rank(method="first"), 3, labels=False)
    base = 0.0
    for t, h in g.groupby("tercile"):
        zero = h[h.upwind_near == 0]
        if len(zero) < 3:
            return np.nan
        base += len(h) / len(g) * zero.pm25_mean.mean()
    return 100 * (1 - base / g.pm25_mean.mean())


for (st, s), g in df.groupby(["station", "season"]):
    val = e3(g)
    lo, hi = block_ci(g, e3) if not np.isnan(val) else (np.nan, np.nan)
    rows.append({"estimator": "E3 zero-upwind baseline", "model": "none", "station": st, "season": s,
                 "n_days": len(g), "fire_share_pct": val, "ci_lo": lo, "ci_hi": hi,
                 "zero_fire_days": int((g.upwind_near == 0).sum())})

R = pd.DataFrame(rows).round(1)
R.to_csv(out / "fire_share_three_estimators.csv", index=False)
W = pd.DataFrame(worst).round(1); W.to_csv(out / "fire_share_worst20.csv", index=False)
print("=== Fire-attributable share of smog-season PM2.5 (%), 95% weekly-block-bootstrap CI ===")
R["cell"] = R.fire_share_pct.astype(str) + " [" + R.ci_lo.astype(str) + ", " + R.ci_hi.astype(str) + "]"
print(R.pivot_table(index=["station", "season"], columns=["estimator", "model"], values="cell", aggfunc="first").to_string())
print("\n=== Lahore, worst 20 days per season, E1 share (%) ===")
print(W[W.station == "Lahore"].pivot_table(index="season", columns="model", values="fire_share_pct").to_string())
