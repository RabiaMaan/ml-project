# Notes for the mid-semester progress report (final-weather version, 11 Nov 2026, late evening)

Tables and figures referenced here are in results/ (SUMMARY.md has every table with numbers).
This version uses the final ERA5 weather layer from the Copernicus Climate Data Store and 925 hPa winds for the
upwind sector. The earlier interim run (Open-Meteo weather, 100 m wind) is summarised in section 6 for comparison.

## 1. What was built

Pipeline, all scripts in src/, config in config.yaml, provenance per raw source in data/raw/*/SOURCE.md,
checksums in MANIFEST.csv (105 raw files, 3.3 GB).

| Layer | Source | Rows / size | Processing |
|---|---|---|---|
| Target: daily PM2.5 | US embassy/consulate AirNow archive, 4 stations, 28 yearly files | 190,878 hourly rows -> 7,474 station-days | QC flag = Valid, 0-1500 range, >= 18 h/day, Lahore 21 Oct-7 Dec 2021 excluded |
| Exposure: fires | NASA FIRMS VIIRS S-NPP, Pakistan + India 2019-2025 | 4.59 M detections -> 932 k cropland fires | bbox 22-37 N, 66-79 E; type 0; not low confidence; WorldCover class 40 at the pixel; persistent cells removed |
| Confounders: weather | ERA5 point time-series from the CDS (hourly single levels, 6-hourly pressure levels) | 2,130 days per station, no gaps | daily mean/min BLH, T, RH, rain, pressure; vector-mean wind at 10 m, 100 m, 925 and 850 hPa |
| Features | 04_features.py | 144 fire columns per station-day | upwind / downwind / all sectors by the 925 hPa wind (45° and 60° half-width), rings 0-50, 50-150, 150-300 km, lags 0-3 days, counts and FRP |
| Merged table | 05_merge.py | 7,473 station-days, 171 columns; 2,624 smog-season rows | season label = May-April year, leave-one-season-out splits on it |

## 2. Methodology and course concepts

- Target is log PM2.5 (heavy-tailed, multiplicative errors); metrics reported on log and on µg/m³ scale.
- Ridge regression on standardised features with the penalty chosen by internal cross-validation:
  the transparent linear baseline, L2 regularisation handles the collinear fire columns.
- Random forest (bagging, 400 trees, min leaf 5) and LightGBM (gradient boosting, 600 trees, learning rate 0.03,
  15 leaves, subsampling) as non-linear learners; interpretation with SHAP (TreeExplainer).
- Validation is leave-one-season-out (6 folds, 2019-20 to 2024-25). A random split would leak because
  neighbouring days are autocorrelated; the held-out season is a block the model has never seen.
- Three feature sets are compared: weather only, weather + upwind fires, weather + upwind + downwind fires
  (the downwind block is the placebo).
- Fire share by three estimators on the held-out season (07_attribution.py):
  E1 zero-fire counterfactual (predict with upwind fire features at zero),
  E2 meteorological normalisation (weather resampled 40 times from the station's own history, fires held fixed,
  then at zero), E3 model-free zero-upwind baseline stratified by boundary-layer tercile.
  95% intervals from a weekly block bootstrap (300 replicates, station-week blocks).

## 3. Preliminary results (final weather, 925 hPa sectors)

Skill, pooled over held-out seasons: random forest and LightGBM reach R² 0.66-0.67 on log PM2.5
(RMSE 54-55 µg/m³) with weather and calendar alone; ridge reaches 0.56. Adding upwind fire features changes
held-out skill by less than 0.01 R² for the tree models and improves ridge slightly (0.560 -> 0.571).

Fire-attributable share of smog-season PM2.5, season-averaged (E1 / E2):
Lahore 14-15% (LightGBM) and 17% (ridge); per-season Lahore values 10-28% with 95% CIs of about ±3 to ±6 points;
worst 20 days per season 10-24%. Islamabad 1-2%, Peshawar about 1%, Karachi 6-14% (see challenge 6).
E1 and E2 agree within 1-3 points. E3 is unusable in Lahore (too few zero-fire days in the burning weeks).

Placebo and lag structure (ridge, standardised coefficients on log counts): the signal sits in the 150-300 km
ring, upwind +0.04 to +0.05 at lags 0-1 against downwind -0.03 to 0.00. In the 50 km ring the pattern is
reversed (downwind +0.06, upwind near zero), which is consistent with Lahore's own urban sources rather than
transport. Residuals of the weather-only model correlate with upwind fires at r = 0.08-0.11 for the 300 km
ring and 0.04-0.07 for 150 km. The lag decay is still not clean because fire counts are strongly autocorrelated.

Spatial gradient: upwind fires within 150 km per smog season are 1,450-5,100 in Lahore against a few dozen in
the other cities; with the 925 hPa sector the burning belt upwind of Lahore is Indian Punjab and Haryana (150-300 km)
plus the Pakistani rice belt to the north-west.

## 4. Challenges found and how they are being handled

1. AirNow archive host offline. dosairnowdata.org no longer resolves (the State Department stopped the
   programme in March 2025). Files were recovered from an EPA-supplied mirror on GitHub and verified
   byte-for-byte against the group's earlier downloads.
2. Copernicus queue. The gridded monthly ERA5 download queued about seven hours per month (140 requests). Switched
   to the CDS point time-series datasets, one request per station and dataset, which finished in 23 minutes and
   were validated identical to the gridded product. The CDS allows one queued request per user per dataset, so
   requests are submitted sequentially.
3. Bounding box too small for Karachi. The original box (south edge 27 N) left Karachi's 50 and 150 km rings
   outside; extended to 22 N and 10 more WorldCover tiles downloaded.
4. Truncated downloads. Flaky network silently cut four FIRMS files at line boundaries; every file is now
   checked against the server Content-Length.
5. Fires and the calendar are collinear. Both fires and calm, shallow boundary layers peak in November, and
   day_of_season is the second most important SHAP feature. Adding fires does not improve held-out skill,
   so the Lahore share rests on the model's partial effect, not on a prediction gain. Planned: fire anomalies
   relative to the seasonal climatology, models without day_of_season as a sensitivity, FRP-weighted exposure.
6. Pooled model inflates shares in low-exposure cities. One model is fitted for all stations, so fire
   coefficients learned mostly from Lahore are applied to Karachi's handful of fires; with the log1p transform
   a few fires look like a sizeable exposure (Karachi 6-14% despite about 30 upwind fires per season).
   Planned: station-specific models or station x fire interactions; report Karachi strictly as the control.
7. Sensitivity to the transport wind. Switching the sector wind from the 100 m wind (interim) to 925 hPa (final)
   moved Peshawar's share from 7-12% to about 1% and Lahore's from 13% to 14-17%, and shifted the ridge signal
   from the 150 km ring to the 300 km ring. The sector definition is therefore a reported sensitivity, not a
   fixed choice; both wind levels are kept in the table.
8. Fire counts fell sharply in Oct-Nov 2024 and 2025 (about 13 k and 10 k in November versus 30-77 k in
   2019-2023). Part is real enforcement, part is burning timed to avoid the satellite overpass, so counts are a
   lower bound and the 2024-25 share may be biased down. MODIS files are on disk for a sensitivity run.
9. Monitor gaps. Karachi offline Nov 2021-Jan 2022 and Feb 2024-Jan 2025 (season 2024 has 52 days);
   Lahore offline 21 Oct-7 Dec 2021 (excluded by design).

## 5. Revisions to the original plan

- ERA5-Land dropped; everything comes from ERA5 single levels and pressure levels via the CDS time-series datasets.
- Bounding box extended south to 22 N.
- Station coordinates still approximate (AirNow metadata no longer online); nearest ERA5 grid point is < 10 km away.
- The Punjab EPD extension is deferred; the core dataset is complete without it.

## 6. Interim run for comparison (Open-Meteo weather, 100 m wind, before the CDS download)

Weather-only R² 0.68; Lahore share 12-14%, Peshawar 7-12%, Islamabad 1-2%, Karachi 4-9%; upwind 150 km
coefficients +0.05 to +0.11 at every lag, downwind near zero. The interim weather agreed with the final ERA5
data at 0.99 daily correlation for boundary layer height and temperature, so the differences above come from
the sector wind definition, not from the weather values.
