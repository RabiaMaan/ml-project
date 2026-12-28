"""Shared loading and feature definitions for the modelling scripts (06, 07, 09)."""
import os
import numpy as np, pandas as pd, yaml
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
import lightgbm as lgb

cfg = yaml.safe_load(open("config.yaml"))
LVL = cfg.get("transport_wind_level", "925")
HW = 45                                   # sector half-width used for the main features
STATIONS = list(cfg["stations"])
WEATHER = ["blh_mean", "blh_min", "t2m", "rh", "rain_mm", "ws10", f"ws{LVL}", "wdir_sin", "wdir_cos"]
CAL = ["day_of_season", "weekday"] + [f"st_{s}" for s in STATIONS]
MET = WEATHER + CAL

# Hyperparameter grids searched by season-blocked inner cross-validation in 06_models.py
GRID = {"ridge": [{"alpha": a} for a in np.logspace(-2, 3, 12)],
        "rf": [{"min_samples_leaf": l, "max_features": f} for l in (3, 10) for f in (0.33, 0.7)],
        "lgbm": [{"num_leaves": n, "learning_rate": r} for n in (7, 15) for r in (0.03, 0.1)]}
DEFAULT = {"ridge": {"alpha": 10.0}, "rf": {"min_samples_leaf": 5, "max_features": 0.5},
           "lgbm": {"num_leaves": 15, "learning_rate": 0.03}}
# QUICK=1 in the environment shrinks the grids to the defaults and the bootstraps to 50 replicates,
# for a fast end-to-end run (used by the Colab notebook); results are then approximate.
QUICK = os.environ.get("QUICK") == "1"
if QUICK:
    GRID = {k: [v] for k, v in DEFAULT.items()}
NBOOT = 50 if QUICK else 300


def load_smog_table():
    """Smog-season station-days with complete fire features, plus derived model columns.
    Returns (df, FIRE, PLACEBO): upwind log1p counts/FRP and downwind log1p counts at HW degrees."""
    return load_table()


def load_table(months=None):
    """As load_smog_table, for the smog season (months=None) or for the given calendar months."""
    df = pd.read_parquet("data/processed/station_day.parquet")
    df = df[df.smog_season if months is None else df.date.dt.month.isin(months)].copy()
    fire_cols = [c for c in df.columns if c.startswith("fire_")]
    df = df.dropna(subset=fire_cols).reset_index(drop=True)
    df["wdir_sin"] = np.sin(np.radians(df[f"wdir_from{LVL}"]))
    df["wdir_cos"] = np.cos(np.radians(df[f"wdir_from{LVL}"]))
    for st in STATIONS:
        df[f"st_{st}"] = (df.station == st).astype(int)
    up = [c for c in fire_cols if c.startswith("fire_up_") and c.endswith(f"_w{HW}_n")]
    upf = [c for c in fire_cols if c.startswith("fire_up_") and c.endswith(f"_w{HW}_frp")]
    down = [c for c in fire_cols if c.startswith("fire_down_") and c.endswith(f"_w{HW}_n")]
    for c in up + upf + down:
        df["log_" + c] = np.log1p(df[c])
    df["week"] = df.station + "_" + df.date.dt.strftime("%G-%V")     # station-week blocks for bootstraps
    return df, ["log_" + c for c in up + upf], ["log_" + c for c in down]


def make(name, params=None):
    p = {**DEFAULT[name], **(params or {})}
    if name == "ridge":
        return make_pipeline(StandardScaler(), Ridge(alpha=p["alpha"]))
    if name == "rf":
        return RandomForestRegressor(n_estimators=400, n_jobs=-1, random_state=0, **p)
    return lgb.LGBMRegressor(n_estimators=600, min_child_samples=20, subsample=0.8, subsample_freq=1,
                             colsample_bytree=0.8, reg_lambda=1.0, random_state=0, verbose=-1, **p)


def tune(name, X, y, groups):
    """Season-blocked inner cross-validation: leave one training season out for every grid point,
    return the parameters with the lowest mean held-out RMSE (log scale)."""
    best, best_rmse = None, np.inf
    for params in GRID[name]:
        errs = []
        for g in np.unique(groups):
            tr, te = groups != g, groups == g
            m = make(name, params).fit(X[tr], y[tr])
            errs.append(np.sqrt(np.mean((m.predict(X[te]) - y[te]) ** 2)))
        if np.mean(errs) < best_rmse:
            best, best_rmse = params, np.mean(errs)
    return best, best_rmse


def tuned_params(model, season, path="results/tuned_hyperparameters.csv", features="weather+fires"):
    """Parameters chosen by 06_models.py for this model and held-out season (defaults if not tuned yet)."""
    try:
        t = pd.read_csv(path)
    except FileNotFoundError:
        return DEFAULT[model]
    r = t[(t.model == model) & (t.season == season) & (t.features == features)]
    if r.empty:
        return DEFAULT[model]
    p = {k: v for k, v in r.iloc[0].drop(["model", "season", "features", "inner_rmse_log"]).items() if pd.notna(v)}
    return {k: int(v) if k in ("num_leaves", "min_samples_leaf") else float(v) for k, v in p.items()}
