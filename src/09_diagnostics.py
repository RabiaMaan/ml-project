"""Diagnostics that tie the pipeline to the course material, all on the leave-one-season-out set-up.

1 Logistic regression: hazardous-day classifier (daily PM2.5 > 150 µg/m³), weather vs weather + fires.
2 Likelihood view: normal vs lognormal vs gamma fits of PM2.5 by maximum likelihood; normality of the
  log-scale ridge residuals (the Gaussian-error assumption behind least squares on log PM2.5).
3 Information theory: mutual information of every input with log PM2.5, and with the residual of the
  weather-only model (information the fires carry beyond weather).
4 Gradient descent: ridge solved by batch gradient descent, checked against the closed form.
5 Error analysis: worst-predicted days and residuals binned by boundary layer and fire exposure.
Writes tables and figures to results/.
"""
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.feature_selection import mutual_info_regression
from sklearn.metrics import roc_auc_score, average_precision_score, log_loss, brier_score_loss, precision_score, recall_score, f1_score
from common import load_smog_table, tuned_params, MET, STATIONS

out = Path("results"); HAZ = 150.0
plt.rcParams.update({"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "font.size": 9, "legend.frameon": False})
df, FIRE, PLACEBO = load_smog_table()
seasons = sorted(df.season.unique()); groups = df.season.values; y = df.log_pm25.values
P = pd.read_parquet(out / "loso_predictions.parquet")
FEATS = {"weather": MET, "weather+fires": MET + FIRE}

# 1. Logistic regression for hazardous days ------------------------------------------------------
h = (df.pm25_mean > HAZ).astype(int).values
print(f"hazardous days (> {HAZ:.0f} µg/m³): {h.sum()} of {len(h)} ({100*h.mean():.1f}%)")
rows, oofp = [], {}
for fs, cols in FEATS.items():
    X = df[cols].values; prob = np.full(len(df), np.nan)
    for s in seasons:
        tr, te = groups != s, groups == s
        if te.sum() < 30:
            continue
        m = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=5000)).fit(X[tr], h[tr])
        prob[te] = m.predict_proba(X[te])[:, 1]
    oofp[fs] = prob
    ok = np.isfinite(prob)
    for name, mask in [("all stations", ok)] + [(st, ok & (df.station == st).values) for st in STATIONS]:
        yt, pp = h[mask], prob[mask]
        if yt.sum() < 5 or (1 - yt).sum() < 5:
            continue
        rows.append({"features": fs, "subset": name, "n": int(mask.sum()), "positives": int(yt.sum()),
                     "auc": roc_auc_score(yt, pp), "average_precision": average_precision_score(yt, pp),
                     "log_loss": log_loss(yt, pp), "brier": brier_score_loss(yt, pp),
                     "precision@0.5": precision_score(yt, pp > 0.5, zero_division=0),
                     "recall@0.5": recall_score(yt, pp > 0.5), "f1@0.5": f1_score(yt, pp > 0.5)})
LR = pd.DataFrame(rows).round(3); LR.to_csv(out / "logistic_hazard_days.csv", index=False)
print("\n=== Logistic regression, hazardous-day classifier, leave-one-season-out ===\n", LR.to_string(index=False))
X = df[MET + FIRE + PLACEBO].values
m = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=5000)).fit(X, h)
lc = pd.DataFrame({"feature": MET + FIRE + PLACEBO, "log_odds_per_sd": m[-1].coef_[0]})
lc["odds_ratio_per_sd"] = np.exp(lc.log_odds_per_sd); lc = lc.round(3); lc.to_csv(out / "logistic_coefficients.csv", index=False)
print("\nfire terms (log-odds per SD):\n", lc[lc.feature.str.contains("fire_")].to_string(index=False))

# 2. Maximum likelihood: which distribution for PM2.5, and are log residuals Gaussian? -----------
rows = []
for name, g in [("all stations", df)] + [(st, df[df.station == st]) for st in STATIONS]:
    x = g.pm25_mean.values
    for dist, fit in (("normal", stats.norm.fit(x)), ("lognormal", stats.lognorm.fit(x, floc=0)), ("gamma", stats.gamma.fit(x, floc=0))):
        d = {"normal": stats.norm, "lognormal": stats.lognorm, "gamma": stats.gamma}[dist]
        ll = d.logpdf(x, *fit).sum(); k = len(fit) - (1 if dist != "normal" else 0)
        rows.append({"subset": name, "distribution": dist, "n": len(x), "log_likelihood": ll, "aic": 2 * k - 2 * ll})
