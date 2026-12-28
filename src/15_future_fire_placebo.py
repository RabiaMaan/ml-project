"""Future-fire placebo: fires that have not happened yet cannot raise today's PM2.5.

Burning and winter stagnation share a season, so a fire coefficient may only be reading the calendar. Fires on
the days AFTER the measurement share that season and the same day-to-day persistence, but cannot have sent any
smoke. Following the falsification test of Graff Zivin et al. (2020), the upwind and downwind counts of days
t+1..t+3 (the lag-0 features of those later days) are added to the ridge model next to the real features of
days t..t-3. If the lag coefficients measure transport, the lead coefficients should be zero; if they measure
the season, leads and lags should look alike.

Pass criterion, fixed before running: in the 150-300 km ring, where the main analysis found its signal, the
95% weekly-block-bootstrap interval of every upwind lead coefficient (leads 1-3) includes zero.
Writes results/final/future_fire_placebo.csv.
"""
from pathlib import Path
import numpy as np, pandas as pd
from common import load_smog_table, make, tuned_params, WEATHER, CAL, HW, NBOOT

out = Path("results/final"); out.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(15)
LEADS, RINGS = (1, 2, 3), (50, 150, 300)

df, FIRE, PLACEBO = load_smog_table()
# lead k of day t = the lag-0 feature of day t+k (its own wind defines the sector), from the full-year table
ff = pd.read_parquet("data/interim/fire_features.parquet")
lead_cols = []
for k in LEADS:
    sh = ff[["station", "date"] + [f"fire_{s}_r{r}_l0_w{HW}_n" for s in ("up", "down") for r in RINGS]].copy()
    sh["date"] = sh.date - pd.Timedelta(days=k)
    ren = {f"fire_{s}_r{r}_l0_w{HW}_n": f"log_fire_{s}_r{r}_f{k}_w{HW}_n" for s in ("up", "down") for r in RINGS}
    sh = sh.rename(columns=ren)
    sh[list(ren.values())] = np.log1p(sh[list(ren.values())])
    df = df.merge(sh, on=["station", "date"], how="left"); lead_cols += list(ren.values())
n0 = len(df); df = df.dropna(subset=lead_cols).reset_index(drop=True)
print(f"station-days with complete lead features: {len(df)} of {n0}")

lag = lambda s, r, k: f"log_fire_{s}_r{r}_l{k}_w{HW}_n"
lead = lambda s, r, k: f"log_fire_{s}_r{r}_f{k}_w{HW}_n"
print("correlation of today's upwind count with the count k days ahead (150-300 km, Lahore):",
      {k: round(df[df.station == "Lahore"][[lag("up", 300, 0), lead("up", 300, k)]].corr().iloc[0, 1], 2) for k in LEADS})

alpha = tuned_params("ridge", sorted(df.season.unique())[0])
rows = []
for subset in ("all", "Lahore"):
    g = df if subset == "all" else df[df.station == "Lahore"]
    base = [c for c in WEATHER + CAL if subset == "all" or not c.startswith("st_")]
    names = FIRE + PLACEBO + lead_cols
    X = g[base + names].values; y = g.log_pm25.values; weeks = g.week.values; uw = np.unique(weeks)
    by_week = {w: np.flatnonzero(weeks == w) for w in uw}
    fit = lambda ix: make("ridge", alpha).fit(X[ix], y[ix])[-1].coef_[len(base):]          # per SD of log1p count
    pt = pd.Series(fit(np.arange(len(y))), index=names)
    boot = pd.DataFrame([fit(np.concatenate([by_week[w] for w in rng.choice(uw, size=len(uw), replace=True)]))
                         for _ in range(NBOOT)], columns=names)
    for r in RINGS:
        for when, k, u, d in [("lag", k, lag("up", r, k), lag("down", r, k)) for k in (1, 0)] + \
                             [("lead", k, lead("up", r, k), lead("down", r, k)) for k in LEADS]:
            ulo, uhi = np.percentile(boot[u], [2.5, 97.5]); lo, hi = np.percentile(boot[u] - boot[d], [2.5, 97.5])
            rows.append({"subset": subset, "n": len(g), "ring_km": r, "day": f"t{'-' if when == 'lag' else '+'}{k}" if k else "t",
                         "kind": when, "upwind": pt[u], "upwind_lo": ulo, "upwind_hi": uhi,
                         "contrast": pt[u] - pt[d], "contrast_lo": lo, "contrast_hi": hi,
                         "upwind_differs_from_zero": bool(ulo > 0 or uhi < 0)})
    # one summary per ring: mean of the real coefficients (t, t-1) against mean of the future ones (t+1..t+3)
    for r in RINGS:
        real = boot[[lag("up", r, 0), lag("up", r, 1)]].mean(1); fut = boot[[lead("up", r, k) for k in LEADS]].mean(1)
        p_real = pt[[lag("up", r, 0), lag("up", r, 1)]].mean(); p_fut = pt[[lead("up", r, k) for k in LEADS]].mean()
        rlo, rhi = np.percentile(real, [2.5, 97.5]); flo, fhi = np.percentile(fut, [2.5, 97.5])
        dlo, dhi = np.percentile(real - fut, [2.5, 97.5])
        rows.append({"subset": subset, "n": len(g), "ring_km": r, "day": "mean(t,t-1) vs mean(t+1..t+3)", "kind": "summary",
                     "upwind": p_real, "upwind_lo": rlo, "upwind_hi": rhi, "contrast": p_real - p_fut,
                     "contrast_lo": dlo, "contrast_hi": dhi, "upwind_differs_from_zero": bool(rlo > 0 or rhi < 0),
                     "future_mean": p_fut, "future_lo": flo, "future_hi": fhi})
R = pd.DataFrame(rows).round(4); R.to_csv(out / "future_fire_placebo.csv", index=False)
pd.set_option("display.width", 220)
print("\n=== Upwind coefficient by day relative to the measurement (per SD of log count); contrast = upwind - downwind ===")
print(R[(R.kind != "summary") & (R.ring_km == 300)].drop(columns=["future_mean", "future_lo", "future_hi"]).to_string(index=False))
print("\n=== Real days (t, t-1) against future days (t+1..t+3); contrast = real - future ===")
print(R[R.kind == "summary"].drop(columns=["day", "kind"]).to_string(index=False))
for subset in ("all", "Lahore"):
    q = R[(R.subset == subset) & (R.ring_km == 300) & (R.kind == "lead")]
    print(f"\nFuture-fire placebo, 150-300 km, {subset}: {'PASS' if not q.upwind_differs_from_zero.any() else 'FAIL'} "
          f"({int(q.upwind_differs_from_zero.sum())} of {len(q)} lead coefficients differ from zero)")
