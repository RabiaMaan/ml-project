"""Collect the key numbers from data/interim logs and results/ into results/SUMMARY.md for the report."""
from pathlib import Path
import numpy as np, pandas as pd, yaml

cfg = yaml.safe_load(open("config.yaml"))
R, I, E = Path("results"), Path("data/interim"), Path("results/eda")
md = ["# Pipeline and results summary", f"Transport wind level for sectors: {cfg.get('transport_wind_level')} hPa", ""]


def table(df, **kw):
    return df.to_markdown(**kw) + "\n"


def csv(name, **kw):
    return pd.read_csv(R / name, **kw)


md += ["## 1. Data processing logs (rows kept at each step)"]
for name in ("log_pm25", "log_fires", "log_met", "log_features", "log_merge"):
    s = pd.read_csv(I / f"{name}.csv", index_col=0).iloc[:, 0]
    md += [f"### {name}", table(s.to_frame("value"))]

md += ["## 2. Exploratory analysis", "Figures and tables are in results/eda/ (index: results/eda/EDA.md).",
       "### Record gaps per station", table(pd.read_csv(E / "record_gaps.csv", index_col=0)),
       "### Target skewness, raw vs log", table(pd.read_csv(E / "target_skewness.csv", index_col=0))]

df = pd.read_parquet("data/processed/station_day.parquet")
s0 = df[df.smog_season]
md += ["### Row counts per city",
       table(pd.DataFrame({"station_days_all_months": df.groupby("station").size(), "smog_season_rows": s0.groupby("station").size(),
                           "seasons_with_data": s0.groupby("station").season.nunique(), "days_over_150": (s0.pm25_mean > 150).groupby(s0.station).sum(),
                           "first_day": df.groupby("station").date.min().dt.date, "last_day": df.groupby("station").date.max().dt.date})),
       "### Smog-season rows per city and season", table(s0.groupby(["station", "season"]).size().unstack(0))]
md += ["### Station-days in the merged table (all months / smog-season Oct-Jan)"]
t = df.groupby(["station", "season"]).agg(all_days=("date", "size"), smog_days=("smog_season", "sum"),
                                          pm25_mean=("pm25_mean", "mean")).round(1)
md += [table(t)]
s = df[df.smog_season]
md += ["### Smog-season PM2.5 by station (µg/m³)",
       table(s.groupby("station").pm25_mean.describe()[["count", "mean", "50%", "max"]].round(1))]
md += ["### Lahore smog-season fire exposure by season (counts in 150 km ring, lag 0, 45° sector)",
       table(s[s.station == "Lahore"].groupby("season").agg(days=("date", "size"), pm25=("pm25_mean", "mean"),
             upwind=("fire_up_r150_l0_w45_n", "sum"), downwind=("fire_down_r150_l0_w45_n", "sum"),
             all_sectors=("fire_all_r150_l0_w45_n", "sum")).round(0))]

md += ["## 3. Model skill, leave-one-season-out",
       "Pooled over held-out seasons; target log PM2.5; µg/m³ columns after back-transform with Duan's smearing factor. "
       "Baselines: station climatology by week of season, and persistence (previous day's value).",
       table(csv("loso_scores_pooled.csv"), index=False)]
md += ["### Training vs held-out error (bias/variance check)", table(csv("loso_train_vs_test.csv"), index=False)]
T = csv("tuned_hyperparameters.csv")
hp = [c for c in T.columns if c not in ("features", "model", "season", "inner_rmse_log")]
T["params"] = T[hp].apply(lambda r: ", ".join(f"{k}={v:g}" for k, v in r.items() if pd.notna(v)), axis=1)
md += ["### Hyperparameters chosen by the inner season-blocked CV (per held-out season)",
       table(T.pivot_table(index=["features", "model"], columns="season", values="params", aggfunc="first"))]
lc = csv("learning_curve.csv").groupby("n_train_seasons")[["n_train_days", "rmse_train", "rmse_test"]].mean().round(3)
md += ["### Learning curve, LightGBM weather+fires (mean over held-out seasons)", table(lc)]
sc = csv("loso_scores_by_season.csv")
md += ["### R² (log scale) per held-out season, LightGBM and baselines",
       table(sc[sc.model.isin(["lgbm", "climatology", "persistence"])]
             .pivot_table(index="season", columns=["features", "model"], values="r2_log").round(3))]

