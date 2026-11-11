"""Hourly AirNow embassy CSVs -> daily PM2.5 per station."""
from pathlib import Path
import pandas as pd, yaml

cfg = yaml.safe_load(open("config.yaml"))
raw, out = Path("data/raw/airnow"), Path("data/interim")
out.mkdir(parents=True, exist_ok=True)

# header names vary slightly between years; map known variants to one name
ALIASES = {"site": "Site", "date (lt)": "Date (LT)", "raw conc.": "Raw Conc.",
           "raw conc": "Raw Conc.", "qc name": "QC Name"}
NEED = ["Site", "Date (LT)", "Raw Conc.", "QC Name"]

frames = []
for f in sorted(raw.glob("*.csv")):
    df = pd.read_csv(f)
    df.columns = [ALIASES.get(c.strip().lower(), c.strip()) for c in df.columns]
    missing = [c for c in NEED if c not in df.columns]
    if missing:
        raise SystemExit(f"{f.name}: missing columns {missing}; has {list(df.columns)}")
    df = df[NEED].copy()
    df["file"] = f.name
    frames.append(df)
h = pd.concat(frames, ignore_index=True)
h["Site"] = h["Site"].str.strip()
h["time"] = pd.to_datetime(h["Date (LT)"], format="%Y-%m-%d %I:%M %p", errors="coerce")   # already local time (PKT)
h["pm25"] = pd.to_numeric(h["Raw Conc."], errors="coerce")       # Raw, not NowCast

unknown = sorted(set(h.Site) - set(cfg["stations"]))
if unknown:
    print("WARNING: Site values not in config.yaml stations:", unknown)

log = {"hourly_rows": len(h)}
end = pd.Timestamp(cfg["period"]["end"]) + pd.Timedelta(days=1)
h = h[h.time.between(cfg["period"]["start"], end, inclusive="left")]
log["in_period"] = len(h)
h = h[h["QC Name"].str.strip() == "Valid"]
log["after_qc_valid"] = len(h)
bad = (h.pm25 < cfg["pm25"]["min"]) | (h.pm25 > cfg["pm25"]["max"]) | h.pm25.isna() | h.time.isna()
log["out_of_range_removed"] = int(bad.sum())
h = h[~bad].drop_duplicates(["Site", "time"])
log["after_dedup"] = len(h)

h["date"] = h.time.dt.normalize()
d = h.groupby(["Site", "date"]).agg(pm25_mean=("pm25", "mean"),
                                    pm25_max=("pm25", "max"),
                                    n_hours=("pm25", "size"))
night = h[h.time.dt.hour.between(1, 8)]
d["pm25_night"] = night.groupby(["Site", "date"]).pm25.mean()
d = d.reset_index().rename(columns={"Site": "station"})

log["days_total"] = len(d)
d = d[d.n_hours >= cfg["pm25"]["min_valid_hours"]]
log["days_with_18h"] = len(d)
for st, spans in cfg["exclude"].items():
    for a, b in spans:
        d = d[~((d.station == st) & d.date.between(a, b))]
log["days_kept"] = len(d)

d.to_parquet(out / "pm25_daily.parquet", index=False)
pd.Series(log).to_csv(out / "log_pm25.csv")
print(log)
print(d.groupby("station").date.agg(["min", "max", "count"]))
