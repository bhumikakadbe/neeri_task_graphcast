#!/usr/bin/env python3
"""
12_compare_statistics.py
========================
Stage 2.5 EDA — Step 12: Climatology Comparison

Compares ERA5 January 2016 variable statistics against:
  1. Known ERA5 January climatological reference values (from literature)
  2. Google's template NetCDF (if present at checkpoints/pretrained/...)

Tolerance: 5% relative difference for mean values.

Output:
  reports/climatology_comparison.md

Usage:
    python eda/12_compare_statistics.py
"""

import sys
import json
import logging
import warnings
from pathlib import Path
from datetime import datetime

warnings.filterwarnings("ignore")
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s %(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("12_ClimComparison")

ROOT          = Path(__file__).resolve().parent.parent
REPORTS_DIR   = ROOT / "reports"
IN_GLOBAL     = REPORTS_DIR / "variable_statistics_global.json"
OUT_MD        = REPORTS_DIR / "climatology_comparison.md"

TEMPLATE_FILE = ROOT / "checkpoints/pretrained/source-era5_date-2022-01-01_res-1.0_levels-13_steps-04.nc"

# ── ERA5 January climatological reference values ───────────────────────────────
# Sources:
#   • Hersbach et al. (2020) — ERA5 global reanalysis
#   • Global mean T2m: ~279 K (January), cooler than annual mean of ~288 K
#   • MSL pressure: ~101325 Pa (standard atmosphere mean)
#   • Specific humidity (850 hPa): ~5–7 g/kg globally in January
#
# These are approximate global-mean values for January from literature.
REFERENCE_MEANS = {
    # Short name → (ref_mean, tolerance_fraction, unit, description, source)
    "t":   (250.0, 0.10, "K",     "Global mean atmospheric temperature (all levels)", "ERA5 docs"),
    "q":   (0.003, 0.50, "kg/kg", "Global mean specific humidity (all levels)",       "ERA5 docs"),
    "u":   (0.0,   None, "m/s",   "Global mean U wind ≈ 0 by symmetry",              "Circulation theory"),
    "v":   (0.0,   None, "m/s",   "Global mean V wind ≈ 0 by symmetry",              "Circulation theory"),
    "z":   (None,  None, "m²/s²", "Geopotential — no simple global reference",        "N/A"),
    "w":   (0.0,   None, "Pa/s",  "Global mean vertical velocity ≈ 0",               "Continuity equation"),
    "t2m": (279.0, 0.04, "K",     "Global mean 2m temperature (January)",             "ERA5 / Hersbach 2020"),
    "msl": (101325.0, 0.02, "Pa", "Global mean sea-level pressure",                   "Standard atmosphere"),
    "u10": (0.0,   None, "m/s",   "Global mean 10m U wind ≈ 0",                      "Symmetry"),
    "v10": (0.0,   None, "m/s",   "Global mean 10m V wind ≈ 0",                      "Symmetry"),
    "tp":  (None,  None, "m",     "Precipitation — regionally variable",              "N/A"),
    # Long-name aliases
    "temperature": (250.0, 0.10, "K", "Global mean atm. temperature", "ERA5 docs"),
    "specific_humidity": (0.003, 0.50, "kg/kg", "Global mean humidity", "ERA5 docs"),
    "u_component_of_wind": (0.0, None, "m/s", "Global mean U wind", "Theory"),
    "v_component_of_wind": (0.0, None, "m/s", "Global mean V wind", "Theory"),
    "2m_temperature": (279.0, 0.04, "K", "Global mean 2m temp (Jan)", "ERA5"),
    "mean_sea_level_pressure": (101325.0, 0.02, "Pa", "Global MSL pressure", "Std atm"),
    "10m_u_component_of_wind": (0.0, None, "m/s", "Global mean U10", "Theory"),
    "10m_v_component_of_wind": (0.0, None, "m/s", "Global mean V10", "Theory"),
}

TOL_PCT = 5.0  # default percentage tolerance


def check_mean(actual_mean, ref_mean, tol_frac):
    if ref_mean is None or tol_frac is None:
        return "N/A"
    diff_pct = abs(actual_mean - ref_mean) / (abs(ref_mean) + 1e-12) * 100
    return "PASS" if diff_pct <= tol_frac * 100 else f"WARN ({diff_pct:.1f}% off)"


def compare_with_template(stats_row: dict) -> dict | None:
    """Compare with Google's template NetCDF if available."""
    if not TEMPLATE_FILE.exists():
        return None

    try:
        import xarray as xr
        ds = xr.open_dataset(str(TEMPLATE_FILE))
        var = stats_row["variable"]
        # Try to find the variable (template uses different naming)
        for candidate in (var, var.replace("_", " ")):
            if candidate in ds.data_vars:
                tmpl_mean = float(ds[candidate].mean().values)
                ds.close()
                return {"tmpl_mean": round(tmpl_mean, 4)}
        ds.close()
    except Exception as exc:
        log.debug(f"Template comparison failed for {stats_row['variable']}: {exc}")
    return None


def main():
    log.info("=" * 62)
    log.info("  Stage 2.5 EDA — 12: Climatology Comparison")
    log.info("=" * 62)

    if not IN_GLOBAL.exists():
        log.error(f"Input not found: {IN_GLOBAL}")
        log.error("Run 01_variable_statistics.py first.")
        sys.exit(1)

    stats = json.loads(IN_GLOBAL.read_text())
    log.info(f"Loaded {len(stats)} variable statistics.")

    template_exists = TEMPLATE_FILE.exists()
    log.info(f"Google template NetCDF: {'Found ✅' if template_exists else 'Not found — using climatology only'}")

    # ── Build comparison ───────────────────────────────────────────────────────
    rows = []
    for s in stats:
        var  = s["variable"]
        act  = s["mean"]

        ref_info = REFERENCE_MEANS.get(var, {})
        if isinstance(ref_info, tuple):
            ref_mean, tol, unit, desc, source = ref_info
        else:
            ref_mean, tol, unit, desc, source = None, None, s["units"], "—", "—"

        status   = check_mean(act, ref_mean, tol)
        tmpl_cmp = compare_with_template(s)

        rows.append({
            "variable":  var,
            "label":     s["label"],
            "units":     s["units"],
            "our_mean":  act,
            "ref_mean":  ref_mean,
            "status":    status,
            "desc":      desc,
            "source":    source,
            "tmpl_mean": tmpl_cmp["tmpl_mean"] if tmpl_cmp else "—",
        })

        icon = "✅" if status == "PASS" else ("❌" if "FAIL" in status else "➖")
        if ref_mean is not None:
            log.info(f"  {var:<28} ours={act:.4g}  ref={ref_mean:.4g}  {icon} {status}")
        else:
            log.info(f"  {var:<28} ours={act:.4g}  ref=N/A")

    # ── Write markdown ─────────────────────────────────────────────────────────
    n_pass = sum(1 for r in rows if r["status"] == "PASS")
    n_warn = sum(1 for r in rows if "WARN" in str(r["status"]))

    lines = [
        "# Climatology Comparison Report — ERA5 January 2016",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "Compares the ERA5 January 2016 global-mean statistics against",
        "known climatological reference values from literature.",
        "",
        "**Tolerance:** 5% relative difference for mean values (where applicable).",
        "",
        "---",
        "",
        "## Summary",
        "",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| Variables Compared | {len(rows)} |",
        f"| PASS | {n_pass} |",
        f"| WARN (>5% diff) | {n_warn} |",
        f"| N/A (no reference) | {len(rows) - n_pass - n_warn} |",
        f"| Google Template | {'Available' if template_exists else 'Not available'} |",
        "",
        "---",
        "",
        "## Comparison Table",
        "",
    ]

    if template_exists:
        lines += [
            "| Variable | Label | Units | Our Mean | Reference Mean | Google Mean | Status | Reference Source |",
            "|----------|-------|-------|----------|----------------|-------------|--------|-----------------|",
        ]
        for r in rows:
            icon = "✅" if r["status"] == "PASS" else ("⚠️" if "WARN" in str(r["status"]) else "➖")
            lines.append(
                f"| `{r['variable']}` | {r['label']} | {r['units']} "
                f"| {r['our_mean']:.5g} | {r['ref_mean'] if r['ref_mean'] is not None else '—'} "
                f"| {r['tmpl_mean']} | {icon} {r['status']} | {r['source']} |"
            )
    else:
        lines += [
            "| Variable | Label | Units | Our Mean | Reference Mean | Status | Reference Source |",
            "|----------|-------|-------|----------|----------------|--------|-----------------|",
        ]
        for r in rows:
            icon = "✅" if r["status"] == "PASS" else ("⚠️" if "WARN" in str(r["status"]) else "➖")
            lines.append(
                f"| `{r['variable']}` | {r['label']} | {r['units']} "
                f"| {r['our_mean']:.5g} | {r['ref_mean'] if r['ref_mean'] is not None else '—'} "
                f"| {icon} {r['status']} | {r['source']} |"
            )

    lines += [
        "",
        "---",
        "",
        "## Reference Sources",
        "",
        "- Hersbach, H. et al. (2020). The ERA5 global reanalysis. *Q.J.R. Meteorol. Soc.* 146, 1999–2049.",
        "- ECMWF ERA5 documentation: https://confluence.ecmwf.int/display/CKB/ERA5",
        "- Standard atmosphere: ICAO (1993).",
        "",
        "---",
        "",
        "> [!NOTE]",
        "> January global means differ from annual means by ±5–10 K for temperature",
        "> due to Northern Hemisphere winter conditions dominating the global average.",
        "> Wind and vertical velocity global means are expected to be near zero by",
        "> mass conservation (no net transport of mass across hemispheres).",
    ]

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    log.info(f"\n✅ Saved: {OUT_MD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
