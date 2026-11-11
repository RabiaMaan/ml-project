"""Leave-one-season-out models on smog-season station-days.

Fits a weather-only and a weather+fires version of ridge (log PM2.5), random forest and
LightGBM, scores each held-out season, and computes the zero-upwind-fire counterfactual
share of PM2.5. Writes CSVs and figures to results/.
"""
from pathlib import Path
import numpy as np, pandas as pd, yaml
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import lightgbm as lgb

cfg = yaml.safe_load(open("config.yaml"))
LVL = cfg.get("transport_wind_level", "925")
HW = 45                      # sector half-width used for the main features
out = Path("results"); out.mkdir(exist_ok=True)

df = pd.read_parquet("data/processed/station_day.parquet")
df = df[df.smog_season].copy()
fire_cols = [c for c in df.columns if c.startswith("fire_")]
df = df.dropna(subset=fire_cols)                       # days without wind on a lag day
df["wdir_sin"] = np.sin(np.radians(df[f"wdir_from{LVL}"]))
df["wdir_cos"] = np.cos(np.radians(df[f"wdir_from{LVL}"]))
for st in cfg["stations"]:
    df[f"st_{st}"] = (df.station == st).astype(int)

MET = ["blh_mean", "blh_min", "t2m", "rh", "rain_mm", "ws10", f"ws{LVL}", "wdir_sin", "wdir_cos",
       "day_of_season", "weekday"] + [f"st_{s}" for s in cfg["stations"]]
UP = [c for c in fire_cols if c.startswith("fire_up_") and c.endswith(f"_w{HW}_n")]
UPF = [c for c in fire_cols if c.startswith("fire_up_") and c.endswith(f"_w{HW}_frp")]
DOWN = [c for c in fire_cols if c.startswith("fire_down_") and c.endswith(f"_w{HW}_n")]
for c in UP + UPF + DOWN:
    df["log_" + c] = np.log1p(df[c])
FIRE = ["log_" + c for c in UP + UPF]
PLACEBO = ["log_" + c for c in DOWN]

FEATS = {"weather": MET, "weather+fires": MET + FIRE, "weather+fires+downwind": MET + FIRE + PLACEBO}


def make(name):
    if name == "ridge":
        return make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 30)))
    if name == "rf":
        return RandomForestRegressor(n_estimators=400, min_samples_leaf=5, max_features=0.5, n_jobs=-1, random_state=0)
    return lgb.LGBMRegressor(n_estimators=600, learning_rate=0.03, num_leaves=15, min_child_samples=20,
                             subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0,
                             random_state=0, verbose=-1)


seasons = sorted(df.season.unique())
y = df.log_pm25.values
scores, preds = [], []
for fs_name, cols in FEATS.items():
    X = df[cols].values
    for mname in ("ridge", "rf", "lgbm"):
        oof = np.full(len(df), np.nan); cf = np.full(len(df), np.nan)
        for s in seasons:
            tr, te = (df.season != s).values, (df.season == s).values
            if te.sum() < 30:
                continue
            m = make(mname).fit(X[tr], y[tr])
            oof[te] = m.predict(X[te])
            if fs_name != "weather":
                Xcf = df[cols].copy(); Xcf[FIRE] = 0.0        # log1p(0) = 0: no upwind fires
                cf[te] = m.predict(Xcf.values[te])
            yt, yp = y[te], oof[te]
            scores.append({"features": fs_name, "model": mname, "season": s, "n": int(te.sum()),
                           "rmse_log": np.sqrt(mean_squared_error(yt, yp)), "mae_log": mean_absolute_error(yt, yp),
                           "r2_log": r2_score(yt, yp),
                           "rmse_ugm3": np.sqrt(mean_squared_error(np.exp(yt), np.exp(yp))),
                           "mae_ugm3": mean_absolute_error(np.exp(yt), np.exp(yp))})
        preds.append(pd.DataFrame({"features": fs_name, "model": mname, "station": df.station.values,
                                   "season": df.season.values, "date": df.date.values, "y": y,
                                   "pred": oof, "pred_nofire": cf}))

