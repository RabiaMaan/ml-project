"""Out-of-season test: does upwind burning raise PM2.5 when winter stagnation is absent?

In the smog season (Oct-Jan) rice-residue fires, shallow boundary layers and the calendar peak together, so the
fire effect cannot be told apart from the season by refitting models on those months. Punjab burns a second crop
residue, wheat stubble, in April-May, when the boundary layer is two to four times deeper and there is no winter
inversion. The same features and the same analysis are run on those months:

  1. held-out skill without and with fires, leave-one-year-out, hyperparameters tuned by year-blocked inner CV;
  2. zero-fire counterfactual share with a weekly block bootstrap interval;
  3. ridge coefficients of upwind fires and of the downwind placebo (150-300 km and 50-150 km rings, lags 0-1),
     estimated with identical code on the spring and on the smog-season table, so the two can be read side by side.

If fires act on PM2.5 by transport, the upwind coefficient should stay positive and above its downwind placebo
in spring. If the smog-season coefficient was the season in disguise, it should vanish.
Writes results/final/spring_skill_share.csv and results/final/spring_placebo.csv.
"""
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.metrics import r2_score
from common import load_table, load_smog_table, make, tune, tuned_params, WEATHER, CAL, HW, NBOOT, STATIONS

out = Path("results/final"); out.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(14)
SPRING = [4, 5]

sp, FIRE, PLACEBO = load_table(months=SPRING)
sp["year"] = sp.date.dt.year
sp["day_of_season"] = (sp.date - pd.to_datetime(sp.year.astype(str) + "-04-01")).dt.days   # days since 1 April
sm, _, _ = load_smog_table()
col = lambda sec, r, k: f"log_fire_{sec}_r{r}_l{k}_w{HW}_n"

# Context: how different is spring from the smog season? -------------------------------------------
ctx = []
for name, t in (("spring (Apr-May)", sp), ("smog season (Oct-Jan)", sm)):
    for st, g in t.groupby("station"):
        ctx.append({"period": name, "station": st, "days": len(g), "pm25": g.pm25_mean.mean(), "blh_mean_m": g.blh_mean.mean(),
                    "upwind_300km_per_day": g[f"fire_up_r300_l0_w{HW}_n"].mean(),
                    "days_with_upwind_fire_pct": 100 * (g[f"fire_up_r300_l0_w{HW}_n"] > 0).mean()})
ctx = pd.DataFrame(ctx).round(1)
pd.set_option("display.width", 220)
print("=== Spring against the smog season ===\n", ctx.to_string(index=False))

# 1-2. Leave-one-year-out skill and zero-fire share ------------------------------------------------
y = sp.log_pm25.values; years = sp.year.values
Xw = sp[WEATHER + CAL].values; Xf = sp[WEATHER + CAL + FIRE].values
X0 = Xf.copy(); X0[:, -len(FIRE):] = 0.0
held = [v for v in np.unique(years) if (years == v).sum() >= 30]


def block_ci(frame, stat):
    """Weekly block bootstrap of stat(frame) -> (lo, hi)."""
    groups = [g for _, g in frame.groupby("week")]
    vals = [stat(pd.concat([groups[i] for i in rng.integers(0, len(groups), len(groups))])) for _ in range(NBOOT)]
    return np.nanpercentile(vals, [2.5, 97.5])


share = lambda g: 100 * (1 - np.exp(g.f0).sum() / np.exp(g.f).sum())
rows = []
for mname in ("ridge", "lgbm"):
    P = pd.DataFrame({"station": sp.station, "week": sp.week, "year": years, "y": y, "w": np.nan, "f": np.nan, "f0": np.nan})
    for v in held:
        tr, te = years != v, years == v
        pw, _ = tune(mname, Xw[tr], y[tr], years[tr]); pf, _ = tune(mname, Xf[tr], y[tr], years[tr])
        P.loc[te, "w"] = make(mname, pw).fit(Xw[tr], y[tr]).predict(Xw[te])
        m = make(mname, pf).fit(Xf[tr], y[tr])
        P.loc[te, "f"], P.loc[te, "f0"] = m.predict(Xf[te]), m.predict(X0[te])
    P = P.dropna(subset=["f"])
    for st, g in [("all", P)] + list(P.groupby("station")):
        lo, hi = block_ci(g, share)
        dlo, dhi = block_ci(g, lambda h: r2_score(h.y, h.f) - r2_score(h.y, h.w))
        rows.append({"model": mname, "station": st, "n": len(g), "r2_weather": r2_score(g.y, g.w), "r2_fires": r2_score(g.y, g.f),
                     "r2_gain": r2_score(g.y, g.f) - r2_score(g.y, g.w), "r2_gain_lo": dlo, "r2_gain_hi": dhi,
                     "share_pct": share(g), "share_lo": lo, "share_hi": hi})
    print(f"done {mname}", flush=True)
