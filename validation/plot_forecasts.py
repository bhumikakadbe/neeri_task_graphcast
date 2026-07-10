#!/usr/bin/env python3
"""
Stage 3C — plot_forecasts.py
=============================
Generates three independent maps per variable at the +24h lead-time step:
  - maps/[variable]_prediction.png
  - maps/[variable]_actual.png
  - maps/[variable]_error.png   (Prediction - Ground Truth, diverging colormap)

Uses pure matplotlib (no cartopy required).

Usage:
    python validation/plot_forecasts.py
"""

import sys
import logging
from pathlib import Path

import numpy as np
import xarray as xr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors

logging.basicConfig(level=logging.INFO,
                    format="[%(asctime)s %(levelname)s] %(message)s",
                    datefmt="%H:%M:%S")
log = logging.getLogger("Plots")

FORECAST_72H  = Path("outputs/2016/01/01/forecast_72h.nc")
PRESSURE_FILE = Path("datasets/era5/2016/era5_pressure_2016_01.nc")
SURFACE_FILE  = Path("datasets/era5/2016/era5_surface_2016_01.nc")
MAPS_DIR      = Path("maps")

VAR_RENAME_MAP = {
    "z": "geopotential", "t": "temperature", "q": "specific_humidity",
    "u": "u_component_of_wind", "v": "v_component_of_wind", "w": "vertical_velocity",
    "t2m": "2m_temperature", "msl": "mean_sea_level_pressure",
    "u10": "10m_u_component_of_wind", "v10": "10m_v_component_of_wind",
    "tp":  "total_precipitation_6hr",
}

# +24h is step index 3 (0-indexed: steps 0..11 = 6h..72h)
LEAD_TIME_STEP = 3

