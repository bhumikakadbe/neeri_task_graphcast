#!/usr/bin/env python3
"""
test_input_pipeline.py

Constructs the T-6h and T0 input states and Forcings sequence using
`graphcast.data_utils` from JAX/Haiku to verify dataset compatibility.
"""

import os
import sys
import logging
from pathlib import Path
import dataclasses
import numpy as np
import pandas as pd
import xarray as xr

# Insert current directory and graphcast folder to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from graphcast import data_utils
from graphcast import graphcast

logging.basicConfig(level=logging.INFO, format="[%(asctime)s - %(levelname)s] %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

TEMPLATE_FILE = Path("checkpoints/pretrained/source-era5_date-2022-01-01_res-1.0_levels-13_steps-04.nc")
PRESSURE_FILE = Path("datasets/era5/2016/era5_pressure_2016_01.nc")
SURFACE_FILE = Path("datasets/era5/2016/era5_surface_2016_01.nc")

VAR_RENAME_MAP = {
    # 3D
    "z": "geopotential",
    "t": "temperature",
    "q": "specific_humidity",
    "u": "u_component_of_wind",
    "v": "v_component_of_wind",
    "w": "vertical_velocity",
    # 2D
    "t2m": "2m_temperature",
    "msl": "mean_sea_level_pressure",
    "u10": "10m_u_component_of_wind",
    "v10": "10m_v_component_of_wind",
    "tp": "total_precipitation_6hr", # GraphCast expects total_precipitation_6hr
}

def align_coordinates(ds: xr.Dataset) -> xr.Dataset:
    rename_dict = {}
    if "latitude" in ds.coords and "lat" not in ds.dims:
        rename_dict["latitude"] = "lat"
    if "longitude" in ds.coords and "lon" not in ds.dims:
        rename_dict["longitude"] = "lon"
    if "pressure_level" in ds.coords and "level" not in ds.dims:
        rename_dict["pressure_level"] = "level"
    if "valid_time" in ds.coords and "time" not in ds.dims:
        rename_dict["valid_time"] = "time"
        
    if rename_dict:
        ds = ds.rename(rename_dict)
        
    # Sort Latitude descending (North to South)
    ds = ds.sortby("lat", ascending=False)
    
    # Sort Longitude ascending and shift range to [0, 360)
    ds = ds.assign_coords(lon=(ds["lon"] % 360))
    ds = ds.sortby("lon", ascending=True)
    
    # Sort levels ascending
    if "level" in ds.coords:
        ds = ds.sortby("level", ascending=True)
        
    return ds

def main():
    if not PRESSURE_FILE.exists() or not SURFACE_FILE.exists():
        log.error("Dataset NetCDF files not found.")
        sys.exit(1)
    if not TEMPLATE_FILE.exists():
        log.error(f"Template NetCDF file not found: {TEMPLATE_FILE}")
        sys.exit(1)

    log.info("1. Loading datasets...")
    ds_pres = xr.open_dataset(PRESSURE_FILE)
    ds_surf = xr.open_dataset(SURFACE_FILE)

    log.info("2. Merging pressure and surface datasets...")
    ds = xr.merge([ds_pres, ds_surf])

    log.info("3. Standardizing coordinate names and ordering...")
    ds = align_coordinates(ds)

    log.info("4. Renaming variables to GNN names...")
    rename_vars = {k: v for k, v in VAR_RENAME_MAP.items() if k in ds.data_vars and v not in ds.data_vars}
    if rename_vars:
        ds = ds.rename(rename_vars)

    log.info("5. Loading and merging static variables (land_sea_mask & geopotential_at_surface)...")
    ds_tmpl = xr.open_dataset(TEMPLATE_FILE, engine="scipy")
    ds_tmpl = align_coordinates(ds_tmpl)
    
    static_vars = ["geopotential_at_surface", "land_sea_mask"]
    static_subset = ds_tmpl[static_vars]
    # Squeeze out batch and time from template static vars if present
    for var in static_subset.data_vars:
        if "time" in static_subset[var].dims:
            static_subset[var] = static_subset[var].isel(time=0, drop=True)
        if "batch" in static_subset[var].dims:
            static_subset[var] = static_subset[var].isel(batch=0, drop=True)
            
    # Interpolate static fields to our grid (in case of precision/coordinate tiny differences)
    static_subset = static_subset.interp(lat=ds.lat, lon=ds.lon, method="linear")
    ds = xr.merge([ds, static_subset])

    log.info("6. Formatting time axis to relative forecast lead times...")
    # Add datetime coordinate containing absolute timestamps
    ds = ds.assign_coords(datetime=ds["time"])
    # Convert time coordinate to timedeltas relative to the start of our slice
    time_deltas = ds["time"] - ds["time"].values[0]
    ds = ds.assign_coords(time=time_deltas)

    # Let's slice a small time window to test the pipeline (e.g. first 3 timesteps: 0h, 6h, 12h)
    # 12 hours of inputs (e.g., -6h, 0h) and 1 target lead time (6h)
    ds_slice = ds.isel(time=slice(0, 3))

    log.info("7. Creating GraphCast task configuration...")
    task_config = graphcast.TaskConfig(
        input_variables=graphcast.TASK.input_variables,
        target_variables=graphcast.TASK.target_variables,
        forcing_variables=graphcast.TASK.forcing_variables,
        pressure_levels=graphcast.PRESSURE_LEVELS[13],
        input_duration=graphcast.TASK.input_duration,
    )

    log.info("8. Running extract_inputs_targets_forcings through the pipeline...")
    # Convert double variables to float32
    for var in ds_slice.data_vars:
        if ds_slice[var].dtype == np.float64:
            ds_slice[var] = ds_slice[var].astype(np.float32)

    inputs, targets, forcings = data_utils.extract_inputs_targets_forcings(
        ds_slice,
        target_lead_times="6h",
        **dataclasses.asdict(task_config)
    )

    log.info("\n🎉 PIPELINE SUCCESS!")
    log.info(f"Inputs extracted successfully: {list(inputs.data_vars.keys())}")
    log.info(f"  Inputs shape/dims:  {dict(inputs.sizes)}")
    log.info(f"Targets extracted successfully: {list(targets.data_vars.keys())}")
    log.info(f"  Targets shape/dims: {dict(targets.sizes)}")
    log.info(f"Forcings extracted successfully: {list(forcings.data_vars.keys())}")
    log.info(f"  Forcings shape/dims: {dict(forcings.sizes)}")

    ds_pres.close()
    ds_surf.close()
    ds_tmpl.close()

if __name__ == "__main__":
    main()
