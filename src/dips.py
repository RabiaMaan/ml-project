"""Implausible-dip rule for daily PM2.5 (shared by 05_merge.py and 00b_quality_checks.py).

A monitor fault shows as a short run of near-zero days inside the smog season, next to days above 100 ug/m3,
with no rain to explain the drop. A real washout has rain. The rule: a run of at most max_run_days consecutive
days in `months` with pm25_mean < max_value, that starts with an abrupt collapse (the day before the run exceeds neighbour_min; what follows the run may
be a recovery or a gap in the record), with rain over the run plus the day before below rain_max_mm. A gradual
decline under strong wind, as Karachi shows in October 2021, is not flagged.
"""
import numpy as np, pandas as pd


def implausible_dips(daily, rule):
    """daily: columns station, date, pm25_mean and rain_mm. Returns a list of (station, Timestamp)."""
    bad = []
    for st, g in daily.groupby("station"):
        g = g.set_index("date").sort_index()
        idx = pd.date_range(g.index.min(), g.index.max())
        s, rain = g.pm25_mean.reindex(idx), g.rain_mm.reindex(idx)
        low = (s < rule["max_value"]) & s.index.month.isin(rule["months"])
        run = (low != low.shift()).cumsum()
        for _, days in s[low].groupby(run[low]).groups.items():
            days = pd.DatetimeIndex(days)
            if len(days) > rule["max_run_days"]:
                continue
            before = days[0] - pd.Timedelta(days=1)
            hi_before = s.get(before, np.nan) > rule["neighbour_min"]
            wet = np.nansum([rain.get(d, 0.0) for d in [before, *days]]) >= rule["rain_max_mm"]
            if hi_before and not wet:
                bad += [(st, d) for d in days]
    return bad
