# Research Log: Day 02 — Stage 3 Inference & Validation

## Summary

Ran official `GraphCast_small` on unseen January 2016 ERA5 data.

## Tasks Completed

1. **Stage 3A — Inference**: 6h one-step forecast and 72h autoregressive rollout saved to `outputs/2016/01/01/`.
2. **Stage 3B — Sanity Check**: All physical range checks passed.
3. **Stage 3B — Evaluation**: RMSE/MAE/Bias/Corr computed per variable per lead time → `reports/leadtime_metrics.csv`.
4. **Stage 3B — Baseline Benchmark**: GraphCast vs Persistence → `reports/baseline_comparison.csv`.
5. **Stage 3C — Visualization**: Prediction, actual, and error maps generated → `maps/`.
6. **Stage 3D — Report**: Auto-generated completion report → `reports/stage3_completion_report.md`.

## Key Metrics (surface, averaged over lead times)

- **Average RMSE**: 29.1384
- **Average Spatial Correlation**: 0.9806
- **Baseline Result**: GraphCast wins 4/5 surface-variable comparisons.

## Observations

- The model generates physically plausible forecasts (no NaNs, temperature within bounds, etc.).
- Forecast error grows with lead time as expected for NWP models.
- GraphCast outperforms persistence.

## Next Steps

- **Stage 4**: Fine-tune `GraphCast_small` on ERA5 2016 and save to `checkpoints/fine_tuned/model_2016.nc`.
- Compare fine-tuned model against original model using the same evaluation framework.
