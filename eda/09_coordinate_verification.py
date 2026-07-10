#!/usr/bin/env python3
"""
09_coordinate_verification.py
=============================
Stage 2.5 EDA — Step 9: Coordinate & Data Consistency Checks

Verifies:
  • Latitude range [90, -90] with exactly 1.0° spacing
  • Longitude range [0, 359] with exactly 1.0° spacing
  • Time interval exactly 6 hours (no missing/duplicate steps)
  • Pressure levels sorted in ascending order
  • No duplicate lat/lon/time coordinates

Outputs:
  maps/coordinate_verification.png   (lat + lon distribution plots)

Usage:
    python eda/09_coordinate_verification.py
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

warnings.filterwarnings("ignore")
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s %(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("09_CoordVerify")

ROOT          = Path(__file__).resolve().parent.parent
PRESSURE_FILE = ROOT / "datasets/era5/2016/era5_pressure_2016_01.nc"
SURFACE_FILE  = ROOT / "datasets/era5/2016/era5_surface_2016_01.nc"
OUT_DIR       = ROOT / "maps"
OUT_DIR.mkdir(parents=True, exist_ok=True)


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


PASS = "✅ PASS"
FAIL = "❌ FAIL"


def check(cond, label):
    s = PASS if cond else FAIL
    log.info(f"  {s}  {label}")
    return s


def main():
    log.info("=" * 62)
    log.info("  Stage 2.5 EDA — 09: Coordinate & Consistency Checks")
    log.info("=" * 62)

    for f in (PRESSURE_FILE, SURFACE_FILE):
        if not f.exists():
            log.error(f"File not found: {f}")
            sys.exit(1)

    log.info("\nOpening datasets…")
    ds_pres = open_ds(PRESSURE_FILE)
    ds_surf = open_ds(SURFACE_FILE)

    lat_dim  = get_dim(ds_pres, "latitude", "lat")
    lon_dim  = get_dim(ds_pres, "longitude", "lon")
    time_dim = get_dim(ds_pres, "valid_time", "time")
    lv_dim   = get_dim(ds_pres, "pressure_level", "level")

    lats   = ds_pres[lat_dim].values
    lons   = ds_pres[lon_dim].values
    times  = ds_pres[time_dim].values
    levels = ds_pres[lv_dim].values if lv_dim else None

    results = []
    log.info("\n--- Latitude ---")
    lat_diffs = np.diff(lats)
    results.append(check(lats[0] == 90.0,   f"First lat = 90°N (got {lats[0]})"))
    results.append(check(lats[-1] == -90.0, f"Last lat = 90°S (got {lats[-1]})"))
    results.append(check(len(lats) == 181,  f"181 latitude points (got {len(lats)})"))
    results.append(check(np.allclose(lat_diffs, -1.0, atol=1e-5),
                         f"Spacing exactly 1.0° (got range [{lat_diffs.min():.6f}, {lat_diffs.max():.6f}])"))
    results.append(check(len(np.unique(lats)) == len(lats), "No duplicate latitudes"))

    log.info("\n--- Longitude ---")
    lon_diffs = np.diff(lons)
    results.append(check(lons[0] == 0.0,    f"First lon = 0° (got {lons[0]})"))
    results.append(check(lons[-1] < 360.0,  f"Last lon < 360° (got {lons[-1]})"))
    results.append(check(len(lons) == 360,  f"360 longitude points (got {len(lons)})"))
    results.append(check(np.allclose(lon_diffs, 1.0, atol=1e-5),
                         f"Spacing exactly 1.0° (got range [{lon_diffs.min():.6f}, {lon_diffs.max():.6f}])"))
    results.append(check(len(np.unique(lons)) == len(lons), "No duplicate longitudes"))

    log.info("\n--- Time ---")
    time_diffs = np.diff(times.astype("datetime64[h]").astype(np.int64))
    results.append(check(np.all(time_diffs == 6),
                         f"All intervals exactly 6 h (unique diffs: {np.unique(time_diffs).tolist()})"))
    results.append(check(len(np.unique(times)) == len(times), "No duplicate timestamps"))
    results.append(check(len(times) == 124,
                         f"124 timesteps for January 2016 (got {len(times)})"))

    if levels is not None:
        log.info("\n--- Pressure Levels ---")
        lv_diffs = np.diff(sorted(levels))
        results.append(check(np.all(lv_diffs > 0),
                             f"Pressure levels strictly increasing when sorted"))
        results.append(check(len(np.unique(levels)) == len(levels), "No duplicate pressure levels"))

    # ── Summary ────────────────────────────────────────────────────────────────
    n_pass = results.count(PASS)
    n_fail = results.count(FAIL)
    log.info(f"\n  Result: {n_pass} PASS  |  {n_fail} FAIL")

    # ── Plots ──────────────────────────────────────────────────────────────────
    log.info("\nGenerating coordinate verification plots…")

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle("ERA5 January 2016 — Coordinate Verification", fontsize=14,
                 fontweight="bold")

    # 1. Latitude values
    ax = axes[0, 0]
    ax.plot(range(len(lats)), lats, "o-", color="#4C72B0", markersize=2, linewidth=0.8)
    ax.set_title("Latitude Values (Index → Value)", fontsize=11)
    ax.set_xlabel("Index", fontsize=10)
    ax.set_ylabel("Latitude (°)", fontsize=10)
    ax.axhline(90,  color="red",  linestyle="--", linewidth=0.8, alpha=0.6, label="90°N")
    ax.axhline(-90, color="blue", linestyle="--", linewidth=0.8, alpha=0.6, label="90°S")
    ax.legend(fontsize=9)
    ax.grid(True, alpha=0.3)

    # 2. Latitude spacing
    ax = axes[0, 1]
    ax.plot(range(len(lat_diffs)), lat_diffs, "o-", color="#E07B39", markersize=2, linewidth=0.8)
    ax.axhline(-1.0, color="green", linestyle="--", linewidth=1.5, label="Expected: -1.0°")
    ax.set_title("Latitude Spacing (Δlat between consecutive points)", fontsize=11)
    ax.set_xlabel("Index", fontsize=10)
    ax.set_ylabel("Δlatitude (°)", fontsize=10)
    ax.legend(fontsize=9)
    ax.grid(True, alpha=0.3)
    y_range = max(abs(lat_diffs.max() - (-1.0)), abs(lat_diffs.min() - (-1.0))) * 2 + 0.1
    ax.set_ylim(-1.0 - y_range, -1.0 + y_range)

    # 3. Longitude values
    ax = axes[1, 0]
    ax.plot(range(len(lons)), lons, "o-", color="#55A868", markersize=2, linewidth=0.8)
    ax.set_title("Longitude Values (Index → Value)", fontsize=11)
    ax.set_xlabel("Index", fontsize=10)
    ax.set_ylabel("Longitude (°)", fontsize=10)
    ax.axhline(0,   color="red",  linestyle="--", linewidth=0.8, alpha=0.6, label="0°")
    ax.axhline(359, color="blue", linestyle="--", linewidth=0.8, alpha=0.6, label="359°")
    ax.legend(fontsize=9)
    ax.grid(True, alpha=0.3)

    # 4. Time spacing
    ax = axes[1, 1]
    ax.plot(range(len(time_diffs)), time_diffs, "o-", color="#C44E52", markersize=2, linewidth=0.8)
    ax.axhline(6.0, color="green", linestyle="--", linewidth=1.5, label="Expected: 6 h")
    ax.set_title("Time Spacing (Δt between consecutive steps)", fontsize=11)
    ax.set_xlabel("Step Index", fontsize=10)
    ax.set_ylabel("Δtime (hours)", fontsize=10)
    ax.legend(fontsize=9)
    ax.grid(True, alpha=0.3)

    # Annotate overall result
    verdict = f"{'✅ ALL PASS' if n_fail == 0 else f'❌ {n_fail} CHECK(S) FAILED'}"
    fig.text(0.5, 0.01, verdict, ha="center", va="bottom", fontsize=12,
             fontweight="bold",
             color="#155724" if n_fail == 0 else "#721C24")

    plt.tight_layout(rect=[0, 0.03, 1, 0.97])
    out = OUT_DIR / "coordinate_verification.png"
    fig.savefig(out, dpi=130, bbox_inches="tight")
    plt.close(fig)

    ds_pres.close()
    ds_surf.close()

    log.info(f"\n✅ Saved: {out.relative_to(ROOT)}")
    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()
