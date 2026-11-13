"""Pre-specified pass/fail criteria for the validity checks.

The synopsis promised a downwind placebo, a lag test and a control city but did not say what would count
as passing. The criteria below are fixed here, before looking at the outcome of any single run, and every
verdict is evaluated with a weekly block bootstrap (station-week blocks) so a PASS means the interval, not
just the point estimate, satisfies the rule.

Coefficients are from ridge on log PM2.5 with weather + upwind + downwind fire features (standardised inputs,
penalty chosen in 06_models.py), so a coefficient is the change in log PM2.5 per standard deviation of
log(1 + fire count). Shares are the E1 zero-fire counterfactual from 07_attribution.py (LightGBM).

P  Placebo, per ring and lag 0-1 : primary (one-sided) rule: downwind coefficient is NOT significantly positive
                                   (95% CI lower bound <= 0) AND (upwind - downwind) 95% CI lies above 0. A positive
                                   downwind effect is the failure the placebo is built to catch (fires standing in for
                                   the calendar); a negative one means downwind fires act as a wind-direction proxy,
                                   which is reported but is not that failure. The stricter two-sided rule (downwind CI
                                   must include 0) is reported alongside as verdict_two_sided.
L  Lag decay, per ring           : upwind (lag0 + lag1) - (lag2 + lag3) 95% CI lies above 0.
C  Control city (Karachi)        : season-mean E1 share below 5 points  AND  at least half of the per-season
                                   95% CIs include 0.
G  Distance gradient             : Lahore season-mean share exceeds both Islamabad's and Peshawar's.
S  Skill                         : adding upwind fires does not worsen pooled held-out RMSE (log) for any model.
Writes results/validity_tests.csv and results/lag_residual_correlation.csv.
"""
from pathlib import Path
import numpy as np, pandas as pd
from common import load_smog_table, make, tuned_params, MET, HW, NBOOT

out = Path("results"); B = NBOOT; rng = np.random.default_rng(1)
CONTROL_MAX_SHARE, CONTROL_MIN_FRAC_CI0 = 5.0, 0.5

df, FIRE, PLACEBO = load_smog_table()
seasons = sorted(df.season.unique())
COLS = MET + FIRE + PLACEBO
params = tuned_params("ridge", seasons[0], features="weather+fires")   # same penalty as the main ridge model
X, y = df[COLS].values, df.log_pm25.values
weeks = df.week.values; uw = np.unique(weeks); by_week = {w: np.flatnonzero(weeks == w) for w in uw}


def fit(ix):
    return make("ridge", params).fit(X[ix], y[ix])[-1].coef_


pt = pd.Series(fit(np.arange(len(df))), index=COLS)
boot = np.empty((B, len(COLS)))
for b in range(B):
    pick = rng.choice(uw, size=len(uw), replace=True)
    boot[b] = fit(np.concatenate([by_week[w] for w in pick]))
C = pd.DataFrame(boot, columns=COLS)
ci = lambda s: tuple(np.percentile(s, [2.5, 97.5]))
col = lambda sec, r, k: f"log_fire_{sec}_r{r}_l{k}_w{HW}_n"
coef_rows = []
for sec in ("up", "down"):
    for r in (50, 150, 300):
        for k in range(4):
            lo, hi = ci(C[col(sec, r, k)])
            coef_rows.append({"sector": sec, "ring_km": r, "lag": k, "coef": pt[col(sec, r, k)], "ci_lo": lo, "ci_hi": hi})
pd.DataFrame(coef_rows).round(4).to_csv(out / "ridge_fire_coefficients_ci.csv", index=False)

rows = []
for r in (50, 150, 300):
    for k in (0, 1):
        u, d = col("up", r, k), col("down", r, k)
        lo, hi = ci(C[d]); dlo, dhi = ci(C[u] - C[d])
        rows.append({"test": "P placebo", "ring_km": r, "lag": str(k), "estimate_name": "downwind coef",
                     "estimate": pt[d], "ci_lo": lo, "ci_hi": hi, "contrast_name": "upwind - downwind",
                     "contrast": pt[u] - pt[d], "contrast_ci_lo": dlo, "contrast_ci_hi": dhi,
                     "criterion": "downwind not significantly positive and contrast CI > 0",
                     "verdict": "PASS" if (lo <= 0 and dlo > 0) else "FAIL",
                     "verdict_two_sided": "PASS" if (lo <= 0 <= hi and dlo > 0) else "FAIL"})
    early = C[col("up", r, 0)] + C[col("up", r, 1)]; late = C[col("up", r, 2)] + C[col("up", r, 3)]
    elo, ehi = ci(early); dlo, dhi = ci(early - late)
    rows.append({"test": "L lag decay", "ring_km": r, "lag": "0+1 vs 2+3", "estimate_name": "upwind lag0+lag1 coef",
                 "estimate": float(early.mean()), "ci_lo": elo, "ci_hi": ehi, "contrast_name": "(lag0+lag1) - (lag2+lag3)",
                 "contrast": float((early - late).mean()), "contrast_ci_lo": dlo, "contrast_ci_hi": dhi,
                 "criterion": "contrast CI > 0", "verdict": "PASS" if dlo > 0 else "FAIL"})

