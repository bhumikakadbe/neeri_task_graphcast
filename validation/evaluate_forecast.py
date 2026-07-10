#!/usr/bin/env python3
"""
Stage 3B — evaluate_forecast.py
================================
Computes RMSE, MAE, Bias, Pearson Correlation per variable per lead time
from the 72h autoregressive rollout, plus precipitation event scores
(CSI, POD, FAR) at multiple thresholds.

Outputs
-------
reports/leadtime_metrics.csv
reports/validation_summary.md

Usage:
    python validation/evaluate_forecast.py
"""

import sys
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

logging.basicConfig(level=logging.INFO,
                    format="[%(asctime)s %(levelname)s] %(message)s",
                    datefmt="%H:%M:%S")
log = logging.getLogger("Evaluate")

FORECAST_72H = Path("outputs/2016/01/01/forecast_72h.nc")
PRESSURE_FILE = Path("datasets/era5/2016/era5_pressure_2016_01.nc")
SURFACE_FILE  = Path("datasets/era5/2016/era5_surface_2016_01.nc")
REPORTS_DIR   = Path("reports")

# Precipitation thresholds (m, as stored in NetCDF)
PRECIP_THRESHOLDS_M = [0.0001, 0.001, 0.010, 0.020]   # 0.1, 1, 10, 20 mm
PRECIP_THRESHOLDS_MM = [0.1, 1.0, 10.0, 20.0]

VAR_RENAME_MAP = {
    "z": "geopotential", "t": "temperature", "q": "specific_humidity",
    "u": "u_component_of_wind", "v": "v_component_of_wind", "w": "vertical_velocity",
    "t2m": "2m_temperature", "msl": "mean_sea_level_pressure",
    "u10": "10m_u_component_of_wind", "v10": "10m_v_component_of_wind",
    "tp":  "total_precipitation_6hr",
}


def align(ds: xr.Dataset) -> xr.Dataset:
    rename = {}
    if "latitude"       in ds.coords and "lat"   not in ds.dims: rename["latitude"]       = "lat"
    if "longitude"      in ds.coords and "lon"   not in ds.dims: rename["longitude"]      = "lon"
    if "pressure_level" in ds.coords and "level" not in ds.dims: rename["pressure_level"] = "level"
    if "valid_time"     in ds.coords and "time"  not in ds.dims: rename["valid_time"]     = "time"
    if rename:
        ds = ds.rename(rename)
    ds = ds.sortby("lat", ascending=False)
    ds = ds.assign_coords(lon=(ds["lon"] % 360)).sortby("lon")
    if "level" in ds.coords:
        ds = ds.sortby("level", ascending=True)
    return ds


def continuous_metrics(act: np.ndarray, pred: np.ndarray) -> dict:
    mask = ~(np.isnan(act) | np.isnan(pred) | np.isinf(act) | np.isinf(pred))
    a, p = act[mask], pred[mask]
    if len(a) == 0:
        return dict(rmse=np.nan, mae=np.nan, bias=np.nan, corr=np.nan)
    rmse = float(np.sqrt(np.mean((p - a) ** 2)))
    mae  = float(np.mean(np.abs(p - a)))
    bias = float(np.mean(p - a))
    corr = float(np.corrcoef(a, p)[0, 1]) if (np.std(a) > 1e-8 and np.std(p) > 1e-8) else 0.0
    return dict(rmse=rmse, mae=mae, bias=bias, corr=corr)


def precip_metrics(act_m: np.ndarray, pred_m: np.ndarray, threshold_m: float) -> dict:
    a, p = act_m.flatten(), pred_m.flatten()
    hits   = int(np.sum((p >= threshold_m) & (a >= threshold_m)))
    misses = int(np.sum((p <  threshold_m) & (a >= threshold_m)))
    fa     = int(np.sum((p >= threshold_m) & (a <  threshold_m)))
    pod = hits / (hits + misses) if (hits + misses) > 0 else 0.0
    far = fa   / (hits + fa)     if (hits + fa) > 0     else 0.0
    csi = hits / (hits + fa + misses) if (hits + fa + misses) > 0 else 0.0
    return dict(pod=float(pod), far=float(far), csi=float(csi))


