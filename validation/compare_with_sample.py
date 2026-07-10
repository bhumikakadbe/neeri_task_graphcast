#!/usr/bin/env python3
"""
compare_with_sample.py

Compares the January 2016 downloaded datasets with Google's official template:
`checkpoints/pretrained/source-era5_date-2022-01-01_res-1.0_levels-13_steps-04.nc`
"""

import sys
import logging
from pathlib import Path
import xarray as xr
import numpy as np

logging.basicConfig(level=logging.INFO, format="[%(asctime)s - %(levelname)s] %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

TEMPLATE_FILE = Path("checkpoints/pretrained/source-era5_date-2022-01-01_res-1.0_levels-13_steps-04.nc")
PRESSURE_FILE = Path("datasets/era5/2016/era5_pressure_2016_01.nc")
SURFACE_FILE = Path("datasets/era5/2016/era5_surface_2016_01.nc")

# GraphCast variable naming map (from ERA5 shortnames to GraphCast names)
VAR_RENAME_MAP = {
    # 3D Variables
    "z": "geopotential",
    "t": "temperature",
    "q": "specific_humidity",
    "u": "u_component_of_wind",
    "v": "v_component_of_wind",
    "w": "vertical_velocity",
    # 2D Variables
    "t2m": "2m_temperature",
    "msl": "mean_sea_level_pressure",
    "u10": "10m_u_component_of_wind",
    "v10": "10m_v_component_of_wind",
    "tp": "total_precipitation",
}

def load_dataset(path: Path) -> xr.Dataset:
    for engine in ("netcdf4", "scipy"):
        try:
            return xr.open_dataset(path, engine=engine)
        except Exception:
            continue
    raise ValueError(f"Failed to open {path}")

def main():
    if not TEMPLATE_FILE.exists():
        log.error(f"Template file not found: {TEMPLATE_FILE}")
        sys.exit(1)
    if not PRESSURE_FILE.exists() or not SURFACE_FILE.exists():
        log.error("Pressure or surface file not found in datasets/era5/2016/")
        sys.exit(1)

    log.info(f"Loading template: {TEMPLATE_FILE.name}")
    ds_tmpl = load_dataset(TEMPLATE_FILE)

    log.info(f"Loading pressure dataset: {PRESSURE_FILE.name}")
    ds_pres = load_dataset(PRESSURE_FILE)

    log.info(f"Loading surface dataset: {SURFACE_FILE.name}")
    ds_surf = load_dataset(SURFACE_FILE)

    # 1. Compare Coordinates
    log.info("\n--- Comparing Coordinates ---")
    coord_mismatch = False

    # Check Latitudes
    tmpl_lat = ds_tmpl["lat"].values
    pres_lat = ds_pres["latitude"].values
    if not np.allclose(sorted(tmpl_lat), sorted(pres_lat)):
        log.error("❌ Latitude coordinates do not match template!")
        coord_mismatch = True
    else:
        log.info("✅ Latitude coordinate values match template exactly (ignoring sorting order).")

    # Check Longitudes
    tmpl_lon = ds_tmpl["lon"].values
    pres_lon = ds_pres["longitude"].values
    if not np.allclose(tmpl_lon, pres_lon):
        log.error("❌ Longitude coordinates do not match template!")
        coord_mismatch = True
    else:
        log.info("✅ Longitude coordinates match template exactly.")

    # Check Pressure levels
    tmpl_levels = ds_tmpl["level"].values # Template uses 'level'
    pres_levels = ds_pres["pressure_level"].values # Our file uses 'pressure_level'
    # Sort for comparison
    if sorted(tmpl_levels) != sorted(pres_levels):
        log.error(f"❌ Pressure levels do not match template! Template: {tmpl_levels}, Got: {pres_levels}")
        coord_mismatch = True
    else:
        log.info(f"✅ Pressure levels ({len(pres_levels)} levels) match template levels exactly.")

    if coord_mismatch:
        log.error("❌ Coordinate check failed.")
    else:
        log.info("✅ All coordinates match template structure.")

    # 2. Compare Variables (Renamed to GraphCast names)
    log.info("\n--- Comparing Variables ---")
    
    # Let's map template variable names
    tmpl_vars = set(ds_tmpl.data_vars.keys())
    log.info(f"Template variables: {sorted(tmpl_vars)}")

    # Let's collect our variables renamed
    our_vars = set()
    for var in list(ds_pres.data_vars.keys()) + list(ds_surf.data_vars.keys()):
        renamed = VAR_RENAME_MAP.get(var, var)
        our_vars.add(renamed)
    
    log.info(f"Our renamed variables: {sorted(our_vars)}")

    # GraphCast small needs:
    # 2D: 10m_u_component_of_wind, 10m_v_component_of_wind, 2m_temperature, mean_sea_level_pressure, total_precipitation
    # 3D: 13 pressure levels for u_component_of_wind, v_component_of_wind, geopotential, specific_humidity, temperature, vertical_velocity
    # Let's check if all GraphCast variables are present
    missing_vars = tmpl_vars - our_vars
    # Note: Google's template may contain extra derived variables or static parameters (like land_sea_mask, geopotential_at_surface, etc.)
    # Let's see what is missing
    if missing_vars:
        log.warning(f"Variables present in template but missing in our downloaded files: {missing_vars}")
        log.info("Note: 'land_sea_mask' and 'geopotential_at_surface' are static parameters and are merged during preprocessing.")
        log.info("Note: 'total_incident_solar_radiation' is optional/computed derived variable.")
    else:
        log.info("✅ All template variables are accounted for in our datasets.")

    ds_tmpl.close()
    ds_pres.close()
    ds_surf.close()

if __name__ == "__main__":
    main()
