#!/usr/bin/env python3
"""
Stage 3B — benchmark_against_persistence.py
============================================
Constructs a Persistence Forecast (Forecast(T+h) = ERA5(T0)) and compares
it against GraphCast for RMSE and MAE across all variables and lead times.

Evaluation hierarchy:
                ERA5 (Ground Truth)
                      ▲
          ┌───────────┴───────────┐
          │                       │
    Persistence           GraphCast_small
         [Future: HRES can be added here as a third branch in Stage 5]

Outputs
-------
reports/baseline_comparison.csv

Usage:
    python validation/benchmark_against_persistence.py
"""

import sys
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

logging.basicConfig(level=logging.INFO,
                    format="[%(asctime)s %(levelname)s] %(message)s",
                    datefmt="%H:%M:%S")
log = logging.getLogger("Baseline")

FORECAST_72H  = Path("outputs/2016/01/01/forecast_72h.nc")
PRESSURE_FILE = Path("datasets/era5/2016/era5_pressure_2016_01.nc")
SURFACE_FILE  = Path("datasets/era5/2016/era5_surface_2016_01.nc")
REPORTS_DIR   = Path("reports")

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


def rmse(a: np.ndarray, p: np.ndarray) -> float:
    mask = ~(np.isnan(a) | np.isnan(p))
    return float(np.sqrt(np.mean((p[mask] - a[mask]) ** 2))) if mask.any() else np.nan


def mae(a: np.ndarray, p: np.ndarray) -> float:
    mask = ~(np.isnan(a) | np.isnan(p))
    return float(np.mean(np.abs(p[mask] - a[mask]))) if mask.any() else np.nan


def main():
    for f in [FORECAST_72H, PRESSURE_FILE, SURFACE_FILE]:
        if not f.exists():
            log.error(f"Required file not found: {f}")
            sys.exit(1)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    log.info("Loading 72h forecast…")
    fc = xr.open_dataset(FORECAST_72H)
    n_steps   = len(fc.time)
    lead_hours = [(s + 1) * 6 for s in range(n_steps)]

    log.info("Loading ERA5 ground truth…")
    ds_p = align(xr.open_dataset(PRESSURE_FILE))
    ds_s = align(xr.open_dataset(SURFACE_FILE))
    ds_truth = xr.merge([ds_p, ds_s])
    rename = {k: v for k, v in VAR_RENAME_MAP.items()
              if k in ds_truth.data_vars and v not in ds_truth.data_vars}
    if rename:
        ds_truth = ds_truth.rename(rename)

    T0_IDX = 1  # T0 is the 06:00 timestep
    # ERA5 at T0 (the persistence state, frozen for all lead times)
    era5_t0 = ds_truth.isel(time=T0_IDX)
    # ERA5 ground truth at each forecast lead time
    truth_steps = ds_truth.isel(time=slice(T0_IDX + 1, T0_IDX + 1 + n_steps))

    records = []

    for s in range(n_steps):
        lh = lead_hours[s]
        log.info(f"Benchmarking lead +{lh}h …")
        fc_step  = fc.isel(time=s)
        tru_step = truth_steps.isel(time=s)

        for var in fc.data_vars:
            if var not in tru_step.data_vars or var not in era5_t0.data_vars:
                continue

            gc_arr   = fc_step[var].values
            tru_arr  = tru_step[var].values
            pers_arr = era5_t0[var].values

            # Broadcast persistence to match truth shape (no level squeeze needed)
            if "level" in fc[var].dims:
                for lvl in fc.level.values:
                    g = fc_step[var].sel(level=lvl).values
                    t = tru_step[var].sel(level=lvl).values
                    p = era5_t0[var].sel(level=lvl).values
                    gc_rmse = rmse(t, g); gc_mae = mae(t, g)
                    ps_rmse = rmse(t, p); ps_mae = mae(t, p)
                    winner = "GraphCast" if gc_rmse < ps_rmse else "Persistence"
                    records.append({
                        "variable": var, "level": int(lvl), "lead_hours": lh,
                        "graphcast_rmse": gc_rmse, "persist_rmse": ps_rmse,
                        "graphcast_mae":  gc_mae,  "persist_mae":  ps_mae,
                        "winner": winner,
                    })
            else:
                gc_rmse = rmse(tru_arr, gc_arr);   gc_mae = mae(tru_arr, gc_arr)
                ps_rmse = rmse(tru_arr, pers_arr); ps_mae = mae(tru_arr, pers_arr)
                winner = "GraphCast" if gc_rmse < ps_rmse else "Persistence"
                records.append({
                    "variable": var, "level": "surface", "lead_hours": lh,
                    "graphcast_rmse": gc_rmse, "persist_rmse": ps_rmse,
                    "graphcast_mae":  gc_mae,  "persist_mae":  ps_mae,
                    "winner": winner,
                })

    fc.close(); ds_p.close(); ds_s.close()

    df = pd.DataFrame(records)
    csv_path = REPORTS_DIR / "baseline_comparison.csv"
    df.to_csv(csv_path, index=False)
    log.info(f"Saved → {csv_path}")

    # ── Quick summary ─────────────────────────────────────────────────────────
    surf = df[df["level"] == "surface"]
    gc_wins = (surf["winner"] == "GraphCast").sum()
    ps_wins = (surf["winner"] == "Persistence").sum()
    log.info(f"\n{'='*50}")
    log.info(f"  Baseline Comparison Summary (surface vars)")
    log.info(f"  GraphCast wins : {gc_wins} / {len(surf)} comparisons")
    log.info(f"  Persistence wins: {ps_wins} / {len(surf)} comparisons")
    overall = "GraphCast" if gc_wins >= ps_wins else "Persistence"
    log.info(f"  Overall winner : {overall}")
    log.info(f"{'='*50}\n")
    log.info("✓ benchmark_against_persistence.py complete.")


if __name__ == "__main__":
    main()
