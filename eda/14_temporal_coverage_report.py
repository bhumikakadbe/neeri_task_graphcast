#!/usr/bin/env python3
"""
14_temporal_coverage_report.py
==============================
Stage 2.5 EDA — Step 14: Temporal Coverage Report

Verifies:
  • First timestamp = 2016-01-01 00:00 UTC
  • Last timestamp  = 2016-01-31 18:00 UTC
  • Timestep count  = 124 (31 days × 4 per day)
  • Time interval   = exactly 6 hours throughout
  • No missing steps
  • No duplicate timestamps

Output:
  reports/temporal_coverage.md

Usage:
    python eda/14_temporal_coverage_report.py
"""

import sys
import logging
import warnings
from pathlib import Path
from datetime import datetime, timezone

import numpy as np
import xarray as xr

warnings.filterwarnings("ignore")
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s %(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("14_TemporalCoverage")

ROOT          = Path(__file__).resolve().parent.parent
PRESSURE_FILE = ROOT / "datasets/era5/2016/era5_pressure_2016_01.nc"
SURFACE_FILE  = ROOT / "datasets/era5/2016/era5_surface_2016_01.nc"
REPORTS_DIR   = ROOT / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
OUT_MD        = REPORTS_DIR / "temporal_coverage.md"

# Expected values for January 2016, 6-hourly
EXPECTED_FIRST    = np.datetime64("2016-01-01T00:00:00", "ns")
EXPECTED_LAST     = np.datetime64("2016-01-31T18:00:00", "ns")
EXPECTED_N        = 124   # 31 days × 4 timesteps/day
EXPECTED_INTERVAL = np.timedelta64(6, "h")


def open_ds(path):
    for engine in ("netcdf4", "scipy"):
        try:
            return xr.open_dataset(path, engine=engine)
        except Exception:
            continue
    raise RuntimeError(f"Cannot open {path}")


def get_time_dim(ds):
    for c in ("valid_time", "time"):
        if c in ds.dims:
            return c
    return None


def format_time(t):
    """Convert numpy datetime64 to readable UTC string."""
    return str(t).replace("T", " ") + " UTC"


PASS_STR = "✅ PASS"
FAIL_STR = "❌ FAIL"


def verify_times(times: np.ndarray, label: str) -> list:
    """Run all checks and return list of (check, status, detail) tuples."""
    results = []

    # 1. First timestamp
    first = times[0].astype("datetime64[s]")
    exp_first = EXPECTED_FIRST.astype("datetime64[s]")
    ok  = (first == exp_first)
    results.append((
        "First Timestamp",
        PASS_STR if ok else FAIL_STR,
        f"Got: {format_time(first)}  |  Expected: {format_time(exp_first)}"
    ))

    # 2. Last timestamp
    last    = times[-1].astype("datetime64[s]")
    exp_last = EXPECTED_LAST.astype("datetime64[s]")
    ok   = (last == exp_last)
    results.append((
        "Last Timestamp",
        PASS_STR if ok else FAIL_STR,
        f"Got: {format_time(last)}  |  Expected: {format_time(exp_last)}"
    ))

    # 3. Total count
    n = len(times)
    results.append((
        "Total Timesteps",
        PASS_STR if n == EXPECTED_N else FAIL_STR,
        f"Got: {n}  |  Expected: {EXPECTED_N} (31 days × 4/day)"
    ))

    # 4. Time interval
    diffs         = np.diff(times)
    expected_diff = EXPECTED_INTERVAL
    bad_intervals = [i for i, d in enumerate(diffs) if d != expected_diff]
    results.append((
        "6-Hour Intervals",
        PASS_STR if not bad_intervals else FAIL_STR,
        f"All intervals 6h" if not bad_intervals
        else f"{len(bad_intervals)} bad intervals at indices {bad_intervals[:5]}"
    ))

    # 5. Missing steps (reconstruct expected and find gaps)
    if n >= 2:
        expected_full = np.arange(
            times[0].astype("datetime64[h]"),
            times[-1].astype("datetime64[h]") + 1,
            6,
            dtype="datetime64[h]"
        )
        actual_h    = times.astype("datetime64[h]")
        missing     = sorted(set(expected_full.tolist()) - set(actual_h.tolist()))
        results.append((
            "Missing Timesteps",
            PASS_STR if not missing else FAIL_STR,
            f"None" if not missing else f"{len(missing)} missing: {missing[:5]}"
        ))

    # 6. Duplicates
    unique_times = np.unique(times)
    n_dup        = len(times) - len(unique_times)
    results.append((
        "Duplicate Timestamps",
        PASS_STR if n_dup == 0 else FAIL_STR,
        f"None" if n_dup == 0 else f"{n_dup} duplicates found"
    ))

    return results


def main():
    log.info("=" * 62)
    log.info("  Stage 2.5 EDA — 14: Temporal Coverage Report")
    log.info("=" * 62)

    for f in (PRESSURE_FILE, SURFACE_FILE):
        if not f.exists():
            log.error(f"File not found: {f}")
            sys.exit(1)

    log.info("\nOpening datasets…")
    ds_pres = open_ds(PRESSURE_FILE)
    ds_surf = open_ds(SURFACE_FILE)

    time_dim_p = get_time_dim(ds_pres)
    time_dim_s = get_time_dim(ds_surf)

    times_pres = ds_pres[time_dim_p].values
    times_surf = ds_surf[time_dim_s].values

    ds_pres.close()
    ds_surf.close()

    # ── Run checks ─────────────────────────────────────────────────────────────
    log.info("\nChecking pressure file times…")
    results_pres = verify_times(times_pres, "Pressure")

    log.info("\nChecking surface file times…")
    results_surf = verify_times(times_surf, "Surface")

    # Print results
    for label, results in [("Pressure", results_pres), ("Surface", results_surf)]:
        log.info(f"\n  [{label} Dataset]")
        for check, status, detail in results:
            log.info(f"  {status}  {check}: {detail}")

    # ── Write Markdown ─────────────────────────────────────────────────────────
    def count_pass(results):
        return sum(1 for _, s, _ in results if "PASS" in s)
    def count_fail(results):
        return sum(1 for _, s, _ in results if "FAIL" in s)

    n_pass_total = count_pass(results_pres) + count_pass(results_surf)
    n_fail_total = count_fail(results_pres) + count_fail(results_surf)

    # Build timestep list for display
    ts_list = [format_time(t.astype("datetime64[s]")) for t in times_pres[:8]]
    ts_list_str = "\n".join(f"- {t}" for t in ts_list)
    if len(times_pres) > 8:
        ts_list_str += f"\n- … ({len(times_pres) - 8} more timesteps)"

    lines = [
        "# Temporal Coverage Report — ERA5 January 2016",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "---",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        f"| Period | January 2016 |",
        f"| Expected First | 2016-01-01 00:00 UTC |",
        f"| Expected Last | 2016-01-31 18:00 UTC |",
        f"| Expected Timesteps | 124 (31 days × 4 per day) |",
        f"| Time Resolution | 6 hours |",
        f"| Checks Passed | {n_pass_total} |",
        f"| Checks Failed | {n_fail_total} |",
        f"| Overall Status | {'✅ PASS' if n_fail_total == 0 else '❌ FAIL'} |",
        "",
        "---",
        "",
        "## Pressure Dataset Checks",
        "",
        "| Check | Status | Detail |",
        "|-------|--------|--------|",
    ]
    for check, status, detail in results_pres:
        lines.append(f"| {check} | {status} | {detail} |")

    lines += [
        "",
        "---",
        "",
        "## Surface Dataset Checks",
        "",
        "| Check | Status | Detail |",
        "|-------|--------|--------|",
    ]
    for check, status, detail in results_surf:
        lines.append(f"| {check} | {status} | {detail} |")

    lines += [
        "",
        "---",
        "",
        "## Timestep Listing (First 8)",
        "",
        ts_list_str,
        "",
        "---",
        "",
        "## Notes",
        "",
        "- ERA5 6-hourly data uses UTC timestamps.",
        "- January 2016 = **31 days × 4 timesteps/day = 124 timesteps**.",
        "- GraphCast requires consecutive 6-hourly inputs for two-step initialization.",
        "- Missing or duplicated timesteps would cause index errors during training.",
    ]

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    log.info(f"\n✅ Saved: {OUT_MD.relative_to(ROOT)}")
    log.info(f"   Checks: {n_pass_total} PASS  |  {n_fail_total} FAIL")

    sys.exit(1 if n_fail_total else 0)


if __name__ == "__main__":
    main()
