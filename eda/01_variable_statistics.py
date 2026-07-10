#!/usr/bin/env python3
"""
01_variable_statistics.py
=========================
Stage 2.5 EDA — Step 1: Variable Statistics

Computes:
  1. Global statistics (min, max, mean, std, NaN count) for every variable
  2. Per-pressure-level statistics for 3D variables
  3. Physical range validation — PASS/FAIL for each variable
  4. Histograms saved to maps/histograms/

JSON outputs (consumed by 02_export_summary_excel.py):
  reports/variable_statistics_global.json
  reports/variable_statistics_levels.json
  reports/range_validation.json

Usage:
    python eda/01_variable_statistics.py
"""

import sys
import json
import logging
import warnings
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import xarray as xr

warnings.filterwarnings("ignore")
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s %(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("01_VarStats")

# ── Paths ──────────────────────────────────────────────────────────────────────
ROOT          = Path(__file__).resolve().parent.parent
PRESSURE_FILE = ROOT / "datasets/era5/2016/era5_pressure_2016_01.nc"
SURFACE_FILE  = ROOT / "datasets/era5/2016/era5_surface_2016_01.nc"
REPORTS_DIR   = ROOT / "reports"
HIST_DIR      = ROOT / "maps/histograms"

REPORTS_DIR.mkdir(parents=True, exist_ok=True)
HIST_DIR.mkdir(parents=True, exist_ok=True)

# ── Metadata lookup tables ─────────────────────────────────────────────────────
VAR_LABELS = {
    "t": "Temperature",             "temperature": "Temperature",
    "q": "Specific Humidity",       "specific_humidity": "Specific Humidity",
    "u": "U Wind",                  "u_component_of_wind": "U Wind",
    "v": "V Wind",                  "v_component_of_wind": "V Wind",
    "z": "Geopotential",            "geopotential": "Geopotential",
    "w": "Vertical Velocity",       "vertical_velocity": "Vertical Velocity",
    "t2m": "2m Temperature",        "2m_temperature": "2m Temperature",
    "msl": "MSL Pressure",          "mean_sea_level_pressure": "MSL Pressure",
    "u10": "10m U Wind",            "10m_u_component_of_wind": "10m U Wind",
    "v10": "10m V Wind",            "10m_v_component_of_wind": "10m V Wind",
    "tp":  "Total Precipitation",   "total_precipitation": "Total Precipitation",
}

VAR_UNITS = {
    "t": "K",       "temperature": "K",
    "q": "kg/kg",   "specific_humidity": "kg/kg",
    "u": "m/s",     "u_component_of_wind": "m/s",
    "v": "m/s",     "v_component_of_wind": "m/s",
    "z": "m²/s²",   "geopotential": "m²/s²",
    "w": "Pa/s",    "vertical_velocity": "Pa/s",
    "t2m": "K",     "2m_temperature": "K",
    "msl": "Pa",    "mean_sea_level_pressure": "Pa",
    "u10": "m/s",   "10m_u_component_of_wind": "m/s",
    "v10": "m/s",   "10m_v_component_of_wind": "m/s",
    "tp":  "m",     "total_precipitation": "m",
}

# Physical bounds (lo, hi) — identical to GraphCast sanity_check.py
PHYSICAL_RANGES = {
    "t":   (180.0,  340.0),   "temperature":              (180.0,  340.0),
    "q":   (-1e-3,  0.045),   "specific_humidity":        (-1e-3,  0.045),
    "u":   (-200.0, 200.0),   "u_component_of_wind":      (-200.0, 200.0),
    "v":   (-200.0, 200.0),   "v_component_of_wind":      (-200.0, 200.0),
    # Geopotential lower bound note:
    # Negative geopotential values can legitimately occur over regions below mean
    # sea level (e.g., the Dead Sea basin at ~-430 m elevation corresponds to
    # roughly -4,200 m²/s²). Therefore small negative geopotential values are
    # physically acceptable and must NOT be treated as dataset errors.
    "z":   (-10000, 700000),  "geopotential":             (-10000, 700000),
    "w":   (-100.0, 100.0),   "vertical_velocity":        (-100.0, 100.0),
    "t2m": (180.0,  340.0),   "2m_temperature":           (180.0,  340.0),
    "msl": (80000,  110000),  "mean_sea_level_pressure":  (80000,  110000),
    "u10": (-150.0, 150.0),   "10m_u_component_of_wind":  (-150.0, 150.0),
    "v10": (-150.0, 150.0),   "10m_v_component_of_wind":  (-150.0, 150.0),
    "tp":  (-1e-5,  1.0),     "total_precipitation":      (-1e-5,  1.0),
}

HIST_COLORS = {
    "t": "#E07B39",   "temperature": "#E07B39",
    "q": "#4C72B0",   "specific_humidity": "#4C72B0",
    "u": "#55A868",   "u_component_of_wind": "#55A868",
    "v": "#C44E52",   "v_component_of_wind": "#C44E52",
    "z": "#8172B2",   "geopotential": "#8172B2",
    "w": "#937860",   "vertical_velocity": "#937860",
    "t2m": "#DD8452", "2m_temperature": "#DD8452",
    "msl": "#4878D0", "mean_sea_level_pressure": "#4878D0",
    "u10": "#6ACC65", "10m_u_component_of_wind": "#6ACC65",
    "v10": "#D65F5F", "10m_v_component_of_wind": "#D65F5F",
    "tp":  "#956CB4", "total_precipitation": "#956CB4",
}


def open_dataset(path: Path) -> xr.Dataset:
    for engine in ("netcdf4", "scipy"):
        try:
            return xr.open_dataset(path, engine=engine)
        except Exception:
            continue
    raise RuntimeError(f"Cannot open {path}")


def _get_level_dim(ds: xr.Dataset):
    for c in ("pressure_level", "level"):
        if c in ds.dims:
            return c
    return None


def compute_global_stats(ds: xr.Dataset, source: str) -> list:
    results = []
    for var in ds.data_vars:
        log.info(f"  [{source}] '{var}' ...")
        try:
            # Load full numpy array first to ensure scale_factor/add_offset are
            # applied before statistics.  xarray lazy .mean() on large 4-D packed
            # NetCDF variables can produce incorrect results due to deferred
            # encoding; loading with .values first guarantees correct decoding.
            data  = ds[var].values.astype(np.float64)
            vmin  = float(np.nanmin(data))
            vmax  = float(np.nanmax(data))
            vmean = float(np.nanmean(data))
            vstd  = float(np.nanstd(data))
            vnan  = int(np.isnan(data).sum())
        except Exception as exc:
            log.warning(f"    Failed for '{var}': {exc}")
            continue

        results.append({
            "variable":  var,
            "label":     VAR_LABELS.get(var, var),
            "units":     VAR_UNITS.get(var, "?"),
            "source":    source,
            "min":       round(vmin, 6),
            "max":       round(vmax, 6),
            "mean":      round(vmean, 6),
            "std":       round(vstd, 6),
            "nan_count": vnan,
        })
    return results


def compute_level_stats(ds: xr.Dataset) -> list:
    level_dim = _get_level_dim(ds)
    if level_dim is None:
        return []

    levels  = ds[level_dim].values
    results = []

    for var in ds.data_vars:
        arr = ds[var]
        if level_dim not in arr.dims:
            continue
        log.info(f"  Per-level stats for '{var}' ({len(levels)} levels)...")
        for lvl in levels:
            try:
                sl = arr.sel({level_dim: lvl})
                results.append({
                    "variable":  var,
                    "label":     VAR_LABELS.get(var, var),
                    "units":     VAR_UNITS.get(var, "?"),
                    "level_hPa": int(lvl),
                    "min":       round(float(sl.min().values), 6),
                    "max":       round(float(sl.max().values), 6),
                    "mean":      round(float(sl.mean().values), 6),
                    "std":       round(float(sl.std().values), 6),
                })
            except Exception as exc:
                log.warning(f"    Level {lvl} failed for '{var}': {exc}")
    return results


def compute_range_validation(global_stats: list) -> list:
    results = []
    for row in global_stats:
        var  = row["variable"]
        vmin = row["min"]
        vmax = row["max"]

        if var in PHYSICAL_RANGES:
            lo, hi = PHYSICAL_RANGES[var]
            status  = "PASS" if (vmin >= lo and vmax <= hi) else "FAIL"
            exp_str = f"{lo} – {hi}"
        else:
            lo, hi  = None, None
            status  = "N/A"
            exp_str = "—"

        results.append({
            "variable":     var,
            "label":        row["label"],
            "units":        row["units"],
            "expected_min": lo,
            "expected_max": hi,
            "actual_min":   vmin,
            "actual_max":   vmax,
            "status":       status,
        })
    return results


def plot_histogram(ds: xr.Dataset, var: str, out_path: Path):
    label = VAR_LABELS.get(var, var)
    units = VAR_UNITS.get(var, "")
    color = HIST_COLORS.get(var, "#4C72B0")

    try:
        arr = ds[var].values.ravel().astype(np.float64)
        if arr.size > 80_000:
            rng = np.random.default_rng(42)
            arr = rng.choice(arr, 80_000, replace=False)
        arr = arr[np.isfinite(arr)]

        fig, ax = plt.subplots(figsize=(9, 5))
        ax.hist(arr, bins=70, color=color, edgecolor="white", linewidth=0.4, alpha=0.88)

        mean_v, std_v = arr.mean(), arr.std()
        ax.axvline(mean_v, color="black", linestyle="--", linewidth=1.4,
                   label=f"Mean: {mean_v:.4g} {units}")
        ax.axvline(mean_v - std_v, color="gray", linestyle=":", linewidth=1.0)
        ax.axvline(mean_v + std_v, color="gray", linestyle=":", linewidth=1.0,
                   label=f"±1σ: {std_v:.4g}")

        ax.set_title(f"{label} — Distribution (ERA5 Jan 2016)", fontsize=13, fontweight="bold", pad=10)
        ax.set_xlabel(f"{label} ({units})", fontsize=11)
        ax.set_ylabel("Frequency", fontsize=11)
        ax.legend(fontsize=10)

        stats_text = (
            f"n = {arr.size:,} (sampled)\n"
            f"Min = {arr.min():.5g}\n"
            f"Max = {arr.max():.5g}\n"
            f"Mean = {mean_v:.5g}\n"
            f"Std  = {std_v:.5g}"
        )
        ax.text(0.975, 0.975, stats_text, transform=ax.transAxes,
                fontsize=8.5, va="top", ha="right",
                bbox=dict(boxstyle="round,pad=0.5", facecolor="#FFF9E6", alpha=0.9))

        plt.tight_layout()
        fig.savefig(out_path, dpi=130, bbox_inches="tight")
        plt.close(fig)
        log.info(f"    Saved: {out_path.name}")
    except Exception as exc:
        log.warning(f"    Histogram failed for '{var}': {exc}")
        plt.close("all")


def main():
    log.info("=" * 62)
    log.info("  Stage 2.5 EDA — 01: Variable Statistics")
    log.info("=" * 62)

    for f in (PRESSURE_FILE, SURFACE_FILE):
        if not f.exists():
            log.error(f"File not found: {f}")
            sys.exit(1)

    np.random.seed(42)

    # ── Open ───────────────────────────────────────────────────────────────────
    log.info(f"\nOpening pressure dataset ({PRESSURE_FILE.stat().st_size / 1e9:.2f} GB)…")
    ds_pres = open_dataset(PRESSURE_FILE)

    log.info(f"Opening surface dataset ({SURFACE_FILE.stat().st_size / 1e6:.1f} MB)…")
    ds_surf = open_dataset(SURFACE_FILE)

    # ── 1. Global stats ────────────────────────────────────────────────────────
    log.info("\n[1/4] Global variable statistics…")
    stats_pres = compute_global_stats(ds_pres, "pressure")
    stats_surf = compute_global_stats(ds_surf, "surface")
    all_stats  = stats_pres + stats_surf

    out = REPORTS_DIR / "variable_statistics_global.json"
    with open(out, "w") as fh:
        json.dump(all_stats, fh, indent=2)
    log.info(f"  → {out.relative_to(ROOT)}")

    # ── 2. Per-level stats ─────────────────────────────────────────────────────
    log.info("\n[2/4] Per-pressure-level statistics…")
    level_stats = compute_level_stats(ds_pres)

    out = REPORTS_DIR / "variable_statistics_levels.json"
    with open(out, "w") as fh:
        json.dump(level_stats, fh, indent=2)
    log.info(f"  → {out.relative_to(ROOT)}")

    # ── 3. Range validation ────────────────────────────────────────────────────
    log.info("\n[3/4] Physical range validation…")
    range_results = compute_range_validation(all_stats)

    out = REPORTS_DIR / "range_validation.json"
    with open(out, "w") as fh:
        json.dump(range_results, fh, indent=2)
    log.info(f"  → {out.relative_to(ROOT)}")

    # Print summary table
    log.info("")
    log.info(f"  {'Variable':<28} {'Actual Range':<32} Status")
    log.info(f"  {'-'*28} {'-'*32} ------")
    for r in range_results:
        actual = f"{r['actual_min']:.4g} – {r['actual_max']:.4g} {r['units']}"
        icon   = "✅" if r["status"] == "PASS" else ("❌" if r["status"] == "FAIL" else "➖")
        log.info(f"  {r['label']:<28} {actual:<32} {icon} {r['status']}")

    # ── 4. Histograms ──────────────────────────────────────────────────────────
    log.info("\n[4/4] Generating histograms…")
    for var in ds_pres.data_vars:
        safe = var.replace("/", "_").replace(" ", "_")
        plot_histogram(ds_pres, var, HIST_DIR / f"{safe}_histogram.png")
    for var in ds_surf.data_vars:
        safe = var.replace("/", "_").replace(" ", "_")
        plot_histogram(ds_surf, var, HIST_DIR / f"{safe}_histogram.png")

    ds_pres.close()
    ds_surf.close()

    n_pass = sum(1 for r in range_results if r["status"] == "PASS")
    n_fail = sum(1 for r in range_results if r["status"] == "FAIL")
    log.info(f"\n{'='*62}")
    log.info(f"  Range validation: {n_pass} PASS  |  {n_fail} FAIL")
    log.info(f"{'='*62}")

    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()
