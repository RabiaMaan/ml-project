"""FIRMS VIIRS points -> filtered cropland fires with local date."""
from pathlib import Path
import numpy as np, pandas as pd, yaml, rasterio

cfg = yaml.safe_load(open("config.yaml")); b = cfg["bbox"]
raw, wc, out = Path("data/raw/firms"), Path("data/raw/worldcover"), Path("data/interim")
out.mkdir(parents=True, exist_ok=True)

f = pd.concat([pd.read_csv(p) for p in sorted(raw.glob("viirs-snpp_*.csv"))], ignore_index=True)
log = {"raw_rows": len(f)}
f = f[f.latitude.between(b["south"], b["north"]) & f.longitude.between(b["west"], b["east"])]
log["in_bbox"] = len(f)
f = f[f["type"] == 0]
log["vegetation_type0"] = len(f)
f = f[f.confidence.astype(str).str.lower() != "l"]
log["not_low_conf"] = len(f)
f = f[f.frp > 0]
log["frp_positive"] = len(f)

# UTC -> PKT, then local date
t = (pd.to_datetime(f.acq_date) + pd.to_timedelta(f.acq_time // 100, unit="h")
     + pd.to_timedelta(f.acq_time % 100, unit="m"))
f["time_pkt"] = t + pd.Timedelta(hours=cfg["timezone_offset_hours"])
f["date"] = f.time_pkt.dt.normalize()

# land cover at each fire (class 40 = cropland)
def tile(lat, lon):
    la, lo = int(np.floor(lat / 3) * 3), int(np.floor(lon / 3) * 3)
    return f"ESA_WorldCover_10m_2021_v200_N{la:02d}E{lo:03d}_Map.tif"

f["tile"] = [tile(a, o) for a, o in zip(f.latitude, f.longitude)]
f["lc"] = 0
for name, idx in f.groupby("tile").groups.items():
    if not (wc / name).exists():
        print("missing tile, fires there dropped:", name, len(idx))
        continue
    with rasterio.open(wc / name) as src:
        pts = list(zip(f.loc[idx, "longitude"], f.loc[idx, "latitude"]))
        f.loc[idx, "lc"] = [v[0] for v in src.sample(pts)]
f = f[f.lc == 40]
log["cropland"] = len(f)

# remove persistent sources (kilns, industry): many days outside burning months
f["cell"] = (np.floor(f.latitude / 0.004).astype(int).astype(str) + "_"
             + np.floor(f.longitude / 0.004).astype(int).astype(str))
off = ~f.date.dt.month.isin([4, 5, 10, 11])
days = f[off].groupby(["cell", f.date.dt.year]).date.nunique()
bad = set(days[days > cfg["fires"]["persistent_days_per_year"]].index.get_level_values(0))
f = f[~f.cell.isin(bad)]
log["after_persistent"] = len(f)
log["persistent_cells_removed"] = len(bad)

f[["latitude", "longitude", "date", "frp", "daynight"]].to_parquet(out / "fires_crop.parquet", index=False)
pd.Series(log).to_csv(out / "log_fires.csv")
print(log)