A = csv("fire_share_three_estimators.csv")
A["cell"] = A.fire_share_pct.round(1).astype(str) + " [" + A.ci_lo.round(1).astype(str) + ", " + A.ci_hi.round(1).astype(str) + "]"
md += ["## 4. Fire-attributable share of smog-season PM2.5 (%), 95% weekly block bootstrap CI",
       table(A.pivot_table(index=["station", "season"], columns=["estimator", "model"], values="cell", aggfunc="first"))]
md += ["### Season-averaged share by station (mean over seasons)",
       table(A.groupby(["station", "estimator", "model"]).fire_share_pct.mean().round(1).unstack(["estimator", "model"]))]
W = csv("fire_share_worst20.csv")
md += ["### Worst 20 days per season: E1 share (%)",
       table(W.pivot_table(index=["station", "season"], columns="model", values="fire_share_pct").round(1))]

coef = csv("ridge_coefficients_standardised.csv", index_col=0).iloc[:, 0]
fc = coef[[c for c in coef.index if "fire_" in c and c.endswith("_n")]]
rows = []
for c in fc.index:
    p = c.replace("log_fire_", "").split("_")
    rows.append({"sector": p[0], "ring_km": int(p[1][1:]), "lag": int(p[2][1:]), "coef": round(fc[c], 3)})
V = csv("validity_tests.csv")
md += ["## 5. Validity tests with pre-specified pass/fail criteria (10_validity_tests.py)",
       "Ridge coefficients are per SD of log(1 + fires) on log PM2.5; intervals from a weekly block bootstrap (300 replicates). "
       "Placebo primary rule: downwind not significantly positive and upwind minus downwind above 0; two-sided rule also requires the downwind CI to include 0.",
       table(V[["test", "ring_km", "lag", "estimate_name", "estimate", "ci_lo", "ci_hi", "contrast_name", "contrast", "contrast_ci_lo", "contrast_ci_hi", "verdict", "verdict_two_sided"]], index=False)]
LRc = csv("lag_residual_correlation.csv")
md += ["### Weather-only residual vs fires by ring and lag (Pearson), Lahore",
       table(LRc[LRc.subset == "Lahore"].pivot_table(index="lag", columns="ring_km", values=["corr_resid_upwind", "corr_resid_downwind"]).round(3))]
md += ["## 6. Interpretation", "### Ridge standardised coefficients on fire counts: upwind vs downwind placebo, by ring and lag",
       table(pd.DataFrame(rows).pivot_table(index=["ring_km", "lag"], columns="sector", values="coef"))]
imp = csv("lgbm_shap_mean_abs.csv", index_col=0).iloc[:, 0]
md += ["### LightGBM mean |SHAP| top 15 (log PM2.5 units)", table(imp.head(15).round(3).to_frame("mean_abs_shap"))]

md += ["## 7. Diagnostics (09_diagnostics.py)"]
LR = csv("logistic_hazard_days.csv")
md += ["### Logistic regression: hazardous days (PM2.5 > 150 µg/m³), leave-one-season-out",
       table(LR[["features", "subset", "n", "positives", "auc", "average_precision", "log_loss", "brier", "recall@0.5", "f1@0.5"]], index=False)]
lc2 = csv("logistic_coefficients.csv")
md += ["Fire terms in the hazardous-day model (log-odds per standard deviation):",
       table(lc2[lc2.feature.str.contains("fire_")], index=False)]
ML = csv("mle_distribution_fit.csv")
md += ["### Maximum-likelihood fits to daily PM2.5: AIC by distribution (lower is better)",
       table(ML.pivot(index="subset", columns="distribution", values="aic").round(0))]
md += ["### Normality of ridge held-out residuals", table(csv("residual_normality.csv"), index=False)]
MI = csv("feature_relevance_mutual_information.csv")
md += ["### Mutual information with log PM2.5 and with the weather-only residual (bits), top 12", table(MI.head(12), index=False)]
GD = csv("gradient_descent_check.csv")
md += ["### Ridge by batch gradient descent vs closed form", table(GD[["iteration", "loss", "max_abs_diff_vs_closed_form"]], index=False),
       f"Closed-form objective {GD.loss_closed_form.iloc[0]:.6f}; alpha {GD.alpha.iloc[0]:g}; step size {GD.step_size.iloc[0]:.4f}."]
md += ["### Ten worst-predicted days (LightGBM weather+fires, held out)", table(csv("worst_predicted_days.csv").head(10), index=False)]
RB = csv("residuals_by_quintile.csv")
md += ["### Mean held-out residual by quintile of upwind fires (300 km ring, lag 1), Lahore",
       table(RB[(RB.variable == "fire_up_r300_l1_w45_n") & (RB.subset == "Lahore")].drop(columns=["variable", "subset"]), index=False)]

(R / "SUMMARY.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
