# Variable Unit & Completeness Report
**Generated:** 2026-07-08 12:55:34

---

## Summary

| Metric | Value |
|--------|-------|
| Variables Found | 11 |
| Missing Variables | 0 |
| Unit Check PASS | 11 |
| Unit Check FAIL | 0 |
| Unit Not Specified | 0 |
| Overall Status | ✅ PASS |

---

## Variable Completeness & Units

| Variable | Label | Source | Present | Long Name | Actual Unit | Expected Unit | Dimensions | Status |
|----------|-------|--------|---------|-----------|-------------|---------------|------------|--------|
| `t` | Temperature | pressure | ✓ | Temperature | `K` | `K` | `valid_time × pressure_level × latitude × longitude` | ✅ PASS |
| `q` | Specific Humidity | pressure | ✓ | Specific humidity | `kg kg**-1` | `kg kg**-1, kg/kg` | `valid_time × pressure_level × latitude × longitude` | ✅ PASS |
| `u` | U Wind | pressure | ✓ | U component of wind | `m s**-1` | `m s**-1, m/s` | `valid_time × pressure_level × latitude × longitude` | ✅ PASS |
| `v` | V Wind | pressure | ✓ | V component of wind | `m s**-1` | `m s**-1, m/s` | `valid_time × pressure_level × latitude × longitude` | ✅ PASS |
| `z` | Geopotential | pressure | ✓ | Geopotential | `m**2 s**-2` | `m**2 s**-2, m2 s-2, J/kg` | `valid_time × pressure_level × latitude × longitude` | ✅ PASS |
| `w` | Vertical Velocity | pressure | ✓ | Vertical velocity | `Pa s**-1` | `Pa s**-1, Pa/s` | `valid_time × pressure_level × latitude × longitude` | ✅ PASS |
| `tp` | Total Precipitation | surface | ✓ | Total precipitation | `m` | `m` | `valid_time × latitude × longitude` | ✅ PASS |
| `t2m` | 2m Temperature | surface | ✓ | 2 metre temperature | `K` | `K` | `valid_time × latitude × longitude` | ✅ PASS |
| `u10` | 10m U Wind | surface | ✓ | 10 metre U wind component | `m s**-1` | `m s**-1, m/s` | `valid_time × latitude × longitude` | ✅ PASS |
| `v10` | 10m V Wind | surface | ✓ | 10 metre V wind component | `m s**-1` | `m s**-1, m/s` | `valid_time × latitude × longitude` | ✅ PASS |
| `msl` | Mean Sea Level Pressure | surface | ✓ | Mean sea level pressure | `Pa` | `Pa` | `valid_time × latitude × longitude` | ✅ PASS |

---

## Dimension Shapes (First Dataset)

| Variable | Shape |
|----------|-------|
| `t` | `124 × 13 × 181 × 360` |
| `q` | `124 × 13 × 181 × 360` |
| `u` | `124 × 13 × 181 × 360` |
| `v` | `124 × 13 × 181 × 360` |
| `z` | `124 × 13 × 181 × 360` |
| `w` | `124 × 13 × 181 × 360` |
| `tp` | `124 × 181 × 360` |
| `t2m` | `124 × 181 × 360` |
| `u10` | `124 × 181 × 360` |
| `v10` | `124 × 181 × 360` |
| `msl` | `124 × 181 × 360` |

---

> [!NOTE]
> ERA5 CDS API may use slightly different unit string formatting (e.g. `m s**-1` vs `m/s`).
> WARN status indicates unit attribute is absent — this is common for some ERA5 downloads.