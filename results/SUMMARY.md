# Pipeline and results summary
Transport wind level for sectors: 925 hPa

## 1. Data processing logs (rows kept at each step)
### log_pm25
|                          |   value |
|:-------------------------|--------:|
| hourly_rows              |  190878 |
| in_period                |  183330 |
| after_qc_valid           |  180787 |
| out_of_range_removed     |     196 |
| after_dedup              |  180591 |
| days_total               |    7736 |
| days_with_18h            |    7474 |
| implausible_dips_removed |       0 |
| days_kept                |    7474 |

### log_fires
|                          |   value |
|:-------------------------|--------:|
| raw_rows                 | 4594762 |
| in_bbox                  | 1549089 |
| vegetation_type0         | 1496333 |
| not_low_conf             | 1262372 |
| frp_positive             | 1262356 |
| cropland                 |  933028 |
| after_persistent         |  932477 |
| persistent_cells_removed |      15 |

### log_met
|                      | value                                                                 |
|:---------------------|:----------------------------------------------------------------------|
| source               | CDS ERA5 time-series (hourly single levels, 6-hourly pressure levels) |
| grid_point_Lahore    | 31.500N 74.250E                                                       |
| days_Lahore          | 2130                                                                  |
| dropped_Lahore       | 2                                                                     |
| grid_point_Islamabad | 33.750N 73.000E                                                       |
| days_Islamabad       | 2130                                                                  |
| dropped_Islamabad    | 2                                                                     |
| grid_point_Peshawar  | 34.000N 71.500E                                                       |
| days_Peshawar        | 2130                                                                  |
| dropped_Peshawar     | 2                                                                     |
| grid_point_Karachi   | 24.750N 67.000E                                                       |
| days_Karachi         | 2130                                                                  |
| dropped_Karachi      | 2                                                                     |

### log_features
|                                     | value        |
|:------------------------------------|:-------------|
| station_days                        | 8520         |
| feature_columns                     | 144          |
| sector_wind                         | wdir_from925 |
| days_missing_wind_on_a_lag_day      | 12           |
| days_complete                       | 8508         |
| days_with_zero_fires_all_rings_lag0 | 1498         |
| days_Lahore                         | 2130         |
| days_Islamabad                      | 2130         |
| days_Peshawar                       | 2130         |
| days_Karachi                        | 2130         |

### log_merge
|                                         | value                         |
|:----------------------------------------|:------------------------------|
| pm25_station_days                       | 7474                          |
| met_station_days                        | 8520                          |
| fire_feature_station_days               | 8520                          |
| pm25_days_without_weather_dropped       | 1                             |
| implausible_dips_removed                | 4                             |
| merged_station_days                     | 7469                          |
| merged_days_missing_fire_features       | 3                             |
| smog_season_days                        | 2620                          |
| smog_season_days_complete_fire_features | 2620                          |
| columns                                 | 171                           |
| seasons                                 | 2019,2020,2021,2022,2023,2024 |

## 2. Exploratory analysis
Figures and tables are in results/eda/ (index: results/eda/EDA.md).
### Record gaps per station
| station   |   days_in_period |   days_present |   days_missing |   longest_gap_days | longest_gap_start   | longest_gap_end   |
|:----------|-----------------:|---------------:|---------------:|-------------------:|:--------------------|:------------------|
| Islamabad |             2131 |           1981 |            150 |                 44 | 2021-07-13          | 2021-08-25        |
| Karachi   |             2131 |           1607 |            524 |                333 | 2024-02-09          | 2025-01-06        |
| Lahore    |             2131 |           1918 |            213 |                 48 | 2021-10-21          | 2021-12-07        |
| Peshawar  |             2131 |           1963 |            168 |                 23 | 2019-05-01          | 2019-05-23        |

### Target skewness, raw vs log
| station   |   mean |   median |   std |   skew_raw |   skew_log |
|:----------|-------:|---------:|------:|-----------:|-----------:|
| Islamabad |  52.68 |    40.79 | 35.64 |       1.71 |       0.1  |
| Karachi   |  49.86 |    34.54 | 35.46 |       1.43 |       0.14 |
| Lahore    | 124.06 |    88.98 | 97.02 |       1.46 |      -0.06 |
| Peshawar  |  82.21 |    64.46 | 60.48 |       2.43 |      -0.11 |

### Row counts per city
| station   |   station_days_all_months |   smog_season_rows |   seasons_with_data |   days_over_150 | first_day   | last_day   |
|:----------|--------------------------:|-------------------:|--------------------:|----------------:|:------------|:-----------|
| Islamabad |                      1981 |                710 |                   6 |              44 | 2019-05-02  | 2025-02-28 |
| Karachi   |                      1607 |                555 |                   6 |              22 | 2019-05-22  | 2025-02-28 |
| Lahore    |                      1918 |                662 |                   6 |             445 | 2019-05-09  | 2025-02-17 |
| Peshawar  |                      1963 |                693 |                   6 |             195 | 2019-05-24  | 2025-02-28 |

### Smog-season rows per city and season
|   season |   Islamabad |   Karachi |   Lahore |   Peshawar |
|---------:|------------:|----------:|---------:|-----------:|
|     2019 |         123 |       123 |      123 |        123 |
|     2020 |         123 |       120 |      121 |        123 |
|     2021 |          97 |        56 |       73 |        123 |
|     2022 |         121 |       110 |      107 |        118 |
|     2023 |         123 |       121 |      116 |         98 |
|     2024 |         123 |        25 |      122 |        108 |

