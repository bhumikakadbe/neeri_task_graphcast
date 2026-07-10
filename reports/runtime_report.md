# Runtime Report — Stage 3A
Inference date: 2016-01-01  |  Rollout: 72h

| Phase | Wall-clock time (s) |
|---|---|
| 1. Model loading | 0.24 |
| 2. Preprocessing | 0.14 |
| 3. JAX compilation (lazy — first call below) | 45.31 |
| 4. One-step 6h inference (incl. compilation) | 45.31 |
| 5. 72h rollout (11 cached steps) | 461.44 |
