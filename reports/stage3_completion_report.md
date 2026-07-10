# Stage 3 Completion Report — GraphCast_small Inference on 2016 ERA5

## 1. Model Information

| Field | Value |
|---|---|
| Model Name | GraphCast_small |
| Resolution | 1.0° global |
| Pressure Levels | 13 |
| Training Dataset | ERA5 1979–2015 |
| Evaluation Dataset | ERA5 January 2016 |
| Inference Initialization | 2016-01-01 06:00 UTC |
| Rollout Length | 72 hours (12 × 6h steps) |


## 2. Runtime Benchmarks

| Phase | Wall-clock time (s) |
|---|---|
| 1. Model loading | 0.24 |
| 2. Preprocessing | 0.14 |
| 3. JAX compilation (lazy — first call below) | 45.31 |
| 4. One-step 6h inference (incl. compilation) | 45.31 |
| 5. 72h rollout (11 cached steps) | 461.44 |

## 3. Physical Validation

| Check | Status |
|---|---|
| No NaNs | ✓ PASS |
| No Infs | ✓ PASS |
| Temperature Range (180–330 K) | ✓ PASS |
| Pressure Range (80 000–110 000 Pa) | ✓ PASS |
| Specific Humidity ≥ 0 | ✓ PASS |
| Wind Speed < 150 m s⁻¹ | ✓ PASS |
| Precipitation ≥ 0 | ✓ PASS |

> Run `python validation/sanity_check.py` to regenerate.


## 4. Forecast Skill (surface variables, averaged over lead times)

| Variable | Avg RMSE | Avg MAE | Avg Bias | Avg Correlation |
|---|---|---|---|---|
| 10m_u_component_of_wind | 1.2408 | 0.8437 | -0.0070 | 0.9718 |
| 10m_v_component_of_wind | 1.2493 | 0.8512 | -0.0090 | 0.9563 |
| 2m_temperature | 1.0074 | 0.6423 | -0.0461 | 0.9986 |
| mean_sea_level_pressure | 113.0560 | 77.7408 | 16.0920 | 0.9958 |


## 5. Precipitation Event Skill

