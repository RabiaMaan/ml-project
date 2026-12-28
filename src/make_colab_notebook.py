"""Build notebooks/colab_pipeline.ipynb: a self-contained notebook that carries config.yaml and every
script in src/ as embedded files, fetches the interim and processed tables from the GitHub repository,
runs the modelling stage, and displays the results. Rebuild it after any change to src/ or config.yaml:

    python src/make_colab_notebook.py            # QUICK = False in the notebook (full tuning, 300 bootstraps)
    python src/make_colab_notebook.py --quick OUT # test build with QUICK = True written to OUT
"""
import sys
from pathlib import Path
import nbformat as nbf

REPO_RAW = "https://raw.githubusercontent.com/RabiaMaan/ml-project/main"
SCRIPTS = ["common", "dips", "download_worldcover", "01_pm25", "02_fires", "03c_era5_timeseries",
           "04_features", "05_merge", "00_eda", "00b_quality_checks", "06_models", "07_attribution", "09_diagnostics", "10_validity_tests",
           "12_confounding_checks", "13_final_extensions", "14_spring_test", "15_future_fire_placebo", "16_weather_regimes", "17_wind_identified_share", "11_figures", "08_summary", "make_manifest"]
DATA = ["data/interim/pm25_daily.parquet", "data/interim/fires_crop.parquet", "data/interim/met_daily.parquet",
        "data/interim/fire_features.parquet", "data/interim/log_pm25.csv", "data/interim/log_fires.csv",
        "data/interim/log_met.csv", "data/interim/log_features.csv", "data/interim/log_merge.csv",
        "data/processed/station_day.parquet"]
quick = "--quick" in sys.argv
out_path = Path(sys.argv[sys.argv.index("--quick") + 1]) if quick else Path("notebooks/colab_pipeline.ipynb")

cells = []
cells.append(f'''# Smoke or Stagnation: self-contained pipeline notebook (CS 871).
# Runs anywhere. On Google Colab it recreates the project under /content/ml-project. On any computer, opened from the
# notebooks/ folder of a clone of the repository, it uses the repository's own files and data and writes results back
# into it; opened anywhere else it recreates the project in ./ml-project. Everything needed is in the cells: config.yaml,
# every script in src/, the data fetch, the model runs and the result tables. The raw-data stage (3 GB of downloads
# and a Copernicus key) is optional; by default the interim and processed tables are reused or fetched.
QUICK = {quick}            # True: default hyperparameters and 50 bootstraps, about 5 min. False: full run, 30-60 min on Colab.
RUN_FROM_RAW = False       # True: download raw AirNow, FIRMS, WorldCover and ERA5 and rebuild the tables (slow, needs ~/.cdsapirc).
REPO_RAW = "{REPO_RAW}"
import os, sys, subprocess
from pathlib import Path
here = Path.cwd()
if Path("/content").exists():
    ROOT, IN_CLONE = Path("/content/ml-project"), False
elif (here.parent / "config.yaml").exists() and (here.parent / "src").is_dir():
    ROOT, IN_CLONE = here.parent, True          # opened from notebooks/ inside a clone
elif (here / "config.yaml").exists() and (here / "src").is_dir():
    ROOT, IN_CLONE = here, True                 # opened from the repository root
else:
    ROOT, IN_CLONE = here / "ml-project", False
for d in ("src", "data/raw", "data/interim", "data/processed", "results", "notebooks"):
    (ROOT / d).mkdir(parents=True, exist_ok=True)
os.chdir(ROOT); os.environ["QUICK"] = "1" if QUICK else "0"


def write(rel, text):
    """Write an embedded file; inside a clone an existing file is kept so local edits are never overwritten."""
    p = ROOT / rel
    if IN_CLONE and p.exists():
        return
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding="utf-8"); print("wrote", rel)


print("working in", ROOT, "| inside a clone:", IN_CLONE)''')
cells.append('''subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pandas>=2.2", "pyarrow", "numpy", "scipy", "xarray", "netcdf4",
                "cdsapi>=0.7", "ecmwf-datastores-client", "rasterio", "pyyaml", "requests", "matplotlib", "scikit-learn",
                "lightgbm", "shap", "tabulate"], check=True)
print("packages ready")''')
def embed(rel):
    text = Path(rel).read_text(encoding="utf-8")
    assert "'''" not in text, f"{rel} contains a triple single quote and cannot be embedded"
    return f"write({rel!r}, r'''{text}''')"


