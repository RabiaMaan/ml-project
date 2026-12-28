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
python src/03c_era5_timeseries.py  # ERA5 point time-series from the CDS -> met_daily.parquet
python src/04_features.py          # upwind/downwind ring and lag fire features
python src/05_merge.py             # data/processed/station_day.parquet; removes implausible monitor dips
python src/00_eda.py               # exploratory analysis: coverage, gaps, distributions, correlations -> results/eda/
python src/00b_quality_checks.py   # outlier and sensor-fault audit of PM2.5, weather and fires -> results/data_quality_*.csv
python src/06_models.py            # LOSO ridge / RF / LightGBM with nested season-blocked tuning, baselines,
                                   # train-vs-test gap, learning curve, SHAP, placebo -> results/
python src/07_attribution.py       # three fire-share estimators with weekly block bootstrap -> results/
python src/09_diagnostics.py       # logistic hazardous-day model, MLE and residual normality, mutual
                                   # information, gradient-descent check, error analysis -> results/
python src/10_validity_tests.py    # pre-specified pass/fail criteria for placebo, lag, control city -> results/
python src/12_confounding_checks.py  # confounding checks: no calendar term, fire anomalies, per-city models -> results/confounding_*.csv
python src/13_final_extensions.py   # station-specific models + control-city test, quantile prediction intervals,
                                   # error by wind sector, lagged-PM2.5 sensitivity -> results/final/
python src/14_spring_test.py        # same analysis on April-May wheat-residue burning (no winter stagnation):
                                   # skill, zero-fire share, upwind vs downwind placebo -> results/final/spring_*.csv
python src/15_future_fire_placebo.py  # fires on days t+1..t+3 cannot affect today: lead coefficients should be zero
python src/16_weather_regimes.py     # k-means weather regimes; PM2.5 on high- vs low-fire days within a regime
python src/17_wind_identified_share.py  # fire share from upwind-minus-downwind coefficients only, refitted bootstrap
python src/11_figures.py           # report figures: shares with CIs, placebo forest plot, obs vs pred, wind vs fires
python src/08_summary.py           # collects logs and results into results/SUMMARY.md
```
`notebooks/colab_pipeline.ipynb` runs anywhere and carries config.yaml and every script as cells. Opened from
this folder inside a clone it uses the repository's own files and data and writes results back into it; on Google
Colab or any other location it recreates the project in ml-project/ and fetches the tables (a GitHub token is
requested because the repository is private). Set QUICK = True in the first cell for a five-minute approximate run.
The committed copy holds the outputs of a full run on the authors' machine. Rebuild it after code changes with
`python src/make_colab_notebook.py`, then execute it in place with
`jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=3600 notebooks/colab_pipeline.ipynb`.
```
python src/make_manifest.py        # SHA-256 of every raw file -> MANIFEST.csv
```
`config.yaml` key `transport_wind_level` selects the wind that defines the upwind sector ("925" hPa by default,
"850" for the sensitivity run).
Each processing script reads config.yaml and writes a log_*.csv of rows kept and removed per step
(data/interim/log_pm25, log_fires, log_met, log_features, log_merge). `src/common.py` holds the shared
feature definitions, model factory and the season-blocked tuner used by 06, 07, 09 and 10; `src/dips.py` holds
the implausible-dip rule (an abrupt collapse to near-zero PM2.5 with no rain) used by 05 and the audit.
`src/make_output_images.py` renders the logs in results/logs/ to PNG for the report appendix.
Raw data is never edited and stays out of git.

## Modelling rules
Validate with leave-one-season-out on the `season` column, never a random split; hyperparameters are
chosen inside each fold by a second season-blocked split of the training seasons, so no held-out season
touches model selection. Skill is reported against climatology and persistence baselines, next to the
training error. Models: ridge on log PM2.5, random forest, LightGBM with SHAP; logistic regression for
hazardous days. Predictions are back-transformed with Duan's smearing factor.
Fire share via three estimators: zero-fire counterfactual, met normalisation,
zero-upwind baseline; 95% CIs from a weekly block bootstrap.
Checks: downwind placebo, lag decay, control city (Karachi), distance gradient and skill, each with a
pass/fail rule fixed in src/10_validity_tests.py and evaluated on bootstrap intervals.