### Station-days in the merged table (all months / smog-season Oct-Jan)
|                     |   all_days |   smog_days |   pm25_mean |
|:--------------------|-----------:|------------:|------------:|
| ('Islamabad', 2019) |        363 |         123 |        49.4 |
| ('Islamabad', 2020) |        359 |         123 |        48.2 |
| ('Islamabad', 2021) |        273 |          97 |        51.2 |
| ('Islamabad', 2022) |        329 |         121 |        51.5 |
| ('Islamabad', 2023) |        366 |         123 |        58.2 |
| ('Islamabad', 2024) |        291 |         123 |        58.1 |
| ('Karachi', 2019)   |        341 |         123 |        48   |
| ('Karachi', 2020)   |        345 |         120 |        54.3 |
| ('Karachi', 2021)   |        295 |          56 |        42.9 |
| ('Karachi', 2022)   |        302 |         110 |        47.1 |
| ('Karachi', 2023)   |        272 |         121 |        51.9 |
| ('Karachi', 2024)   |         52 |          25 |        77.9 |
| ('Lahore', 2019)    |        356 |         123 |       113.7 |
| ('Lahore', 2020)    |        357 |         121 |       120.9 |
| ('Lahore', 2021)    |        270 |          73 |       124.6 |
| ('Lahore', 2022)    |        338 |         107 |       117.6 |
| ('Lahore', 2023)    |        342 |         116 |       122.8 |
| ('Lahore', 2024)    |        255 |         122 |       152.7 |
| ('Peshawar', 2019)  |        343 |         123 |        75.4 |
| ('Peshawar', 2020)  |        345 |         123 |        79.9 |
| ('Peshawar', 2021)  |        318 |         123 |        93.2 |
| ('Peshawar', 2022)  |        349 |         118 |        76.9 |
| ('Peshawar', 2023)  |        339 |          98 |        90   |
| ('Peshawar', 2024)  |        269 |         108 |        77.9 |

### Smog-season PM2.5 by station (µg/m³)
| station   |   count |   mean |   50% |   max |
|:----------|--------:|-------:|------:|------:|
| Islamabad |     710 |   81.6 |  74.4 | 252.1 |
| Karachi   |     555 |   78.6 |  77   | 233.2 |
| Lahore    |     662 |  213.2 | 204.6 | 621.1 |
| Peshawar  |     693 |  129.7 | 108.2 | 575   |

### Lahore smog-season fire exposure by season (counts in 150 km ring, lag 0, 45° sector)
|   season |   days |   pm25 |   upwind |   downwind |   all_sectors |
|---------:|-------:|-------:|---------:|-----------:|--------------:|
|     2019 |    123 |    197 |     3302 |      11252 |         24239 |
|     2020 |    121 |    205 |     3496 |      17974 |         38787 |
|     2021 |     73 |    220 |     1454 |       1306 |          5437 |
|     2022 |    107 |    198 |     4983 |      12281 |         26075 |
|     2023 |    116 |    227 |     2498 |      10430 |         18737 |
|     2024 |    122 |    235 |     2768 |       2658 |         10644 |

## 3. Model skill, leave-one-season-out
Pooled over held-out seasons; target log PM2.5; µg/m³ columns after back-transform with Duan's smearing factor. Baselines: station climatology by week of season, and persistence (previous day's value).
| features               | model       |   rmse_log |   mae_log |   r2_log_mean |   rmse_ugm3 |   mae_ugm3 |   rmse_log_train |   r2_log_train_mean |
|:-----------------------|:------------|-----------:|----------:|--------------:|------------:|-----------:|-----------------:|--------------------:|
| baseline               | climatology |      0.464 |     0.355 |         0.525 |      64.097 |     42.906 |          nan     |             nan     |
| baseline               | persistence |      0.373 |     0.264 |         0.69  |      49.912 |     31.736 |          nan     |             nan     |
| weather                | lgbm        |      0.371 |     0.279 |         0.69  |      53.585 |     34.744 |            0.254 |               0.858 |
| weather                | rf          |      0.366 |     0.272 |         0.698 |      53.168 |     33.755 |            0.194 |               0.917 |
| weather                | ridge       |      0.432 |     0.327 |         0.578 |      60.989 |     41.137 |            0.412 |               0.629 |
| weather+fires          | lgbm        |      0.37  |     0.277 |         0.692 |      53.168 |     34.27  |            0.243 |               0.873 |
| weather+fires          | rf          |      0.364 |     0.27  |         0.7   |      52.629 |     33.308 |            0.181 |               0.928 |
| weather+fires          | ridge       |      0.426 |     0.321 |         0.589 |      59.437 |     40.108 |            0.402 |               0.646 |
| weather+fires+downwind | lgbm        |      0.366 |     0.273 |         0.698 |      52.582 |     33.624 |            0.244 |               0.869 |
| weather+fires+downwind | rf          |      0.366 |     0.27  |         0.696 |      53.193 |     33.282 |            0.172 |               0.934 |
| weather+fires+downwind | ridge       |      0.425 |     0.318 |         0.592 |      59.204 |     39.783 |            0.398 |               0.653 |

