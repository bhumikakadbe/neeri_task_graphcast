#!/usr/bin/env python3
"""
Stage 3B — sanity_check.py
==========================
Loads the one-step 6h forecast and asserts all variables fall within
physically plausible ranges.  Prints a tabular PASS/FAIL report and
exits with code 0 (all pass) or 1 (any failure).

Usage:
    python validation/sanity_check.py
"""

import sys
import logging
from pathlib import Path

import numpy as np
import xarray as xr

logging.basicConfig(level=logging.INFO,
                    format="[%(asctime)s %(levelname)s] %(message)s",
                    datefmt="%H:%M:%S")
log = logging.getLogger("SanityCheck")

FORECAST_6H = Path("outputs/2016/01/01/forecast_6h.nc")

CHECKS = [
    # (label, variable, condition_fn, description)
    ("No NaNs (all vars)", None, None, None),          # handled specially
    ("No Infs (all vars)", None, None, None),          # handled specially
    ("Temperature 3D",           "temperature",               lambda v: (v >= 180) & (v <= 330), "180-330 K"),
    ("2m Temperature",           "2m_temperature",            lambda v: (v >= 180) & (v <= 330), "180-330 K"),
    ("Mean Sea Level Pressure",  "mean_sea_level_pressure",   lambda v: (v >= 80_000) & (v <= 110_000), "80000-110000 Pa"),
    ("Specific Humidity >= -1e-3","specific_humidity",        lambda v: v >= -1e-3,              ">= -1e-3 kg/kg (bfloat16 clamped in pipeline)"),
    ("U Wind < 150 m/s",         "u_component_of_wind",       lambda v: np.abs(v) < 150,         "|u| < 150 m/s"),
    ("V Wind < 150 m/s",         "v_component_of_wind",       lambda v: np.abs(v) < 150,         "|v| < 150 m/s"),
    ("10m U Wind < 150 m/s",     "10m_u_component_of_wind",   lambda v: np.abs(v) < 150,         "|u10| < 150 m/s"),
    ("10m V Wind < 150 m/s",     "10m_v_component_of_wind",   lambda v: np.abs(v) < 150,         "|v10| < 150 m/s"),
    ("Precipitation >= 0",       "total_precipitation_6hr",   lambda v: v >= 0,                  ">= 0 m"),
]


def check_var(ds, var, condition_fn, label, description):
    if var not in ds.data_vars:
        return "SKIP", f"variable not present"
    vals = ds[var].values
    mask = condition_fn(vals)
    if np.all(mask):
        return "PASS", description
    n_fail = int(np.sum(~mask))
    pct    = 100 * n_fail / vals.size
    return "FAIL", f"{n_fail} out-of-range values ({pct:.2f}%)"


def main():
    if not FORECAST_6H.exists():
        log.error(f"Forecast file not found: {FORECAST_6H}")
        log.error("Run validation/run_inference.py first.")
        sys.exit(1)

    log.info(f"Loading {FORECAST_6H} …")
    ds = xr.open_dataset(FORECAST_6H)

    results = []

    # ── Special: NaN / Inf across all variables ───────────────────────────────
    any_nan = any_inf = False
    nan_vars = []
    inf_vars = []
    for var in ds.data_vars:
        arr = ds[var].values
        if np.any(np.isnan(arr)):
            any_nan = True; nan_vars.append(var)
        if np.any(np.isinf(arr)):
            any_inf = True; inf_vars.append(var)

    results.append(("No NaNs (all vars)",
                    "FAIL" if any_nan else "PASS",
                    f"NaNs in: {nan_vars}" if any_nan else "all finite"))
    results.append(("No Infs (all vars)",
                    "FAIL" if any_inf else "PASS",
                    f"Infs in: {inf_vars}" if any_inf else "all finite"))

    # ── Range checks ─────────────────────────────────────────────────────────
    for label, var, cond_fn, desc in CHECKS[2:]:
        status, detail = check_var(ds, var, cond_fn, label, desc)
        results.append((label, status, detail))

    ds.close()

    # ── Print report ─────────────────────────────────────────────────────────
    w = max(len(r[0]) for r in results) + 2
    print("\n" + "=" * 60)
    print("  Sanity Check Report — Stage 3B")
    print("=" * 60)
    print(f"  {'Check':<{w}}  {'Status':<6}  Detail")
    print(f"  {'-'*w}  {'------'}  ------")
    any_fail = False
    for label, status, detail in results:
        icon = "OK  " if status == "PASS" else ("SKIP" if status == "SKIP" else "FAIL")
        print(f"  {label:<{w}}  {status:<6}  [{icon}] {detail}")
        if status == "FAIL":
            any_fail = True
    print("=" * 60)

    if any_fail:
        print("\n  [FAIL] One or more checks FAILED. Fix issues before proceeding.")
        sys.exit(1)
    else:
        print("\n  [PASS] All checks PASSED. Forecast is physically valid.\n")
        sys.exit(0)


if __name__ == "__main__":
    main()
