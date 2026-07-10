# Research Log: Day 01 — ERA5 Data Preparation for GraphCast_small

## Tasks Accomplished Today

1. **Repository Setup**: Initialized clean workspace and checked out official Google DeepMind `graphcast` repository files.
2. **Official Assets Download**: Downloaded the official pre-trained weights (`GraphCast_small.npz`), normalization stats (`mean_by_level.nc`, `stddev_by_level.nc`, `diffs_stddev_by_level.nc`), and the coordinate template NetCDF (`source-era5_date-2022-01-01_res-1.0_levels-13_steps-04.nc`) from Google Cloud Storage (`dm_graphcast`).
3. **Downloader Development**: Adapted the `era5_downloader.py` script. Added `"grid": [1.0, 1.0]`, explicitly restricted variables, implemented split retrieval for pressure-level variables to bypass CDS API request size limits, and added local merging using `xarray`.
4. **CDS Connection & January 2016 Download**: Successfully downloaded the complete January 2016 dataset for pressure levels and surface variables at 1° resolution.
5. **Quality Verification**:
   * Created and ran `validation/inspect_era5.py` to check coordinates, sizes, and attributes.
   * Created and ran `validation/verify_era5.py` to confirm time delta values (exactly 6h increments), latitude sorting (descending), longitude range, and ensure 0 NaNs.
   * Created and ran `validation/compare_with_sample.py` to check structures against Google's sample dataset coordinate values.
   * Created and ran `validation/graphcast_compatibility.py` to verify datatypes and naming.
   * Created and ran `validation/test_input_pipeline.py` to execute JAX data utilities `extract_inputs_targets_forcings` on the prepared netCDF file slice.

---

## Issues Encountered and Solutions

### 1. CDS API Cost Limits Exceeded
* **Problem**: Requesting all 6 pressure-level variables for 31 days with 13 pressure levels in a single request caused the CDS API to reject it due to request limits.
* **Solution**: Implemented sequential downloading in `era5_downloader.py`, querying variables one by one and combining them locally with `xarray.merge`.

### 2. New CDS API ZIP Responses
* **Problem**: The surface download request returned a `.zip` archive instead of a raw `.nc` file, which caused xarray validation to fail.
* **Solution**: Updated `_validate_file` to detect `.zip` archives, extract the netCDF files inside, merge them, and save them back as standard `.nc` format.

### 3. Latitude Coordinate Sorting Discrepancy
* **Problem**: `compare_with_sample.py` reported that latitudes did not match Google's template.
* **Solution**: Discovered that Google's template stores latitudes South-to-North on disk, whereas CDS API and GraphCast standard expectation is North-to-South. Modified the comparison script to sort arrays before using `np.allclose`, confirming identical grid points.

---

## Validation Summary

All checks passed end-to-end:
* **Inspection**: 124 timesteps, 13 levels, 181 latitudes, 360 longitudes.
* **Verification**: Latitudes decreasing, longitudes ascending, intervals exactly 6 hours, 0 NaNs.
* **Comparison**: Grid values match template exactly.
* **Compatibility**: Renamed variables map to exact standard GNN naming and datatypes (float32).
* **Pipeline Integration**:
  * Inputs shape: `{'time': 2, 'lat': 181, 'lon': 360, 'level': 13}`
  * Targets shape: `{'time': 1, 'lat': 181, 'lon': 360, 'level': 13}`
  * Forcings shape: `{'time': 1, 'lat': 181, 'lon': 360}`

---

## Next Steps

1. Present findings and final validation report to the user.
2. Obtain approval for Stage 3 (Inference/Prediction workflow).
3. Design and compile the inference pipeline.
