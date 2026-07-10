#!/usr/bin/env python3
"""
inspect_era5.py

Inspects metadata, variables, coordinates, and units of the downloaded 
ERA5 pressure and surface datasets for January 2016.
"""

import sys
import logging
from pathlib import Path
import xarray as xr

# Configure logging
logging.basicConfig(level=logging.INFO, format="[%(asctime)s - %(levelname)s] %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

DATASETS_DIR = Path("datasets/era5/2016")
PRESSURE_FILE = DATASETS_DIR / "era5_pressure_2016_01.nc"
SURFACE_FILE = DATASETS_DIR / "era5_surface_2016_01.nc"

def inspect_dataset(filepath: Path, name: str):
    log.info(f"\n================ Inspecting {name} Dataset ================")
    log.info(f"File: {filepath} ({filepath.stat().st_size / (1024**2):.2f} MB)")
    
    try:
        # Try opening with netcdf4 first, fallback to scipy
        ds = None
        for engine in ("netcdf4", "scipy"):
            try:
                ds = xr.open_dataset(filepath, engine=engine)
                break
            except Exception:
                continue
        
        if ds is None:
            log.error(f"Failed to open {filepath} with any engine.")
            return

        # Dimensions
        log.info("\n--- Dimensions ---")
        for dim, size in ds.sizes.items():
            log.info(f"  {dim}: {size}")

        # Coordinates
        log.info("\n--- Coordinates ---")
        for coord_name, coord in ds.coords.items():
            dtype = coord.dtype
            shape = coord.shape
            # Show a slice of values
            if coord.ndim == 0:
                val_summary = str(coord.values)
            else:
                val_summary = coord.values[:5]
                if len(coord.values) > 5:
                    val_summary = f"{val_summary} ... {coord.values[-1]}"
            log.info(f"  {coord_name} (dtype={dtype}, shape={shape}): {val_summary}")
            if coord_name in coord.attrs:
                log.info(f"    Attrs: {dict(coord.attrs)}")

        # Data Variables
        log.info("\n--- Data Variables ---")
        for var_name, var in ds.data_vars.items():
            dtype = var.dtype
            dims = var.dims
            log.info(f"  {var_name} {dims} (dtype={dtype})")
            if var.attrs:
                log.info(f"    Attrs: {dict(var.attrs)}")

        # Dataset Attributes
        if ds.attrs:
            log.info("\n--- Global Attributes ---")
            for attr_name, attr_val in ds.attrs.items():
                log.info(f"  {attr_name}: {attr_val}")

        ds.close()
    except Exception as e:
        log.error(f"Error inspecting {filepath.name}: {e}")

def main():
    if not PRESSURE_FILE.exists():
        log.error(f"Pressure level file not found: {PRESSURE_FILE}")
        sys.exit(1)
    if not SURFACE_FILE.exists():
        log.error(f"Surface level file not found: {SURFACE_FILE}")
        sys.exit(1)

    inspect_dataset(PRESSURE_FILE, "Pressure Level")
    inspect_dataset(SURFACE_FILE, "Surface Level")

if __name__ == "__main__":
    main()
