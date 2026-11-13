"""Leave-one-season-out models on smog-season station-days.

For each feature set (weather; weather + upwind fires; weather + fires + downwind placebo) and model
(ridge on log PM2.5, random forest, LightGBM), every held-out season is predicted by a model whose
hyperparameters were chosen by an inner season-blocked cross-validation on the training seasons only.
Two naive baselines (station climatology by week of season; persistence) anchor the skill scores.
Training-set scores sit next to held-out scores for the bias/variance discussion, a learning curve is
drawn, and the µg/m³ metrics use Duan's smearing factor for the back-transform from log space.
Writes CSVs and figures to results/.
"""
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from common import load_smog_table, make, tune, MET, DEFAULT

out = Path("results"); out.mkdir(exist_ok=True)
rng = np.random.default_rng(0)
df, FIRE, PLACEBO = load_smog_table()
FEATS = {"weather": MET, "weather+fires": MET + FIRE}                 # the downwind placebo is tested by coefficients in 10_validity_tests.py
full = pd.read_parquet("data/processed/station_day.parquet")[["station", "date", "log_pm25"]]
prev = full.assign(date=full.date + pd.Timedelta(days=1)).rename(columns={"log_pm25": "prev_log"})
df = df.merge(prev, on=["station", "date"], how="left")           # yesterday's observation where it exists
df["woy"] = df.day_of_season // 7
seasons = sorted(df.season.unique()); y = df.log_pm25.values; groups = df.season.values


def metrics(yt, yp, smear=1.0):
    return {"rmse_log": np.sqrt(mean_squared_error(yt, yp)), "mae_log": mean_absolute_error(yt, yp),
            "r2_log": r2_score(yt, yp),
            "rmse_ugm3": np.sqrt(mean_squared_error(np.exp(yt), np.exp(yp) * smear)),
            "mae_ugm3": mean_absolute_error(np.exp(yt), np.exp(yp) * smear)}


def pred_frame(fs, model, mask, pred, cf, smear):
    return pd.DataFrame({"features": fs, "model": model, "station": df.station.values[mask], "season": groups[mask],
                         "date": df.date.values[mask], "y": y[mask], "pred": pred, "pred_nofire": cf, "smear": smear})


scores, preds, tuned = [], [], []

# Baselines: station climatology by week of season, and persistence (yesterday's value, else climatology)
n_persist = 0
for s in seasons:
    tr, te = groups != s, groups == s
    if te.sum() < 30:
        continue
    clim = df[tr].groupby(["station", "woy"]).log_pm25.mean()
    st_mean = df[tr].groupby("station").log_pm25.mean()
    c = clim.reindex(pd.MultiIndex.from_arrays([df.station[te], df.woy[te]])).values
    c = np.where(np.isnan(c), st_mean.reindex(df.station[te]).values, c)
    p = df.prev_log.values[te]; n_persist += int(np.isfinite(p).sum()); p = np.where(np.isnan(p), c, p)
    for name, yp in (("climatology", c), ("persistence", p)):
        scores.append({"features": "baseline", "model": name, "season": s, "n": int(te.sum()), **metrics(y[te], yp),
                       "rmse_log_train": np.nan, "r2_log_train": np.nan, "smear": 1.0})
        preds.append(pred_frame("baseline", name, te, yp, np.nan, 1.0))
print(f"persistence baseline: {n_persist} of {len(df)} days have an observed previous day")

# Models with nested season-blocked tuning
for fs_name, cols in FEATS.items():
    X = df[cols].values
    for mname in ("ridge", "rf", "lgbm"):
        oof = np.full(len(df), np.nan); cf = oof.copy(); sm = oof.copy()
        for s in seasons:
            tr, te = groups != s, groups == s
            if te.sum() < 30:
                continue
            params, inner = tune(mname, X[tr], y[tr], groups[tr])
            tuned.append({"features": fs_name, "model": mname, "season": s, "inner_rmse_log": round(inner, 4), **params})
            m = make(mname, params).fit(X[tr], y[tr])
            ptr = m.predict(X[tr]); smear = float(np.mean(np.exp(y[tr] - ptr)))
            oof[te] = m.predict(X[te]); sm[te] = smear
            if fs_name != "weather":
                Xcf = df[cols].copy(); Xcf[FIRE] = 0.0            # log1p(0) = 0: no upwind fires
                cf[te] = m.predict(Xcf.values[te])
            mt = metrics(y[tr], ptr, smear)
            scores.append({"features": fs_name, "model": mname, "season": s, "n": int(te.sum()),
                           **metrics(y[te], oof[te], smear), "rmse_log_train": mt["rmse_log"],
                           "r2_log_train": mt["r2_log"], "smear": round(smear, 3)})
            print(f"{fs_name:24s} {mname:5s} season {s}: held-out RMSE(log) {scores[-1]['rmse_log']:.3f} "
                  f"train {mt['rmse_log']:.3f}  params {params}", flush=True)
        preds.append(pred_frame(fs_name, mname, np.ones(len(df), bool), oof, cf, sm))

