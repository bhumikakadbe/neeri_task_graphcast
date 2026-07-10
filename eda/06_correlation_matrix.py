#!/usr/bin/env python3
"""
06_correlation_matrix.py
========================
Stage 2.5 EDA — Step 6: Multi-Region Correlation Analysis

Computes Pearson correlation between 6 key variables for 4 regions:
  • Global     — full grid
  • Nagpur     — 18–24°N, 76–82°E
  • Tropical   — 30°S–30°N (all longitudes)
  • Mid-lat    — 40–60°N (all longitudes)

Variables correlated:
  t2m (2m Temp), msl (MSL Pressure), q850 (Humidity@850hPa),
  u10 (10m U-wind), v10 (10m V-wind), tp (Precipitation)

Outputs:
  maps/correlation_global.png
  maps/correlation_nagpur.png
  maps/correlation_tropical.png
  maps/correlation_midlat.png

Usage:
    python eda/06_correlation_matrix.py
"""

import sys
import logging
import warnings
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import xarray as xr

try:
    import seaborn as sns
    HAS_SEABORN = True
except ImportError:
    HAS_SEABORN = False
    log_msg = "seaborn not available; using matplotlib for heatmap."

warnings.filterwarnings("ignore")
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s %(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("06_Correlation")

if not HAS_SEABORN:
    log.warning("seaborn not installed — falling back to matplotlib heatmap.")

ROOT          = Path(__file__).resolve().parent.parent
PRESSURE_FILE = ROOT / "datasets/era5/2016/era5_pressure_2016_01.nc"
SURFACE_FILE  = ROOT / "datasets/era5/2016/era5_surface_2016_01.nc"
OUT_DIR       = ROOT / "maps"
OUT_DIR.mkdir(parents=True, exist_ok=True)

REGIONS = {
    "global":   {"lat": (-90, 90),  "lon": (0, 360),  "title": "Global",           "color": "#1F3864"},
    "nagpur":   {"lat": (18, 24),   "lon": (76, 82),   "title": "Nagpur Region",    "color": "#7B3F00"},
    "tropical": {"lat": (-30, 30),  "lon": (0, 360),  "title": "Tropical (30°S–30°N)", "color": "#1A5276"},
    "midlat":   {"lat": (40, 60),   "lon": (0, 360),  "title": "Mid-Latitude (40–60°N)", "color": "#145A32"},
}

VAR_NAMES = ["T2m", "MSL", "Q@850", "U10", "V10", "Precip"]

MAX_SAMPLE = 30_000  # cap per region to avoid OOM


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


def extract_region(ds, lat_dim, lon_dim, lat_range, lon_range):
    """Slice dataset to lat/lon bounding box."""
    lo_lat, hi_lat = lat_range
    lo_lon, hi_lon = lon_range
    lats = ds[lat_dim].values
    lons = ds[lon_dim].values

    lat_mask = (lats >= lo_lat) & (lats <= hi_lat)
    lon_mask = (lons >= lo_lon) & (lons <= hi_lon)

    lat_idx = np.where(lat_mask)[0]
    lon_idx = np.where(lon_mask)[0]

    return ds.isel({lat_dim: lat_idx, lon_dim: lon_idx})


def build_data_matrix(ds_pres, ds_surf, lat_dim_p, lon_dim_p, lv_dim,
                       lat_range, lon_range, rng):
    """Extract and flatten 6 variables for a region."""
    # Subset to region
    r_pres = extract_region(ds_pres, lat_dim_p, lon_dim_p, lat_range, lon_range)
    lat_dim_s = get_dim(ds_surf, "latitude", "lat")
    lon_dim_s = get_dim(ds_surf, "longitude", "lon")
    r_surf = extract_region(ds_surf, lat_dim_s, lon_dim_s, lat_range, lon_range)

    # Flatten all (time × lat × lon) into 1-D
    def flat(da):
        return da.values.ravel()

    arrays = {}
    arrays["T2m"]   = flat(pick_var(r_surf, "t2m", "2m_temperature"))
    arrays["MSL"]   = flat(pick_var(r_surf, "msl", "mean_sea_level_pressure"))
    arrays["U10"]   = flat(pick_var(r_surf, "u10", "10m_u_component_of_wind"))
    arrays["V10"]   = flat(pick_var(r_surf, "v10", "10m_v_component_of_wind"))
    arrays["Precip"]= flat(pick_var(r_surf, "tp",  "total_precipitation"))

    # Q at 850 hPa
    q_var = pick_var(r_pres, "q", "specific_humidity")
    if q_var is not None and lv_dim and 850 in ds_pres[lv_dim].values:
        arrays["Q@850"] = flat(q_var.sel({lv_dim: 850}))
    else:
        arrays["Q@850"] = np.full_like(arrays["T2m"], np.nan)

    # Remove None entries and align lengths
    min_len = min(len(v) for v in arrays.values() if v is not None)
    for k in arrays:
        if arrays[k] is None:
            arrays[k] = np.full(min_len, np.nan)

    # Stack into matrix
    mat = np.column_stack([arrays[k][:min_len] for k in VAR_NAMES])
    mat = mat.astype(np.float64)

    # Remove rows with any NaN
    valid = np.all(np.isfinite(mat), axis=1)
    mat = mat[valid]

    # Sample for speed
    if len(mat) > MAX_SAMPLE:
        idx = rng.choice(len(mat), MAX_SAMPLE, replace=False)
        mat = mat[idx]

    log.info(f"    Region sample: {len(mat):,} rows")
    return mat


def compute_corr(mat):
    """Pearson correlation matrix, shape (6, 6)."""
    return np.corrcoef(mat.T)


def plot_corr(corr, region_key, region_meta):
    title  = region_meta["title"]
    color  = region_meta["color"]
    n      = len(VAR_NAMES)

    fig, ax = plt.subplots(figsize=(7, 6))

    if HAS_SEABORN:
        import pandas as pd
        df_corr = pd.DataFrame(corr, index=VAR_NAMES, columns=VAR_NAMES)
        sns.heatmap(
            df_corr, ax=ax, annot=True, fmt=".2f", cmap="RdBu_r",
            vmin=-1, vmax=1, center=0, linewidths=0.5,
            annot_kws={"size": 11},
            cbar_kws={"shrink": 0.8, "label": "Pearson r"},
        )
    else:
        im = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
        ax.set_xticks(range(n)); ax.set_xticklabels(VAR_NAMES, fontsize=10)
        ax.set_yticks(range(n)); ax.set_yticklabels(VAR_NAMES, fontsize=10)
        for i in range(n):
            for j in range(n):
                ax.text(j, i, f"{corr[i,j]:.2f}", ha="center", va="center",
                        fontsize=10, color="white" if abs(corr[i,j]) > 0.5 else "black")
        plt.colorbar(im, ax=ax, shrink=0.8, label="Pearson r")

    ax.set_title(
        f"Correlation Matrix — {title}\nERA5 January 2016",
        fontsize=13, fontweight="bold", pad=12
    )
    plt.tight_layout()

    out = OUT_DIR / f"correlation_{region_key}.png"
    fig.savefig(out, dpi=130, bbox_inches="tight")
    plt.close(fig)
    log.info(f"    Saved: {out.name}")
    return out


def main():
    log.info("=" * 62)
    log.info("  Stage 2.5 EDA — 06: Multi-Region Correlation Matrices")
    log.info("=" * 62)

    for f in (PRESSURE_FILE, SURFACE_FILE):
        if not f.exists():
            log.error(f"File not found: {f}")
            sys.exit(1)

    log.info("\nOpening datasets…")
    ds_pres = open_ds(PRESSURE_FILE)
    ds_surf = open_ds(SURFACE_FILE)

    lat_dim_p = get_dim(ds_pres, "latitude", "lat")
    lon_dim_p = get_dim(ds_pres, "longitude", "lon")
    lv_dim    = get_dim(ds_pres, "pressure_level", "level")

    rng = np.random.default_rng(42)

    saved = []
    for region_key, region_meta in REGIONS.items():
        log.info(f"\nRegion: {region_meta['title']}")
        try:
            mat  = build_data_matrix(
                ds_pres, ds_surf, lat_dim_p, lon_dim_p, lv_dim,
                region_meta["lat"], region_meta["lon"], rng
            )
            corr = compute_corr(mat)

            # Print top correlations
            for i in range(len(VAR_NAMES)):
                for j in range(i+1, len(VAR_NAMES)):
                    log.info(f"    {VAR_NAMES[i]} ↔ {VAR_NAMES[j]}: r = {corr[i,j]:+.3f}")

            out = plot_corr(corr, region_key, region_meta)
            saved.append(out)
        except Exception as exc:
            log.error(f"  Failed for region '{region_key}': {exc}")

    ds_pres.close()
    ds_surf.close()

    log.info(f"\n✅ Saved {len(saved)} correlation matrices.")


if __name__ == "__main__":
    main()