cells.append(embed("config.yaml"))
for name in SCRIPTS:
    cells.append(embed(f"src/{name}.py"))
cells.append('''# Data. Default: fetch the interim and processed tables produced by scripts 01-05 from the repository.
# The repository is private: an anonymous fetch returns 404, so the cell asks for a GitHub personal access
# token (read access to the repo is enough). Alternatives: set ML_PROJECT_SOURCE to a local copy of the
# project, or upload the files listed below into data/interim and data/processed by hand.
import shutil, requests
from getpass import getpass
FILES = ''' + repr(DATA) + '''
if not RUN_FROM_RAW:
    missing = [rel for rel in FILES if not (Path(rel).exists() and Path(rel).stat().st_size > 0)]
    src_dir = os.environ.get("ML_PROJECT_SOURCE")
    if missing and src_dir:
        for rel in missing:
            shutil.copy(Path(src_dir) / rel, rel); print("copied", rel)
        missing = []
    headers = {}
    for rel in missing:
        r = requests.get(f"{REPO_RAW}/{rel}", headers=headers, timeout=120)
        if r.status_code == 404 and not headers:
            headers = {"Authorization": "token " + getpass("GitHub token with read access to the repository: ").strip()}
            r = requests.get(f"{REPO_RAW}/{rel}", headers=headers, timeout=120)
        r.raise_for_status()
        Path(rel).write_bytes(r.content); print("fetched", rel, len(r.content) // 1000, "kB")
    for rel in FILES:
        assert Path(rel).stat().st_size > 0, rel
    print("data ready")''')
cells.append('''# Optional raw-data stage. Rebuilds data/interim and data/processed from the original sources.
# AirNow: EPA-supplied mirror of the embassy archive. FIRMS: NASA yearly country CSVs, no key. WorldCover: ESA tiles (~3 GB).
# ERA5: CDS point time-series, needs a ~/.cdsapirc with url and key (https://cds.climate.copernicus.eu/how-to-api).
if RUN_FROM_RAW:
    import yaml
    cfg = yaml.safe_load(open("config.yaml")); years = range(2019, 2026)
    Path("data/raw/airnow").mkdir(exist_ok=True); Path("data/raw/firms").mkdir(exist_ok=True)
    mirror = "https://raw.githubusercontent.com/dolekhanhdang/Air-Quality-Data-from-U.S.-Embassies/main/Data"
    for city in cfg["stations"]:
        for y in years:
            dst = Path(f"data/raw/airnow/{city}_PM2.5_{y}_YTD.csv")
            if dst.exists():
                continue
            r = requests.get(f"{mirror}/{city}/{y}/{city}_PM2.5_{y}_YTD.csv", timeout=120)
            if r.ok and r.text.lstrip().startswith("Site"):
                dst.write_text(r.text); print("airnow", dst.name)
            else:
                print("missing on mirror:", city, y)
    for country in ("Pakistan", "India"):
        for y in years:
            dst = Path(f"data/raw/firms/viirs-snpp_{y}_{country}.csv")
            if dst.exists():
                continue
            url = f"https://firms.modaps.eosdis.nasa.gov/data/country/viirs-snpp/{y}/viirs-snpp_{y}_{country}.csv"
            with requests.get(url, stream=True, timeout=300) as r:
                r.raise_for_status(); size = int(r.headers.get("Content-Length", 0))
                with open(dst, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
            assert size == 0 or dst.stat().st_size == size, f"truncated download {dst}"
            print("firms", dst.name)
    for s in ("download_worldcover", "01_pm25", "02_fires", "03c_era5_timeseries", "04_features", "05_merge"):
        print("=== running", s, flush=True); subprocess.run([sys.executable, f"src/{s}.py"], check=True)''')