scores = pd.DataFrame(scores); scores.to_csv(out / "loso_scores_by_season.csv", index=False)
T = pd.DataFrame(tuned); T.to_csv(out / "tuned_hyperparameters.csv", index=False)


def pool(g):
    w = g.n
    return pd.Series({"rmse_log": np.sqrt(np.average(g.rmse_log ** 2, weights=w)), "mae_log": np.average(g.mae_log, weights=w),
                      "r2_log_mean": g.r2_log.mean(), "rmse_ugm3": np.sqrt(np.average(g.rmse_ugm3 ** 2, weights=w)),
                      "mae_ugm3": np.average(g.mae_ugm3, weights=w),
                      "rmse_log_train": np.sqrt(np.average(g.rmse_log_train ** 2, weights=w)) if g.rmse_log_train.notna().all() else np.nan,
                      "r2_log_train_mean": g.r2_log_train.mean()})


pooled = scores.groupby(["features", "model"]).apply(pool).round(3).reset_index()
order = {"baseline": 0, "weather": 1, "weather+fires": 2}
pooled = pooled.sort_values(["features", "model"], key=lambda c: c.map(order) if c.name == "features" else c).reset_index(drop=True)
pooled.to_csv(out / "loso_scores_pooled.csv", index=False)
print("\n=== Leave-one-season-out skill (pooled over seasons) ===\n", pooled.to_string(index=False))

gap = pooled[pooled.features != "baseline"][["features", "model", "rmse_log_train", "rmse_log", "r2_log_train_mean", "r2_log_mean"]]
gap = gap.rename(columns={"rmse_log": "rmse_log_test", "r2_log_mean": "r2_log_test_mean"})
gap["rmse_gap"] = (gap.rmse_log_test - gap.rmse_log_train).round(3)
gap.to_csv(out / "loso_train_vs_test.csv", index=False)
print("\n=== Training vs held-out (overfitting check) ===\n", gap.to_string(index=False))

P = pd.concat(preds, ignore_index=True); P.to_parquet(out / "loso_predictions.parquet", index=False)

# Estimator 1: zero-upwind-fire counterfactual share, by season and station (natural scale; smearing cancels)
A = P[P.features == "weather+fires"].dropna(subset=["pred"]).copy()
A["p"], A["p0"] = np.exp(A.pred), np.exp(A.pred_nofire)
share = (A.groupby(["model", "station", "season"])
         .apply(lambda g: pd.Series({"n_days": len(g), "obs_mean": np.exp(g.y).mean(),
                                     "pred_mean": (g.p * g.smear).mean(), "nofire_mean": (g.p0 * g.smear).mean(),
                                     "fire_share_pct": 100 * (1 - g.p0.sum() / g.p.sum())}))
         .round(1).reset_index())
share.to_csv(out / "fire_share_zero_fire_counterfactual.csv", index=False)
print("\n=== Zero-upwind-fire counterfactual share of smog-season PM2.5 (%) ===")
print(share.pivot_table(index=["station", "season"], columns="model", values="fire_share_pct").round(1).to_string())

# Ridge coefficients on all data (alpha tuned season-blocked): lag structure and downwind placebo
X = df[MET + FIRE + PLACEBO]
pr, _ = tune("ridge", X.values, y, groups)
m = make("ridge", pr).fit(X.values, y)
coef = pd.Series(m[-1].coef_, index=X.columns); coef.to_csv(out / "ridge_coefficients_standardised.csv")
print(f"\n=== Ridge standardised coefficients (alpha={pr['alpha']:.3g}), fire terms: upwind vs downwind placebo ===")
print(coef[[c for c in coef.index if "fire_" in c]].round(3).to_string())

