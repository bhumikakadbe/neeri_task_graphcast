# EDA Runtime Report — Stage 2.5
**Generated:** 2026-07-08 12:55:52

---

## Script Performance

| # | Script | Description | Time (s) | Peak RAM (MB) | Status |
|---|--------|-------------|----------|---------------|--------|
| 01 | `01_variable_statistics.py` | Variable statistics + histograms | 73.4 | 3850 | ⚠️ WARN |
| 02 | `02_export_summary_excel.py` | Excel summary (4 sheets) | 1.5 | 49 | ✅ PASS |
| 03 | `03_export_sample_csv_excel.py` | Sample CSV + Excel export | 53.2 | 766 | ✅ PASS |
| 04 | `04_time_series_plots.py` | Nagpur time-series plots | 11.5 | 246 | ✅ PASS |
| 05 | `05_missing_value_heatmap.py` | Missing value heatmap | 73.2 | 3430 | ✅ PASS |
| 06 | `06_correlation_matrix.py` | Multi-region correlation matrices | 30.1 | 1433 | ✅ PASS |
| 07 | `07_monthly_daily_statistics.py` | Daily statistics + anomaly plot | 22.6 | 897 | ✅ PASS |
| 08 | `08_pressure_level_report.py` | Pressure level verification | 183.3 | 552 | ⚠️ WARN |
| 09 | `09_coordinate_verification.py` | Coordinate & consistency checks | 5.5 | 187 | ✅ PASS |
| 10 | `10_variable_unit_report.py` | Variable unit & completeness report | 3.0 | 134 | ✅ PASS |
| 11 | `11_netcdf_structure_report.py` | NetCDF structure report | 2.5 | 127 | ✅ PASS |
| 12 | `12_compare_statistics.py` | Climatology comparison | 2.5 | 134 | ✅ PASS |
| 13 | `13_spatial_mean_maps.py` | Spatial mean maps | 10.0 | 687 | ✅ PASS |
| 14 | `14_temporal_coverage_report.py` | Temporal coverage report | 2.6 | 137 | ✅ PASS |

**Total Runtime:** 475.0 seconds (7.9 minutes)

---

> [!NOTE]
> Peak RAM is measured by monitoring the subprocess RSS memory.
> psutil must be installed for RAM tracking; otherwise shown as —.