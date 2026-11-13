"""Data-quality audit of the cleaned inputs: outliers, stuck sensors, implausible dips, range violations.

Reads the raw hourly PM2.5 files (same parsing as 01_pm25.py), the daily PM2.5, weather and fire tables, and
writes results/data_quality_checks.csv (one row per check with the count found) and
results/data_quality_flagged_days.csv (the station-days flagged by the daily checks).
Nothing is removed here; 05_merge.py applies the implausible-dip rule from config.yaml.
"""
from pathlib import Path
import numpy as np, pandas as pd, yaml
from dips import implausible_dips

cfg = yaml.safe_load(open("config.yaml")); out = Path("results"); out.mkdir(exist_ok=True)
ALIASES = {"site": "Site", "date (lt)": "Date (LT)", "raw conc.": "Raw Conc.", "raw conc": "Raw Conc.", "qc name": "QC Name"}
frames = []
for f in sorted(Path("data/raw/airnow").glob("*.csv")):
    df = pd.read_csv(f); df.columns = [ALIASES.get(c.strip().lower(), c.strip()) for c in df.columns]
    frames.append(df[["Site", "Date (LT)", "Raw Conc.", "QC Name"]])
h = pd.concat(frames, ignore_index=True)
h["station"] = h.Site.str.strip(); h["time"] = pd.to_datetime(h["Date (LT)"], format="%Y-%m-%d %I:%M %p", errors="coerce")
h["pm25"] = pd.to_numeric(h["Raw Conc."], errors="coerce"); h["qc"] = h["QC Name"].str.strip()
h = h[h.time.between(cfg["period"]["start"], pd.Timestamp(cfg["period"]["end"]) + pd.Timedelta(days=1), inclusive="left")]
checks = []
add = lambda layer, check, n, note="": checks.append({"layer": layer, "check": check, "count": int(n), "note": note})

# Hourly PM2.5 ------------------------------------------------------------------------------------
add("PM2.5 hourly", "rows with QC flag other than Valid", (h.qc != "Valid").sum(), "removed by 01_pm25.py")
v = h[h.qc == "Valid"].copy()
add("PM2.5 hourly", "negative values", (v.pm25 < 0).sum(), "removed by the 0-1500 range rule")
add("PM2.5 hourly", "values above 1500", (v.pm25 > 1500).sum(), "removed by the 0-1500 range rule")
add("PM2.5 hourly", "exact zeros", (v.pm25 == 0).sum(), "kept; a true zero is implausible but rare")
add("PM2.5 hourly", "duplicate station-hours", v.duplicated(["station", "time"]).sum(), "removed by 01_pm25.py")
v = v[(v.pm25 >= 0) & (v.pm25 <= 1500)].drop_duplicates(["station", "time"]).sort_values(["station", "time"])
v["jump"] = v.groupby("station").pm25.diff().abs()
add("PM2.5 hourly", "hour-to-hour jumps above 500 ug/m3", (v.jump > 500).sum(), "kept; checked against the daily rules below")
run_id = (v.pm25 != v.groupby("station").pm25.shift()).cumsum()
runs = v.groupby(["station", run_id]).agg(n=("pm25", "size"), val=("pm25", "first"), start=("time", "first"))
stuck = runs[(runs.n >= 6) & (runs.val > 0)]
stuck_days = set(zip(stuck.index.get_level_values(0), stuck.start.dt.normalize()))
add("PM2.5 hourly", "runs of 6+ identical consecutive non-zero values (stuck sensor)", len(stuck), "; ".join(f"{a} {b.date()}" for a, b in sorted(stuck_days)))
jump_days = v.loc[v.jump > 500, ["station", "time"]].assign(day=lambda x: x.time.dt.normalize()).drop_duplicates(["station", "day"])
add("PM2.5 hourly", "days containing an hour-to-hour jump above 500 ug/m3", len(jump_days), "; ".join(f"{r.station} {r.day.date()}" for r in jump_days.itertuples()))