scores = pd.DataFrame(scores)
scores.to_csv(out / "loso_scores_by_season.csv", index=False)
pooled = (scores.groupby(["features", "model"])
          .apply(lambda g: pd.Series({"rmse_log": np.sqrt(np.average(g.rmse_log**2, weights=g.n)),
                                      "mae_log": np.average(g.mae_log, weights=g.n),
                                      "r2_log_mean": g.r2_log.mean(),
                                      "rmse_ugm3": np.sqrt(np.average(g.rmse_ugm3**2, weights=g.n)),
                                      "mae_ugm3": np.average(g.mae_ugm3, weights=g.n)}))
          .round(3).reset_index())
pooled.to_csv(out / "loso_scores_pooled.csv", index=False)
print("\n=== Leave-one-season-out skill (pooled over seasons) ===\n", pooled.to_string(index=False))

P = pd.concat(preds, ignore_index=True)
P.to_parquet(out / "loso_predictions.parquet", index=False)

# Estimator 1: zero-upwind-fire counterfactual share, by season and station (on the natural scale)
A = P[(P.features == "weather+fires")].dropna(subset=["pred"]).copy()
A["p"], A["p0"] = np.exp(A.pred), np.exp(A.pred_nofire)
share = (A.groupby(["model", "station", "season"])
         .apply(lambda g: pd.Series({"n_days": len(g), "obs_mean": g.y.pipe(np.exp).mean(),
                                     "pred_mean": g.p.mean(), "nofire_mean": g.p0.mean(),
                                     "fire_share_pct": 100 * (1 - g.p0.sum() / g.p.sum())}))
         .round(1).reset_index())
share.to_csv(out / "fire_share_zero_fire_counterfactual.csv", index=False)
print("\n=== Zero-upwind-fire counterfactual share of smog-season PM2.5 (%) ===")
print(share.pivot_table(index=["station", "season"], columns="model", values="fire_share_pct").round(1).to_string())

# Ridge coefficients on all data: lag structure and downwind placebo
X = df[FEATS["weather+fires+downwind"]]
m = make("ridge").fit(X.values, y)
coef = pd.Series(m[-1].coef_, index=X.columns)
coef.to_csv(out / "ridge_coefficients_standardised.csv")
print("\n=== Ridge standardised coefficients, fire terms (upwind vs downwind placebo) ===")
print(coef[[c for c in coef.index if "fire_" in c]].round(3).to_string())

# SHAP for LightGBM on all data
try:
    import shap
    Xf = df[FEATS["weather+fires"]]
    g = make("lgbm").fit(Xf.values, y)
    sv = shap.TreeExplainer(g).shap_values(Xf.values)
    imp = pd.Series(np.abs(sv).mean(0), index=Xf.columns).sort_values(ascending=False)
    imp.to_csv(out / "lgbm_shap_mean_abs.csv")
    print("\n=== LightGBM mean |SHAP| (log PM2.5 units), top 15 ===\n", imp.head(15).round(3).to_string())
    plt.figure(figsize=(7, 6)); shap.summary_plot(sv, Xf, show=False, max_display=15)
    plt.tight_layout(); plt.savefig(out / "fig_shap_summary.png", dpi=150); plt.close()
except Exception as e:
    print("SHAP skipped:", e)

# Figures: observed vs predicted for Lahore, weather-only vs weather+fires (LightGBM)
L = P[(P.station == "Lahore") & (P.model == "lgbm") & P.features.isin(["weather", "weather+fires"])]
fig, axes = plt.subplots(len(seasons), 1, figsize=(11, 2.2 * len(seasons)), sharey=True)
for ax, s in zip(axes, seasons):
    g = L[L.season == s].sort_values("date")
    if g.empty:
        ax.set_visible(False); continue
    days = pd.date_range(g.date.min(), g.date.max())            # reindex so gaps are not drawn as lines
    obs = g[g.features == "weather"].set_index("date").reindex(days)
    ax.plot(days, np.exp(obs.y), "k-", lw=1, label="observed")
    for fs, c in (("weather", "tab:blue"), ("weather+fires", "tab:red")):
        gg = g[g.features == fs].set_index("date").reindex(days); ax.plot(days, np.exp(gg.pred), c, lw=1, label=fs)
    ax.set_title(f"Lahore smog season {s}-{s+1} (held out)", fontsize=9); ax.set_ylabel("PM2.5 µg/m³")
axes[0].legend(fontsize=8, ncol=3); plt.tight_layout(); plt.savefig(out / "fig_lahore_loso_timeseries.png", dpi=150)
print("\nwrote results/ ->", sorted(p.name for p in out.iterdir()))