ML = pd.DataFrame(rows).round(1); ML.to_csv(out / "mle_distribution_fit.csv", index=False)
print("\n=== Maximum-likelihood fits to daily PM2.5 (lower AIC is better) ===\n",
      ML.pivot(index="subset", columns="distribution", values="aic").to_string())

R = P[(P.features == "weather+fires") & (P.model == "ridge")].dropna(subset=["pred"])
res_log = (R.y - R.pred).values; res_raw = (np.exp(R.y) - np.exp(R.pred) * R.smear).values
rows = []
for name, r in (("log scale", res_log), ("raw scale (µg/m³)", res_raw)):
    rows.append({"residuals": name, "n": len(r), "mean": r.mean(), "std": r.std(), "skewness": stats.skew(r),
                 "excess_kurtosis": stats.kurtosis(r), "shapiro_W": stats.shapiro(r).statistic,
                 "shapiro_p": stats.shapiro(r).pvalue, "jarque_bera_p": stats.jarque_bera(r).pvalue})
RN = pd.DataFrame(rows).round(4); RN.to_csv(out / "residual_normality.csv", index=False)
print("\n=== Ridge held-out residuals: normality on log vs raw scale ===\n", RN.to_string(index=False))
fig, axes = plt.subplots(1, 2, figsize=(9, 3.8))
for ax, (name, r) in zip(axes, (("log scale", res_log), ("raw scale", res_raw))):
    (osm, osr), (slope, inter, _) = stats.probplot(r, dist="norm")
    ax.scatter(osm, osr, s=6, color="#2a78d6", lw=0); ax.plot(osm, slope * osm + inter, color="#52514e", lw=1.5)
    ax.set(title=f"Ridge held-out residuals, {name}", xlabel="normal quantiles", ylabel="residual quantiles")
plt.tight_layout(); plt.savefig(out / "fig_residual_qq.png"); plt.close()

# 3. Mutual information --------------------------------------------------------------------------
cols = MET + FIRE + PLACEBO; Xm = df[cols].values
disc = np.array([c.startswith("st_") or c == "weekday" for c in cols])
mi = mutual_info_regression(Xm, y, discrete_features=disc, n_neighbors=5, random_state=0) / np.log(2)
w = P[(P.features == "weather") & (P.model == "lgbm")].dropna(subset=["pred"]).set_index(["station", "date"])
resid_w = (w.y - w.pred).reindex(pd.MultiIndex.from_arrays([df.station, df.date])).values
okm = np.isfinite(resid_w)
mi_res = mutual_info_regression(Xm[okm], resid_w[okm], discrete_features=disc, n_neighbors=5, random_state=0) / np.log(2)
MI = pd.DataFrame({"feature": cols, "mi_bits_with_log_pm25": mi, "mi_bits_with_weather_only_residual": mi_res,
                   "abs_pearson": [abs(np.corrcoef(Xm[:, i], y)[0, 1]) for i in range(len(cols))],
                   "abs_spearman": [abs(stats.spearmanr(Xm[:, i], y).statistic) for i in range(len(cols))]})
MI = MI.sort_values("mi_bits_with_log_pm25", ascending=False).round(4); MI.to_csv(out / "feature_relevance_mutual_information.csv", index=False)
print("\n=== Mutual information (bits) with log PM2.5, top 15 ===\n", MI.head(15).to_string(index=False))
top = MI.head(20).iloc[::-1]
fig, ax = plt.subplots(figsize=(7, 6))
ax.barh(top.feature, top.mi_bits_with_log_pm25, color="#2a78d6", lw=0, label="with log PM2.5")
ax.barh(top.feature, top.mi_bits_with_weather_only_residual, color="#eb6834", lw=0, height=0.4, label="with weather-only residual")
ax.set(xlabel="mutual information (bits)", title="Feature relevance by mutual information"); ax.legend()
plt.tight_layout(); plt.savefig(out / "fig_mutual_information.png"); plt.close()

