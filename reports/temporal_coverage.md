# Temporal Coverage Report — ERA5 January 2016
**Generated:** 2026-07-08 12:55:52

---

## Summary

| Metric | Value |
|--------|-------|
| Period | January 2016 |
| Expected First | 2016-01-01 00:00 UTC |
| Expected Last | 2016-01-31 18:00 UTC |
| Expected Timesteps | 124 (31 days × 4 per day) |
| Time Resolution | 6 hours |
| Checks Passed | 12 |
| Checks Failed | 0 |
| Overall Status | ✅ PASS |

---

## Pressure Dataset Checks

| Check | Status | Detail |
|-------|--------|--------|
| First Timestamp | ✅ PASS | Got: 2016-01-01 00:00:00 UTC  |  Expected: 2016-01-01 00:00:00 UTC |
| Last Timestamp | ✅ PASS | Got: 2016-01-31 18:00:00 UTC  |  Expected: 2016-01-31 18:00:00 UTC |
| Total Timesteps | ✅ PASS | Got: 124  |  Expected: 124 (31 days × 4/day) |
| 6-Hour Intervals | ✅ PASS | All intervals 6h |
| Missing Timesteps | ✅ PASS | None |
| Duplicate Timestamps | ✅ PASS | None |

---

## Surface Dataset Checks

| Check | Status | Detail |
|-------|--------|--------|
| First Timestamp | ✅ PASS | Got: 2016-01-01 00:00:00 UTC  |  Expected: 2016-01-01 00:00:00 UTC |
| Last Timestamp | ✅ PASS | Got: 2016-01-31 18:00:00 UTC  |  Expected: 2016-01-31 18:00:00 UTC |
| Total Timesteps | ✅ PASS | Got: 124  |  Expected: 124 (31 days × 4/day) |
| 6-Hour Intervals | ✅ PASS | All intervals 6h |
| Missing Timesteps | ✅ PASS | None |
| Duplicate Timestamps | ✅ PASS | None |

---

## Timestep Listing (First 8)

- 2016-01-01 00:00:00 UTC
- 2016-01-01 06:00:00 UTC
- 2016-01-01 12:00:00 UTC
- 2016-01-01 18:00:00 UTC
- 2016-01-02 00:00:00 UTC
- 2016-01-02 06:00:00 UTC
- 2016-01-02 12:00:00 UTC
- 2016-01-02 18:00:00 UTC
- … (116 more timesteps)

---

## Notes

- ERA5 6-hourly data uses UTC timestamps.
- January 2016 = **31 days × 4 timesteps/day = 124 timesteps**.
- GraphCast requires consecutive 6-hourly inputs for two-step initialization.
- Missing or duplicated timesteps would cause index errors during training.