### Training vs held-out error (bias/variance check)
| features               | model   |   rmse_log_train |   rmse_log_test |   r2_log_train_mean |   r2_log_test_mean |   rmse_gap |
|:-----------------------|:--------|-----------------:|----------------:|--------------------:|-------------------:|-----------:|
| weather                | lgbm    |            0.254 |           0.371 |               0.858 |              0.69  |      0.117 |
| weather                | rf      |            0.194 |           0.366 |               0.917 |              0.698 |      0.172 |
| weather                | ridge   |            0.412 |           0.432 |               0.629 |              0.578 |      0.02  |
| weather+fires          | lgbm    |            0.243 |           0.37  |               0.873 |              0.692 |      0.127 |
| weather+fires          | rf      |            0.181 |           0.364 |               0.928 |              0.7   |      0.183 |
| weather+fires          | ridge   |            0.402 |           0.426 |               0.646 |              0.589 |      0.024 |
| weather+fires+downwind | lgbm    |            0.244 |           0.366 |               0.869 |              0.698 |      0.122 |
| weather+fires+downwind | rf      |            0.172 |           0.366 |               0.934 |              0.696 |      0.194 |
| weather+fires+downwind | ridge   |            0.398 |           0.425 |               0.653 |              0.592 |      0.027 |

### Hyperparameters chosen by the inner season-blocked CV (per held-out season)
|                                     | 2019                                  | 2020                                  | 2021                                  | 2022                                  | 2023                                 | 2024                                  |
|:------------------------------------|:--------------------------------------|:--------------------------------------|:--------------------------------------|:--------------------------------------|:-------------------------------------|:--------------------------------------|
| ('weather', 'lgbm')                 | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03     | num_leaves=7, learning_rate=0.03      |
| ('weather', 'rf')                   | min_samples_leaf=3, max_features=0.33 | min_samples_leaf=3, max_features=0.33 | min_samples_leaf=3, max_features=0.33 | min_samples_leaf=3, max_features=0.33 | min_samples_leaf=3, max_features=0.7 | min_samples_leaf=3, max_features=0.33 |
| ('weather', 'ridge')                | alpha=123.285                         | alpha=123.285                         | alpha=123.285                         | alpha=123.285                         | alpha=43.2876                        | alpha=43.2876                         |
| ('weather+fires', 'lgbm')           | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03      | num_leaves=15, learning_rate=0.03     | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03     | num_leaves=7, learning_rate=0.03      |
| ('weather+fires', 'rf')             | min_samples_leaf=3, max_features=0.33 | min_samples_leaf=3, max_features=0.33 | min_samples_leaf=3, max_features=0.7  | min_samples_leaf=3, max_features=0.7  | min_samples_leaf=3, max_features=0.7 | min_samples_leaf=3, max_features=0.33 |
| ('weather+fires', 'ridge')          | alpha=123.285                         | alpha=123.285                         | alpha=123.285                         | alpha=123.285                         | alpha=43.2876                        | alpha=43.2876                         |
| ('weather+fires+downwind', 'lgbm')  | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03     | num_leaves=7, learning_rate=0.03      |
| ('weather+fires+downwind', 'rf')    | min_samples_leaf=3, max_features=0.7  | min_samples_leaf=3, max_features=0.7  | min_samples_leaf=3, max_features=0.33 | min_samples_leaf=3, max_features=0.7  | min_samples_leaf=3, max_features=0.7 | min_samples_leaf=3, max_features=0.33 |
| ('weather+fires+downwind', 'ridge') | alpha=123.285                         | alpha=123.285                         | alpha=123.285                         | alpha=123.285                         | alpha=43.2876                        | alpha=43.2876                         |

### Learning curve, LightGBM weather+fires (mean over held-out seasons)
|   n_train_seasons |   n_train_days |   rmse_train |   rmse_test |
|------------------:|---------------:|-------------:|------------:|
|                 1 |        428.875 |        0.081 |       0.441 |
|                 2 |        878.125 |        0.109 |       0.399 |
|                 3 |       1309.58  |        0.141 |       0.386 |
|                 4 |       1744.62  |        0.163 |       0.375 |
|                 5 |       2183.33  |        0.183 |       0.372 |

### R² (log scale) per held-out season, LightGBM and baselines
|   season |   ('baseline', 'climatology') |   ('baseline', 'persistence') |   ('weather', 'lgbm') |   ('weather+fires', 'lgbm') |   ('weather+fires+downwind', 'lgbm') |
|---------:|------------------------------:|------------------------------:|----------------------:|----------------------------:|-------------------------------------:|
|     2019 |                         0.535 |                         0.634 |                 0.716 |                       0.715 |                                0.727 |
|     2020 |                         0.403 |                         0.565 |                 0.61  |                       0.628 |                                0.631 |
|     2021 |                         0.604 |                         0.724 |                 0.734 |                       0.739 |                                0.758 |
|     2022 |                         0.575 |                         0.687 |                 0.756 |                       0.747 |                                0.752 |
|     2023 |                         0.482 |                         0.792 |                 0.703 |                       0.7   |                                0.705 |
|     2024 |                         0.553 |                         0.737 |                 0.619 |                       0.619 |                                0.611 |