def main():
    for f in [FORECAST_72H, PRESSURE_FILE, SURFACE_FILE]:
        if not f.exists():
            log.error(f"Required file not found: {f}")
            sys.exit(1)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # ── Load forecast ─────────────────────────────────────────────────────────
    log.info("Loading 72h forecast…")
    fc = xr.open_dataset(FORECAST_72H)
    n_steps = len(fc.time)
    lead_hours = [(s + 1) * 6 for s in range(n_steps)]

    # ── Load ERA5 truth for the matching window ───────────────────────────────
    log.info("Loading ERA5 ground truth…")
    ds_p = align(xr.open_dataset(PRESSURE_FILE))
    ds_s = align(xr.open_dataset(SURFACE_FILE))
    ds_truth = xr.merge([ds_p, ds_s])
    rename = {k: v for k, v in VAR_RENAME_MAP.items()
              if k in ds_truth.data_vars and v not in ds_truth.data_vars}
    if rename:
        ds_truth = ds_truth.rename(rename)

    # T0 index = 1 (06:00); truth steps follow from index 2 onward
    T0_IDX = 1
    truth_steps = ds_truth.isel(time=slice(T0_IDX + 1, T0_IDX + 1 + n_steps))

    records = []

    for s in range(n_steps):
        lh = lead_hours[s]
        log.info(f"Evaluating lead time +{lh}h …")
        fc_step   = fc.isel(time=s)
        tru_step  = truth_steps.isel(time=s)

        for var in fc.data_vars:
            if var not in tru_step.data_vars:
                continue

            pred_arr = fc_step[var].values
            act_arr  = tru_step[var].values

            if "level" in fc[var].dims:
                for lvl in fc.level.values:
                    p = fc_step[var].sel(level=lvl).values
                    a = tru_step[var].sel(level=lvl).values
                    m = continuous_metrics(a, p)
                    records.append({"variable": var, "level": int(lvl),
                                    "lead_hours": lh, **m,
                                    "pod": np.nan, "far": np.nan, "csi": np.nan,
                                    "precip_threshold_mm": np.nan})
            else:
                is_precip = var == "total_precipitation_6hr"
                m = continuous_metrics(act_arr, pred_arr)
                if is_precip:
                    for thr_m, thr_mm in zip(PRECIP_THRESHOLDS_M, PRECIP_THRESHOLDS_MM):
                        pm = precip_metrics(act_arr, pred_arr, thr_m)
                        records.append({"variable": var, "level": "surface",
                                        "lead_hours": lh, **m, **pm,
                                        "precip_threshold_mm": thr_mm})
                else:
                    records.append({"variable": var, "level": "surface",
                                    "lead_hours": lh, **m,
                                    "pod": np.nan, "far": np.nan, "csi": np.nan,
                                    "precip_threshold_mm": np.nan})

    fc.close(); ds_p.close(); ds_s.close()

    df = pd.DataFrame(records)
    csv_path = REPORTS_DIR / "leadtime_metrics.csv"
    df.to_csv(csv_path, index=False)
    log.info(f"Saved → {csv_path}")

    # ── Validation summary markdown ───────────────────────────────────────────
    surface_df = df[df["level"] == "surface"].groupby(["variable", "lead_hours"]).mean(numeric_only=True).reset_index()
    lines = ["# Validation Summary — Stage 3B\n\n",
             "## Continuous Skill (Surface Variables, averaged across initializations)\n\n",
             "| Variable | Lead Hours | RMSE | MAE | Bias | Corr |\n",
             "|---|---|---|---|---|---|\n"]
    for _, row in surface_df.iterrows():
        lines.append(f"| {row['variable']} | {int(row['lead_hours'])}h "
                     f"| {row['rmse']:.4f} | {row['mae']:.4f} "
                     f"| {row['bias']:.4f} | {row['corr']:.4f} |\n")

    precip_df = df[(df["variable"] == "total_precipitation_6hr") &
                   df["precip_threshold_mm"].notna()]
    if not precip_df.empty:
        lines += ["\n## Precipitation Event Skill\n\n",
                  "| Lead Hours | Threshold (mm) | CSI | POD | FAR |\n",
                  "|---|---|---|---|---|\n"]
        for _, row in precip_df.sort_values(["lead_hours", "precip_threshold_mm"]).iterrows():
            lines.append(f"| {int(row['lead_hours'])}h | {row['precip_threshold_mm']} mm "
                         f"| {row['csi']:.4f} | {row['pod']:.4f} | {row['far']:.4f} |\n")

    md_path = REPORTS_DIR / "validation_summary.md"
    md_path.write_text("".join(lines))
    log.info(f"Saved → {md_path}")
    log.info("✓ evaluate_forecast.py complete.")


if __name__ == "__main__":
    main()
