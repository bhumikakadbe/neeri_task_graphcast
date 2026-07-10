#!/usr/bin/env python3
"""
graphcast_compatibility.py

Verifies that the downloaded files can be preprocessed and aligned to match
the exact coordinate naming, sorting, data types, and dimensions required
by GraphCast.
"""

import sys
import logging
from pathlib import Path
import numpy as np
import xarray as xr

logging.basicConfig(level=logging.INFO, format="[%(asctime)s - %(levelname)s] %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

PRESSURE_FILE = Path("datasets/era5/2016/era5_pressure_2016_01.nc")
SURFACE_FILE = Path("datasets/era5/2016/era5_surface_2016_01.nc")

EXPECTED_LEVELS = [50, 100, 150, 200, 250, 300, 400, 500, 600, 700, 850, 925, 1000]
EXPECTED_PRESSURE_VARS = ["temperature", "specific_humidity", "u_component_of_wind", "v_component_of_wind", "geopotential", "vertical_velocity"]
EXPECTED_SURFACE_VARS = ["2m_temperature", "mean_sea_level_pressure", "10m_u_component_of_wind", "10m_v_component_of_wind", "total_precipitation"]

# Renaming map
COORD_RENAME = {
    "latitude": "lat",
    "longitude": "lon",
    "pressure_level": "level",
    "valid_time": "time",
}

VAR_RENAME = {
    "z": "geopotential",
    "t": "temperature",
    "q": "specific_humidity",
    "u": "u_component_of_wind",
    "v": "v_component_of_wind",
    "w": "vertical_velocity",
    "t2m": "2m_temperature",
    "msl": "mean_sea_level_pressure",
    "u10": "10m_u_component_of_wind",
    "v10": "10m_v_component_of_wind",
    "tp": "total_precipitation",
}

def align_and_standardize(ds: xr.Dataset) -> xr.Dataset:
    # Rename coordinates
    rename_coords = {k: v for k, v in COORD_RENAME.items() if k in ds.coords and v not in ds.dims}
    if rename_coords:
        ds = ds.rename(rename_coords)

    # Sort latitude North-to-South (descending)
    if "lat" in ds.coords:
        ds = ds.sortby("lat", ascending=False)

    # Shift longitude range to [0, 360) and sort ascending
    if "lon" in ds.coords:
        ds = ds.assign_coords(lon=(ds["lon"] % 360))
        ds = ds.sortby("lon", ascending=True)

    # Sort pressure levels ascending
    if "level" in ds.coords:
        ds = ds.sortby("level", ascending=True)

    # Rename variables
    rename_vars = {k: v for k, v in VAR_RENAME.items() if k in ds.data_vars and v not in ds.data_vars}
    if rename_vars:
        ds = ds.rename(rename_vars)

    # Cast to float32
    for var in ds.data_vars:
        if ds[var].dtype != np.float32:
            ds[var] = ds[var].astype(np.float32)

    return ds

def main():
    if not PRESSURE_FILE.exists() or not SURFACE_FILE.exists():
        log.error("Dataset files not found. Ensure downloader has run.")
        sys.exit(1)

    log.info("Loading and processing datasets...")
    ds_pres = align_and_standardize(xr.open_dataset(PRESSURE_FILE))
    ds_surf = align_and_standardize(xr.open_dataset(SURFACE_FILE))

    failed = False

    # 1. Check Dimensions
    log.info("\n--- Checking Preprocessed Dimensions ---")
    log.info(f"Pressure dataset sizes: {dict(ds_pres.sizes)}")
    log.info(f"Surface dataset sizes: {dict(ds_surf.sizes)}")
    
    if ds_pres.sizes.get("lat") != 181 or ds_pres.sizes.get("lon") != 360:
        log.error("❌ Dimensions of processed pressure dataset do not match 181x360 grid.")
        failed = True
    else:
        log.info("✅ Spatial dimensions (181x360) correct.")

    if ds_pres.sizes.get("level") != 13:
        log.error(f"❌ Processed pressure level count is {ds_pres.sizes.get('level')}, expected 13.")
        failed = True
    else:
        log.info("✅ 13 pressure levels present.")

    # 2. Check Coordinate Sorting and Values
    log.info("\n--- Checking Coordinates Asserts ---")
    
    # Lat order descending (North-to-South)
    lat_vals = ds_pres["lat"].values
    if not np.all(np.diff(lat_vals) < 0):
        log.error("❌ Latitudes are not descending.")
        failed = True
    else:
        log.info("✅ Latitudes descending (90 -> -90) correct.")

    # Lon order ascending (0 -> 359)
    lon_vals = ds_pres["lon"].values
    if not np.all(np.diff(lon_vals) > 0):
        log.error("❌ Longitudes are not ascending.")
        failed = True
    else:
        log.info("✅ Longitudes ascending (0 -> 359) correct.")

    # Levels ascending (50 -> 1000)
    level_vals = ds_pres["level"].values
    if not np.all(np.diff(level_vals) > 0) or sorted(EXPECTED_LEVELS) != list(level_vals):
        log.error(f"❌ Pressure levels incorrect sorting or values: {level_vals}")
        failed = True
    else:
        log.info("✅ Pressure levels ascending (50 -> 1000) correct.")

    # 3. Check Variables Names and Types
    log.info("\n--- Checking Variables and Data Types ---")
    for var in EXPECTED_PRESSURE_VARS:
        if var not in ds_pres.data_vars:
            log.error(f"❌ Missing pressure-level variable: '{var}'")
            failed = True
        elif ds_pres[var].dtype != np.float32:
            log.error(f"❌ Variable '{var}' dtype is {ds_pres[var].dtype}, expected float32.")
            failed = True
        else:
            log.info(f"  ✅ '{var}' standard GNN variable, type float32.")

    for var in EXPECTED_SURFACE_VARS:
        if var not in ds_surf.data_vars:
            log.error(f"❌ Missing surface-level variable: '{var}'")
            failed = True
        elif ds_surf[var].dtype != np.float32:
            log.error(f"❌ Variable '{var}' dtype is {ds_surf[var].dtype}, expected float32.")
            failed = True
        else:
            log.info(f"  ✅ '{var}' standard GNN variable, type float32.")

    ds_pres.close()
    ds_surf.close()

    if failed:
        log.error("\n❌ GraphCast compatibility checks failed.")
        sys.exit(1)
    else:
        log.info("\n🎉 Success! Dataset variables, dimensions, types and coordinates are fully GraphCast-compatible!")
        sys.exit(0)

if __name__ == "__main__":
    main()
