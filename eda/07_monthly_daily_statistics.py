#!/usr/bin/env python3
"""
07_monthly_daily_statistics.py
==============================
Stage 2.5 EDA — Step 7: Daily Statistics for January 2016

Groups all 124 timesteps into 31 calendar days and computes
global-mean mean/std/min/max per day per variable.

Outputs:
  reports/daily_statistics_jan2016.csv
  maps/time_series/daily_temp_anomaly.png   (T2m daily mean + anomaly)

Usage:
    python eda/07_monthly_daily_statistics.py
"""

import sys
import logging
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import xarray as xr

warnings.filterwarnings("ignore")
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s %(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("07_DailyStats")

ROOT          = Path(__file__).resolve().parent.parent
PRESSURE_FILE = ROOT / "datasets/era5/2016/era5_pressure_2016_01.nc"
SURFACE_FILE  = ROOT / "datasets/era5/2016/era5_surface_2016_01.nc"
REPORTS_DIR   = ROOT / "reports"
TS_DIR        = ROOT / "maps/time_series"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
TS_DIR.mkdir(parents=True, exist_ok=True)


def open_ds(path):
    for engine in ("netcdf4", "scipy"):
        try:
            return xr.open_dataset(path, engine=engine)
        except Exception:
            continue
    raise RuntimeError(f"Cannot open {path}")


def get_dim(ds, *cands):
    for c in cands:
        if c in ds.dims:
            return c
    return None


def pick_var(ds, *names):
    for n in names:
        if n in ds.data_vars:
            return n
    return None


def daily_stats(values: np.ndarray, n_timesteps: int = 4) -> pd.DataFrame:
    """
    Compute daily mean/std/min/max from a 1-D array of n_time global-mean values.
    4 timesteps per day (6-hourly).
    """
    n_days = len(values) // n_timesteps
    values = values[: n_days * n_timesteps].reshape(n_days, n_timesteps)
    day_mean = values.mean(axis=1)
    day_std  = values.std(axis=1)
    day_min  = values.min(axis=1)
    day_max  = values.max(axis=1)
    return day_mean, day_std, day_min, day_max


def main():
    log.info("=" * 62)
    log.info("  Stage 2.5 EDA — 07: Daily Statistics January 2016")
    log.info("=" * 62)

    for f in (PRESSURE_FILE, SURFACE_FILE):
        if not f.exists():
            log.error(f"File not found: {f}")
            sys.exit(1)

    log.info("\nOpening datasets…")
    ds_pres = open_ds(PRESSURE_FILE)
    ds_surf = open_ds(SURFACE_FILE)

    time_dim_s = get_dim(ds_surf, "valid_time", "time")
    lat_dim_s  = get_dim(ds_surf, "latitude", "lat")
    lon_dim_s  = get_dim(ds_surf, "longitude", "lon")
    lv_dim     = get_dim(ds_pres, "pressure_level", "level")
    time_dim_p = get_dim(ds_pres, "valid_time", "time")

    n_time = ds_surf.sizes[time_dim_s]
    n_days = n_time // 4
    days   = np.arange(1, n_days + 1)

    log.info(f"  Timesteps: {n_time}  |  Days: {n_days}")

    # ── Compute global-mean time series for each variable ──────────────────────
    log.info("\nComputing global-mean time series…")
    records = {}

    # Surface variables
    for var_short in ds_surf.data_vars:
        log.info(f"  surface/{var_short}")
        gm = ds_surf[var_short].mean(dim=[lat_dim_s, lon_dim_s]).values  # (n_time,)
        records[var_short] = gm

    # Pressure variables at 850 hPa
    if lv_dim and 850 in ds_pres[lv_dim].values:
        lat_dim_p = get_dim(ds_pres, "latitude", "lat")
        lon_dim_p = get_dim(ds_pres, "longitude", "lon")
        for var_short in ds_pres.data_vars:
            log.info(f"  pressure/{var_short} @ 850 hPa")
            try:
                sl = ds_pres[var_short].sel({lv_dim: 850})
                gm = sl.mean(dim=[lat_dim_p, lon_dim_p]).values
                records[f"{var_short}_850"] = gm
            except Exception as exc:
                log.warning(f"    Skipped: {exc}")

    # ── Build daily statistics DataFrame ──────────────────────────────────────
    log.info("\nAggregating to daily statistics…")
    df_rows = []
    for var, gm_series in records.items():
        d_mean, d_std, d_min, d_max = daily_stats(gm_series)
        for day_idx, day in enumerate(days):
            df_rows.append({
                "Day":     day,
                "Variable": var,
                "Mean":    round(float(d_mean[day_idx]), 6),
                "Std":     round(float(d_std[day_idx]),  6),
                "Min":     round(float(d_min[day_idx]),  6),
                "Max":     round(float(d_max[day_idx]),  6),
            })

    df = pd.DataFrame(df_rows)
    out_csv = REPORTS_DIR / "daily_statistics_jan2016.csv"
    df.to_csv(out_csv, index=False)
    log.info(f"  → {out_csv.relative_to(ROOT)}  ({len(df)} rows)")

    # Print T2m table
    t2m_var = next((v for v in records if v in ("t2m", "2m_temperature")), None)
    if t2m_var:
        df_t2m = df[df["Variable"] == t2m_var][["Day", "Mean", "Std", "Min", "Max"]].reset_index(drop=True)
        log.info("\n  2m Temperature — Daily Statistics (Global Mean):")
        log.info(f"  {'Day':>4} {'Mean (K)':>10} {'Std':>8} {'Min':>10} {'Max':>10}")
        log.info(f"  {'----':>4} {'--------':>10} {'---':>8} {'---':>10} {'---':>10}")
        for _, row in df_t2m.iterrows():
            log.info(f"  {int(row.Day):>4} {row.Mean:>10.3f} {row.Std:>8.4f} {row.Min:>10.3f} {row.Max:>10.3f}")

    # ── Plot T2m daily mean + anomaly ──────────────────────────────────────────
    log.info("\nPlotting daily T2m mean + anomaly…")
    if t2m_var:
        d_mean_t2m, d_std_t2m, d_min_t2m, d_max_t2m = daily_stats(records[t2m_var])
        mean_jan = d_mean_t2m.mean()
        anomaly  = d_mean_t2m - mean_jan

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
        fig.suptitle("ERA5 January 2016 — 2m Temperature Daily Statistics (Global Mean)",
                     fontsize=13, fontweight="bold")

        # Panel 1: Daily mean ± std
        ax1.plot(days, d_mean_t2m, "o-", color="#E07B39", linewidth=2, markersize=5,
                 label="Daily Mean")
        ax1.fill_between(days, d_mean_t2m - d_std_t2m, d_mean_t2m + d_std_t2m,
                         alpha=0.25, color="#E07B39", label="±1σ")
        ax1.plot(days, d_min_t2m, "--", color="#4C72B0", linewidth=1, alpha=0.7, label="Daily Min")
        ax1.plot(days, d_max_t2m, "--", color="#C44E52", linewidth=1, alpha=0.7, label="Daily Max")
        ax1.set_ylabel("2m Temperature (K)", fontsize=11)
        ax1.legend(fontsize=9, loc="lower right")
        ax1.grid(axis="y", linestyle=":", alpha=0.5)
        ax1.axhline(mean_jan, color="black", linestyle=":", linewidth=1,
                    label=f"Jan Mean: {mean_jan:.2f} K")

        # Panel 2: Daily anomaly
        bar_colors = ["#C44E52" if a > 0 else "#4C72B0" for a in anomaly]
        ax2.bar(days, anomaly, color=bar_colors, alpha=0.85, edgecolor="white", linewidth=0.4)
        ax2.axhline(0, color="black", linewidth=1)
        ax2.set_xlabel("Day of January 2016", fontsize=11)
        ax2.set_ylabel("Temperature Anomaly (K)", fontsize=11)
        ax2.set_title(f"Anomaly from January Mean ({mean_jan:.2f} K)", fontsize=10)
        ax2.grid(axis="y", linestyle=":", alpha=0.5)

        plt.xticks(days[::2], fontsize=9)
        plt.tight_layout()

        out = TS_DIR / "daily_temp_anomaly.png"
        fig.savefig(out, dpi=130, bbox_inches="tight")
        plt.close(fig)
        log.info(f"  → {out.relative_to(ROOT)}")

    ds_pres.close()
    ds_surf.close()

    log.info("\n✅ Daily statistics complete.")


if __name__ == "__main__":
    main()
