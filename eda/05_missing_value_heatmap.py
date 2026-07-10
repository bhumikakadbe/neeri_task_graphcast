#!/usr/bin/env python3
"""
05_missing_value_heatmap.py
===========================
Stage 2.5 EDA — Step 5: Missing Value Heatmap

For each variable, computes a 2-D NaN matrix:
    axes: time (rows) × latitude (cols), averaged over longitude

White = valid data, Red = missing (NaN)

Output:
  maps/missing_value_heatmap.png

Usage:
    python eda/05_missing_value_heatmap.py
"""

import sys
import logging
import warnings
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import xarray as xr

warnings.filterwarnings("ignore")
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s %(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("05_MissingHeatmap")

ROOT          = Path(__file__).resolve().parent.parent
PRESSURE_FILE = ROOT / "datasets/era5/2016/era5_pressure_2016_01.nc"
SURFACE_FILE  = ROOT / "datasets/era5/2016/era5_surface_2016_01.nc"
OUT_DIR       = ROOT / "maps"
OUT_DIR.mkdir(parents=True, exist_ok=True)

VAR_LABELS = {
    "t": "Temp (pressure)", "temperature": "Temp (pressure)",
    "q": "Spec. Humidity",  "specific_humidity": "Spec. Humidity",
    "u": "U Wind (pres.)",  "u_component_of_wind": "U Wind (pres.)",
    "v": "V Wind (pres.)",  "v_component_of_wind": "V Wind (pres.)",
    "z": "Geopotential",    "geopotential": "Geopotential",
    "w": "Vert. Velocity",  "vertical_velocity": "Vert. Velocity",
    "t2m": "Temp 2m",       "2m_temperature": "Temp 2m",
    "msl": "MSL Pressure",  "mean_sea_level_pressure": "MSL Pressure",
    "u10": "U Wind 10m",    "10m_u_component_of_wind": "U Wind 10m",
    "v10": "V Wind 10m",    "10m_v_component_of_wind": "V Wind 10m",
    "tp":  "Precipitation", "total_precipitation": "Precipitation",
}


def open_ds(path):
    for engine in ("netcdf4", "scipy"):
        try:
            return xr.open_dataset(path, engine=engine)
        except Exception:
            continue
    raise RuntimeError(f"Cannot open {path}")


def get_dim(ds, *candidates):
    for c in candidates:
        if c in ds.dims:
            return c
    return None


def nan_fraction_time_lat(ds, var, time_dim, lat_dim, lon_dim, lv_dim=None):
    """
    Returns a 2-D array of shape (n_time, n_lat) where each cell is the
    fraction of NaN values across the longitude axis (and level axis if 3D).
    """
    arr = ds[var]
    # If 3D (has level), average over levels first → (time, lat, lon)
    if lv_dim and lv_dim in arr.dims:
        arr = np.isnan(arr.values).any(axis=arr.dims.index(lv_dim))
        # arr is now bool (time, lat, lon) — True where ANY level is NaN
        return arr.mean(axis=-1).astype(float)   # (time, lat)
    else:
        data = arr.values   # (time, lat, lon)
        if data.ndim == 3:
            return np.isnan(data).mean(axis=-1)   # (time, lat)
        elif data.ndim == 2:
            return np.isnan(data).astype(float)   # already (time, lat) or something
        else:
            return np.isnan(data).astype(float).reshape(1, -1)


def main():
    log.info("=" * 62)
    log.info("  Stage 2.5 EDA — 05: Missing Value Heatmap")
    log.info("=" * 62)

    for f in (PRESSURE_FILE, SURFACE_FILE):
        if not f.exists():
            log.error(f"File not found: {f}")
            sys.exit(1)

    log.info("\nOpening datasets…")
    ds_pres = open_ds(PRESSURE_FILE)
    ds_surf = open_ds(SURFACE_FILE)

    time_dim_p = get_dim(ds_pres, "valid_time", "time")
    lat_dim_p  = get_dim(ds_pres, "latitude", "lat")
    lon_dim_p  = get_dim(ds_pres, "longitude", "lon")
    lv_dim     = get_dim(ds_pres, "pressure_level", "level")

    time_dim_s = get_dim(ds_surf, "valid_time", "time")
    lat_dim_s  = get_dim(ds_surf, "latitude", "lat")
    lon_dim_s  = get_dim(ds_surf, "longitude", "lon")

    lats = ds_pres[lat_dim_p].values  # (181,)
    n_time = ds_pres.sizes[time_dim_p]

    # ── Collect NaN fraction matrices ──────────────────────────────────────────
    log.info("\nComputing NaN fraction matrices…")
    panels = {}

    for var in ds_pres.data_vars:
        log.info(f"  pressure/{var}")
        try:
            mat = nan_fraction_time_lat(
                ds_pres, var, time_dim_p, lat_dim_p, lon_dim_p, lv_dim
            )
            panels[VAR_LABELS.get(var, var)] = mat
        except Exception as exc:
            log.warning(f"    Skipped {var}: {exc}")

    for var in ds_surf.data_vars:
        log.info(f"  surface/{var}")
        try:
            arr = ds_surf[var].values
            if arr.ndim == 3:
                mat = np.isnan(arr).mean(axis=-1)
            else:
                mat = np.isnan(arr).astype(float).reshape(n_time, -1)[:, :1]
            panels[VAR_LABELS.get(var, var)] = mat
        except Exception as exc:
            log.warning(f"    Skipped {var}: {exc}")

    n_vars = len(panels)
    log.info(f"\n  Total variables: {n_vars}")

    # ── Plot ───────────────────────────────────────────────────────────────────
    log.info("Plotting heatmap…")
    n_cols = 3
    n_rows = (n_vars + n_cols - 1) // n_cols
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(5 * n_cols, 3.5 * n_rows))
    axes_flat = axes.ravel() if n_vars > 1 else [axes]

    cmap = mcolors.LinearSegmentedColormap.from_list(
        "nanmap", ["#FFFFFF", "#FFD0D0", "#FF4444", "#990000"]
    )

    fig.suptitle(
        "ERA5 January 2016 — Missing Value (NaN) Heatmap\n"
        "White = Valid Data  |  Red = Missing / NaN",
        fontsize=13, fontweight="bold", y=1.01
    )

    for ax, (label, mat) in zip(axes_flat, panels.items()):
        # mat shape: (n_time, n_lat)
        total_nan = mat.sum()
        im = ax.imshow(
            mat.T, aspect="auto", cmap=cmap,
            vmin=0, vmax=1, origin="upper",
            interpolation="nearest"
        )
        ax.set_title(label, fontsize=9, fontweight="bold", pad=3)
        ax.set_xlabel("Timestep (0–123)", fontsize=7)
        ax.set_ylabel("Latitude (90°N→ 90°S)", fontsize=7)
        ax.tick_params(labelsize=6)

        # Annotate total NaN count
        nan_pct = total_nan / mat.size * 100
        ax.text(0.98, 0.02, f"NaN: {nan_pct:.2f}%",
                transform=ax.transAxes, fontsize=7, ha="right", va="bottom",
                color="red" if nan_pct > 0 else "green",
                bbox=dict(boxstyle="round,pad=0.2", facecolor="white", alpha=0.8))

    # Hide unused axes
    for ax in axes_flat[n_vars:]:
        ax.set_visible(False)

    plt.colorbar(im, ax=axes_flat[:n_vars], shrink=0.6, label="NaN Fraction (0=valid, 1=all missing)")
    plt.tight_layout()

    out = OUT_DIR / "missing_value_heatmap.png"
    fig.savefig(out, dpi=130, bbox_inches="tight")
    plt.close(fig)

    ds_pres.close()
    ds_surf.close()

    total_nan_all = sum(m.sum() for m in panels.values())
    log.info(f"\n✅ Saved: {out.relative_to(ROOT)}")
    if total_nan_all == 0:
        log.info("  ✅ No missing values detected in any variable.")
    else:
        log.warning(f"  ❌ {total_nan_all:.0f} NaN-fraction units detected across variables.")


if __name__ == "__main__":
    main()