## 4. Fire-attributable share of smog-season PM2.5 (%), 95% weekly block bootstrap CI
|                     | ('E1 zero-fire counterfactual', 'lgbm')   | ('E1 zero-fire counterfactual', 'ridge')   | ('E2 met normalisation', 'lgbm')   | ('E2 met normalisation', 'ridge')   | ('E3 zero-upwind baseline', 'none')   |
|:--------------------|:------------------------------------------|:-------------------------------------------|:-----------------------------------|:------------------------------------|:--------------------------------------|
| ('Islamabad', 2019) | 0.4 [0.1, 0.9]                            | 0.9 [0.2, 2.1]                             | 0.4 [0.1, 0.8]                     | 1.2 [0.1, 2.4]                      | 0.0 [-0.0, 0.0]                       |
| ('Islamabad', 2020) | 0.9 [0.4, 1.5]                            | 1.1 [0.4, 1.7]                             | 0.9 [0.4, 1.4]                     | 1.1 [0.4, 1.9]                      | 1.0 [-1.9, 3.8]                       |
| ('Islamabad', 2021) | 1.4 [0.7, 2.6]                            | 2.8 [1.4, 4.4]                             | 1.5 [0.7, 2.5]                     | 3.2 [1.6, 5.0]                      | 1.3 [-4.1, 6.4]                       |
| ('Islamabad', 2022) | 1.2 [0.4, 2.4]                            | 2.1 [0.7, 4.2]                             | 1.1 [0.4, 2.2]                     | 2.7 [0.8, 5.1]                      | -1.7 [-4.2, 0.4]                      |
| ('Islamabad', 2023) | 0.9 [0.5, 1.5]                            | 1.6 [0.5, 3.1]                             | 1.1 [0.6, 1.8]                     | 2.1 [0.6, 3.9]                      | -0.1 [-5.9, 4.6]                      |
| ('Islamabad', 2024) | 1.1 [0.5, 1.7]                            | 1.6 [0.9, 2.4]                             | 1.2 [0.8, 1.7]                     | 1.8 [0.8, 2.9]                      | -2.5 [-5.4, -0.1]                     |
| ('Karachi', 2019)   | 6.9 [5.5, 8.0]                            | 11.1 [8.7, 13.5]                           | 9.2 [7.3, 10.7]                    | 11.0 [8.6, 13.5]                    | 6.6 [-0.4, 14.1]                      |
| ('Karachi', 2020)   | 7.2 [5.9, 8.2]                            | 14.6 [12.0, 16.9]                          | 8.0 [6.6, 9.3]                     | 13.5 [10.9, 16.1]                   | 8.7 [-0.7, 15.5]                      |
| ('Karachi', 2021)   | 4.6 [2.8, 6.0]                            | 10.9 [8.2, 13.2]                           | 4.6 [2.7, 6.1]                     | 9.2 [6.3, 11.7]                     | 12.4 [4.5, 27.2]                      |
| ('Karachi', 2022)   | 11.2 [8.0, 13.3]                          | 13.7 [9.6, 17.2]                           | 10.8 [6.8, 13.8]                   | 12.6 [8.8, 16.2]                    | 6.0 [-1.6, 13.1]                      |
| ('Karachi', 2023)   | 8.2 [6.6, 9.9]                            | 14.3 [10.6, 17.4]                          | 8.8 [6.6, 10.3]                    | 12.6 [8.5, 16.4]                    | 12.1 [3.8, 16.9]                      |
| ('Karachi', 2024)   | 12.9 [10.4, 16.6]                         | 17.3 [12.9, 18.9]                          | 12.9 [9.8, 15.7]                   | 16.4 [11.2, 19.0]                   | 8.5 [-4.4, 14.5]                      |
| ('Lahore', 2019)    | 11.6 [9.6, 13.5]                          | 16.5 [12.3, 20.5]                          | 12.0 [9.7, 14.5]                   | 17.2 [12.6, 22.1]                   | 3.2 [-20.1, 18.2]                     |
| ('Lahore', 2020)    | 12.3 [10.2, 14.6]                         | 23.4 [17.9, 28.8]                          | 13.9 [10.9, 17.1]                  | 24.0 [18.2, 29.2]                   | 9.8 [-12.7, 28.0]                     |
| ('Lahore', 2021)    | 10.5 [7.0, 14.8]                          | 18.5 [13.0, 24.0]                          | 10.2 [6.8, 13.6]                   | 19.6 [12.8, 25.7]                   | nan                                   |
| ('Lahore', 2022)    | 18.3 [16.2, 20.4]                         | 29.4 [22.7, 36.5]                          | 19.5 [17.0, 21.9]                  | 30.6 [23.3, 37.7]                   | nan                                   |
| ('Lahore', 2023)    | 19.8 [15.6, 24.0]                         | 12.9 [9.6, 16.0]                           | 18.7 [15.3, 22.2]                  | 14.0 [11.0, 17.6]                   | nan                                   |
| ('Lahore', 2024)    | 15.6 [13.3, 18.4]                         | 17.3 [13.9, 21.6]                          | 16.5 [14.1, 19.0]                  | 18.3 [14.2, 22.0]                   | -37.6 [-59.9, -10.3]                  |
| ('Peshawar', 2019)  | 0.6 [0.1, 1.0]                            | 0.9 [0.1, 2.0]                             | 0.6 [0.1, 1.2]                     | 1.0 [0.1, 2.5]                      | 1.1 [-0.0, 2.6]                       |
| ('Peshawar', 2020)  | 0.3 [0.1, 0.5]                            | 0.7 [0.1, 1.7]                             | 0.5 [0.1, 1.1]                     | 0.9 [0.1, 1.9]                      | 0.0 [-0.0, 0.0]                       |
| ('Peshawar', 2021)  | 0.3 [-0.0, 1.1]                           | 1.2 [0.1, 3.0]                             | 0.5 [0.0, 1.3]                     | 1.5 [0.1, 3.6]                      | 0.0 [-0.0, 0.0]                       |
| ('Peshawar', 2022)  | 0.8 [0.0, 1.9]                            | 1.5 [0.2, 3.1]                             | 0.7 [-0.0, 1.7]                    | 1.6 [0.2, 3.7]                      | 0.0 [-0.0, 0.0]                       |
| ('Peshawar', 2023)  | 1.0 [0.3, 1.8]                            | 1.5 [0.4, 3.1]                             | 1.0 [0.2, 1.8]                     | 1.5 [0.5, 2.8]                      | 1.1 [-0.0, 2.7]                       |
| ('Peshawar', 2024)  | 0.9 [0.5, 1.5]                            | 1.8 [0.9, 2.8]                             | 1.2 [0.5, 2.0]                     | 2.1 [1.1, 3.2]                      | -0.4 [-2.4, 1.7]                      |

