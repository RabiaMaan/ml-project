"""Diagnostics on the leave-one-season-out set-up: target distribution, residual normality, information content, error analysis.

1 Likelihood view: normal vs lognormal vs gamma fits of PM2.5 by maximum likelihood; normality of the
  log-scale ridge residuals (the Gaussian-error assumption behind least squares on log PM2.5).
2 Information theory: mutual information of every input with log PM2.5, and with the residual of the
  weather-only model (information the fires carry beyond weather).
3 Error analysis: worst-predicted days and residuals binned by boundary layer and fire exposure.
Writes tables and figures to results/.
"""
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.feature_selection import mutual_info_regression
from common import load_smog_table, MET, STATIONS

out = Path("results")
plt.rcParams.update({"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "font.size": 9, "legend.frameon": False})
df, FIRE, PLACEBO = load_smog_table()
seasons = sorted(df.season.unique()); groups = df.season.values; y = df.log_pm25.values
P = pd.read_parquet(out / "loso_predictions.parquet")
FEATS = {"weather": MET, "weather+fires": MET + FIRE}

# 1. Maximum likelihood: which distribution for PM2.5, and are log residuals Gaussian? -----------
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

# 2. Mutual information --------------------------------------------------------------------------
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

# 3. Error analysis on LightGBM weather+fires held-out predictions -------------------------------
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
