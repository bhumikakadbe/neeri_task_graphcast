#!/usr/bin/env python3
"""
03_export_sample_csv_excel.py
=============================
Stage 2.5 EDA — Step 3: Sample Data Export

Extracts the first timestep (2016-01-01 00:00 UTC) and exports:
  exports/sample_2016_01_01_00UTC.csv
      Columns: latitude, longitude, + all surface variables
               + pressure variables at 850 hPa

  exports/ERA5_2016_sample.xlsx
      Sheet per variable: full 181×360 grid (one sheet per var)

Usage:
    python eda/03_export_sample_csv_excel.py
"""

import sys
import logging
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

warnings.filterwarnings("ignore")
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s %(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("03_SampleExport")

ROOT          = Path(__file__).resolve().parent.parent
PRESSURE_FILE = ROOT / "datasets/era5/2016/era5_pressure_2016_01.nc"
SURFACE_FILE  = ROOT / "datasets/era5/2016/era5_surface_2016_01.nc"
EXPORTS_DIR   = ROOT / "exports"
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)

OUT_CSV  = EXPORTS_DIR / "sample_2016_01_01_00UTC.csv"
OUT_XLSX = EXPORTS_DIR / "ERA5_2016_sample.xlsx"

# Display names for columns
DISPLAY_NAMES = {
    "t":   "Temperature_K",      "temperature":              "Temperature_K",
    "q":   "Specific_Humidity",  "specific_humidity":        "Specific_Humidity",
    "u":   "U_Wind_ms",          "u_component_of_wind":      "U_Wind_ms",
    "v":   "V_Wind_ms",          "v_component_of_wind":      "V_Wind_ms",
    "z":   "Geopotential",       "geopotential":             "Geopotential",
    "w":   "Vert_Velocity_Pas",  "vertical_velocity":        "Vert_Velocity_Pas",
    "t2m": "Temp_2m_K",          "2m_temperature":           "Temp_2m_K",
    "msl": "MSL_Pressure_Pa",    "mean_sea_level_pressure":  "MSL_Pressure_Pa",
    "u10": "U10_Wind_ms",        "10m_u_component_of_wind":  "U10_Wind_ms",
    "v10": "V10_Wind_ms",        "10m_v_component_of_wind":  "V10_Wind_ms",
    "tp":  "Total_Precip_m",     "total_precipitation":      "Total_Precip_m",
}

EXCEL_SHEET_NAMES = {
    "t":   "Temperature",   "temperature":              "Temperature",
    "q":   "Humidity",      "specific_humidity":        "Humidity",
    "u":   "U_Wind",        "u_component_of_wind":      "U_Wind",
    "v":   "V_Wind",        "v_component_of_wind":      "V_Wind",
    "z":   "Geopotential",  "geopotential":             "Geopotential",
    "w":   "Vert_Velocity", "vertical_velocity":        "Vert_Velocity",
    "t2m": "Temp_2m",       "2m_temperature":           "Temp_2m",
    "msl": "MSL_Pressure",  "mean_sea_level_pressure":  "MSL_Pressure",
    "u10": "U10_Wind",      "10m_u_component_of_wind":  "U10_Wind",
    "v10": "V10_Wind",      "10m_v_component_of_wind":  "V10_Wind",
    "tp":  "Precip",        "total_precipitation":      "Precip",
}


def open_ds(path):
    for engine in ("netcdf4", "scipy"):
        try:
            return xr.open_dataset(path, engine=engine)
        except Exception:
            continue
    raise RuntimeError(f"Cannot open {path}")


def get_first_time(ds):
    for dim in ("valid_time", "time"):
        if dim in ds.dims:
            return ds.isel({dim: 0})
    raise KeyError("No time dimension found")


def get_level_dim(ds):
    for d in ("pressure_level", "level"):
        if d in ds.dims:
            return d
    return None


