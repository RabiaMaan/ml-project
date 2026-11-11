# Smoke or Stagnation? (CS 871 Machine Learning, Fall 2026)

Attributing Punjab's smog-season PM2.5 to crop-residue fires and weather trapping
with interpretable machine learning.

Group: Rabia Luqman (582753), Maryam Fatima (583429), Saida Ahmadi (624145), MS AI 2026.

## Goal
Estimate the share of day-to-day smog-season (Oct-Jan) PM2.5 in Pakistani Punjab
attributable to upwind crop-residue fires, controlling for boundary layer height, wind,
humidity, temperature and time of season.

## Data
- US embassy/consulate hourly PM2.5 (Lahore, Islamabad, Peshawar, Karachi), May 2019 to Feb 2025.
- NASA FIRMS VIIRS S-NPP active fires, kept only on ESA WorldCover cropland.
- ERA5 single levels plus 925 and 850 hPa winds.
- All times in PKT (UTC+5). Lahore 2021-22 season excluded (monitor offline).
- Provenance notes for each raw source are in data/raw/<source>/SOURCE.md; checksums in MANIFEST.csv.

## Setup
```
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
ERA5 needs a Copernicus CDS token in `~/.cdsapirc` and the licences accepted for the
ERA5 single-levels and pressure-levels datasets.

## Pipeline
```
python src/01_pm25.py              # hourly AirNow CSVs -> data/interim/pm25_daily.parquet
python src/download_worldcover.py  # once: WorldCover 2021 tiles (about 3 GB)
python src/02_fires.py             # FIRMS points -> cropland fires -> fires_crop.parquet
python src/03b_met_openmeteo.py    # interim weather from the Open-Meteo ERA5 archive -> met_daily.parquet
python src/03_era5.py              # final weather: direct CDS download (slow) -> met_daily.parquet
python src/04_features.py          # upwind/downwind ring and lag fire features
python src/05_merge.py             # data/processed/station_day.parquet and .csv
python src/06_models.py            # leave-one-season-out ridge / RF / LightGBM, SHAP, placebo -> results/
python src/07_attribution.py       # three fire-share estimators with weekly block bootstrap -> results/
python src/08_summary.py           # collects logs and results into results/SUMMARY.md
python src/make_manifest.py        # SHA-256 of every raw file -> MANIFEST.csv
```
`config.yaml` key `transport_wind_level` selects the wind that defines the upwind sector:
"100" (100 m wind, interim Open-Meteo layer) or "925" (925 hPa, final ERA5 layer).
Each script reads config.yaml and writes a log_*.csv of rows removed per step.
Raw data is never edited and stays out of git.

## Modelling rules
Validate with leave-one-season-out on the `season` column, never a random split.
Models: ridge on log PM2.5, random forest, LightGBM with SHAP.
Fire share via three estimators: zero-fire counterfactual, met normalisation,
zero-upwind baseline; 95% CIs from a weekly block bootstrap.
Checks: downwind placebo near zero, effect decays with lag, control city (Karachi).
