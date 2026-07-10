"""
era5_downloader.py
==================
Automated ERA5 reanalysis data downloader via the Copernicus Climate Data Store (CDS) API.

Setup:
    1. Credentials file must be at: C:\\Users\\Asus\\.cdsapirc
    2. pip install cdsapi

Usage:
    # Test connection (downloads 1 day, global 1°, ~500 KB)
    python data_collection/era5_downloader.py --test --region global

    # Download January 2016 (global 1°)
    python data_collection/era5_downloader.py --year 2016 --month 1 --region global
"""

import os
import sys
import time
import logging
import argparse
import calendar
from pathlib import Path
from typing import List, Optional

# Add parent dir
sys.path.insert(0, str(Path(__file__).parent.parent))

# ─── Logging ──────────────────────────────────────────────────────────────────
Path("logs").mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s - %(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("logs/era5_download.log", mode="a", encoding="utf-8"),
    ],
)
log = logging.getLogger("ERA5Downloader")

# ─── Geographic Configuration ─────────────────────────────────────────────────
NAGPUR_REGION = [25.0, 74.0, 17.0, 85.0]
INDIA_REGION = [38.0, 66.0, 6.0, 100.0]

# ─── ERA5 Variable Configuration ──────────────────────────────────────────────
# Pressure-level variables (require 'reanalysis-era5-pressure-levels')
PRESSURE_VARIABLES = [
    "temperature",
    "specific_humidity",
    "u_component_of_wind",
    "v_component_of_wind",
    "geopotential",
    "vertical_velocity",
]

# Surface/single-level variables (require 'reanalysis-era5-single-levels')
# Pruned to only contain variables actually used by GraphCast_small
SURFACE_VARIABLES = [
    "2m_temperature",
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
    "mean_sea_level_pressure",
    "total_precipitation",
]

# The 13 pressure levels used by GraphCast (hPa)
GRAPHCAST_PRESSURE_LEVELS = [
    "50", "100", "150", "200", "250",
    "300", "400", "500", "600", "700",
    "850", "925", "1000",
]

# 6-hourly timesteps (GraphCast operates at 6h resolution)
TIMESTEPS_6H = ["00:00", "06:00", "12:00", "18:00"]

# ─── CDS Dataset Names ────────────────────────────────────────────────────────
CDS_PRESSURE_DATASET = "reanalysis-era5-pressure-levels"
CDS_SURFACE_DATASET  = "reanalysis-era5-single-levels"

# ─── Output Directory ─────────────────────────────────────────────────────────
DATA_DIR = Path("datasets")
ERA5_RAW_DIR = DATA_DIR / "era5"
ERA5_RAW_DIR.mkdir(parents=True, exist_ok=True)