### Season-averaged share by station (mean over seasons)
| station   |   ('E1 zero-fire counterfactual', 'lgbm') |   ('E1 zero-fire counterfactual', 'ridge') |   ('E2 met normalisation', 'lgbm') |   ('E2 met normalisation', 'ridge') |   ('E3 zero-upwind baseline', 'none') |
|:----------|------------------------------------------:|-------------------------------------------:|-----------------------------------:|------------------------------------:|--------------------------------------:|
| Islamabad |                                       1   |                                        1.7 |                                1   |                                 2   |                                  -0.3 |
| Karachi   |                                       8.5 |                                       13.6 |                                9   |                                12.5 |                                   9   |
| Lahore    |                                      14.7 |                                       19.7 |                               15.1 |                                20.6 |                                  -8.2 |
| Peshawar  |                                       0.6 |                                        1.3 |                                0.8 |                                 1.4 |                                   0.3 |

### Worst 20 days per season: E1 share (%)
|                     |   lgbm |   ridge |
|:--------------------|-------:|--------:|
| ('Islamabad', 2019) |    0.2 |     0.6 |
| ('Islamabad', 2020) |    0.5 |     0.6 |
| ('Islamabad', 2021) |    0.8 |     2.3 |
| ('Islamabad', 2022) |    0   |     0.1 |
| ('Islamabad', 2023) |    1.4 |     1.3 |
| ('Islamabad', 2024) |    1.3 |     2   |
| ('Karachi', 2019)   |    9   |    12.4 |
| ('Karachi', 2020)   |   10   |    17.3 |
| ('Karachi', 2021)   |    4.8 |    13.6 |
| ('Karachi', 2022)   |   13.6 |    16.5 |
| ('Karachi', 2023)   |    9.9 |    17.4 |
| ('Karachi', 2024)   |   14   |    17.8 |
| ('Lahore', 2019)    |   15.1 |    22   |
| ('Lahore', 2020)    |   14   |    27.4 |
| ('Lahore', 2021)    |   13.6 |    18.5 |
| ('Lahore', 2022)    |   18.6 |    23.6 |
| ('Lahore', 2023)    |   22.2 |    16   |
| ('Lahore', 2024)    |   16.3 |    16.3 |
| ('Peshawar', 2019)  |    0.6 |     1.7 |
| ('Peshawar', 2020)  |    0   |     0.9 |
| ('Peshawar', 2021)  |    0   |     0   |
| ('Peshawar', 2022)  |    0   |     0   |
| ('Peshawar', 2023)  |    1   |     1.3 |
| ('Peshawar', 2024)  |    1   |     1.4 |

