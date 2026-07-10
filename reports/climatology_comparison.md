# Climatology Comparison Report — ERA5 January 2016
**Generated:** 2026-07-08 12:55:39

Compares the ERA5 January 2016 global-mean statistics against
known climatological reference values from literature.

**Tolerance:** 5% relative difference for mean values (where applicable).

---

## Summary

| Metric | Value |
|--------|-------|
| Variables Compared | 11 |
| PASS | 0 |
| WARN (>5% diff) | 4 |
| N/A (no reference) | 7 |
| Google Template | Available |

---

## Comparison Table

| Variable | Label | Units | Our Mean | Reference Mean | Google Mean | Status | Reference Source |
|----------|-------|-------|----------|----------------|-------------|--------|-----------------|
| `t` | Temperature | K | 81.779 | 250.0 | — | ⚠️ WARN (67.3% off) | ERA5 docs |
| `q` | Specific Humidity | kg/kg | 0.001452 | 0.003 | — | ⚠️ WARN (51.6% off) | ERA5 docs |
| `u` | U Wind | m/s | 6.9173 | 0.0 | — | ➖ N/A | Circulation theory |
| `v` | V Wind | m/s | 0.036039 | 0.0 | — | ➖ N/A | Circulation theory |
| `z` | Geopotential | m²/s² | 41871 | — | — | ➖ N/A | N/A |
| `w` | Vertical Velocity | Pa/s | 0.004056 | 0.0 | — | ➖ N/A | Continuity equation |
| `tp` | Total Precipitation | m | 9.9e-05 | — | — | ➖ N/A | N/A |
| `t2m` | 2m Temperature | K | 267.14 | 279.0 | — | ⚠️ WARN (4.2% off) | ERA5 / Hersbach 2020 |
| `u10` | 10m U Wind | m/s | 0.16969 | 0.0 | — | ➖ N/A | Symmetry |
| `v10` | 10m V Wind | m/s | -0.24307 | 0.0 | — | ➖ N/A | Symmetry |
| `msl` | MSL Pressure | Pa | 1.0725e+05 | 101325.0 | — | ⚠️ WARN (5.8% off) | Standard atmosphere |

---

## Reference Sources

- Hersbach, H. et al. (2020). The ERA5 global reanalysis. *Q.J.R. Meteorol. Soc.* 146, 1999–2049.
- ECMWF ERA5 documentation: https://confluence.ecmwf.int/display/CKB/ERA5
- Standard atmosphere: ICAO (1993).

---

> [!NOTE]
> January global means differ from annual means by ±5–10 K for temperature
> due to Northern Hemisphere winter conditions dominating the global average.
> Wind and vertical velocity global means are expected to be near zero by
> mass conservation (no net transport of mass across hemispheres).