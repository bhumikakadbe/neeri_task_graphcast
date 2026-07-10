#!/usr/bin/env python3
"""
04_time_series_plots.py
=======================
Stage 2.5 EDA — Step 4: Time-Series Analysis

Extracts all 124 timesteps (Jan 2016) at the Nagpur grid point
(lat ≈ 21.15°N, lon ≈ 79.09°E — nearest-neighbour) and produces
a 4-panel figure:

  Panel 1 — 2m Temperature (K)
  Panel 2 — Specific Humidity at 850 hPa (kg/kg)
  Panel 3 — Mean Sea Level Pressure (Pa)
  Panel 4 — Total Precipitation (m / 6 h)

Seasonal context: January 2016 — Northern Hemisphere Winter / Southern Hemisphere Summer

Output:
  maps/time_series/nagpur_january_2016.png

Usage:
    python eda/04_time_series_plots.py
"""

import sys
import logging
import warnings
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import xarray as xr

warnings.filterwarnings("ignore")
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s %(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("04_TimeSeries")

ROOT          = Path(__file__).resolve().parent.parent
PRESSURE_FILE = ROOT / "datasets/era5/2016/era5_pressure_2016_01.nc"
SURFACE_FILE  = ROOT / "datasets/era5/2016/era5_surface_2016_01.nc"
OUT_DIR       = ROOT / "maps/time_series"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Nagpur coordinates
NAGPUR_LAT = 21.15
NAGPUR_LON = 79.09


def open_ds(path):
    for engine in ("netcdf4", "scipy"):
        try:
            return xr.open_dataset(path, engine=engine)
        except Exception:
            continue
    raise RuntimeError(f"Cannot open {path}")


def get_coord(ds, candidates):
    for c in candidates:
        if c in ds.coords or c in ds.dims:
            return c
    return None


def nearest_point(ds, lat_dim, lon_dim, lat, lon):
    """Select the nearest grid point to (lat, lon)."""
    return ds.sel({lat_dim: lat, lon_dim: lon}, method="nearest")


def main():
    log.info("=" * 62)
    log.info("  Stage 2.5 EDA — 04: Nagpur Time-Series Plots")
    log.info("=" * 62)

    for f in (PRESSURE_FILE, SURFACE_FILE):
        if not f.exists():
            log.error(f"File not found: {f}")
            sys.exit(1)

    log.info(f"\nNagpur grid point: {NAGPUR_LAT}°N, {NAGPUR_LON}°E")

    # ── Open ───────────────────────────────────────────────────────────────────
    log.info("Opening datasets…")
    ds_pres = open_ds(PRESSURE_FILE)
    ds_surf = open_ds(SURFACE_FILE)

    lat_dim  = get_coord(ds_pres, ["latitude", "lat"])
    lon_dim  = get_coord(ds_pres, ["longitude", "lon"])
    time_dim = get_coord(ds_pres, ["valid_time", "time"])
    lv_dim   = get_coord(ds_pres, ["pressure_level", "level"])

    # Confirm nearest point
    actual_lat = float(ds_pres[lat_dim].sel({lat_dim: NAGPUR_LAT}, method="nearest").values)
    actual_lon = float(ds_pres[lon_dim].sel({lon_dim: NAGPUR_LON}, method="nearest").values)
    log.info(f"Nearest ERA5 grid point: {actual_lat}°N, {actual_lon}°E")

    # ── Extract point time series ──────────────────────────────────────────────
    log.info("Extracting Nagpur time series…")

    pt_surf = nearest_point(ds_surf, lat_dim, lon_dim, NAGPUR_LAT, NAGPUR_LON)
    pt_pres = nearest_point(ds_pres, lat_dim, lon_dim, NAGPUR_LAT, NAGPUR_LON)

    # Timestamps
    times = ds_surf[get_coord(ds_surf, ["valid_time", "time"])].values
    times_pd = [np.datetime64(t, "ns") for t in times]

    # ── Extract variables ──────────────────────────────────────────────────────
    def pick_var(ds, *candidates):
        """Return the first candidate variable found in ds."""
        for c in candidates:
            if c in ds.data_vars:
                return ds[c].values.ravel()
        return None

    t2m   = pick_var(pt_surf, "t2m", "2m_temperature")
    msl   = pick_var(pt_surf, "msl", "mean_sea_level_pressure")
    tp    = pick_var(pt_surf, "tp", "total_precipitation")
    q850  = None

    if lv_dim and 850 in ds_pres[lv_dim].values:
        for var_name in ("q", "specific_humidity"):
            if var_name in pt_pres.data_vars:
                q850 = pt_pres[var_name].sel({lv_dim: 850}).values.ravel()
                break

    # Convert timestamps to matplotlib dates for clean x-axis
    import matplotlib.dates as mdates
    times_dt = [np.datetime64(t).astype("datetime64[ms]").astype(object) for t in times]

    # ── Plot ───────────────────────────────────────────────────────────────────
    log.info("Plotting 4-panel time series…")

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.spines.top": False,
        "axes.spines.right": False,
    })

    fig, axes = plt.subplots(4, 1, figsize=(15, 14), sharex=True)
    fig.suptitle(
        "ERA5 January 2016 — Nagpur (21°N, 79°E)\n"
        "Northern Hemisphere Winter  |  6-hourly timesteps",
        fontsize=14, fontweight="bold", y=0.98
    )

    panel_config = [
        (axes[0], t2m,  "2m Temperature (K)",
         "#E07B39", "Daily cycle visible — warm days (~300 K), cool nights"),
        (axes[1], q850, "Specific Humidity @ 850 hPa (kg/kg)",
         "#4C72B0", "Low winter values (~0.006–0.010 kg/kg) expected"),
        (axes[2], msl,  "Mean Sea Level Pressure (Pa)",
         "#2F7BBE", "Synoptic variability — typical range 99000–103000 Pa"),
        (axes[3], tp,   "Total Precipitation (m / 6h)",
         "#56A868", "Near-zero in Jan (dry winter over Nagpur)"),
    ]

    for ax, data, ylabel, color, annotation in panel_config:
        if data is None:
            ax.text(0.5, 0.5, "Variable not available", transform=ax.transAxes,
                    ha="center", va="center", fontsize=11, color="gray")
            ax.set_ylabel(ylabel, fontsize=10)
            continue

        ax.plot(times_dt, data, color=color, linewidth=1.1, alpha=0.9)
        ax.fill_between(times_dt, data, alpha=0.12, color=color)
        ax.set_ylabel(ylabel, fontsize=10)

        # Annotations
        ax.axhline(np.nanmean(data), color="black", linestyle="--",
                   linewidth=0.8, alpha=0.6, label=f"Mean: {np.nanmean(data):.4g}")
        ax.legend(fontsize=9, loc="upper right")

        # Note annotation
        ax.annotate(annotation, xy=(0.01, 0.05), xycoords="axes fraction",
                    fontsize=8, color="#555555", style="italic")

        ax.grid(axis="y", linestyle=":", alpha=0.5)
        ax.grid(axis="x", linestyle=":", alpha=0.3)

    # X-axis formatting
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    axes[-1].xaxis.set_major_locator(mdates.DayLocator(interval=3))
    plt.xticks(rotation=30, ha="right", fontsize=9)
    axes[-1].set_xlabel("Date (January 2016)", fontsize=11)

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    out = OUT_DIR / "nagpur_january_2016.png"
    fig.savefig(out, dpi=140, bbox_inches="tight")
    plt.close(fig)

    log.info(f"\n✅ Saved: {out.relative_to(ROOT)}")

    ds_pres.close()
    ds_surf.close()


if __name__ == "__main__":
    main()