## 5. Validity tests with pre-specified pass/fail criteria (10_validity_tests.py)
Ridge coefficients are per SD of log(1 + fires) on log PM2.5; intervals from a weekly block bootstrap (300 replicates). Placebo primary rule: downwind not significantly positive and upwind minus downwind above 0; two-sided rule also requires the downwind CI to include 0.
| test                |   ring_km | lag        | estimate_name                              |   estimate |    ci_lo |    ci_hi | contrast_name                           |   contrast |   contrast_ci_lo |   contrast_ci_hi | verdict   | verdict_two_sided   |
|:--------------------|----------:|:-----------|:-------------------------------------------|-----------:|---------:|---------:|:----------------------------------------|-----------:|-----------------:|-----------------:|:----------|:--------------------|
| P placebo           |        50 | 0          | downwind coef                              |     0.0319 |   0.0022 |   0.0608 | upwind - downwind                       |    -0.0303 |          -0.066  |           0.0034 | FAIL      | FAIL                |
| P placebo           |        50 | 1          | downwind coef                              |     0.025  |  -0.0033 |   0.0496 | upwind - downwind                       |    -0.0343 |          -0.0613 |          -0.0011 | FAIL      | FAIL                |
| L lag decay         |        50 | 0+1 vs 2+3 | upwind lag0+lag1 coef                      |    -0.0067 |  -0.042  |   0.0312 | (lag0+lag1) - (lag2+lag3)               |    -0.0089 |          -0.0532 |           0.0387 | FAIL      | nan                 |
| P placebo           |       150 | 0          | downwind coef                              |    -0.033  |  -0.0628 |  -0.0015 | upwind - downwind                       |     0.0356 |          -0.0018 |           0.0724 | FAIL      | FAIL                |
| P placebo           |       150 | 1          | downwind coef                              |    -0.015  |  -0.0435 |   0.0076 | upwind - downwind                       |     0.0008 |          -0.0394 |           0.0514 | FAIL      | FAIL                |
| L lag decay         |       150 | 0+1 vs 2+3 | upwind lag0+lag1 coef                      |    -0.0115 |  -0.0566 |   0.0468 | (lag0+lag1) - (lag2+lag3)               |    -0.0423 |          -0.1006 |           0.0137 | FAIL      | nan                 |
| P placebo           |       300 | 0          | downwind coef                              |    -0.0312 |  -0.0601 |  -0.0052 | upwind - downwind                       |     0.0589 |           0.0268 |           0.0984 | PASS      | FAIL                |
| P placebo           |       300 | 1          | downwind coef                              |    -0.0029 |  -0.025  |   0.0177 | upwind - downwind                       |     0.0386 |           0.0077 |           0.0701 | PASS      | PASS                |
| L lag decay         |       300 | 0+1 vs 2+3 | upwind lag0+lag1 coef                      |     0.064  |   0.0236 |   0.1051 | (lag0+lag1) - (lag2+lag3)               |     0.0459 |          -0.0027 |           0.0893 | FAIL      | nan                 |
| C control city      |       nan | nan        | Karachi season-mean E1 share (%)           |     8.1387 |   2.8    |  16.6    | fraction of seasons whose CI includes 0 |     0      |         nan      |         nan      | FAIL      | nan                 |
| G distance gradient |       nan | nan        | Lahore season-mean E1 share (%)            |    14.8636 | nan      | nan      | max(Islamabad, Peshawar) share (%)      |     0.9675 |         nan      |         nan      | PASS      | nan                 |
| S skill             |       nan | nan        | largest RMSE(log) change from adding fires |    -0.001  | nan      | nan      | nan                                     |   nan      |         nan      |         nan      | PASS      | nan                 |

### Weather-only residual vs fires by ring and lag (Pearson), Lahore
|   lag |   ('corr_resid_downwind', 50) |   ('corr_resid_downwind', 150) |   ('corr_resid_downwind', 300) |   ('corr_resid_upwind', 50) |   ('corr_resid_upwind', 150) |   ('corr_resid_upwind', 300) |
|------:|------------------------------:|-------------------------------:|-------------------------------:|----------------------------:|-----------------------------:|-----------------------------:|
|     0 |                         0.013 |                         -0.006 |                         -0.022 |                       0.026 |                        0.053 |                        0.082 |
|     1 |                         0.062 |                          0.025 |                         -0.03  |                       0.028 |                        0.072 |                        0.134 |
|     2 |                         0.096 |                          0.072 |                          0.051 |                       0.081 |                        0.092 |                        0.105 |
|     3 |                         0.093 |                          0.082 |                          0.064 |                       0.068 |                        0.094 |                        0.056 |

## 6. Interpretation
### Ridge standardised coefficients on fire counts: upwind vs downwind placebo, by ring and lag
|          |   down |     up |
|:---------|-------:|-------:|
| (50, 0)  |  0.032 |  0.002 |
| (50, 1)  |  0.025 | -0.009 |
| (50, 2)  |  0.012 |  0.009 |
| (50, 3)  |  0.009 | -0.008 |
| (150, 0) | -0.033 |  0.003 |
| (150, 1) | -0.015 | -0.014 |
| (150, 2) | -0.005 |  0.001 |
| (150, 3) | -0.007 |  0.031 |
| (300, 0) | -0.031 |  0.028 |
| (300, 1) | -0.003 |  0.036 |
| (300, 2) |  0.032 |  0.005 |
| (300, 3) |  0.035 |  0.013 |

### LightGBM mean |SHAP| top 15 (log PM2.5 units)
|                             |   mean_abs_shap |
|:----------------------------|----------------:|
| day_of_season               |           0.213 |
| st_Lahore                   |           0.207 |
| st_Islamabad                |           0.117 |
| ws10                        |           0.096 |
| blh_min                     |           0.086 |
| blh_mean                    |           0.074 |
| rh                          |           0.055 |
| t2m                         |           0.035 |
| st_Peshawar                 |           0.034 |
| ws925                       |           0.029 |
| log_fire_up_r300_l1_w45_frp |           0.027 |
| rain_mm                     |           0.025 |
| wdir_sin                    |           0.02  |
| log_fire_up_r300_l1_w45_n   |           0.015 |
| wdir_cos                    |           0.01  |