A = pd.read_csv(out / "fire_share_three_estimators.csv")
E1 = A[(A.estimator.str.startswith("E1")) & (A.model == "lgbm")]
mean_share = E1.groupby("station").apply(lambda g: np.average(g.fire_share_pct, weights=g.n_days))
k = E1[E1.station == "Karachi"]; frac0 = float(((k.ci_lo <= 0) & (k.ci_hi >= 0)).mean())
rows.append({"test": "C control city", "ring_km": "", "lag": "", "estimate_name": "Karachi season-mean E1 share (%)",
             "estimate": mean_share["Karachi"], "ci_lo": k.ci_lo.min(), "ci_hi": k.ci_hi.max(),
             "contrast_name": "fraction of seasons whose CI includes 0", "contrast": frac0,
             "contrast_ci_lo": np.nan, "contrast_ci_hi": np.nan,
             "criterion": f"share < {CONTROL_MAX_SHARE:g} and fraction >= {CONTROL_MIN_FRAC_CI0:g}",
             "verdict": "PASS" if (mean_share["Karachi"] < CONTROL_MAX_SHARE and frac0 >= CONTROL_MIN_FRAC_CI0) else "FAIL"})
rows.append({"test": "G distance gradient", "ring_km": "", "lag": "", "estimate_name": "Lahore season-mean E1 share (%)",
             "estimate": mean_share["Lahore"], "ci_lo": np.nan, "ci_hi": np.nan,
             "contrast_name": "max(Islamabad, Peshawar) share (%)", "contrast": max(mean_share["Islamabad"], mean_share["Peshawar"]),
             "contrast_ci_lo": np.nan, "contrast_ci_hi": np.nan, "criterion": "Lahore > both",
             "verdict": "PASS" if mean_share["Lahore"] > max(mean_share["Islamabad"], mean_share["Peshawar"]) else "FAIL"})
S = pd.read_csv(out / "loso_scores_pooled.csv").set_index(["features", "model"]).rmse_log
worst = max(S[("weather+fires", m)] - S[("weather", m)] for m in ("ridge", "rf", "lgbm"))
rows.append({"test": "S skill", "ring_km": "", "lag": "", "estimate_name": "largest RMSE(log) change from adding fires",
             "estimate": worst, "ci_lo": np.nan, "ci_hi": np.nan, "contrast_name": "", "contrast": np.nan,
             "contrast_ci_lo": np.nan, "contrast_ci_hi": np.nan, "criterion": "change <= 0.005",
             "verdict": "PASS" if worst <= 0.005 else "FAIL"})

V = pd.DataFrame(rows).round(4); V.to_csv(out / "validity_tests.csv", index=False)
pd.set_option("display.width", 200)
print("=== Validity tests with pre-specified criteria ===")
print(V[["test", "ring_km", "lag", "estimate_name", "estimate", "ci_lo", "ci_hi", "contrast", "contrast_ci_lo", "contrast_ci_hi", "verdict", "verdict_two_sided"]].to_string(index=False))

# Descriptive lag profile: correlation of the weather-only residual with upwind fires, by ring and lag
P = pd.read_parquet(out / "loso_predictions.parquet")
w = P[(P.features == "weather") & (P.model == "lgbm")].dropna(subset=["pred"])
w = w.assign(resid=w.y - w.pred)[["station", "date", "resid"]].merge(df, on=["station", "date"])
rows = []
for name, g in (("all", w), ("Lahore", w[w.station == "Lahore"])):
    for r in (50, 150, 300):
        for k in range(4):
            rows.append({"subset": name, "ring_km": r, "lag": k, "n": len(g),
                         "corr_resid_upwind": g.resid.corr(g[col("up", r, k)]), "corr_resid_downwind": g.resid.corr(g[col("down", r, k)])})
LR = pd.DataFrame(rows).round(3); LR.to_csv(out / "lag_residual_correlation.csv", index=False)
print("\n=== Weather-only residual vs fires (Pearson), Lahore ===")
print(LR[LR.subset == "Lahore"].pivot_table(index="lag", columns="ring_km", values=["corr_resid_upwind", "corr_resid_downwind"]).to_string())
