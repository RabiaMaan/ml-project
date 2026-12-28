"""Wind-identified fire share: the part of the fire effect that depends on which way the wind blows.

The zero-fire share of 07_attribution.py credits fires with everything their coefficients carry, including any
seasonal signal the fire columns share with winter weather. Here every upwind fire feature (count and radiative
power, three rings, lags 0-3) is entered next to its downwind twin in one ridge model. The downwind twin sees
the same fires, the same season and the same burning weeks, but no smoke from it can reach the monitor, so its
coefficient estimates what fires "do" without transport. The transport effect of a feature is taken as

    beta_upwind - beta_downwind        (raw scale, per unit of log1p)

following the upwind-minus-downwind design of Rangel and Vogl (2019) and Graff Zivin et al. (2020), and the
share is the zero-fire counterfactual computed with those contrasts only. It is a lower bound on the fire share:
smoke that lingers, recirculates or arrives from outside the 45-degree sector is not counted.

Three versions are reported:
  contrast       beta_up - beta_down, all rings and lags (the estimator fixed before running);
  conservative   beta_up - max(beta_down, 0): a negative downwind coefficient is not allowed to add to the share;
  upwind only    beta_up, no subtraction: what the same model would credit to fires without the placebo.
Coefficients come from the pooled model and, separately, from each city fitted alone. Intervals are a weekly
block bootstrap in which the model is REFITTED on every resample, so they include coefficient uncertainty.
A leave-one-season-out point estimate (coefficients from the other winters) is given as a check.
Writes results/final/wind_identified_share.csv.
"""
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.linear_model import Ridge
from common import load_smog_table, tuned_params, WEATHER, CAL, HW, NBOOT, STATIONS

out = Path("results/final"); out.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(17)
df, _, _ = load_smog_table()
pairs = [(f"fire_up_r{r}_l{k}_w{HW}_{v}", f"fire_down_r{r}_l{k}_w{HW}_{v}")
         for r in (50, 150, 300) for k in (0, 1, 2, 3) for v in ("n", "frp")]
for u, d in pairs:
    df["L" + u], df["L" + d] = np.log1p(df[u]), np.log1p(df[d])
UP, DOWN = ["L" + u for u, _ in pairs], ["L" + d for _, d in pairs]
alpha = tuned_params("ridge", sorted(df.season.unique())[0])["alpha"]
VERSIONS = ("contrast", "conservative", "upwind only")


def raw_coefs(X, y):
    """Ridge on standardised columns, coefficients returned per raw unit."""
    mu, sd = X.mean(0), X.std(0); sd[sd == 0] = 1.0
    return Ridge(alpha=alpha).fit((X - mu) / sd, y).coef_ / sd


def effects(g, base):
    """Per-version raw transport coefficients for the 24 upwind features, fitted on g."""
    b = raw_coefs(g[base + UP + DOWN].values, g.log_pm25.values)
    bu, bd = b[len(base):len(base) + len(UP)], b[len(base) + len(UP):]
    return {"contrast": bu - bd, "conservative": bu - np.maximum(bd, 0.0), "upwind only": bu}


def share(target, coef, pm):
    """Zero-fire share (%) of mean PM2.5 over the target days: 1 - sum(PM * exp(-delta)) / sum(PM)."""
    delta = target[UP].values @ coef
    return 100 * (1 - (pm * np.exp(-delta)).sum() / pm.sum())


rows = []
for fit_on in ("pooled", "city alone"):
    for st in STATIONS:
        g = df if fit_on == "pooled" else df[df.station == st]
        base = [c for c in WEATHER + CAL if fit_on == "pooled" or not c.startswith("st_")]
        tgt = g[g.station == st]
        pt = {v: share(tgt, c, tgt.pm25_mean.values) for v, c in effects(g, base).items()}
        # leave-one-season-out: coefficients from the other winters applied to the held-out winter
        num = {v: 0.0 for v in VERSIONS}; den = 0.0
        for s in sorted(tgt.season.unique()):
            te = tgt[tgt.season == s]
            for v, c in effects(g[g.season != s], base).items():
                num[v] += (te.pm25_mean.values * np.exp(-(te[UP].values @ c))).sum()
            den += te.pm25_mean.sum()
        loso = {v: 100 * (1 - num[v] / den) for v in VERSIONS}
        # weekly block bootstrap with refitting
        wk = {w: h for w, h in g.groupby("week")}; keys = list(wk)
        boot = {v: [] for v in VERSIONS}
        for _ in range(NBOOT):
            gb = pd.concat([wk[keys[i]] for i in rng.integers(0, len(keys), len(keys))])
            tb = gb[gb.station == st]
            for v, c in effects(gb, base).items():
                boot[v].append(share(tb, c, tb.pm25_mean.values))
        for v in VERSIONS:
            lo, hi = np.percentile(boot[v], [2.5, 97.5])
            rows.append({"coefficients": fit_on, "station": st, "version": v, "n": len(tgt), "share_pct": pt[v],
                         "lo": lo, "hi": hi, "share_loso_pct": loso[v], "interval_excludes_zero": bool(lo > 0 or hi < 0)})
    print(f"done {fit_on}", flush=True)
R = pd.DataFrame(rows).round(2); R.to_csv(out / "wind_identified_share.csv", index=False)
pd.set_option("display.width", 220)
print("\n=== Wind-identified fire share of smog-season PM2.5 (%), 95% weekly block bootstrap with refitting ===")
print(R.to_string(index=False))