## 7. Diagnostics (09_diagnostics.py)
### Logistic regression: hazardous days (PM2.5 > 150 µg/m³), leave-one-season-out
| features      | subset       |    n |   positives |   auc |   average_precision |   log_loss |   brier |   recall@0.5 |   f1@0.5 |
|:--------------|:-------------|-----:|------------:|------:|--------------------:|-----------:|--------:|-------------:|---------:|
| weather       | all stations | 2620 |         706 | 0.903 |               0.806 |      0.345 |   0.104 |        0.659 |    0.709 |
| weather       | Lahore       |  662 |         445 | 0.839 |               0.912 |      0.464 |   0.151 |        0.879 |    0.844 |
| weather       | Islamabad    |  710 |          44 | 0.714 |               0.138 |      0.216 |   0.057 |        0     |    0     |
| weather       | Peshawar     |  693 |         195 | 0.785 |               0.577 |      0.478 |   0.161 |        0.379 |    0.465 |
| weather       | Karachi      |  555 |          22 | 0.695 |               0.098 |      0.203 |   0.038 |        0     |    0     |
| weather+fires | all stations | 2620 |         706 | 0.905 |               0.816 |      0.341 |   0.103 |        0.67  |    0.713 |
| weather+fires | Lahore       |  662 |         445 | 0.862 |               0.927 |      0.443 |   0.142 |        0.885 |    0.851 |
| weather+fires | Islamabad    |  710 |          44 | 0.747 |               0.139 |      0.211 |   0.057 |        0     |    0     |
| weather+fires | Peshawar     |  693 |         195 | 0.776 |               0.549 |      0.487 |   0.165 |        0.405 |    0.473 |
| weather+fires | Karachi      |  555 |          22 | 0.698 |               0.107 |      0.205 |   0.038 |        0     |    0     |

Fire terms in the hazardous-day model (log-odds per standard deviation):
| feature                     |   log_odds_per_sd |   odds_ratio_per_sd |
|:----------------------------|------------------:|--------------------:|
| log_fire_up_r50_l0_w45_n    |            -0.197 |               0.821 |
| log_fire_up_r150_l0_w45_n   |             0.168 |               1.183 |
| log_fire_up_r300_l0_w45_n   |             0.163 |               1.178 |
| log_fire_up_r50_l1_w45_n    |            -0.203 |               0.816 |
| log_fire_up_r150_l1_w45_n   |             0.115 |               1.122 |
| log_fire_up_r300_l1_w45_n   |             0.192 |               1.212 |
| log_fire_up_r50_l2_w45_n    |             0.358 |               1.43  |
| log_fire_up_r150_l2_w45_n   |            -0.087 |               0.916 |
| log_fire_up_r300_l2_w45_n   |            -0.292 |               0.746 |
| log_fire_up_r50_l3_w45_n    |            -0.189 |               0.828 |
| log_fire_up_r150_l3_w45_n   |             0.279 |               1.322 |
| log_fire_up_r300_l3_w45_n   |             0.276 |               1.318 |
| log_fire_up_r50_l0_w45_frp  |             0.167 |               1.182 |
| log_fire_up_r150_l0_w45_frp |            -0.103 |               0.903 |
| log_fire_up_r300_l0_w45_frp |             0.036 |               1.037 |
| log_fire_up_r50_l1_w45_frp  |             0.055 |               1.056 |
| log_fire_up_r150_l1_w45_frp |            -0.119 |               0.888 |
| log_fire_up_r300_l1_w45_frp |             0.074 |               1.076 |
| log_fire_up_r50_l2_w45_frp  |            -0.252 |               0.777 |
| log_fire_up_r150_l2_w45_frp |             0.183 |               1.201 |
| log_fire_up_r300_l2_w45_frp |             0.448 |               1.565 |
| log_fire_up_r50_l3_w45_frp  |             0.019 |               1.019 |
| log_fire_up_r150_l3_w45_frp |            -0.192 |               0.825 |
| log_fire_up_r300_l3_w45_frp |            -0.374 |               0.688 |
| log_fire_down_r50_l0_w45_n  |             0.087 |               1.091 |
| log_fire_down_r150_l0_w45_n |            -0.151 |               0.859 |
| log_fire_down_r300_l0_w45_n |            -0.07  |               0.933 |
| log_fire_down_r50_l1_w45_n  |             0.217 |               1.243 |
| log_fire_down_r150_l1_w45_n |            -0.015 |               0.985 |
| log_fire_down_r300_l1_w45_n |            -0.082 |               0.921 |
| log_fire_down_r50_l2_w45_n  |             0.181 |               1.199 |
| log_fire_down_r150_l2_w45_n |             0.037 |               1.037 |
| log_fire_down_r300_l2_w45_n |            -0.064 |               0.938 |
| log_fire_down_r50_l3_w45_n  |             0.207 |               1.23  |
| log_fire_down_r150_l3_w45_n |            -0.175 |               0.839 |
| log_fire_down_r300_l3_w45_n |             0.242 |               1.274 |

### Maximum-likelihood fits to daily PM2.5: AIC by distribution (lower is better)
| subset       |   gamma |   lognormal |   normal |
|:-------------|--------:|------------:|---------:|
| Islamabad    |    7118 |        7122 |     7268 |
| Karachi      |    5618 |        5729 |     5630 |
| Lahore       |    7927 |        7959 |     8011 |
| Peshawar     |    7658 |        7615 |     7932 |
| all stations |   29680 |       29628 |    30911 |

### Normality of ridge held-out residuals
| residuals         |    n |   mean |     std |   skewness |   excess_kurtosis |   shapiro_W |   shapiro_p |   jarque_bera_p |
|:------------------|-----:|-------:|--------:|-----------:|------------------:|------------:|------------:|----------------:|
| log scale         | 2620 | 0.0017 |  0.4264 |    -0.4695 |            4.7826 |      0.9667 |           0 |               0 |
| raw scale (µg/m³) | 2620 | 0.8346 | 59.4312 |     1.5718 |            6.8035 |      0.8927 |           0 |               0 |

