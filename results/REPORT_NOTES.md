# Notes for the mid-semester progress report (12 Nov 2026)

Tables and figures referenced here are in results/ (SUMMARY.md has every table with numbers; results/eda/EDA.md
has the exploratory analysis). This version uses the final ERA5 weather from the Copernicus Climate Data Store,
925 hPa winds for the upwind sector, nested season-blocked hyperparameter tuning, and naive baselines.

## 1. What was built

Pipeline, all scripts in src/, config in config.yaml, provenance per raw source in data/raw/*/SOURCE.md,
checksums in MANIFEST.csv (105 raw files, 3.3 GB). Every processing step writes a log of rows kept and removed
(data/interim/log_*.csv, reproduced in SUMMARY.md section 1).

| Layer | Source | Rows / size | Processing |
|---|---|---|---|
| Target: daily PM2.5 | US embassy/consulate AirNow archive, 4 stations, 28 yearly files | 190,878 hourly rows -> 7,474 station-days | QC flag = Valid, 0-1500 range, duplicates removed, >= 18 h/day, Lahore 21 Oct-7 Dec 2021 excluded |
| Exposure: fires | NASA FIRMS VIIRS S-NPP, Pakistan + India 2019-2025 | 4.59 M detections -> 932 k cropland fires | bbox 22-37 N, 66-79 E; type 0; not low confidence; WorldCover class 40 at the pixel; persistent cells removed |
| Confounders: weather | ERA5 point time-series from the CDS (hourly single levels, 6-hourly pressure levels) | 2,130 days per station, no gaps | daily mean/min BLH, T, RH, rain, pressure; vector-mean wind at 10 m, 100 m, 925 and 850 hPa |
| Features | 04_features.py | 144 fire columns per station-day; 3 station-days lack a lag-day wind | upwind / downwind / all sectors by the 925 hPa wind (45° and 60° half-width), rings 0-50, 50-150, 150-300 km, lags 0-3 days, counts and FRP |
| Merged table | 05_merge.py | 7,469 station-days after 4 monitor-fault days removed, 171 columns; 2,620 smog-season rows, all with complete fire features | season label = May-April year, leave-one-season-out splits on it |

Exploratory analysis (00_eda.py, results/eda/): coverage and record gaps per station, missing-value report,
target distribution raw vs log (skewness 1.4-2.3 raw, -0.3 to 0.2 log), seasonal cycle, daily series, monthly fire
counts and a fire map with the station rings, Spearman correlation matrix of the inputs, Lahore fires-vs-PM2.5 inside
boundary-layer terciles, November transport-wind roses, weekday means.

Row counts per city (the synopsis review asked for counts beyond Lahore):

| station | station-days, all months | smog-season rows | seasons | days > 150 µg/m³ | first day | last day |
|---|---|---|---|---|---|---|
| Lahore | 1,922 | 666 | 6 | 445 | 2019-05-09 | 2025-02-17 |
| Islamabad | 1,981 | 710 | 6 | 44 | 2019-05-02 | 2025-02-28 |
| Peshawar | 1,963 | 693 | 6 | 195 | 2019-05-24 | 2025-02-28 |
| Karachi | 1,607 | 555 | 6 | 22 | 2019-05-22 | 2025-02-28 |

Smog-season rows per season run 97-123 for Islamabad, 73-123 for Lahore, 98-123 for Peshawar and 25-123 for
Karachi (full table in SUMMARY.md section 2 and results/eda/coverage_by_station_season.csv).

## 2. Methodology and course concepts

- Target is log PM2.5. Maximum-likelihood fits (09_diagnostics.py) prefer the lognormal to the normal by a wide margin
  (pooled AIC 29,692 vs 30,961), so least squares on the log is the Gaussian-likelihood model for this target.
  Held-out residuals on the log scale are far closer to normal than on the raw scale (skew -0.8 vs +1.5), though
  heavy-tailed (excess kurtosis 6.4): the QQ plot shows the tails come from a few episode days.
- Ridge regression on standardised features (linear regression with L2 penalty): the transparent baseline. The
  penalty is chosen inside every fold by a second leave-one-season-out split of the training seasons, so model
  selection never sees the held-out season (nested cross-validation). The chosen alpha is 123 in every fold: the
  fire columns are highly collinear and the penalty shrinks them hard. As a check on the optimisation, the same ridge
  problem is solved by batch gradient descent and matches the closed form to 1e-5 after 2,000 iterations
  (fig_gradient_descent.png).
- Random forest (bagging) and LightGBM (gradient boosting) as non-linear learners, hyperparameters tuned by the same
  nested season-blocked search (chosen: RF min leaf 3, a third of the features per split; LightGBM 7 leaves, learning rate
  0.03). Interpretation with SHAP (TreeExplainer).
- Logistic regression for a hazardous-day classifier (daily PM2.5 > 150 µg/m³, 27% of smog-season days): the
  classification view of the same question, scored by AUC, average precision, log loss and Brier score.
- Information theory: mutual information of every input with log PM2.5, and with the residual of the weather-only
  model, to measure how much information the fire features carry beyond weather.
- Validation is leave-one-season-out (6 folds, 2019-20 to 2024-25). A random split would leak because neighbouring
  days are autocorrelated. Two naive baselines anchor the scores: station climatology by week of season, and
  persistence (yesterday's value). Training error is reported next to held-out error, and a learning curve shows
  how the held-out error falls as seasons are added.
- Three feature sets: weather only, weather + upwind fires, weather + upwind + downwind fires (the downwind block is
  the placebo).
- Fire share by three estimators on the held-out season (07_attribution.py): E1 zero-fire counterfactual,
  E2 meteorological normalisation (weather resampled 40 times from the station's own history, fires held fixed,
  then at zero; the method of Grange & Carslaw 2019 and Vu et al. 2019), E3 model-free zero-upwind baseline
  stratified by boundary-layer tercile. 95% intervals from a weekly block bootstrap (300 replicates).
- Back-transform to µg/m³ uses Duan's smearing factor from the training residuals (about 1.09), so the µg/m³ errors
  are not biased low. The factor cancels in the share estimators.

## 3. Preliminary results

Skill, pooled over held-out seasons (R² on log PM2.5 / RMSE in µg/m³):

| model | weather | weather + fires |
|---|---|---|
| climatology baseline | 0.53 / 64 | |
| persistence baseline | 0.69 / 50 | |
| ridge | 0.58 / 61 | 0.59 / 59 |
| random forest | 0.70 / 53 | 0.70 / 53 |
| LightGBM | 0.69 / 54 | 0.69 / 53 |

Weather and calendar alone explain about 70% of the day-to-day variance on seasons the model never saw. Adding
upwind fires changes held-out skill by less than 0.01 R² for the tree models and by +0.01 for ridge. The persistence
baseline matches the tree models and beats ridge (see challenge 1). Within one city the held-out R² is lower
(Lahore 0.55, Islamabad 0.63, Peshawar 0.41, Karachi 0.53) because part of the pooled variance is between cities.

Overfitting check: random forest training RMSE 0.19 vs held-out 0.38 (variance-dominated), LightGBM 0.26 vs 0.39,
ridge 0.42 vs 0.44 (bias-dominated). The learning curve for LightGBM falls from 0.46 to 0.39 held-out RMSE between
one and five training seasons and has not flattened, so more seasons would still help.

Fire-attributable share of smog-season PM2.5, season-averaged (E1 / E2):
Lahore 14.7 / 15.1% (LightGBM) and 19.7 / 20.6% (ridge); per-season Lahore values 10-29% with 95% CIs of about ±2 to
±4 points; worst 20 days per season 14-22% (LightGBM) and 16-27% (ridge). Islamabad 1-2%, Peshawar about 1%,
Karachi 8-14% (see challenge 4). E1 and E2 agree within 1 point. E3 is unusable in Lahore (negative; too few
zero-fire days in the burning weeks).

Placebo and lag structure (ridge, standardised coefficients on log counts): in the 150-300 km ring upwind is
+0.03 (lag 0) and +0.04 (lag 1) against downwind -0.03 and 0.00. In the 50 km ring the pattern is reversed
(downwind +0.05, upwind 0.00), consistent with Lahore's own urban sources rather than transport. In the 150 km ring
both sectors are near zero or negative. The lag decay is not clean because fire counts are strongly autocorrelated.

Hazardous-day classifier: AUC 0.90 pooled with weather alone, 0.90 with fires; in Lahore 0.84 -> 0.86 and
average precision 0.91 -> 0.92. The 300 km upwind terms carry positive log-odds (odds ratio 1.2 per SD at lags 0-1).

Mutual information: boundary-layer minimum is the most informative single input (0.27 bits), then the Lahore
indicator, day of season and temperature. The best fire feature (150 km, lag 1) holds 0.15 bits about PM2.5 but
only 0.02 bits about the weather-only residual: most of what fires "know" is already in the weather and calendar.

SHAP (LightGBM): day_of_season 0.21, Lahore indicator 0.21, 10 m wind 0.09, BLH min 0.09, BLH mean 0.07; the first
fire feature is 11th (300 km lag-1 FRP, 0.02).

## 4. Validity tests with pre-specified pass/fail criteria

The synopsis review noted that the placebo and lag tests had no pass/fail criteria. They are now fixed in
10_validity_tests.py and evaluated on weekly block-bootstrap intervals (300 replicates), so a PASS means the
interval satisfies the rule, not only the point estimate. Coefficients are ridge effects on log PM2.5 per SD of
log(1 + fires); shares are the LightGBM zero-fire counterfactual.

| test | rule | result |
|---|---|---|
| P placebo, per ring and lag 0-1 | downwind coefficient not significantly positive AND (upwind - downwind) 95% CI above 0 | 300 km: PASS at lags 0 and 1. 150 km: FAIL at both lags (lag 0 contrast +0.04 with CI [-0.002, 0.07]). 50 km: FAIL (downwind positive, upwind near zero) |
| L lag decay, per ring | upwind (lag 0 + lag 1) minus (lag 2 + lag 3) 95% CI above 0 | 300 km: FAIL narrowly (+0.05, CI [-0.003, 0.09]). 150 km and 50 km: FAIL |
| C control city | Karachi season-mean share below 5 points AND at least half of per-season CIs include 0 | FAIL (8.1%, no season's CI includes 0) |
| G distance gradient | Lahore share exceeds Islamabad and Peshawar | PASS (14.9% vs 1.0%) |
| S skill | adding fires does not worsen pooled held-out RMSE by more than 0.005 | PASS (fires lower RMSE by 0.001) |

A stricter two-sided placebo rule (downwind CI must also include 0) passes only at 300 km lag 1, because the
downwind coefficients at 150-300 km are significantly negative: downwind fires act as a proxy for wind blowing
from the city toward the burning belt, which brings cleaner air. That is reported, but it is not the failure the
placebo is designed to catch (a positive downwind effect would mean fires are standing in for the calendar).

Reading: the transport signal is credible only in the 150-300 km ring, which is where the fires are (fire map in
results/eda). The 50 km ring fails in the direction expected from Lahore's own urban sources. The control city
fails because the pooled model lends Lahore's fire coefficients to Karachi (challenge 4 below); the planned
station-specific models are the fix, and the test will be rerun.

## 5. Challenges found and how they are being handled

1. Persistence matches the models. Yesterday's PM2.5 predicts today as well (R² 0.69) as the tree models (0.69-0.70) and better than ridge.
   The models are deliberately not autoregressive: a lagged-PM2.5 term would absorb the multi-day fire signal we
   want to measure. For the final version a model with lagged PM2.5 will be reported as a sensitivity, and the
   persistence result will be stated as the forecasting benchmark the explanatory models do not aim to beat.
2. Fires and the calendar are collinear. Fires, calm shallow boundary layers and day_of_season all peak in November
   (Spearman correlations in results/eda). Adding fires does not improve held-out skill, and the mutual-information
   check shows fires add little information beyond weather, so the Lahore share rests on the model's partial effect.
   Planned: fire anomalies relative to the seasonal climatology, models without day_of_season as a sensitivity.
3. Error analysis points at November 2024. The worst-predicted days are Lahore 6-15 Nov 2024 (observed 400-620
   µg/m³, predicted 140-250) and Peshawar episodes in January 2023 and 2024 with no upwind fires at all. In
   November 2024 the fire count was a third of earlier years (overpass evasion and enforcement), so the exposure
   variable under-reads exactly when PM2.5 was highest. MODIS files are on disk for a sensitivity run.
4. Pooled model inflates shares in low-exposure cities. One model is fitted for all stations, so fire coefficients
   learned mostly from Lahore are applied to Karachi's handful of fires (Karachi 9-14% despite about 30 upwind fires
   per season). Planned: station-specific models or station x fire interactions; Karachi reported strictly as control.
   This is why the pre-specified control-city test fails (section 4).
5. Sensitivity to the transport wind. Switching the sector wind from the 100 m wind (interim) to 925 hPa (final)
   moved Peshawar's share from 7-12% to about 1% and shifted the ridge signal from the 150 km ring to the 300 km
   ring. The sector definition is a reported sensitivity, not a fixed choice.
6. A monitor fault survived QC. Error analysis found Lahore at 10-18 µg/m³ for four days from 19 Nov 2022, straight
   after a day at 133 with no rain, after which the monitor went offline until December. An implausible-dip rule
   (abrupt collapse from above 100 to a run of at most five days below 20 with under 1 mm of rain) now lives in
   config.yaml and 05_merge.py; it removes exactly those four days. A separate audit (00b_quality_checks.py) counts
   every cleaning rule and confirms the weather and fire layers are clean; 14 fire detections with zero radiative
   power are now dropped in 02_fires.py.
7. AirNow archive host offline. dosairnowdata.org no longer resolves (the State Department stopped the programme in
   March 2025). Files were recovered from an EPA-supplied mirror on GitHub and verified byte-for-byte.
8. Copernicus queue. The gridded monthly ERA5 download queued about seven hours per month. Switched to the CDS point
   time-series datasets, which finished in 23 minutes and were validated identical to the gridded product.
9. Bounding box too small for Karachi; truncated FIRMS downloads. Box extended to 22 N; every file now checked
   against the server Content-Length.
10. Monitor gaps. Karachi offline Nov 2021-Jan 2022 and Feb 2024-Jan 2025 (season 2024 has 52 days); Lahore offline
    21 Oct-7 Dec 2021 (excluded by design). Record-gap table in results/eda/record_gaps.csv.

## 6. Revisions to the original plan

- ERA5-Land dropped; everything comes from ERA5 single levels and pressure levels via the CDS time-series datasets.
- Bounding box extended south to 22 N.
- Pass/fail criteria for the placebo, lag, control-city, gradient and skill checks are now fixed in code and
  evaluated on bootstrap intervals; row counts are reported for all four cities (both from the synopsis review).
- Hyperparameters are now tuned by nested season-blocked cross-validation instead of fixed by hand; naive baselines,
  training error and a learning curve are reported alongside held-out skill.
- Added a hazardous-day logistic model, mutual-information feature relevance, a maximum-likelihood check of the
  target distribution and a gradient-descent check of the ridge solution, to tie the project to the course material.
- Station coordinates still approximate (AirNow metadata no longer online); nearest ERA5 grid point is < 10 km away.
- The Punjab EPD extension is deferred; the core dataset is complete without it.

## 7. Comparison with published work

Delhi chemical-transport studies put nonlocal fires at about 20% of October-November PM2.5 (Kulkarni et al. 2020,
WRF-Chem) and 15% of November PM2.5 (Beig et al. 2020, SAFAR), with daily peaks of 50-75%. Our Lahore season average
of 14-19% sits in the same band with a receptor-side statistical method. The closest design in the literature is
Liu et al. 2018 (local weather plus fire radiative power in the airshed, Delhi R² 0.39 in-sample); our weather-only
R² of 0.67 is on held-out seasons. No published Lahore study uses multi-season held-out validation, a downwind
placebo or a control city; the 2026 Scientific Reports paper on the November 2024 haze reports a raw correlation of
0.02 between Lahore PM2.5 and fire radiative power, which is what one expects before controlling for weather.

## 8. Interim run for comparison (Open-Meteo weather, 100 m wind, before the CDS download)

Weather-only R² 0.68; Lahore share 12-14%, Peshawar 7-12%, Islamabad 1-2%, Karachi 4-9%; upwind 150 km
coefficients +0.05 to +0.11 at every lag, downwind near zero. The interim weather agreed with the final ERA5
data at 0.99 daily correlation for boundary layer height and temperature, so the differences come from
the sector wind definition, not from the weather values.