cells.append('''# Modelling stage: EDA, leave-one-season-out models, attribution, diagnostics, validity tests, confounding checks, summary.
for s in ("00_eda", "00b_quality_checks", "06_models", "07_attribution", "09_diagnostics", "10_validity_tests", "12_confounding_checks",
          "13_final_extensions", "14_spring_test", "15_future_fire_placebo", "16_weather_regimes", "17_wind_identified_share", "11_figures", "08_summary"):
    print("=== running", s, flush=True)
    subprocess.run([sys.executable, f"src/{s}.py"], check=True)
print("done; results in", ROOT / "results")''')
# Result display cells (same as notebooks/project_walkthrough.ipynb)
cells += [
r'''import numpy as np, pandas as pd, yaml
from IPython.display import Image, display
pd.set_option("display.width", 200); pd.set_option("display.max_columns", 40)
R, E, I = Path("results"), Path("results/eda"), Path("data/interim")
logs = {p.stem: pd.read_csv(p, index_col=0).iloc[:, 0] for p in sorted(I.glob("log_*.csv"))}
for k, v in logs.items():
    print(f"--- {k}"); print(v.to_string()); print()''',
r'''df = pd.read_parquet("data/processed/station_day.parquet")
smog = df[df.smog_season]
print(df.shape, "station-days;", len(smog), "smog-season rows")
pd.DataFrame({"station_days": df.groupby("station").size(), "smog_rows": smog.groupby("station").size(),
              "seasons": smog.groupby("station").season.nunique(), "days_over_150": (smog.pm25_mean > 150).groupby(smog.station).sum(),
              "first": df.groupby("station").date.min().dt.date, "last": df.groupby("station").date.max().dt.date})''',
r'''smog.groupby(["station", "season"]).size().unstack(0)''',
r'''for name in ["fig_pm25_distribution", "fig_seasonal_cycle", "fig_pm25_daily_series", "fig_fires_monthly",
             "fig_fire_map_oct_nov", "fig_correlation_matrix", "fig_lahore_fires_vs_pm25"]:
    display(Image(filename=str(E / f"{name}.png"), width=900))''',
r'''pd.read_csv(R / "loso_scores_pooled.csv")''',
r'''pd.read_csv(R / "loso_train_vs_test.csv")''',
r'''display(Image(filename=str(R / "fig_learning_curve.png"), width=600))
display(Image(filename=str(R / "fig_lahore_loso_timeseries.png"), width=1000))''',
r'''A = pd.read_csv(R / "fire_share_three_estimators.csv")
A["cell"] = A.fire_share_pct.round(1).astype(str) + " [" + A.ci_lo.round(1).astype(str) + ", " + A.ci_hi.round(1).astype(str) + "]"
display(A.pivot_table(index=["station", "season"], columns=["estimator", "model"], values="cell", aggfunc="first"))
A.groupby(["station", "estimator", "model"]).fire_share_pct.mean().round(1).unstack(["estimator", "model"])''',
r'''pd.read_csv(R / "fire_share_worst20.csv").pivot_table(index=["station", "season"], columns="model", values="fire_share_pct").round(1)''',
r'''V = pd.read_csv(R / "validity_tests.csv")
V[["test", "ring_km", "lag", "estimate_name", "estimate", "ci_lo", "ci_hi", "contrast", "contrast_ci_lo", "contrast_ci_hi", "verdict", "verdict_two_sided"]]''',
r'''coef = pd.read_csv(R / "ridge_coefficients_standardised.csv", index_col=0).iloc[:, 0]
rows = []
for c in coef.index:
    if "fire_" in c and c.endswith("_n"):
        p = c.replace("log_fire_", "").split("_")
        rows.append({"sector": p[0], "ring_km": int(p[1][1:]), "lag": int(p[2][1:]), "coef": round(coef[c], 3)})
display(pd.DataFrame(rows).pivot_table(index=["ring_km", "lag"], columns="sector", values="coef"))
display(Image(filename=str(R / "fig_shap_summary.png"), width=700))
pd.read_csv(R / "lgbm_shap_mean_abs.csv", index_col=0).head(15)''',
r'''display(pd.read_csv(R / "mle_distribution_fit.csv").pivot(index="subset", columns="distribution", values="aic").round(0))
display(Image(filename=str(R / "fig_residual_qq.png"), width=800))
pd.read_csv(R / "residual_normality.csv")''',
r'''display(Image(filename=str(R / "fig_mutual_information.png"), width=650))
display(pd.read_csv(R / "feature_relevance_mutual_information.csv").head(15))
pd.read_csv(R / "feature_relevance_mutual_information.csv").head(5)''',
r'''# Confounding checks (12_confounding_checks.py): can the fire effect be separated from the season it shares with winter weather?
# Variants: main run; no day_of_season; fire features as deviations from the weekly norm; one model per city.
C = pd.read_csv(R / "confounding_checks.csv")
display(C[C.station == "all"][["variant", "model", "r2_weather", "r2_fires", "rmse_change"]].round(3))
display(C[C.station != "all"].pivot_table(index=["variant", "model"], columns="station", values="share_pct").round(1))
print("Lahore zero-fire share (%) in the burning months and after them")
display(pd.read_csv(R / "confounding_dose_response.csv"))
Pl = pd.read_csv(R / "confounding_placebo.csv")
Pl[Pl.ring_km == 300][["variant", "subset", "lag", "upwind", "downwind", "contrast", "contrast_lo", "contrast_hi", "verdict"]]''',
r'''# Final-report extensions (13_final_extensions.py): station-specific models and the control-city test,
# quantile prediction intervals, error by wind sector, lagged-PM2.5 sensitivity.
F = R / "final"
S = pd.read_csv(F / "station_specific_fire_shares.csv")
display(S.pivot_table(index=["station", "season"], columns="model", values="fire_share_pct"))
display(pd.read_csv(F / "control_city_station_specific_test.csv"))
display(pd.read_csv(F / "prediction_interval_coverage.csv"))
Wd = pd.read_csv(F / "error_analysis_by_wind_sector.csv"); display(Wd[Wd.station == "Lahore"])
display(pd.read_csv(F / "lagged_pm25_sensitivity.csv"))
# Spring wheat-burning test (14_spring_test.py): the same analysis in April-May, without winter stagnation
display(pd.read_csv(F / "spring_context.csv"))
display(pd.read_csv(F / "spring_skill_share.csv"))
Sp = pd.read_csv(F / "spring_placebo.csv"); display(Sp[Sp.ring_km == 300])
# Future-fire placebo (15) and k-means weather regimes (16)
Fu = pd.read_csv(F / "future_fire_placebo.csv"); display(Fu[Fu.ring_km == 300])
display(pd.read_csv(F / "weather_regimes_summary.csv"))
Wr = pd.read_csv(F / "weather_regimes.csv"); display(Wr[Wr.station == "Lahore"])
# Wind-identified share (17): zero-fire share from upwind-minus-downwind coefficients only
pd.read_csv(F / "wind_identified_share.csv")''',
r'''for name in ["fig_fire_share_ci", "fig_placebo_coefficients", "fig_obs_vs_pred", "fig_wind_vs_fires_lahore", "fig_model_metrics"]:
    display(Image(filename=str(R / f"{name}.png"), width=900))''',
r'''display(pd.read_csv(R / "worst_predicted_days.csv").head(10))
print((R / "SUMMARY.md").read_text(encoding="utf-8")[:3000])''',
]
nb = nbf.v4.new_notebook()
nb.cells = [nbf.v4.new_code_cell(c) for c in cells]
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out_path.parent.mkdir(parents=True, exist_ok=True)
nbf.write(nb, str(out_path))
print("wrote", out_path, len(cells), "cells, QUICK =", quick)