### Mutual information with log PM2.5 and with the weather-only residual (bits), top 12
| feature                     |   mi_bits_with_log_pm25 |   mi_bits_with_weather_only_residual |   abs_pearson |   abs_spearman |
|:----------------------------|------------------------:|-------------------------------------:|--------------:|---------------:|
| blh_min                     |                  0.2685 |                               0      |        0.4155 |         0.4254 |
| st_Lahore                   |                  0.2504 |                               0.013  |        0.5254 |         0.5328 |
| day_of_season               |                  0.2294 |                               0.0452 |        0.3532 |         0.3382 |
| t2m                         |                  0.2146 |                               0.0237 |        0.3999 |         0.3811 |
| rh                          |                  0.2004 |                               0.0029 |        0.133  |         0.14   |
| blh_mean                    |                  0.1755 |                               0.0121 |        0.4357 |         0.4307 |
| ws10                        |                  0.1574 |                               0      |        0.3694 |         0.3725 |
| log_fire_up_r150_l1_w45_n   |                  0.1516 |                               0.0107 |        0.3672 |         0.3822 |
| log_fire_up_r150_l3_w45_n   |                  0.1486 |                               0      |        0.3714 |         0.3733 |
| log_fire_up_r150_l3_w45_frp |                  0.1287 |                               0.0072 |        0.3709 |         0.3701 |
| log_fire_up_r150_l0_w45_frp |                  0.1274 |                               0.0221 |        0.3567 |         0.3613 |
| log_fire_up_r150_l1_w45_frp |                  0.1237 |                               0.0193 |        0.372  |         0.3798 |

### Ridge by batch gradient descent vs closed form
|   iteration |     loss |   max_abs_diff_vs_closed_form |
|------------:|---------:|------------------------------:|
|           1 | 0.327322 |                      0.190382 |
|           2 | 0.283705 |                      0.181643 |
|           5 | 0.224579 |                      0.155912 |
|          10 | 0.195862 |                      0.129984 |
|          20 | 0.181493 |                      0.104566 |
|          50 | 0.173403 |                      0.060025 |
|         100 | 0.171429 |                      0.025927 |
|         200 | 0.170943 |                      0.008555 |
|         500 | 0.17087  |                      0.00235  |
|        1000 | 0.170868 |                      0.000344 |
|        2000 | 0.170867 |                      9e-06    |
|        3000 | 0.170867 |                      0        |

Closed-form objective 0.170867; alpha 123.285; step size 0.0323.
### Ten worst-predicted days (LightGBM weather+fires, held out)
| station   | date       |    obs |   pred_ugm3 |   resid_ugm3 |   resid_log |   blh_min |   ws10 |    rh |   rain_mm |   fire_up_r300_l1_w45_n |   fire_up_r150_l0_w45_n |
|:----------|:-----------|-------:|------------:|-------------:|------------:|----------:|-------:|------:|----------:|------------------------:|------------------------:|
| Peshawar  | 2023-01-07 | 574.96 |      124.85 |       450.11 |        1.56 |     22.79 |   1.84 | 66.76 |      0    |                       0 |                       0 |
| Lahore    | 2024-11-14 | 621.12 |      206.68 |       414.44 |        1.13 |     14.97 |   1.29 | 88.34 |      0.15 |                     130 |                       0 |
| Lahore    | 2024-11-06 | 565.63 |      172.14 |       393.49 |        1.22 |     14.3  |   1.33 | 75.12 |      0    |                       0 |                       0 |
| Peshawar  | 2024-01-08 | 504.71 |      158.16 |       346.55 |        1.19 |     15.91 |   1.42 | 59.01 |      0.02 |                       0 |                       0 |
| Lahore    | 2024-11-11 | 466.58 |      140.73 |       325.85 |        1.23 |     39.76 |   1.81 | 88.82 |      3.83 |                      28 |                       8 |
| Lahore    | 2024-11-08 | 516.75 |      193.69 |       323.06 |        1.01 |     42.49 |   1.54 | 79.06 |      0    |                     310 |                      96 |
| Peshawar  | 2024-01-09 | 455.46 |      137.39 |       318.07 |        1.23 |     18.78 |   1.49 | 49.98 |      0    |                       0 |                       0 |
| Lahore    | 2024-11-07 | 513.88 |      219.62 |       294.25 |        0.88 |     12.87 |   1.25 | 76.02 |      0    |                       0 |                     173 |
| Peshawar  | 2020-01-01 | 397.13 |      116.22 |       280.91 |        1.26 |     28.19 |   1.82 | 60.44 |      0.15 |                       0 |                       0 |
| Peshawar  | 2024-01-26 | 398.83 |      123.67 |       275.17 |        1.2  |     12.3  |   1.13 | 58.66 |      0.3  |                       0 |                       0 |

### Mean held-out residual by quintile of upwind fires (300 km ring, lag 1), Lahore
| quintile   |   n |   var_mean |   mean_resid_log |   rmse_log |   obs_mean |
|:-----------|----:|-----------:|-----------------:|-----------:|-----------:|
| Q1         | 133 |      0     |            0.006 |      0.374 |    176.465 |
| Q2         | 132 |      0.689 |            0.024 |      0.356 |    219.6   |
| Q3         | 132 |      3.773 |           -0.004 |      0.313 |    208.234 |
| Q4         | 132 |     11.379 |           -0.03  |      0.279 |    228.717 |
| Q5         | 133 |    102.301 |            0.027 |      0.41  |    233.207 |