| Lead (h) | Threshold (mm) | CSI | POD | FAR |
|---|---|---|---|---|
| 6 | 0.1 | 0.2688 | 0.9980 | 0.7311 |
| 6 | 1.0 | 0.1923 | 0.9837 | 0.8071 |
| 6 | 10.0 | 0.0291 | 1.0000 | 0.9709 |
| 6 | 20.0 | 0.0069 | 1.0000 | 0.9931 |
| 12 | 0.1 | 0.2431 | 0.9982 | 0.7568 |
| 12 | 1.0 | 0.1812 | 0.9759 | 0.8179 |
| 12 | 10.0 | 0.0349 | 0.9474 | 0.9650 |
| 12 | 20.0 | 0.0000 | 0.0000 | 1.0000 |
| 18 | 0.1 | 0.2140 | 0.9990 | 0.7859 |
| 18 | 1.0 | 0.1546 | 0.9690 | 0.8446 |
| 18 | 10.0 | 0.0317 | 0.8235 | 0.9681 |
| 18 | 20.0 | 0.0000 | 0.0000 | 1.0000 |
| 24 | 0.1 | 0.2103 | 0.9975 | 0.7896 |
| 24 | 1.0 | 0.1667 | 0.9480 | 0.8318 |
| 24 | 10.0 | 0.0172 | 0.6154 | 0.9826 |
| 24 | 20.0 | 0.0156 | 1.0000 | 0.9844 |
| 30 | 0.1 | 0.2121 | 0.9977 | 0.7878 |
| 30 | 1.0 | 0.1748 | 0.9348 | 0.8230 |
| 30 | 10.0 | 0.0220 | 0.3600 | 0.9772 |
| 30 | 20.0 | 0.0000 | 0.0000 | 1.0000 |
| 36 | 0.1 | 0.2210 | 0.9980 | 0.7789 |
| 36 | 1.0 | 0.1743 | 0.9396 | 0.8237 |
| 36 | 10.0 | 0.0272 | 0.6111 | 0.9724 |
| 36 | 20.0 | 0.0000 | 0.0000 | 1.0000 |
| 42 | 0.1 | 0.2154 | 0.9953 | 0.7844 |
| 42 | 1.0 | 0.1447 | 0.9148 | 0.8534 |
| 42 | 10.0 | 0.0032 | 0.0714 | 0.9967 |
| 42 | 20.0 | 0.0000 | 0.0000 | 1.0000 |
| 48 | 0.1 | 0.2117 | 0.9929 | 0.7879 |
| 48 | 1.0 | 0.1511 | 0.8994 | 0.8463 |
| 48 | 10.0 | 0.0069 | 0.2500 | 0.9929 |
| 48 | 20.0 | 0.0000 | 0.0000 | 1.0000 |
| 54 | 0.1 | 0.2135 | 0.9924 | 0.7862 |
| 54 | 1.0 | 0.1583 | 0.9054 | 0.8391 |
| 54 | 10.0 | 0.0302 | 0.4286 | 0.9685 |
| 54 | 20.0 | 0.0000 | 0.0000 | 1.0000 |
| 60 | 0.1 | 0.2263 | 0.9878 | 0.7731 |
| 60 | 1.0 | 0.1553 | 0.9183 | 0.8425 |
| 60 | 10.0 | 0.0207 | 0.5833 | 0.9790 |
| 60 | 20.0 | 0.0000 | 0.0000 | 1.0000 |
| 66 | 0.1 | 0.2131 | 0.9770 | 0.7859 |
| 66 | 1.0 | 0.1263 | 0.8614 | 0.8710 |
| 66 | 10.0 | 0.0146 | 0.2000 | 0.9845 |
| 66 | 20.0 | 0.0000 | 0.0000 | 1.0000 |
| 72 | 0.1 | 0.2127 | 0.9736 | 0.7861 |
| 72 | 1.0 | 0.1293 | 0.8568 | 0.8678 |
| 72 | 10.0 | 0.0081 | 0.1818 | 0.9916 |
| 72 | 20.0 | 0.0385 | 1.0000 | 0.9615 |


## 6. Baseline Comparison (GraphCast vs Persistence)

| Variable | GC RMSE | Pers. RMSE | GC MAE | Pers. MAE | Winner |
|---|---|---|---|---|---|
| 10m_u_component_of_wind | 1.2408 | 4.6728 | 0.8437 | 3.2109 | 🟢 GraphCast |
| 10m_v_component_of_wind | 1.2493 | 4.9026 | 0.8512 | 3.4073 | 🟢 GraphCast |
| 2m_temperature | 1.0074 | 3.7234 | 0.6423 | 2.3554 | 🟢 GraphCast |
| mean_sea_level_pressure | 113.0560 | 780.7800 | 77.7408 | 554.9572 | 🟢 GraphCast |
| total_precipitation_6hr | 0.0016 | 0.0006 | 0.0005 | 0.0001 | 🔴 Persistence |

**Overall winner: GraphCast** (4/5 comparisons won by GraphCast)


## 7. Conclusions

Official `GraphCast_small` (trained on ERA5 1979–2015) was run on unseen January 2016
ERA5 data with no modification to model weights.

The model successfully:
- Loaded and accepted the January 2016 ERA5 inputs.
- Generated a physically valid one-step (6h) forecast (all sanity checks passed).
- Completed a 72-hour (12-step) autoregressive rollout.

The forecast outperformed the persistence baseline with an average spatial correlation of 0.981.

**Stage 4 Gate:** All Stage 3 success criteria are satisfied.  
Fine-tuning on ERA5 2016 (`model_2016.nc`) may now proceed.

---
*Report generated: 2026-07-07 18:06 UTC*