# SHAP for LightGBM on all data (parameters tuned season-blocked)
try:
    import shap
    Xf = df[FEATS["weather+fires"]]
    pl, _ = tune("lgbm", Xf.values, y, groups)
    g = make("lgbm", pl).fit(Xf.values, y)
    sv = shap.TreeExplainer(g).shap_values(Xf.values)
    imp = pd.Series(np.abs(sv).mean(0), index=Xf.columns).sort_values(ascending=False)
    imp.to_csv(out / "lgbm_shap_mean_abs.csv")
    print(f"\n=== LightGBM mean |SHAP| (log PM2.5 units, params {pl}), top 15 ===\n", imp.head(15).round(3).to_string())
    plt.figure(figsize=(7, 6)); shap.summary_plot(sv, Xf, show=False, max_display=15)
    plt.tight_layout(); plt.savefig(out / "fig_shap_summary.png", dpi=150); plt.close()
except Exception as e:
    print("SHAP skipped:", e)

# Learning curve: LightGBM, weather+fires, default parameters, held-out RMSE vs number of training seasons
Xl = df[FEATS["weather+fires"]].values; lc = []
for s in seasons:
    te = groups == s
    if te.sum() < 30:
        continue
    others = [o for o in seasons if o != s and (groups == o).sum() >= 30]
    for k in range(1, len(others) + 1):
        subsets = [tuple(others)] if k == len(others) else [tuple(rng.choice(others, k, replace=False)) for _ in range(4)]
        for sub in subsets:
            tr = np.isin(groups, sub)
            m = make("lgbm", DEFAULT["lgbm"]).fit(Xl[tr], y[tr])
            lc.append({"held_out": s, "n_train_seasons": k, "n_train_days": int(tr.sum()),
                       "rmse_train": np.sqrt(mean_squared_error(y[tr], m.predict(Xl[tr]))),
                       "rmse_test": np.sqrt(mean_squared_error(y[te], m.predict(Xl[te])))})
lc = pd.DataFrame(lc); lc.to_csv(out / "learning_curve.csv", index=False)
agg = lc.groupby("n_train_seasons")[["n_train_days", "rmse_train", "rmse_test"]].mean()
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25})
fig, ax = plt.subplots(figsize=(6, 3.6))
ax.plot(agg.index, agg.rmse_train, "-o", ms=4, lw=2, color="#2a78d6", label="training seasons")
ax.plot(agg.index, agg.rmse_test, "-o", ms=4, lw=2, color="#eb6834", label="held-out season")
ax.set(xlabel="number of training seasons", ylabel="RMSE (log PM2.5)", xticks=agg.index, title="Learning curve: LightGBM, weather+fires")
ax.legend(frameon=False); plt.tight_layout(); plt.savefig(out / "fig_learning_curve.png", dpi=150); plt.close()
print("\n=== Learning curve ===\n", agg.round(3).to_string())

# Figure: observed vs predicted for Lahore, weather-only vs weather+fires (LightGBM), held-out seasons
L = P[(P.station == "Lahore") & (P.model == "lgbm") & P.features.isin(["weather", "weather+fires"])]
fig, axes = plt.subplots(len(seasons), 1, figsize=(11, 2.2 * len(seasons)), sharey=True)
for ax, s in zip(axes, seasons):
    g = L[L.season == s].sort_values("date")
    if g.empty:
        ax.set_visible(False); continue
    days = pd.date_range(g.date.min(), g.date.max())            # reindex so gaps are not drawn as lines
    obs = g[g.features == "weather"].set_index("date").reindex(days)
    ax.plot(days, np.exp(obs.y), "-", color="#0b0b0b", lw=1, label="observed")
    for fs, c in (("weather", "#2a78d6"), ("weather+fires", "#eb6834")):
        gg = g[g.features == fs].set_index("date").reindex(days); ax.plot(days, np.exp(gg.pred) * gg.smear, color=c, lw=1, label=fs)
    ax.set_title(f"Lahore smog season {s}-{s+1} (held out)", fontsize=9); ax.set_ylabel("PM2.5 µg/m³")
axes[0].legend(fontsize=8, ncol=3, frameon=False); plt.tight_layout(); plt.savefig(out / "fig_lahore_loso_timeseries.png", dpi=150)
print("\nwrote results/ ->", sorted(p.name for p in out.iterdir()))
