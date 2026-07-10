#!/usr/bin/env python3
"""
10_variable_unit_report.py
==========================
Stage 2.5 EDA — Step 10: Variable Unit & Completeness Report

For every variable in both datasets:
  • Checks presence (completeness)
  • Reads units attribute from NetCDF
  • Compares against expected GraphCast units
  • Reports dimensions

Output:
  reports/variable_units.md

Usage:
    python eda/10_variable_unit_report.py
"""

import sys
import logging
import warnings
from pathlib import Path
from datetime import datetime

import xarray as xr

warnings.filterwarnings("ignore")
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s %(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("10_UnitReport")

ROOT          = Path(__file__).resolve().parent.parent
PRESSURE_FILE = ROOT / "datasets/era5/2016/era5_pressure_2016_01.nc"
SURFACE_FILE  = ROOT / "datasets/era5/2016/era5_surface_2016_01.nc"
REPORTS_DIR   = ROOT / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
OUT_MD        = REPORTS_DIR / "variable_units.md"

# ── Expected configuration ─────────────────────────────────────────────────────
EXPECTED = {
    # GraphCast short name → (display label, expected unit variants, source)
    "t":   ("Temperature",           ["K"],                            "pressure"),
    "q":   ("Specific Humidity",     ["kg kg**-1", "kg/kg"],           "pressure"),
    "u":   ("U Wind",                ["m s**-1", "m/s"],               "pressure"),
    "v":   ("V Wind",                ["m s**-1", "m/s"],               "pressure"),
    "z":   ("Geopotential",          ["m**2 s**-2", "m2 s-2", "J/kg"], "pressure"),
    "w":   ("Vertical Velocity",     ["Pa s**-1", "Pa/s"],             "pressure"),
    "t2m": ("2m Temperature",        ["K"],                            "surface"),
    "msl": ("Mean Sea Level Pressure",["Pa"],                          "surface"),
    "u10": ("10m U Wind",            ["m s**-1", "m/s"],               "surface"),
    "v10": ("10m V Wind",            ["m s**-1", "m/s"],               "surface"),
    "tp":  ("Total Precipitation",   ["m"],                            "surface"),
}

# Also handle long-name variants
LONG_TO_SHORT = {
    "temperature": "t",
    "specific_humidity": "q",
    "u_component_of_wind": "u",
    "v_component_of_wind": "v",
    "geopotential": "z",
    "vertical_velocity": "w",
    "2m_temperature": "t2m",
    "mean_sea_level_pressure": "msl",
    "10m_u_component_of_wind": "u10",
    "10m_v_component_of_wind": "v10",
    "total_precipitation": "tp",
}


def open_ds(path):
    for engine in ("netcdf4", "scipy"):
        try:
            return xr.open_dataset(path, engine=engine)
        except Exception:
            continue
    raise RuntimeError(f"Cannot open {path}")


def unit_status(actual_unit: str, expected_units: list) -> str:
    """PASS if actual unit matches any expected variant."""
    if not actual_unit or actual_unit.lower() in ("", "unknown", "n/a"):
        return "WARN"
    for exp in expected_units:
        if actual_unit.strip().lower() == exp.strip().lower():
            return "PASS"
    return "FAIL"


def main():
    log.info("=" * 62)
    log.info("  Stage 2.5 EDA — 10: Variable Unit & Completeness Report")
    log.info("=" * 62)

    for f in (PRESSURE_FILE, SURFACE_FILE):
        if not f.exists():
            log.error(f"File not found: {f}")
            sys.exit(1)

    log.info("\nOpening datasets…")
    ds_pres = open_ds(PRESSURE_FILE)
    ds_surf = open_ds(SURFACE_FILE)

    # ── Inspect each dataset ───────────────────────────────────────────────────
    rows = []

    for ds, ds_label in [(ds_pres, "pressure"), (ds_surf, "surface")]:
        for var in ds.data_vars:
            # Resolve to canonical short name
            short = LONG_TO_SHORT.get(var, var)
            meta  = EXPECTED.get(short, None)

            label     = meta[0] if meta else var
            exp_units = meta[1] if meta else []
            source    = ds_label

            # NetCDF attrs
            attrs      = ds[var].attrs
            act_unit   = attrs.get("units", attrs.get("unit", "not specified"))
            long_name  = attrs.get("long_name", attrs.get("standard_name", "—"))
            dimensions = " × ".join(ds[var].dims)
            shape_str  = " × ".join(str(s) for s in ds[var].shape)

            # Unit status
            status = unit_status(act_unit, exp_units) if exp_units else "N/A"

            rows.append({
                "short":     short,
                "var":       var,
                "label":     label,
                "source":    source,
                "present":   "✓",
                "long_name": long_name,
                "act_unit":  act_unit,
                "exp_units": ", ".join(exp_units) if exp_units else "—",
                "dims":      dimensions,
                "shape":     shape_str,
                "status":    status,
            })

            icon = {"PASS": "✅", "FAIL": "❌", "WARN": "⚠️", "N/A": "➖"}.get(status, "")
            log.info(f"  [{source}] {var:<28} unit='{act_unit}'  {icon} {status}")

    # Check for missing expected variables
    found_shorts = {r["short"] for r in rows}
    missing = [s for s in EXPECTED if s not in found_shorts]

    ds_pres.close()
    ds_surf.close()

    # ── Write Markdown ─────────────────────────────────────────────────────────
    n_pass = sum(1 for r in rows if r["status"] == "PASS")
    n_fail = sum(1 for r in rows if r["status"] == "FAIL")
    n_warn = sum(1 for r in rows if r["status"] == "WARN")

    lines = [
        "# Variable Unit & Completeness Report",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "---",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        f"| Variables Found | {len(rows)} |",
        f"| Missing Variables | {len(missing)} |",
        f"| Unit Check PASS | {n_pass} |",
        f"| Unit Check FAIL | {n_fail} |",
        f"| Unit Not Specified | {n_warn} |",
        f"| Overall Status | {'✅ PASS' if n_fail == 0 and not missing else '❌ FAIL'} |",
        "",
        "---",
        "",
        "## Variable Completeness & Units",
        "",
        "| Variable | Label | Source | Present | Long Name | Actual Unit | Expected Unit | Dimensions | Status |",
        "|----------|-------|--------|---------|-----------|-------------|---------------|------------|--------|",
    ]

    for r in rows:
        icon = {"PASS": "✅", "FAIL": "❌", "WARN": "⚠️", "N/A": "➖"}.get(r["status"], "")
        lines.append(
            f"| `{r['var']}` | {r['label']} | {r['source']} | {r['present']} "
            f"| {r['long_name']} | `{r['act_unit']}` | `{r['exp_units']}` "
            f"| `{r['dims']}` | {icon} {r['status']} |"
        )

    if missing:
        lines += [
            "",
            "---",
            "",
            "## Missing Variables",
            "",
            "These variables were expected but not found in the downloaded files:",
            "",
        ]
        for s in missing:
            label, _, source = EXPECTED[s]
            lines.append(f"- `{s}` — {label} (expected in {source} file)")

    lines += [
        "",
        "---",
        "",
        "## Dimension Shapes (First Dataset)",
        "",
        "| Variable | Shape |",
        "|----------|-------|",
    ]
    for r in rows:
        lines.append(f"| `{r['var']}` | `{r['shape']}` |")

    lines += [
        "",
        "---",
        "",
        "> [!NOTE]",
        "> ERA5 CDS API may use slightly different unit string formatting (e.g. `m s**-1` vs `m/s`).",
        "> WARN status indicates unit attribute is absent — this is common for some ERA5 downloads.",
    ]

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    log.info(f"\n✅ Saved: {OUT_MD.relative_to(ROOT)}")
    log.info(f"   Unit checks: {n_pass} PASS  |  {n_fail} FAIL  |  {n_warn} WARN")

    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()
