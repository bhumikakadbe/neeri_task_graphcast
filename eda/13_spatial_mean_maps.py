#!/usr/bin/env python3
"""
13_spatial_mean_maps.py
=======================
Stage 2.5 EDA — Step 13: Spatial Mean Maps

Computes the temporal mean (over all 124 Jan 2016 timesteps) for
each key variable and generates a global map.

Variables:
  • 2m Temperature
  • Mean Sea Level Pressure
  • Specific Humidity @ 850 hPa
  • Wind Speed @ 850 hPa  (sqrt(u² + v²))
  • Total Precipitation (monthly total)

Seasonal context annotation: January 2016 — NH Winter / SH Summer

Tries cartopy for coastlines; falls back to imshow if unavailable.

Outputs:
  maps/spatial_means/temperature_mean_jan2016.png
  maps/spatial_means/pressure_mean_jan2016.png
  maps/spatial_means/humidity_mean_jan2016.png
  maps/spatial_means/wind_speed_mean_jan2016.png
  maps/spatial_means/precipitation_mean_jan2016.png

Usage:
    python eda/13_spatial_mean_maps.py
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
log = logging.getLogger("13_SpatialMaps")

# Try cartopy
try:
    import cartopy.crs as ccrs
    import cartopy.feature as cfeature
    HAS_CARTOPY = True
    log.info("cartopy available — using full map projection.")
except ImportError:
    HAS_CARTOPY = False
    log.warning("cartopy not available — using simple imshow for maps.")

ROOT          = Path(__file__).resolve().parent.parent
PRESSURE_FILE = ROOT / "datasets/era5/2016/era5_pressure_2016_01.nc"
SURFACE_FILE  = ROOT / "datasets/era5/2016/era5_surface_2016_01.nc"
OUT_DIR       = ROOT / "maps/spatial_means"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SEASON_NOTE = "January 2016  ·  Northern Hemisphere Winter  /  Southern Hemisphere Summer"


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
            return ds[n]
    return None


def time_mean(da, time_dim):
    return da.mean(dim=time_dim).values


def plot_map(data2d: np.ndarray, lats: np.ndarray, lons: np.ndarray,
             title: str, cmap: str, unit: str, out_path: Path,
             vmin=None, vmax=None):
    """Plot a 2-D (lat × lon) array as a global map."""

    if HAS_CARTOPY:
        fig = plt.figure(figsize=(14, 7))
        ax  = fig.add_subplot(1, 1, 1, projection=ccrs.Robinson())
        ax.set_global()
        ax.add_feature(cfeature.COASTLINE, linewidth=0.7, edgecolor="black")
        ax.add_feature(cfeature.BORDERS,   linewidth=0.3, edgecolor="gray")
        ax.add_feature(cfeature.LAND,      facecolor="#F5F5F0", alpha=0.3)

        im = ax.pcolormesh(lons, lats, data2d, transform=ccrs.PlateCarree(),
                           cmap=cmap, vmin=vmin, vmax=vmax, shading="auto")
        cbar = plt.colorbar(im, ax=ax, orientation="horizontal",
                            pad=0.05, shrink=0.7, fraction=0.03)
        cbar.set_label(unit, fontsize=10)
    else:
        fig, ax = plt.subplots(figsize=(14, 7))
        im = ax.imshow(data2d, aspect="auto", cmap=cmap,
                       vmin=vmin, vmax=vmax, origin="upper",
                       extent=[lons[0], lons[-1], lats[-1], lats[0]])
        cbar = plt.colorbar(im, ax=ax, orientation="vertical", pad=0.02, shrink=0.9)
        cbar.set_label(unit, fontsize=10)
        ax.set_xlabel("Longitude (°E)", fontsize=10)
        ax.set_ylabel("Latitude (°N)", fontsize=10)
        ax.set_xticks(range(0, 361, 60))
        ax.set_yticks(range(-90, 91, 30))

    plt.suptitle(title, fontsize=13, fontweight="bold", y=0.98)
    plt.title(SEASON_NOTE, fontsize=9, color="#555555", pad=6)

    # Global mean annotation
    global_mean = np.nanmean(data2d)
    fig.text(0.01, 0.01, f"Global Mean: {global_mean:.4g} {unit}",
             fontsize=9, color="#333333",
             bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))

    plt.tight_layout()
    fig.savefig(out_path, dpi=140, bbox_inches="tight")
    plt.close(fig)
    log.info(f"  Saved: {out_path.name}  (global mean={global_mean:.4g} {unit})")


def main():
    log.info("=" * 62)
    log.info("  Stage 2.5 EDA — 13: Spatial Mean Maps")
    log.info("=" * 62)

    for f in (PRESSURE_FILE, SURFACE_FILE):
        if not f.exists():
            log.error(f"File not found: {f}")
            sys.exit(1)

    log.info("\nOpening datasets…")
    ds_pres = open_ds(PRESSURE_FILE)
    ds_surf = open_ds(SURFACE_FILE)

    lat_dim_s = get_dim(ds_surf, "latitude", "lat")
    lon_dim_s = get_dim(ds_surf, "longitude", "lon")
    time_dim_s = get_dim(ds_surf, "valid_time", "time")
    lv_dim    = get_dim(ds_pres, "pressure_level", "level")
    lat_dim_p = get_dim(ds_pres, "latitude", "lat")
    lon_dim_p = get_dim(ds_pres, "longitude", "lon")
    time_dim_p = get_dim(ds_pres, "valid_time", "time")

    lats = ds_surf[lat_dim_s].values
    lons = ds_surf[lon_dim_s].values

    # ── 1. 2m Temperature ──────────────────────────────────────────────────────
    log.info("\n[1/5] 2m Temperature…")
    t2m_var = pick_var(ds_surf, "t2m", "2m_temperature")
    if t2m_var is not None:
        t2m_mean = time_mean(t2m_var, time_dim_s)
        plot_map(t2m_mean, lats, lons,
                 "2m Temperature — Monthly Mean (January 2016)",
                 "RdBu_r", "K", OUT_DIR / "temperature_mean_jan2016.png",
                 vmin=230, vmax=315)

    # ── 2. Mean Sea Level Pressure ─────────────────────────────────────────────
    log.info("\n[2/5] Mean Sea Level Pressure…")
    msl_var = pick_var(ds_surf, "msl", "mean_sea_level_pressure")
    if msl_var is not None:
        msl_mean = time_mean(msl_var, time_dim_s)
        plot_map(msl_mean / 100.0, lats, lons,    # convert Pa → hPa for display
                 "Mean Sea Level Pressure — Monthly Mean (January 2016)",
                 "coolwarm", "hPa", OUT_DIR / "pressure_mean_jan2016.png",
                 vmin=975, vmax=1035)

    # ── 3. Specific Humidity @ 850 hPa ────────────────────────────────────────
    log.info("\n[3/5] Specific Humidity @ 850 hPa…")
    q_var = pick_var(ds_pres, "q", "specific_humidity")
    if q_var is not None and lv_dim and 850 in ds_pres[lv_dim].values:
        q850 = q_var.sel({lv_dim: 850})
        q850_mean = time_mean(q850, time_dim_p) * 1000  # kg/kg → g/kg
        lats_p = ds_pres[lat_dim_p].values
        lons_p = ds_pres[lon_dim_p].values
        plot_map(q850_mean, lats_p, lons_p,
                 "Specific Humidity @ 850 hPa — Monthly Mean (January 2016)",
                 "YlGnBu", "g/kg", OUT_DIR / "humidity_mean_jan2016.png",
                 vmin=0, vmax=14)

    # ── 4. Wind Speed @ 850 hPa ───────────────────────────────────────────────
    log.info("\n[4/5] Wind Speed @ 850 hPa…")
    u_var = pick_var(ds_pres, "u", "u_component_of_wind")
    v_var = pick_var(ds_pres, "v", "v_component_of_wind")
    if (u_var is not None and v_var is not None and
            lv_dim and 850 in ds_pres[lv_dim].values):
        u850 = u_var.sel({lv_dim: 850})
        v850 = v_var.sel({lv_dim: 850})
        u850_mean = time_mean(u850, time_dim_p)
        v850_mean = time_mean(v850, time_dim_p)
        ws_mean   = np.sqrt(u850_mean**2 + v850_mean**2)
        plot_map(ws_mean, lats_p, lons_p,
                 "Wind Speed @ 850 hPa — Monthly Mean (January 2016)",
                 "viridis", "m/s", OUT_DIR / "wind_speed_mean_jan2016.png",
                 vmin=0, vmax=25)

    # ── 5. Total Precipitation ────────────────────────────────────────────────
    log.info("\n[5/5] Total Precipitation (monthly total)…")
    tp_var = pick_var(ds_surf, "tp", "total_precipitation")
    if tp_var is not None:
        # Sum over time for monthly total (each step = 6h accumulation)
        tp_total = ds_surf[tp_var.name if hasattr(tp_var, 'name') else "tp"].sum(dim=time_dim_s).values
        tp_mm    = tp_total * 1000  # m → mm
        plot_map(tp_mm, lats, lons,
                 "Total Precipitation — Monthly Total (January 2016)",
                 "Blues", "mm", OUT_DIR / "precipitation_mean_jan2016.png",
                 vmin=0, vmax=300)

    ds_pres.close()
    ds_surf.close()

    log.info(f"\n✅ All spatial mean maps saved to: {OUT_DIR.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