# Daily PM2.5 ------------------------------------------------------------------------------------
d = pd.read_parquet("data/interim/pm25_daily.parquet").merge(pd.read_parquet("data/interim/met_daily.parquet")[["station", "date", "rain_mm"]], on=["station", "date"], how="left").sort_values(["station", "date"])
flags = []
dips = set(implausible_dips(d, cfg["pm25"]["implausible_dip"]))
for st, g in d.groupby("station"):
    g = g.set_index("date").reindex(pd.date_range(g.date.min(), g.date.max()))
    prev, nxt = g.pm25_mean.shift(1), g.pm25_mean.shift(-1)
    spike = (g.pm25_mean > 5 * prev) & (g.pm25_mean > 5 * nxt) & (g.pm25_mean > 150)
    extreme = g.pm25_mean > 600
    isdip = pd.Series([(st, day) in dips for day in g.index], index=g.index)
    for name, m in (("implausible dip run (<20 for <=5 days next to a day >100, no rain, Oct-Jan)", isdip),
                    ("one-day spike >5x both neighbours", spike), ("daily mean above 600", extreme)):
        for day in g.index[m.fillna(False)]:
            flags.append({"station": st, "date": day.date(), "flag": name, "pm25_mean": round(g.pm25_mean[day], 1),
                          "prev_day": round(prev[day], 1) if pd.notna(prev[day]) else np.nan, "next_day": round(nxt[day], 1) if pd.notna(nxt[day]) else np.nan,
                          "n_hours": g.n_hours[day], "pm25_max": round(g.pm25_max[day], 1)})
F = pd.DataFrame(flags).sort_values(["flag", "station", "date"]) if flags else pd.DataFrame(columns=["station", "date", "flag"])
for name, g in F.groupby("flag"):
    add("PM2.5 daily", name, len(g), "; ".join(f"{r.station} {r.date}" for r in g.itertuples()) if len(g) <= 8 else f"{len(g)} days, see flagged list")
add("PM2.5 daily", "days with 18-23 valid hours (kept, mean of available hours)", (d.n_hours < 24).sum())
add("PM2.5 daily", "days removed by the implausible-dip rule in 05_merge.py", len(dips), "; ".join(f"{a} {b.date()}" for a, b in sorted(dips)))

# Weather ---------------------------------------------------------------------------------------
m = pd.read_parquet("data/interim/met_daily.parquet")
add("weather", "relative humidity outside 0-105%", ((m.rh < 0) | (m.rh > 105)).sum())
add("weather", "boundary layer height <= 0 or > 5000 m", ((m.blh_mean <= 0) | (m.blh_mean > 5000)).sum())
add("weather", "10 m wind speed above 25 m/s", (m.ws10 > 25).sum())
add("weather", "2 m temperature outside -10 to 50 C", ((m.t2m < -10) | (m.t2m > 50)).sum())
add("weather", "negative rain", (m.rain_mm < 0).sum())
add("weather", "missing station-days inside the period", int(len(pd.date_range(cfg["period"]["start"], cfg["period"]["end"])) * len(cfg["stations"]) - len(m)), "2 per station, the first and last UTC-shifted days")

# Fires -----------------------------------------------------------------------------------------
fr = pd.read_parquet("data/interim/fires_crop.parquet"); b = cfg["bbox"]
add("fires", "FRP <= 0", (fr.frp <= 0).sum())
add("fires", "FRP above 1000 MW", (fr.frp > 1000).sum(), "kept; large but physical for stubble fires")
add("fires", "duplicate detections (same point, same acquisition)", fr.duplicated(["latitude", "longitude", "date", "frp"]).sum())
add("fires", "outside the bounding box", (~fr.latitude.between(b["south"], b["north"]) | ~fr.longitude.between(b["west"], b["east"])).sum())

C = pd.DataFrame(checks); C.to_csv(out / "data_quality_checks.csv", index=False)
F.to_csv(out / "data_quality_flagged_days.csv", index=False)
pd.set_option("display.width", 200); pd.set_option("display.max_colwidth", 120)
print(C.to_string(index=False)); print(); print(F.to_string(index=False) if len(F) else "no daily flags")