# 4. Gradient descent for ridge vs the closed form -----------------------------------------------
Xg = StandardScaler().fit_transform(df[MET + FIRE].values); yc = y - y.mean(); n, p = Xg.shape
alpha = float(tuned_params("ridge", seasons[0]).get("alpha", 10.0))
w_closed = np.linalg.solve(Xg.T @ Xg + alpha * np.eye(p), Xg.T @ yc)
w_sk = Ridge(alpha=alpha, fit_intercept=False).fit(Xg, yc).coef_
L = 2 * (np.linalg.norm(Xg, 2) ** 2 + alpha) / n; lr = 1.0 / L                # step 1/L for the smooth objective
w = np.zeros(p); trace = []
loss = lambda w: (np.sum((Xg @ w - yc) ** 2) + alpha * np.sum(w ** 2)) / n
for it in range(1, 3001):
    w -= lr * (2.0 / n) * (Xg.T @ (Xg @ w - yc) + alpha * w)
    if it in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 3000):
        trace.append({"iteration": it, "loss": loss(w), "max_abs_diff_vs_closed_form": np.abs(w - w_closed).max()})
GD = pd.DataFrame(trace); GD["loss_closed_form"] = loss(w_closed); GD["alpha"] = alpha; GD["step_size"] = lr
GD = GD.round(6); GD.to_csv(out / "gradient_descent_check.csv", index=False)
print(f"\n=== Ridge by batch gradient descent (alpha={alpha:.3g}, step={lr:.4f}); sklearn vs closed form max diff {np.abs(w_sk - w_closed).max():.2e} ===\n",
      GD[["iteration", "loss", "max_abs_diff_vs_closed_form"]].to_string(index=False))
fig, ax = plt.subplots(figsize=(6, 3.6))
ax.plot(GD.iteration, GD.loss, "-o", ms=4, lw=2, color="#2a78d6", label="gradient descent")
ax.axhline(loss(w_closed), color="#eb6834", lw=1.5, ls="--", label="closed-form minimum")
ax.set(xscale="log", xlabel="iteration", ylabel="ridge objective", title="Batch gradient descent on the ridge objective"); ax.legend()
plt.tight_layout(); plt.savefig(out / "fig_gradient_descent.png"); plt.close()

# 5. Error analysis on LightGBM weather+fires held-out predictions -------------------------------
G = P[(P.features == "weather+fires") & (P.model == "lgbm")].dropna(subset=["pred"]).copy()
G["obs"], G["pred_ugm3"] = np.exp(G.y), np.exp(G.pred) * G.smear
G["resid_log"], G["resid_ugm3"] = G.y - G.pred, G.obs - np.exp(G.pred) * G.smear
G = G.merge(df[["station", "date", "blh_min", "ws10", "rh", "rain_mm", "fire_up_r300_l1_w45_n", "fire_up_r150_l0_w45_n"]], on=["station", "date"])
worst = G.reindex(G.resid_ugm3.abs().sort_values(ascending=False).index).head(20)
worst = worst[["station", "date", "obs", "pred_ugm3", "resid_ugm3", "resid_log", "blh_min", "ws10", "rh", "rain_mm",
               "fire_up_r300_l1_w45_n", "fire_up_r150_l0_w45_n"]].round(2)
worst.to_csv(out / "worst_predicted_days.csv", index=False)
print("\n=== 20 worst-predicted days (LightGBM, weather+fires, held out) ===\n", worst.to_string(index=False))
rows = []
for var in ("blh_min", "fire_up_r300_l1_w45_n"):
    for name, g in (("all", G), ("Lahore", G[G.station == "Lahore"])):
        q = pd.qcut(g[var].rank(method="first"), 5, labels=[f"Q{i}" for i in range(1, 6)])
        t = g.groupby(q, observed=True).agg(n=("resid_log", "size"), var_mean=(var, "mean"), mean_resid_log=("resid_log", "mean"),
                                           rmse_log=("resid_log", lambda r: np.sqrt(np.mean(r ** 2))), obs_mean=("obs", "mean"))
        t.insert(0, "subset", name); t.insert(0, "variable", var); rows.append(t.reset_index(names="quintile"))
RB = pd.concat(rows).round(3); RB.to_csv(out / "residuals_by_quintile.csv", index=False)
print("\n=== Mean held-out residual (log) by quintile of boundary layer and upwind fires ===\n", RB.to_string(index=False))
bym = G.groupby(["station", G.date.dt.month]).agg(n=("resid_log", "size"), mean_resid_log=("resid_log", "mean"),
                                                  rmse_log=("resid_log", lambda r: np.sqrt(np.mean(r ** 2)))).round(3)
bym.index.names = ["station", "month"]; bym.to_csv(out / "residuals_by_station_month.csv")
print("\nwrote diagnostics to results/")