# ─── Retry Decorator ──────────────────────────────────────────────────────────
def retry_download(max_retries: int = 5, backoff: float = 30.0):
    """Decorator that retries CDS API calls with exponential backoff."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            for attempt in range(1, max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as exc:
                    if attempt == max_retries:
                        log.error(f"Download failed after {max_retries} attempts: {exc}")
                        raise
                    wait = backoff * (2 ** (attempt - 1))
                    log.warning(f"Attempt {attempt} failed: {exc}. Retrying in {wait:.0f}s...")
                    time.sleep(wait)
        return wrapper
    return decorator


# ─── Core Downloader Class ────────────────────────────────────────────────────
class ERA5Downloader:
    """
    Downloads ERA5 reanalysis data from the Copernicus CDS API at 1.0° resolution.
    """

    def __init__(self, region: Optional[List[float]] = None):
        """
        Args:
            region: [N, W, S, E] bounding box in degrees, or None for global.
        """
        self.region = region
        self._client = None

    @property
    def client(self):
        if self._client is None:
            try:
                import cdsapi
                self._client = cdsapi.Client()
                from importlib.metadata import version as pkg_version
                ver = pkg_version("cdsapi")
                log.info(f"CDS API client initialized. Library version: {ver}")
            except ImportError:
                log.error("cdsapi not installed. Run: pip install cdsapi")
                raise
            except Exception as exc:
                log.error(f"CDS API init failed. Check C:\\Users\\Asus\\.cdsapirc: {exc}")
                raise
        return self._client

    def _output_path(self, year: int, month: int, level_type: str) -> Path:
        """Returns the output filepath for a given year/month/level_type download."""
        year_dir = ERA5_RAW_DIR / str(year)
        year_dir.mkdir(parents=True, exist_ok=True)
        return year_dir / f"era5_{level_type}_{year}_{month:02d}.nc"

    def _validate_file(self, filepath: Path, min_size_mb: float = 0.1) -> bool:
        """Checks that the downloaded file exists, is large enough, and opens in xarray."""
        if not filepath.exists():
            return False

        # Check if the file is a zip archive (sometimes returned by new CDS API)
        import zipfile
        import shutil
        if zipfile.is_zipfile(filepath):
            log.info(f"File {filepath.name} is a zip archive. Extracting...")
            temp_dir = filepath.parent / f"temp_{filepath.stem}_{int(time.time())}"
            temp_dir.mkdir(exist_ok=True, parents=True)
            try:
                with zipfile.ZipFile(filepath, 'r') as zip_ref:
                    zip_ref.extractall(temp_dir)
                nc_files = list(temp_dir.glob("*.nc"))
                if nc_files:
                    import xarray as xr
                    datasets = []
                    log.info(f"  Found {len(nc_files)} .nc files in zip archive: {[f.name for f in nc_files]}")
                    for f in nc_files:
                        ds_loaded = None
                        for engine in ("netcdf4", "scipy"):
                            try:
                                ds_loaded = xr.open_dataset(f, engine=engine).load()
                                datasets.append(ds_loaded)
                                break
                            except Exception:
                                if ds_loaded is not None:
                                    ds_loaded.close()
                                continue
                    
                    if datasets:
                        merged_ds = xr.merge(datasets)
                        try:
                            filepath.unlink()
                        except PermissionError:
                            log.warning(f"Could not delete zip file {filepath.name} (locked). Overwriting instead.")
                        merged_ds.to_netcdf(filepath)
                        merged_ds.close()
                        for ds_obj in datasets:
                            ds_obj.close()
                        log.info(f"Successfully merged {len(nc_files)} files into {filepath.name}")
                    else:
                        log.warning(f"Failed to read any of the extracted .nc files from zip archive {filepath.name}")
                else:
                    log.warning(f"No .nc files found inside zip archive {filepath.name}")
            except Exception as e:
                log.error(f"Error handling zip file {filepath.name}: {e}")
            finally:
                shutil.rmtree(temp_dir, ignore_errors=True)

        size_mb = filepath.stat().st_size / (1024 ** 2)
        if size_mb < min_size_mb:
            log.warning(f"File {filepath.name} is suspiciously small ({size_mb:.2f} MB). Deleting.")
            try:
                filepath.unlink()
            except PermissionError:
                log.warning(f"Could not delete {filepath.name} (still locked by OS).")
            return False

        ds = None
        try:
            import xarray as xr
            for engine in ("netcdf4", "scipy"):
                try:
                    ds = xr.open_dataset(filepath, engine=engine)
                    ds.close()
                    log.info(f"Validated: {filepath.name} ({size_mb:.2f} MB, engine={engine})")
                    return True
                except Exception:
                    if ds is not None:
                        ds.close()
                    continue
            raise ValueError(f"No xarray engine could open {filepath.name}")
        except Exception as exc:
            log.warning(f"File {filepath.name} failed validation: {exc}. Deleting.")
            try:
                filepath.unlink()
            except PermissionError:
                log.warning(f"Could not delete {filepath.name} (locked).")
            return False

    def _build_days_list(self, year: int, month: int) -> List[str]:
        n_days = calendar.monthrange(year, month)[1]
        return [f"{d:02d}" for d in range(1, n_days + 1)]

    @retry_download(max_retries=5, backoff=30.0)
    def _download_pressure_variable(self, year: int, month: int, variable: str, temp_path: Path) -> Path:
        """Downloads a single 3D pressure-level variable for a given year/month."""
        log.info(f"Requesting ERA5 pressure variable '{variable}' for {year}-{month:02d}...")
        request = {
            "product_type": "reanalysis",
            "variable": [variable],
            "pressure_level": GRAPHCAST_PRESSURE_LEVELS,
            "year": str(year),
            "month": f"{month:02d}",
            "day": self._build_days_list(year, month),
            "time": TIMESTEPS_6H,
            "data_format": "netcdf",
            "download_format": "unarchived",
            "grid": [1.0, 1.0],
        }
        if self.region:
            request["area"] = self.region

        self.client.retrieve(CDS_PRESSURE_DATASET, request, str(temp_path))
        return temp_path

    def _download_pressure_levels(self, year: int, month: int) -> Path:
        output_path = self._output_path(year, month, "pressure")
        if self._validate_file(output_path):
            log.info(f"Skipping {output_path.name} — already downloaded and valid.")
            return output_path

        import xarray as xr
        temp_files = []
        try:
            for variable in PRESSURE_VARIABLES:
                temp_path = output_path.parent / f"temp_{variable}_{year}_{month:02d}.nc"
                if not self._validate_file(temp_path):
                    self._download_pressure_variable(year, month, variable, temp_path)
                temp_files.append(temp_path)

            log.info(f"Merging {len(temp_files)} pressure variables into {output_path.name}...")
            datasets = []
            for f in temp_files:
                for engine in ("netcdf4", "scipy"):
                    try:
                        ds = xr.open_dataset(f, engine=engine).load()
                        datasets.append(ds)
                        break
                    except Exception:
                        continue
            
            if len(datasets) == len(temp_files):
                merged_ds = xr.merge(datasets)
                merged_ds.to_netcdf(output_path)
                merged_ds.close()
                for ds in datasets:
                    ds.close()
                log.info(f"Successfully merged pressure variables into {output_path.name}")
                # Clean up temp files
                for f in temp_files:
                    try:
                        f.unlink()
                    except Exception as e:
                        log.warning(f"Could not delete temp file {f.name}: {e}")
            else:
                raise ValueError(f"Failed to load some of the temporary files: {temp_files}")

        except Exception as exc:
            log.error(f"Pressure levels download/merge failed: {exc}")
            raise

        self._validate_file(output_path)
        return output_path

    @retry_download(max_retries=5, backoff=30.0)
    def _download_surface_levels(self, year: int, month: int) -> Path:
        output_path = self._output_path(year, month, "surface")
        if self._validate_file(output_path):
            log.info(f"Skipping {output_path.name} — already downloaded and valid.")
            return output_path

        log.info(f"Requesting ERA5 surface-level data (1.0° resolution): {year}-{month:02d} ...")
        request = {
            "product_type": "reanalysis",
            "variable": SURFACE_VARIABLES,
            "year": str(year),
            "month": f"{month:02d}",
            "day": self._build_days_list(year, month),
            "time": TIMESTEPS_6H,
            "data_format": "netcdf",
            "download_format": "unarchived",
            "grid": [1.0, 1.0], # 1.0 degree resolution request
        }
        if self.region:
            request["area"] = self.region

        self.client.retrieve(CDS_SURFACE_DATASET, request, str(output_path))
        self._validate_file(output_path)
        log.info(f"Surface download complete: {output_path.name}")
        return output_path

    def download_month(self, year: int, month: int) -> dict:
        log.info(f"─── Downloading ERA5: {year}-{month:02d} ───")
        pressure_path = self._download_pressure_levels(year, month)
        surface_path = self._download_surface_levels(year, month)
        return {
            "pressure_path": pressure_path,
            "surface_path": surface_path,
        }

    def download_year(self, year: int, months: Optional[List[int]] = None) -> List[dict]:
        months = months or list(range(1, 13))
        log.info(f"═══ Starting ERA5 download for year {year} ({len(months)} months) ═══")
        log.info(f"Region: {'Global' if not self.region else self.region}")
        log.info(f"Pressure levels: {GRAPHCAST_PRESSURE_LEVELS}")
        log.info(f"Timesteps: {TIMESTEPS_6H}")

        results = []
        for month in months:
            try:
                result = self.download_month(year, month)
                results.append(result)
            except Exception as exc:
                log.error(f"Failed to download {year}-{month:02d}: {exc}")
                results.append({"pressure_path": None, "surface_path": None, "error": str(exc)})

        success = sum(1 for r in results if r.get("pressure_path") and r.get("surface_path"))
        log.info(f"═══ Year {year} download complete: {success}/{len(months)} months succeeded ═══")
        return results

    def test_connection(self) -> bool:
        log.info("Testing CDS API connection (downloading 2 timesteps of global 1° ERA5 2016-01-01)...")
        test_path = ERA5_RAW_DIR / "test_era5_connection.nc"
        try:
            self.client.retrieve(
                CDS_SURFACE_DATASET,
                {
                    "product_type": "reanalysis",
                    "variable": ["2m_temperature", "mean_sea_level_pressure"],
                    "year": "2016",
                    "month": "01",
                    "day": "01",
                    "time": ["00:00", "12:00"],
                    "data_format": "netcdf",
                    "download_format": "unarchived",
                    "grid": [1.0, 1.0],
                },
                str(test_path),
            )
            import xarray as xr
            ds = xr.open_dataset(test_path)
            lat_dim = ds.sizes.get("latitude", ds.sizes.get("lat", "?"))
            lon_dim = ds.sizes.get("longitude", ds.sizes.get("lon", "?"))
            size_mb = test_path.stat().st_size / (1024**2)
            log.info(f"\n{'='*55}")
            log.info(f"  ✅ CDS API test PASSED")
            log.info(f"  Variables: {list(ds.data_vars)}")
            log.info(f"  Grid: lat={lat_dim}, lon={lon_dim}")
            log.info(f"  File size: {size_mb:.2f} MB")
            log.info(f"{'='*55}\n")
            ds.close()
            # Clean up test file
            test_path.unlink()
            return True
        except Exception as exc:
            log.error(f"\n{'='*55}")
            log.error(f"  ❌ CDS API test FAILED")
            log.error(f"  Error: {exc}")
            log.error(f"  Check: C:\\Users\\Asus\\.cdsapirc exists and key is correct")
            log.error(f"{'='*55}\n")
            return False


# ─── CLI ──────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="ERA5 CDS API Downloader for GraphCast")
    parser.add_argument("--year",       type=int, help="Download a single year (e.g., 2016)")
    parser.add_argument("--month",      type=int, help="Download a single month (1-12). Used with --year.")
    parser.add_argument("--region",     type=str, default="global",
                        choices=["nagpur", "india", "global"],
                        help="Geographic region to download (default: global)")
    parser.add_argument("--test",       action="store_true",
                        help="Run connection test (downloads 1 day only)")
    args = parser.parse_args()

    # Select region
    region_map = {
        "nagpur": NAGPUR_REGION,
        "india":  INDIA_REGION,
        "global": None,
    }
    region = region_map[args.region]

    downloader = ERA5Downloader(region=region)

    if args.test:
        success = downloader.test_connection()
        sys.exit(0 if success else 1)

    if args.year and args.month:
        downloader.download_month(args.year, args.month)
    elif args.year:
        downloader.download_year(args.year)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