def main():
    log.info("=" * 62)
    log.info("  Stage 2.5 EDA — 03: Sample Data Export")
    log.info("=" * 62)

    for f in (PRESSURE_FILE, SURFACE_FILE):
        if not f.exists():
            log.error(f"File not found: {f}")
            sys.exit(1)

    log.info("\nOpening datasets…")
    ds_pres = open_ds(PRESSURE_FILE)
    ds_surf = open_ds(SURFACE_FILE)

    log.info("Selecting first timestep (2016-01-01 00:00 UTC)…")
    t0_pres = get_first_time(ds_pres)
    t0_surf = get_first_time(ds_surf)

    # ── Detect dimension names ─────────────────────────────────────────────────
    lat_dim = "latitude" if "latitude" in ds_pres.dims else "lat"
    lon_dim = "longitude" if "longitude" in ds_pres.dims else "lon"
    lv_dim  = get_level_dim(ds_pres)

    lats = ds_pres[lat_dim].values  # (181,)
    lons = ds_pres[lon_dim].values  # (360,)
    LAT, LON = np.meshgrid(lats, lons, indexing="ij")  # (181, 360)

    # ── Build flat CSV ─────────────────────────────────────────────────────────
    log.info("\n[1/2] Building flat CSV…")
    rows = {"latitude": LAT.ravel(), "longitude": LON.ravel()}

    # Surface variables at t=0
    for var in t0_surf.data_vars:
        col_name = DISPLAY_NAMES.get(var, var)
        vals = t0_surf[var].values
        if vals.ndim == 2:
            rows[col_name] = vals.ravel()
        else:
            rows[col_name] = np.full(LAT.size, float(vals))

    # Pressure variables at 850 hPa, t=0
    if lv_dim and 850 in ds_pres[lv_dim].values:
        for var in t0_pres.data_vars:
            try:
                sl = t0_pres[var].sel({lv_dim: 850}).values
                col_name = DISPLAY_NAMES.get(var, var) + "_850hPa"
                rows[col_name] = sl.ravel() if sl.ndim == 2 else np.full(LAT.size, float(sl))
            except Exception as exc:
                log.warning(f"  Could not extract {var} @ 850 hPa: {exc}")

    df_flat = pd.DataFrame(rows)
    df_flat = df_flat.round(6)
    df_flat.to_csv(OUT_CSV, index=False)
    log.info(f"  Saved: {OUT_CSV.relative_to(ROOT)}  ({len(df_flat):,} rows × {len(df_flat.columns)} cols)")

    # ── Build Excel with grid sheets ───────────────────────────────────────────
    log.info("\n[2/2] Building Excel workbook (one sheet per variable)…")
    try:
        with pd.ExcelWriter(OUT_XLSX, engine="openpyxl") as writer:
            # Surface variables — one sheet each (181 rows × 360 cols)
            for var in t0_surf.data_vars:
                sheet = EXCEL_SHEET_NAMES.get(var, var[:31])
                vals  = t0_surf[var].values
                if vals.ndim != 2:
                    continue
                df_grid = pd.DataFrame(vals, index=lats, columns=lons)
                df_grid.index.name   = "lat↓ / lon→"
                df_grid.to_excel(writer, sheet_name=f"Surf_{sheet}")
                log.info(f"  Sheet: Surf_{sheet}  ({df_grid.shape})")

            # Pressure variables at 850 hPa
            if lv_dim:
                for var in t0_pres.data_vars:
                    sheet = EXCEL_SHEET_NAMES.get(var, var[:25])
                    try:
                        sl = t0_pres[var].sel({lv_dim: 850}).values
                        if sl.ndim != 2:
                            continue
                        df_grid = pd.DataFrame(sl, index=lats, columns=lons)
                        df_grid.index.name = "lat↓ / lon→"
                        df_grid.to_excel(writer, sheet_name=f"P850_{sheet}")
                        log.info(f"  Sheet: P850_{sheet}  ({df_grid.shape})")
                    except Exception as exc:
                        log.warning(f"  Skipped {var}: {exc}")

        log.info(f"\n  Saved: {OUT_XLSX.relative_to(ROOT)}  ({OUT_XLSX.stat().st_size/1024:.0f} KB)")

    except ImportError:
        log.error("openpyxl not installed. Run: pip install openpyxl")
        sys.exit(1)

    ds_pres.close()
    ds_surf.close()

    log.info("\n✅ Sample export complete.")


if __name__ == "__main__":
    main()