S = pd.DataFrame(rows).round(3); S.to_csv(out / "spring_skill_share.csv", index=False)
print("\n=== Spring (Apr-May), leave-one-year-out: skill without / with fires and zero-fire share ===")
print(S.to_string(index=False))

# 3. Upwind and downwind-placebo coefficients, same code on both periods ---------------------------
prow = []
for period, t, alpha in (("spring", sp, tune("ridge", Xf, y, years)[0]),
                         ("smog", sm, tuned_params("ridge", sorted(sm.season.unique())[0]))):
    for subset in ("all", "Lahore"):
        g = t if subset == "all" else t[t.station == "Lahore"]
        base = [c for c in WEATHER + CAL if subset == "all" or not c.startswith("st_")]
        names = FIRE + PLACEBO
        X = g[base + names].values; yy = g.log_pm25.values; weeks = g.week.values; uw = np.unique(weeks)
        by_week = {w: np.flatnonzero(weeks == w) for w in uw}
        fit = lambda ix: make("ridge", alpha).fit(X[ix], yy[ix])[-1].coef_[len(base):]     # per SD of log1p count
        pt = pd.Series(fit(np.arange(len(yy))), index=names)
        boot = pd.DataFrame([fit(np.concatenate([by_week[w] for w in rng.choice(uw, size=len(uw), replace=True)]))
                             for _ in range(NBOOT)], columns=names)
        for r in (50, 150, 300):
            for k in (0, 1):
                u, d = col("up", r, k), col("down", r, k)
                ulo, uhi = np.percentile(boot[u], [2.5, 97.5]); dlo, dhi = np.percentile(boot[d], [2.5, 97.5])
                lo, hi = np.percentile(boot[u] - boot[d], [2.5, 97.5])
                prow.append({"period": period, "subset": subset, "n": len(g), "ring_km": r, "lag": k,
                             "upwind": pt[u], "upwind_lo": ulo, "upwind_hi": uhi, "downwind": pt[d], "downwind_lo": dlo,
                             "downwind_hi": dhi, "contrast": pt[u] - pt[d], "contrast_lo": lo, "contrast_hi": hi,
                             "verdict": "PASS" if (dlo <= 0 and lo > 0) else "FAIL"})
        # all upwind count coefficients summed against all downwind ones: one number per period
        ups = [c for c in FIRE if c.endswith("_n")]
        lo, hi = np.percentile(boot[ups].sum(1) - boot[PLACEBO].sum(1), [2.5, 97.5])
        ulo, uhi = np.percentile(boot[ups].sum(1), [2.5, 97.5]); dlo, dhi = np.percentile(boot[PLACEBO].sum(1), [2.5, 97.5])
        prow.append({"period": period, "subset": subset, "n": len(g), "ring_km": 0, "lag": -1,
                     "upwind": pt[ups].sum(), "upwind_lo": ulo, "upwind_hi": uhi, "downwind": pt[PLACEBO].sum(),
                     "downwind_lo": dlo, "downwind_hi": dhi, "contrast": pt[ups].sum() - pt[PLACEBO].sum(),
                     "contrast_lo": lo, "contrast_hi": hi, "verdict": "PASS" if (dlo <= 0 and lo > 0) else "FAIL"})
Pl = pd.DataFrame(prow).round(4); Pl.to_csv(out / "spring_placebo.csv", index=False)
ctx.to_csv(out / "spring_context.csv", index=False)
print("\n=== Ridge coefficients per SD of log fire count: upwind, downwind placebo, contrast ===")
print("(ring_km 0, lag -1 = sum over all rings and lags)")
print(Pl[Pl.ring_km.isin([0, 150, 300])].to_string(index=False))
