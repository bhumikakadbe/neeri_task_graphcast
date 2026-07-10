#!/usr/bin/env python3
"""
11_netcdf_structure_report.py
=============================
Stage 2.5 EDA — Step 11: NetCDF Structure Report

Dumps complete metadata for both ERA5 files:
  • Dimensions (name, size)
  • Coordinates (dtype, shape, units, sample values)
  • Data Variables (dims, dtype, shape, attrs)
  • Global Attributes
  • Encoding (chunks, dtype, compression, fill_value)

Output:
  reports/netcdf_structure.md

Usage:
    python eda/11_netcdf_structure_report.py
"""

import sys
import logging
import warnings
from pathlib import Path
from datetime import datetime

import numpy as np
import xarray as xr

warnings.filterwarnings("ignore")
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s %(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("11_NetCDFStructure")

ROOT          = Path(__file__).resolve().parent.parent
PRESSURE_FILE = ROOT / "datasets/era5/2016/era5_pressure_2016_01.nc"
SURFACE_FILE  = ROOT / "datasets/era5/2016/era5_surface_2016_01.nc"
REPORTS_DIR   = ROOT / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
OUT_MD        = REPORTS_DIR / "netcdf_structure.md"


def open_ds(path):
    for engine in ("netcdf4", "scipy"):
        try:
            return xr.open_dataset(path, engine=engine)
        except Exception:
            continue
    raise RuntimeError(f"Cannot open {path}")


def format_val(val, max_len=60):
    s = str(val)
    return s[:max_len] + "…" if len(s) > max_len else s


def sample_coord(coord, n=5):
    vals = coord.values
    if vals.ndim == 0:
        return str(vals.item())
    if len(vals) <= n * 2:
        return str(vals.tolist())
    return f"[{', '.join(str(v) for v in vals[:n])}, …, {vals[-1]}]"


def describe_dataset(ds: xr.Dataset, filepath: Path) -> list:
    """Return a list of markdown lines describing a dataset."""
    size_mb = filepath.stat().st_size / 1e6
    lines   = []

    # ── File info ──────────────────────────────────────────────────────────────
    lines += [
        f"### File: `{filepath.name}`",
        "",
        f"| Property | Value |",
        f"|----------|-------|",
        f"| Path | `{filepath}` |",
        f"| Size | {size_mb:.1f} MB |",
        f"| Format | NetCDF4 |",
        "",
    ]

    # ── Dimensions ─────────────────────────────────────────────────────────────
    lines += ["#### Dimensions", "", "| Dimension | Size |", "|-----------|------|"]
    for dim, size in ds.sizes.items():
        lines.append(f"| `{dim}` | {size:,} |")
    lines.append("")

    # ── Coordinates ────────────────────────────────────────────────────────────
    lines += [
        "#### Coordinates",
        "",
        "| Name | dtype | Shape | Units | Sample Values |",
        "|------|-------|-------|-------|---------------|",
    ]
    for cname, coord in ds.coords.items():
        units     = coord.attrs.get("units", "—")
        sample    = sample_coord(coord)
        shape_str = str(coord.shape)
        lines.append(f"| `{cname}` | `{coord.dtype}` | `{shape_str}` | {units} | {sample} |")
    lines.append("")

    # ── Data Variables ─────────────────────────────────────────────────────────
    lines += [
        "#### Data Variables",
        "",
        "| Variable | dims | dtype | Shape | long_name | units | standard_name |",
        "|----------|------|-------|-------|-----------|-------|---------------|",
    ]
    for vname, var in ds.data_vars.items():
        attrs        = var.attrs
        long_name    = attrs.get("long_name", "—")
        units        = attrs.get("units", attrs.get("unit", "—"))
        std_name     = attrs.get("standard_name", "—")
        dims_str     = ", ".join(var.dims)
        shape_str    = " × ".join(str(s) for s in var.shape)
        lines.append(
            f"| `{vname}` | `{dims_str}` | `{var.dtype}` | `{shape_str}` "
            f"| {long_name[:40]} | {units} | {std_name[:30]} |"
        )
    lines.append("")

    # ── Encoding ───────────────────────────────────────────────────────────────
    lines += [
        "#### Encoding / Compression",
        "",
        "| Variable | dtype | chunks | fill_value | compression |",
        "|----------|-------|--------|------------|-------------|",
    ]
    for vname, var in ds.data_vars.items():
        enc  = ds[vname].encoding
        dtype     = enc.get("dtype", var.dtype)
        chunks    = enc.get("chunksizes", enc.get("chunks", "—"))
        fill_val  = enc.get("_FillValue", "—")
        comp      = enc.get("zlib", False)
        comp_str  = f"zlib={comp}, level={enc.get('complevel','—')}" if comp else "none"
        lines.append(
            f"| `{vname}` | `{dtype}` | {chunks} | {fill_val} | {comp_str} |"
        )
    lines.append("")

    # ── Global attributes ──────────────────────────────────────────────────────
    if ds.attrs:
        lines += ["#### Global Attributes", "", "| Attribute | Value |", "|-----------|-------|"]
        for k, v in ds.attrs.items():
            lines.append(f"| `{k}` | {format_val(v)} |")
        lines.append("")

    # ── Total size calculation ─────────────────────────────────────────────────
    total_elements = sum(
        int(np.prod(var.shape)) for var in ds.data_vars.values()
    )
    total_bytes = sum(
        int(np.prod(var.shape)) * var.dtype.itemsize
        for var in ds.data_vars.values()
    )
    lines += [
        "#### Storage Summary",
        "",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| Total Variables | {len(ds.data_vars)} |",
        f"| Total Elements | {total_elements:,} |",
        f"| Uncompressed Size | {total_bytes / 1e9:.3f} GB |",
        f"| On-disk Size | {size_mb:.1f} MB |",
        f"| Compression Ratio | {total_bytes / (size_mb * 1e6):.1f}x |",
        "",
    ]

    return lines


def main():
    log.info("=" * 62)
    log.info("  Stage 2.5 EDA — 11: NetCDF Structure Report")
    log.info("=" * 62)

    for f in (PRESSURE_FILE, SURFACE_FILE):
        if not f.exists():
            log.error(f"File not found: {f}")
            sys.exit(1)

    log.info("\nOpening datasets…")
    ds_pres = open_ds(PRESSURE_FILE)
    ds_surf = open_ds(SURFACE_FILE)

    lines = [
        "# NetCDF Structure Report — ERA5 January 2016",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "This report documents the complete structure of the ERA5 datasets",
        "used as input for GraphCast_small fine-tuning.",
        "",
        "---",
        "",
        "## Pressure-Level Dataset",
        "",
    ]

    lines += describe_dataset(ds_pres, PRESSURE_FILE)
    lines += ["---", "", "## Surface Dataset", ""]
    lines += describe_dataset(ds_surf, SURFACE_FILE)

    lines += [
        "---",
        "",
        "## Compatibility Notes",
        "",
        "| Check | Status |",
        "|-------|--------|",
        f"| Pressure levels: 13 | {'✅' if ds_pres.sizes.get('pressure_level', ds_pres.sizes.get('level', 0)) == 13 else '❌'} |",
        f"| Latitude points: 181 | {'✅' if ds_pres.sizes.get('latitude', ds_pres.sizes.get('lat', 0)) == 181 else '❌'} |",
        f"| Longitude points: 360 | {'✅' if ds_pres.sizes.get('longitude', ds_pres.sizes.get('lon', 0)) == 360 else '❌'} |",
        f"| Time steps: 124 | {'✅' if ds_pres.sizes.get('valid_time', ds_pres.sizes.get('time', 0)) == 124 else '❌'} |",
        "",
        "> [!NOTE]",
        "> GraphCast_small requires exactly 13 pressure levels, 181 latitudes,",
        "> 360 longitudes, and 6-hourly timesteps.",
    ]

    ds_pres.close()
    ds_surf.close()

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    log.info(f"\n✅ Saved: {OUT_MD.relative_to(ROOT)}")
    log.info(f"   Size: {OUT_MD.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
