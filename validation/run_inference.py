#!/usr/bin/env python3
"""
Stage 3A — run_inference.py
===========================
Loads the official GraphCast_small checkpoint and normalization statistics,
prepares January 2016 ERA5 inputs, runs a single 6-hour forecast step, then
executes a 72-hour autoregressive rollout.  All timings are saved to
reports/runtime_report.md.

Usage:
    python validation/run_inference.py
"""

import os
import sys
import time
import logging
import dataclasses
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
import jax
import haiku as hk
import functools

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from graphcast import checkpoint
from graphcast import graphcast
from graphcast import data_utils
from graphcast import autoregressive
from graphcast import casting
from graphcast import normalization as gc_norm

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s %(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("Stage3A")

# ── Paths ────────────────────────────────────────────────────────────────────
PRETRAINED_DIR   = Path("checkpoints/pretrained")
CHECKPOINT_FILE  = PRETRAINED_DIR / "GraphCast_small.npz"
MEAN_FILE        = PRETRAINED_DIR / "mean_by_level.nc"
STDDEV_FILE      = PRETRAINED_DIR / "stddev_by_level.nc"
DIFFS_STDDEV_FILE= PRETRAINED_DIR / "diffs_stddev_by_level.nc"
TEMPLATE_FILE    = PRETRAINED_DIR / "source-era5_date-2022-01-01_res-1.0_levels-13_steps-04.nc"
PRESSURE_FILE    = Path("datasets/era5/2016/era5_pressure_2016_01.nc")
SURFACE_FILE     = Path("datasets/era5/2016/era5_surface_2016_01.nc")
OUTPUT_DIR       = Path("outputs/2016/01/01")
REPORTS_DIR      = Path("reports")

VAR_RENAME_MAP = {
    "z": "geopotential",
    "t": "temperature",
    "q": "specific_humidity",
    "u": "u_component_of_wind",
    "v": "v_component_of_wind",
    "w": "vertical_velocity",
    "t2m": "2m_temperature",
    "msl": "mean_sea_level_pressure",
    "u10": "10m_u_component_of_wind",
    "v10": "10m_v_component_of_wind",
    "tp":  "total_precipitation_6hr",
}

FORECAST_METADATA = {
    "model":           "GraphCast_small",
    "training":        "ERA5 1979-2015",
    "inference_date":  "2016-01-01",
    "resolution":      "1.0 degree",
    "pressure_levels": "13",
}

ROLLOUT_STEPS = 12   # 12 × 6h = 72 h


# ── Helpers ──────────────────────────────────────────────────────────────────

def align_coordinates(ds: xr.Dataset) -> xr.Dataset:
    rename = {}
    if "latitude"       in ds.coords and "lat"   not in ds.dims: rename["latitude"]       = "lat"
    if "longitude"      in ds.coords and "lon"   not in ds.dims: rename["longitude"]      = "lon"
    if "pressure_level" in ds.coords and "level" not in ds.dims: rename["pressure_level"] = "level"
    if "valid_time"     in ds.coords and "time"  not in ds.dims: rename["valid_time"]     = "time"
    if rename:
        ds = ds.rename(rename)
    ds = ds.sortby("lat", ascending=False)
    ds = ds.assign_coords(lon=(ds["lon"] % 360)).sortby("lon")
    if "level" in ds.coords:
        ds = ds.sortby("level", ascending=True)
    return ds


def load_era5(pressure_file: Path, surface_file: Path,
              template_file: Path) -> xr.Dataset:
    """Merge pressure + surface + static variables."""
    log.info("Loading ERA5 pressure and surface datasets…")
    ds_p = xr.open_dataset(pressure_file)
    ds_s = xr.open_dataset(surface_file)
    ds = xr.merge([ds_p, ds_s])

    log.info("Aligning coordinates…")
    ds = align_coordinates(ds)

    # Rename GRIB short-names → GNN long-names
    rename = {k: v for k, v in VAR_RENAME_MAP.items()
              if k in ds.data_vars and v not in ds.data_vars}
    if rename:
        ds = ds.rename(rename)

    log.info("Merging static variables from template…")
    ds_tmpl = xr.open_dataset(template_file, engine="scipy")
    ds_tmpl = align_coordinates(ds_tmpl)
    for var in ["geopotential_at_surface", "land_sea_mask"]:
        if var in ds_tmpl.data_vars and var not in ds.data_vars:
            v = ds_tmpl[var]
            for dim in ("time", "batch"):
                if dim in v.dims:
                    v = v.isel({dim: 0}, drop=True)
            ds[var] = v.interp(lat=ds.lat, lon=ds.lon, method="linear")
    ds_tmpl.close()
    ds_p.close()
    ds_s.close()
    return ds


def prepare_window(ds: xr.Dataset, task_config: graphcast.TaskConfig,
                   t0_idx: int, n_lead: int = 1):
    """
    Slice a rolling (T-6h, T0, T+n_lead*6h) window from ds,
    set relative timedelta coordinates, add forcings, and extract
    inputs / targets / forcings via data_utils.
    """
    n_steps = 1 + 1 + n_lead        # history=1, T0=1, targets=n_lead
    seq = ds.isel(time=slice(t0_idx - 1, t0_idx + n_lead + 1))

    # Absolute timestamps → store as 'datetime' then convert to timedeltas
    seq = seq.assign_coords(datetime=seq["time"])
    rel = [pd.Timedelta(hours=h) for h in range(-6, n_lead * 6 + 1, 6)]
    seq = seq.assign_coords(time=rel)

    # Float64 → float32
    for var in seq.data_vars:
        if seq[var].dtype == np.float64:
            seq[var] = seq[var].astype(np.float32)

    target_lead = "6h" if n_lead == 1 else slice("6h", f"{n_lead*6}h")
    inputs, targets, forcings = data_utils.extract_inputs_targets_forcings(
        seq,
        target_lead_times=target_lead,
        **dataclasses.asdict(task_config),
    )
    return inputs, targets, forcings


def jit_forward(ckpt, diffs_std, mean, stddev, params, state):
    """Construct model inside hk.transform (required by Haiku) and JIT-compile."""
    @hk.transform_with_state
    def fwd(inputs, targets_template, forcings):
        # All hk.Modules must be instantiated inside the transform boundary.
        predictor = graphcast.GraphCast(ckpt.model_config, ckpt.task_config)
        predictor = casting.Bfloat16Cast(predictor)
        predictor = gc_norm.InputsAndResiduals(
            predictor,
            diffs_stddev_by_level=diffs_std,
            mean_by_level=mean,
            stddev_by_level=stddev,
        )
        predictor = autoregressive.Predictor(predictor, gradient_checkpointing=False)
        return predictor(inputs, targets_template=targets_template, forcings=forcings)

    apply_fn = functools.partial(fwd.apply, params, state, jax.random.PRNGKey(0))

    def run(inputs, targets_template, forcings):
        preds, _ = apply_fn(inputs=inputs,
                            targets_template=targets_template,
                            forcings=forcings)
        return preds

    return jax.jit(run)


def add_batch(ds: xr.Dataset) -> xr.Dataset:
    """GraphCast's dataset_to_stacked requires a 'batch' dimension."""
    return ds.expand_dims("batch", axis=0)


def drop_batch(ds: xr.Dataset) -> xr.Dataset:
    """Remove the batch dimension added for GraphCast."""
    return ds.squeeze("batch", drop=True)


def clamp_outputs(ds: xr.Dataset) -> xr.Dataset:
    """Apply physical lower-bound constraints to model outputs.
    Both precipitation and specific_humidity can go marginally negative
    due to bfloat16 arithmetic; clamp them to zero.
    """
    if "total_precipitation_6hr" in ds:
        ds["total_precipitation_6hr"] = xr.where(
            ds["total_precipitation_6hr"] < 0, 0.0,
            ds["total_precipitation_6hr"])
    if "specific_humidity" in ds:
        ds["specific_humidity"] = xr.where(
            ds["specific_humidity"] < 0, 0.0,
            ds["specific_humidity"])
    return ds


# Keep backward-compatible alias
clamp_precip = clamp_outputs


def save_nc(ds: xr.Dataset, path: Path, lead_hours: int):
    path.parent.mkdir(parents=True, exist_ok=True)
    attrs = {**FORECAST_METADATA, "lead_time_hours": str(lead_hours)}
    ds.attrs.update(attrs)
    ds.to_netcdf(path)
    log.info(f"Saved → {path}  ({path.stat().st_size / 1e6:.1f} MB)")


def write_runtime_report(timings: dict):
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    lines = ["# Runtime Report — Stage 3A\n",
             f"Inference date: 2016-01-01  |  Rollout: {ROLLOUT_STEPS * 6}h\n",
             "\n| Phase | Wall-clock time (s) |\n",
             "|---|---|\n"]
    for phase, secs in timings.items():
        lines.append(f"| {phase} | {secs:.2f} |\n")
    out = REPORTS_DIR / "runtime_report.md"
    out.write_text("".join(lines), encoding="utf-8")
    log.info(f"Runtime report → {out}")


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    timings = {}

    # ── 1. Load checkpoint ───────────────────────────────────────────────────
    log.info("=== Stage 3A: Official GraphCast_small Inference ===")
    t0 = time.perf_counter()
    log.info(f"Loading checkpoint: {CHECKPOINT_FILE}")
    with open(CHECKPOINT_FILE, "rb") as f:
        ckpt = checkpoint.load(f, graphcast.CheckPoint)
    log.info(f"  Model: {ckpt.description[:80]}…")
    log.info(f"  Pressure levels: {list(ckpt.task_config.pressure_levels)}")
    timings["1. Model loading"] = time.perf_counter() - t0

    # ── 2. Load normalization stats ──────────────────────────────────────────
    log.info("Loading normalization statistics…")
    diffs_std = xr.load_dataset(DIFFS_STDDEV_FILE)
    mean      = xr.load_dataset(MEAN_FILE)
    stddev    = xr.load_dataset(STDDEV_FILE)

    # ── 3. Preprocess ERA5 ───────────────────────────────────────────────────
    t0 = time.perf_counter()
    log.info("Preprocessing ERA5 January 2016…")
    ds = load_era5(PRESSURE_FILE, SURFACE_FILE, TEMPLATE_FILE)
    # We use time index 1 (06:00) as T0 → history at index 0 (00:00)
    T0_IDX = 1
    task_config = ckpt.task_config
    timings["2. Preprocessing"] = time.perf_counter() - t0

    # ── 4. Build + JIT-compile predictor ────────────────────────────────────
    log.info("Building predictor and JIT-compiling…")
    t0 = time.perf_counter()
    forward_fn = jit_forward(ckpt, diffs_std, mean, stddev, ckpt.params, {})
    timings["3. JAX compilation (lazy — first call below)"] = 0.0

    # ── 5. One-step 6-hour forecast ──────────────────────────────────────────
    log.info("Preparing inputs for one-step 6h forecast…")
    inputs, targets, forcings = prepare_window(ds, task_config, T0_IDX, n_lead=1)
    targets_template = targets.isel(time=[0])

    log.info("Running one-step 6h forecast (includes JAX compilation on first call)…")
    t0 = time.perf_counter()
    forecast_6h = forward_fn(inputs=add_batch(inputs),
                             targets_template=add_batch(targets_template),
                             forcings=add_batch(forcings))
    # block_until_ready works on JAX arrays; trigger compute on each variable
    jax.tree_util.tree_map(lambda x: x.block_until_ready(),
                           jax.tree_util.tree_leaves(forecast_6h))
    elapsed_6h = time.perf_counter() - t0
    timings["3. JAX compilation (lazy — first call below)"] = elapsed_6h
    timings["4. One-step 6h inference (incl. compilation)"] = elapsed_6h

    forecast_6h = drop_batch(clamp_precip(forecast_6h))
    save_nc(forecast_6h, OUTPUT_DIR / "forecast_6h.nc", lead_hours=6)
    log.info("✓ 6h forecast saved.")

    # ── 6. 72-hour autoregressive rollout ────────────────────────────────────
    log.info(f"Preparing full {ROLLOUT_STEPS*6}h rollout inputs…")
    inputs_full, targets_full, forcings_full = prepare_window(
        ds, task_config, T0_IDX, n_lead=ROLLOUT_STEPS)

    step_duration = pd.Timedelta("6h")
    current_inputs = inputs_full
    predictions = []

    log.info(f"Starting autoregressive rollout ({ROLLOUT_STEPS} steps)…")
    t0 = time.perf_counter()
    for step in range(ROLLOUT_STEPS):
        lead_td = (step + 1) * step_duration
        log.info(f"  Step {step+1:2d}/{ROLLOUT_STEPS}  lead={lead_td}")

        cur_forcing  = forcings_full.sel(time=[lead_td])
        cur_template = targets_full.isel(time=[step]).assign_coords(time=[lead_td])

        pred = forward_fn(inputs=add_batch(current_inputs),
                          targets_template=add_batch(cur_template),
                          forcings=add_batch(cur_forcing))
        pred = drop_batch(clamp_precip(pred))
        predictions.append(pred)

        # Slide the input window: drop T-6h, push T0 → T-6h, pred → T0
        if step < ROLLOUT_STEPS - 1:
            next_dict = {}
            # pred has no batch dim (dropped above); cur_forcing may retain batch
            cur_forcing_nb = drop_batch(cur_forcing) if "batch" in cur_forcing.dims else cur_forcing
            new_t0_frame = xr.merge([pred, cur_forcing_nb]).assign_coords(
                time=[pd.Timedelta(0)])
            for var in current_inputs.data_vars:
                if "time" in current_inputs[var].dims:
                    prev_t0 = current_inputs[var].isel(time=[-1]).assign_coords(
                        time=[-step_duration])
                    next_dict[var] = xr.concat([prev_t0, new_t0_frame[var]], dim="time")
                else:
                    next_dict[var] = current_inputs[var]
            current_inputs = xr.Dataset(next_dict, coords=current_inputs.coords)

    rollout_elapsed = time.perf_counter() - t0
    timings["5. 72h rollout (11 cached steps)"] = rollout_elapsed

    log.info("Concatenating rollout predictions…")
    forecast_72h = xr.concat(predictions, dim="time")
    forecast_72h = forecast_72h.assign_coords(
        time=[pd.Timedelta(hours=(s+1)*6) for s in range(ROLLOUT_STEPS)])
    save_nc(forecast_72h, OUTPUT_DIR / "forecast_72h.nc", lead_hours=72)
    log.info("✓ 72h rollout saved.")

    write_runtime_report(timings)

    log.info("")
    log.info("=== Stage 3A Complete ===")
    log.info(f"  Forecast 6h  → {OUTPUT_DIR/'forecast_6h.nc'}")
    log.info(f"  Forecast 72h → {OUTPUT_DIR/'forecast_72h.nc'}")
    log.info(f"  Runtime      → {REPORTS_DIR/'runtime_report.md'}")


if __name__ == "__main__":
    main()