# (display_name, unit_label, level_sel_hPa or None, scale_fn, cmap)
VAR_SPECS = {
    "2m_temperature": (
        "2m Temperature", "K", None,
        lambda v: v, "RdYlBu_r"),
    "mean_sea_level_pressure": (
        "Mean Sea Level Pressure", "hPa", None,
        lambda v: v / 100.0, "viridis"),
    "_wind_speed": (
        "10m Wind Speed", "m/s", None,
        lambda v: v, "YlOrRd"),
    "geopotential": (
        "Geopotential @ 500 hPa", "m2/s2", 500,
        lambda v: v, "plasma"),
    "specific_humidity": (
        "Specific Humidity @ 850 hPa", "g/kg", 850,
        lambda v: v * 1000.0, "BuGn"),
    "total_precipitation_6hr": (
        "Total Precipitation (6h)", "mm", None,
        lambda v: np.maximum(v * 1000.0, 0), "Blues"),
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


def get_arrays(fc_step, tru_step, var_key, level=None, scale_fn=None):
    if var_key == "_wind_speed":
        u_fc  = fc_step["10m_u_component_of_wind"].values
        v_fc  = fc_step["10m_v_component_of_wind"].values
        u_tru = tru_step["10m_u_component_of_wind"].values
        v_tru = tru_step["10m_v_component_of_wind"].values
        pred = np.sqrt(u_fc**2 + v_fc**2)
        act  = np.sqrt(u_tru**2 + v_tru**2)
    else:
        if level is not None:
            pred = fc_step[var_key].sel(level=level).values
            act  = tru_step[var_key].sel(level=level).values
        else:
            pred = fc_step[var_key].values
            act  = tru_step[var_key].values

    pred, act = pred.squeeze(), act.squeeze()
    if scale_fn:
        pred = scale_fn(pred)
        act  = scale_fn(act)
    return pred, act


def save_field_map(data: np.ndarray, lat, lon, title: str,
                   cmap: str, unit: str, path: Path):
    """Save a single global field map (lat/lon axes)."""
    fig, ax = plt.subplots(figsize=(14, 6))
    vmin = float(np.nanpercentile(data, 2))
    vmax = float(np.nanpercentile(data, 98))
    im = ax.pcolormesh(lon, lat, data, cmap=cmap, vmin=vmin, vmax=vmax,
                       shading="auto", rasterized=True)
    plt.colorbar(im, ax=ax, orientation="vertical", fraction=0.025,
                 pad=0.02, label=unit)
    ax.set_title(title, fontsize=11, fontweight="bold")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_xlim(lon.min(), lon.max())
    ax.set_ylim(lat.min(), lat.max())
    # Draw coastline-like grey lines at ±90 lat (simple decorators)
    ax.axhline(0, color="gray", linewidth=0.3, linestyle=":")
    ax.grid(True, linewidth=0.2, color="gray", alpha=0.5)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    log.info(f"  Saved -> {path}")


def save_error_map(err: np.ndarray, lat, lon, title: str, path: Path, unit: str):
    fig, ax = plt.subplots(figsize=(14, 6))
    abs_max = max(float(np.nanpercentile(np.abs(err), 98)), 1e-6)
    norm = mcolors.TwoSlopeNorm(vmin=-abs_max, vcenter=0.0, vmax=abs_max)
    im = ax.pcolormesh(lon, lat, err, cmap="coolwarm", norm=norm,
                       shading="auto", rasterized=True)
    plt.colorbar(im, ax=ax, orientation="vertical", fraction=0.025,
                 pad=0.02, label=unit)
    ax.set_title(title, fontsize=11, fontweight="bold")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_xlim(lon.min(), lon.max())
    ax.set_ylim(lat.min(), lat.max())
    ax.axhline(0, color="gray", linewidth=0.3, linestyle=":")
    ax.grid(True, linewidth=0.2, color="gray", alpha=0.5)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    log.info(f"  Saved -> {path}")


def main():
    for f in [FORECAST_72H, PRESSURE_FILE, SURFACE_FILE]:
        if not f.exists():
            log.error(f"Required file not found: {f}")
            sys.exit(1)

    MAPS_DIR.mkdir(parents=True, exist_ok=True)

    log.info("Loading 72h forecast...")
    fc = xr.open_dataset(FORECAST_72H)

    log.info("Loading ERA5 ground truth...")
    ds_p = align(xr.open_dataset(PRESSURE_FILE))
    ds_s = align(xr.open_dataset(SURFACE_FILE))
    ds_truth = xr.merge([ds_p, ds_s])
    rename = {k: v for k, v in VAR_RENAME_MAP.items()
              if k in ds_truth.data_vars and v not in ds_truth.data_vars}
    if rename:
        ds_truth = ds_truth.rename(rename)

    T0_IDX = 1
    STEP   = min(LEAD_TIME_STEP, len(fc.time) - 1)
    lead_h = (STEP + 1) * 6

    fc_step  = fc.isel(time=STEP)
    tru_step = ds_truth.isel(time=T0_IDX + 1 + STEP)

    lat = fc.lat.values
    lon = fc.lon.values

    log.info(f"Generating maps at +{lead_h}h lead time...")

    for var_key, (display, unit, level, scale_fn, cmap) in VAR_SPECS.items():
        slug = var_key.lstrip("_")

        if var_key == "_wind_speed":
            needed = ["10m_u_component_of_wind", "10m_v_component_of_wind"]
            if not all(v in fc.data_vars and v in tru_step for v in needed):
                log.warning(f"Skipping wind speed -- components not in forecast.")
                continue
        elif var_key not in fc.data_vars:
            log.warning(f"Skipping {var_key} -- not in forecast.")
            continue

        log.info(f"Plotting {display} ...")
        try:
            pred, act = get_arrays(fc_step, tru_step, var_key, level, scale_fn)
            err = pred - act

            save_field_map(pred, lat, lon,
                           f"{display} -- Prediction (+{lead_h}h)",
                           cmap, unit, MAPS_DIR / f"{slug}_prediction.png")

            save_field_map(act, lat, lon,
                           f"{display} -- ERA5 Ground Truth",
                           cmap, unit, MAPS_DIR / f"{slug}_actual.png")

            save_error_map(err, lat, lon,
                           f"{display} -- Error (Prediction - Truth) +{lead_h}h",
                           MAPS_DIR / f"{slug}_error.png", unit)
        except Exception as e:
            log.warning(f"  Failed to plot {var_key}: {e}")

    fc.close(); ds_p.close(); ds_s.close()
    log.info(f"All maps saved to {MAPS_DIR}/")


if __name__ == "__main__":
    main()
