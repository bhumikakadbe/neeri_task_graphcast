#!/usr/bin/env python3
"""
02_export_summary_excel.py
==========================
Stage 2.5 EDA — Step 2: Excel Summary Report

Reads JSON outputs from 01_variable_statistics.py and writes:
  reports/ERA5_2016_Summary.xlsx

Sheets:
  1 — Dataset Information   (static metadata)
  2 — Variable Statistics   (global min/max/mean/std/NaN)
  3 — Per-Level Statistics  (per pressure level stats for 3D variables)
  4 — Range Validation      (PASS/FAIL physical bounds)

Usage:
    python eda/02_export_summary_excel.py
    (run AFTER 01_variable_statistics.py)
"""

import sys
import json
import logging
from pathlib import Path
from datetime import datetime

try:
    import openpyxl
    from openpyxl import Workbook
    from openpyxl.styles import (
        Font, PatternFill, Alignment, Border, Side
    )
    from openpyxl.utils import get_column_letter
except ImportError:
    print("[ERROR] openpyxl not installed. Run: pip install openpyxl")
    sys.exit(1)

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s %(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("02_ExcelExport")

# ── Paths ──────────────────────────────────────────────────────────────────────
ROOT        = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT / "reports"

IN_GLOBAL  = REPORTS_DIR / "variable_statistics_global.json"
IN_LEVELS  = REPORTS_DIR / "variable_statistics_levels.json"
IN_RANGE   = REPORTS_DIR / "range_validation.json"
OUT_XLSX   = REPORTS_DIR / "ERA5_2016_Summary.xlsx"

# ── Style helpers ──────────────────────────────────────────────────────────────
_HEADER_FILL    = PatternFill("solid", fgColor="1F3864")   # dark navy
_SUB_FILL       = PatternFill("solid", fgColor="2F5496")   # medium blue
_ALT_FILL       = PatternFill("solid", fgColor="EEF3FB")   # pale blue
_PASS_FILL      = PatternFill("solid", fgColor="C6EFCE")   # green
_FAIL_FILL      = PatternFill("solid", fgColor="FFC7CE")   # red
_NA_FILL        = PatternFill("solid", fgColor="FFEB9C")   # yellow
_HEADER_FONT    = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
_TITLE_FONT     = Font(name="Calibri", bold=True, color="FFFFFF", size=13)
_BOLD_FONT      = Font(name="Calibri", bold=True, size=10)
_NORMAL_FONT    = Font(name="Calibri", size=10)
_CENTER         = Alignment(horizontal="center", vertical="center", wrap_text=True)
_LEFT           = Alignment(horizontal="left",   vertical="center")
_RIGHT          = Alignment(horizontal="right",  vertical="center")
_THIN_BORDER    = Border(
    left=Side(style="thin"), right=Side(style="thin"),
    top=Side(style="thin"),  bottom=Side(style="thin"),
)


def _header_cell(ws, row, col, text, width_hint=None):
    c = ws.cell(row=row, column=col, value=text)
    c.font      = _HEADER_FONT
    c.fill      = _HEADER_FILL
    c.alignment = _CENTER
    c.border    = _THIN_BORDER
    if width_hint:
        ws.column_dimensions[get_column_letter(col)].width = width_hint
    return c


def _data_cell(ws, row, col, value, align=None, fill=None, bold=False, fmt=None):
    c = ws.cell(row=row, column=col, value=value)
    c.font      = Font(name="Calibri", bold=bold, size=10)
    c.alignment = align or _LEFT
    c.border    = _THIN_BORDER
    if fill:
        c.fill = fill
    if fmt:
        c.number_format = fmt
    return c


def _auto_width(ws, min_w=10, max_w=40):
    for col_cells in ws.columns:
        length = max(
            len(str(cell.value)) if cell.value is not None else 0
            for cell in col_cells
        )
        col_letter = get_column_letter(col_cells[0].column)
        ws.column_dimensions[col_letter].width = min(max(length + 2, min_w), max_w)


# ── Sheet builders ─────────────────────────────────────────────────────────────

def build_sheet1(wb: Workbook):
    ws = wb.active
    ws.title = "Dataset Information"
    ws.sheet_view.showGridLines = False
    ws.row_dimensions[1].height = 28

    # Title banner
    ws.merge_cells("A1:C1")
    c = ws["A1"]
    c.value     = "ERA5 2016 — Dataset Information"
    c.font      = _TITLE_FONT
    c.fill      = _HEADER_FILL
    c.alignment = _CENTER

    # Column headers
    for col, text, w in [(1, "Property", 28), (2, "Value", 40), (3, "Notes", 38)]:
        _header_cell(ws, 2, col, text, w)

    info_rows = [
        ("Dataset",           "ERA5 Reanalysis",             "ECMWF ERA5 — Copernicus CDS"),
        ("Year",              "2016",                        "January 2016 downloaded"),
        ("Months Available",  "January (01)",                "Expandable to full year"),
        ("Resolution",        "1.0° × 1.0°",                 "Global, ~111 km at equator"),
        ("Time Interval",     "6 hours",                     "00, 06, 12, 18 UTC daily"),
        ("Timesteps",         "124",                         "31 days × 4 per day"),
        ("Pressure Levels",   "13",                          "50–1000 hPa (GraphCast_small)"),
        ("Latitude Points",   "181",                         "90°N to 90°S, 1° spacing"),
        ("Longitude Points",  "360",                         "0° to 359°E, 1° spacing"),
        ("Pressure Variables","6",                           "t, q, u, v, z, w"),
        ("Surface Variables", "5",                           "t2m, msl, u10, v10, tp"),
        ("Total Variables",   "11",                          "Compatible with GraphCast_small"),
        ("Pressure File Size","~1.27 GB",                    "era5_pressure_2016_01.nc"),
        ("Surface File Size", "~73 MB",                      "era5_surface_2016_01.nc"),
        ("Coordinate System", "WGS84",                       "Standard geographic"),
        ("Generated",         datetime.now().strftime("%Y-%m-%d %H:%M"), "By EDA pipeline"),
    ]

    for i, (prop, val, note) in enumerate(info_rows):
        row = i + 3
        fill = _ALT_FILL if i % 2 == 0 else None
        _data_cell(ws, row, 1, prop,  bold=True,  fill=fill)
        _data_cell(ws, row, 2, val,   align=_CENTER, fill=fill)
        _data_cell(ws, row, 3, note,  fill=fill)

    log.info("  Sheet 1 built: Dataset Information")


def build_sheet2(wb: Workbook, stats: list):
    ws = wb.create_sheet("Variable Statistics")
    ws.sheet_view.showGridLines = False

    # Title
    ws.merge_cells("A1:H1")
    c = ws["A1"]
    c.value     = "ERA5 January 2016 — Global Variable Statistics"
    c.font      = _TITLE_FONT
    c.fill      = _HEADER_FILL
    c.alignment = _CENTER
    ws.row_dimensions[1].height = 26

    headers = ["Variable", "Label", "Units", "Source", "Min", "Max", "Mean", "Std Dev", "NaN Count"]
    widths  = [14, 24, 12, 12, 14, 14, 14, 14, 12]
    for col, (h, w) in enumerate(zip(headers, widths), 1):
        _header_cell(ws, 2, col, h, w)

    for i, row_data in enumerate(stats):
        row = i + 3
        fill = _ALT_FILL if i % 2 == 0 else None
        _data_cell(ws, row, 1, row_data["variable"],  fill=fill, bold=True)
        _data_cell(ws, row, 2, row_data["label"],     fill=fill)
        _data_cell(ws, row, 3, row_data["units"],     fill=fill, align=_CENTER)
        _data_cell(ws, row, 4, row_data["source"],    fill=fill, align=_CENTER)
        _data_cell(ws, row, 5, row_data["min"],       fill=fill, align=_RIGHT, fmt="0.000000")
        _data_cell(ws, row, 6, row_data["max"],       fill=fill, align=_RIGHT, fmt="0.000000")
        _data_cell(ws, row, 7, row_data["mean"],      fill=fill, align=_RIGHT, fmt="0.000000")
        _data_cell(ws, row, 8, row_data["std"],       fill=fill, align=_RIGHT, fmt="0.000000")
        _data_cell(ws, row, 9, row_data["nan_count"], fill=fill, align=_CENTER)

    log.info("  Sheet 2 built: Variable Statistics")


def build_sheet3(wb: Workbook, level_stats: list):
    ws = wb.create_sheet("Per-Level Statistics")
    ws.sheet_view.showGridLines = False

    ws.merge_cells("A1:G1")
    c = ws["A1"]
    c.value     = "ERA5 January 2016 — Per-Pressure-Level Statistics (3D Variables)"
    c.font      = _TITLE_FONT
    c.fill      = _HEADER_FILL
    c.alignment = _CENTER
    ws.row_dimensions[1].height = 26

    headers = ["Variable", "Label", "Units", "Level (hPa)", "Min", "Max", "Mean", "Std Dev"]
    widths  = [14, 22, 10, 14, 14, 14, 14, 14]
    for col, (h, w) in enumerate(zip(headers, widths), 1):
        _header_cell(ws, 2, col, h, w)

    prev_var = None
    for i, row_data in enumerate(level_stats):
        row  = i + 3
        var  = row_data["variable"]
        fill = _ALT_FILL if var != prev_var and (i // 13) % 2 == 0 else (None if var == prev_var else _ALT_FILL)
        # Simpler: alternate fill by variable block
        fill = _ALT_FILL if (level_stats.index(row_data) // 13) % 2 == 0 else None
        prev_var = var

        _data_cell(ws, row, 1, row_data["variable"],  fill=fill, bold=True)
        _data_cell(ws, row, 2, row_data["label"],     fill=fill)
        _data_cell(ws, row, 3, row_data["units"],     fill=fill, align=_CENTER)
        _data_cell(ws, row, 4, row_data["level_hPa"], fill=fill, align=_CENTER, bold=True)
        _data_cell(ws, row, 5, row_data["min"],       fill=fill, align=_RIGHT, fmt="0.000000")
        _data_cell(ws, row, 6, row_data["max"],       fill=fill, align=_RIGHT, fmt="0.000000")
        _data_cell(ws, row, 7, row_data["mean"],      fill=fill, align=_RIGHT, fmt="0.000000")
        _data_cell(ws, row, 8, row_data["std"],       fill=fill, align=_RIGHT, fmt="0.000000")

    log.info("  Sheet 3 built: Per-Level Statistics")


def build_sheet4(wb: Workbook, range_data: list):
    ws = wb.create_sheet("Range Validation")
    ws.sheet_view.showGridLines = False

    ws.merge_cells("A1:G1")
    c = ws["A1"]
    c.value     = "ERA5 January 2016 — Physical Range Validation"
    c.font      = _TITLE_FONT
    c.fill      = _HEADER_FILL
    c.alignment = _CENTER
    ws.row_dimensions[1].height = 26

    headers = ["Variable", "Label", "Units", "Expected Min", "Expected Max", "Actual Min", "Actual Max", "Status"]
    widths  = [14, 24, 10, 14, 14, 14, 14, 10]
    for col, (h, w) in enumerate(zip(headers, widths), 1):
        _header_cell(ws, 2, col, h, w)

    for i, r in enumerate(range_data):
        row    = i + 3
        status = r["status"]
        sfill  = _PASS_FILL if status == "PASS" else (_FAIL_FILL if status == "FAIL" else _NA_FILL)

        _data_cell(ws, row, 1, r["variable"],     bold=True)
        _data_cell(ws, row, 2, r["label"])
        _data_cell(ws, row, 3, r["units"],        align=_CENTER)
        _data_cell(ws, row, 4, r["expected_min"], align=_RIGHT, fmt="0.00E+00")
        _data_cell(ws, row, 5, r["expected_max"], align=_RIGHT, fmt="0.00E+00")
        _data_cell(ws, row, 6, r["actual_min"],   align=_RIGHT, fmt="0.000000")
        _data_cell(ws, row, 7, r["actual_max"],   align=_RIGHT, fmt="0.000000")

        c = ws.cell(row=row, column=8, value=f"{'✅' if status=='PASS' else '❌'} {status}")
        c.font      = Font(name="Calibri", bold=True, size=10)
        c.fill      = sfill
        c.alignment = _CENTER
        c.border    = _THIN_BORDER

    log.info("  Sheet 4 built: Range Validation")


def main():
    log.info("=" * 62)
    log.info("  Stage 2.5 EDA — 02: Excel Summary Export")
    log.info("=" * 62)

    for f in (IN_GLOBAL, IN_LEVELS, IN_RANGE):
        if not f.exists():
            log.error(f"Input JSON not found: {f}")
            log.error("Run 01_variable_statistics.py first.")
            sys.exit(1)

    log.info("\nLoading JSON outputs from script 01…")
    global_stats  = json.loads(IN_GLOBAL.read_text())
    level_stats   = json.loads(IN_LEVELS.read_text())
    range_results = json.loads(IN_RANGE.read_text())

    log.info(f"  Global stats: {len(global_stats)} variables")
    log.info(f"  Level stats:  {len(level_stats)} rows")
    log.info(f"  Range checks: {len(range_results)} variables")

    log.info("\nBuilding workbook…")
    wb = Workbook()
    build_sheet1(wb)
    build_sheet2(wb, global_stats)
    build_sheet3(wb, level_stats)
    build_sheet4(wb, range_results)

    wb.save(OUT_XLSX)
    log.info(f"\n✅ Saved: {OUT_XLSX.relative_to(ROOT)}")
    log.info(f"   Size: {OUT_XLSX.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
