#!/usr/bin/env python3
"""
verify_era5.py

Runs quality checks on the downloaded January 2016 ERA5 dataset:
- Check for NaNs
- Check latitude ordering (North-to-South)
- Check longitude range and ordering ([0, 360))
- Check time intervals (exactly 6h increments)
- Check pressure levels (exactly 13 levels)
"""

import sys
import logging
from pathlib import Path
import numpy as np
import xarray as xr

logging.basicConfig(level=logging.INFO, format="[%(asctime)s - %(levelname)s] %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

DATASETS_DIR = Path("datasets/era5/2016")
PRESSURE_FILE = DATASETS_DIR / "era5_pressure_2016_01.nc"
SURFACE_FILE = DATASETS_DIR / "era5_surface_2016_01.nc"

EXPECTED_LEVELS = [50, 100, 150, 200, 250, 300, 400, 500, 600, 700, 850, 925, 1000]

def verify_dataset(filepath: Path, is_pressure: bool) -> bool:
    log.info(f"\n--- Verifying {filepath.name} ---")
    try:
        ds = None
        for engine in ("netcdf4", "scipy"):
            try:
                ds = xr.open_dataset(filepath, engine=engine)
                break
            except Exception:
                continue
        
        if ds is None:
            log.error(f"Could not open dataset {filepath}")
            return False

        failed = False

        # 1. Latitudes
        lats = ds["latitude"].values
        if not np.all(np.diff(lats) < 0):
            log.error("❌ Latitudes are NOT sorted from North to South (descending).")
            failed = True
        else:
            log.info("✅ Latitudes are correctly sorted North-to-South.")

        if lats[0] != 90.0 or lats[-1] != -90.0 or len(lats) != 181:
            log.error(f"❌ Latitude range or size incorrect. Expected [90, -90] (len 181), got [{lats[0]}, {lats[-1]}] (len {len(lats)}).")
            failed = True
        else:
            log.info("✅ Latitude coordinates range [90, -90] (181 points) matches.")

        # 2. Longitudes
        lons = ds["longitude"].values
        if not np.all(np.diff(lons) > 0):
            log.error("❌ Longitudes are NOT sorted from West to East (ascending).")
            failed = True
        else:
            log.info("✅ Longitudes are correctly sorted West-to-East.")

        if lons[0] < 0.0 or lons[-1] >= 360.0 or len(lons) != 360:
            log.error(f"❌ Longitude range or size incorrect. Expected [0, 359] (len 360), got [{lons[0]}, {lons[-1]}] (len {len(lons)}).")
            failed = True
        else:
            log.info("✅ Longitude coordinates range [0, 359] (360 points) matches.")

        # 3. Timesteps (6h increments)
        times = ds["valid_time"].values
        time_diffs = np.diff(times)
        expected_diff = np.timedelta64(6, 'h')
        if not np.all(time_diffs == expected_diff):
            log.error(f"❌ Time intervals are NOT exactly 6 hours. Got diffs: {np.unique(time_diffs)}")
            failed = True
        else:
            log.info("✅ Time intervals are exactly 6 hours.")

        # 4. Pressure levels (if applicable)
        if is_pressure:
            levels = ds["pressure_level"].values
            # Sort levels ascending for comparison
            sorted_levels = sorted(levels)
            if sorted(EXPECTED_LEVELS) != sorted_levels:
                log.error(f"❌ Pressure levels do not match GraphCast requirements. Expected {EXPECTED_LEVELS}, got {levels}")
                failed = True
            else:
                log.info("✅ Pressure levels match 13 levels expected by GraphCast.")

        # 5. Check for NaNs
        log.info("Checking data variables for missing values (NaNs)...")
        for var_name in ds.data_vars:
            has_nan = np.isnan(ds[var_name].values).any()
            if has_nan:
                log.error(f"❌ Variable '{var_name}' contains NaNs/missing values!")
                failed = True
            else:
                log.info(f"  ✅ '{var_name}' is complete (0 NaNs).")

        ds.close()
        return not failed

    except Exception as e:
        log.error(f"Verification crashed for {filepath.name}: {e}")
        return False

def main():
    if not PRESSURE_FILE.exists():
        log.error(f"Pressure level file not found: {PRESSURE_FILE}")
        sys.exit(1)
    if not SURFACE_FILE.exists():
        log.error(f"Surface level file not found: {SURFACE_FILE}")
        sys.exit(1)

    pressure_ok = verify_dataset(PRESSURE_FILE, is_pressure=True)
    surface_ok = verify_dataset(SURFACE_FILE, is_pressure=False)

    if pressure_ok and surface_ok:
        log.info("\n🎉 All ERA5 datasets passed quality checks successfully!")
        sys.exit(0)
    else:
        log.error("\n❌ Some dataset checks failed.")
        sys.exit(1)

if __name__ == "__main__":
    main()
