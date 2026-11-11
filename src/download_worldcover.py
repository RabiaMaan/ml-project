"""Run once: download the ESA WorldCover 2021 tiles covering the bounding box (about 2-3 GB)."""
from pathlib import Path
import requests, yaml

cfg = yaml.safe_load(open("config.yaml")); b = cfg["bbox"]
base = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
wc = Path("data/raw/worldcover"); wc.mkdir(parents=True, exist_ok=True)
for la in range(b["south"], b["north"], 3):
    for lo in range(b["west"], b["east"], 3):
        name = f"ESA_WorldCover_10m_2021_v200_N{la:02d}E{lo:03d}_Map.tif"
        if (wc / name).exists():
            continue
        r = requests.get(base + name, stream=True, timeout=120)
        if r.status_code != 200:
            print("not found:", name); continue
        tmp = wc / (name + ".part")
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
        tmp.rename(wc / name)
        print("saved", name)
