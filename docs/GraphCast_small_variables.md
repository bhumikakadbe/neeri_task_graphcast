# GraphCast_small Variable Mapping Document

This document outlines the mapping between ERA5 raw variables (downloaded via the CDS API) and the input/target/forcing arrays expected by the `GraphCast_small` model.

---

## Coordinate Mappings

The data pipeline renames and formats raw netCDF coordinates into standard GraphCast coordinates:

| ERA5 Coordinate | GraphCast Coordinate | Expected Ordering | Description |
| :--- | :--- | :--- | :--- |
| `latitude` | `lat` | Descending (90.0 down to -90.0) | Latitudinal grid points |
| `longitude` | `lon` | Ascending (0.0 to 359.0) | Longitudinal grid points shifted to `[0, 360)` |
| `pressure_level` | `level` | Ascending (50 to 1000) | Isobaric levels in hPa |
| `valid_time` | `time` | Ascending (e.g. `0h`, `6h`, `12h`) | Timesteps represented as relative forecast lead-time offsets |
| (Index generated) | `datetime` | Ascending | 2D coordinate containing absolute timestamps |

---

## Variable Mappings

The table below catalogs every variable involved in the input-to-target forward pass, detailing whether it serves as an **Input**, **Target**, or **Forcing**:

| ERA5 Short Name | GraphCast Name | Type | Level | Units | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `t` | `temperature` | Input + Target | 3D (13 levels) | K | Atmospheric temperature |
| `q` | `specific_humidity` | Input + Target | 3D (13 levels) | kg kg⁻¹ | Specific humidity |
| `u` | `u_component_of_wind` | Input + Target | 3D (13 levels) | m s⁻¹ | Eastward component of wind velocity |
| `v` | `v_component_of_wind` | Input + Target | 3D (13 levels) | m s⁻¹ | Northward component of wind velocity |
| `z` | `geopotential` | Input + Target | 3D (13 levels) | m² s⁻² | Geopotential height |
| `w` | `vertical_velocity` | Input + Target | 3D (13 levels) | Pa s⁻¹ | Lagrangian tendency of air pressure |
| `t2m` | `2m_temperature` | Input + Target | 2D (surface) | K | 2 metre temperature |
| `msl` | `mean_sea_level_pressure` | Input + Target | 2D (surface) | Pa | Mean sea level air pressure |
| `u10` | `10m_u_component_of_wind` | Input + Target | 2D (surface) | m s⁻¹ | Eastward 10 metre wind velocity |
| `v10` | `10m_v_component_of_wind` | Input + Target | 2D (surface) | m s⁻¹ | Northward 10 metre wind velocity |
| `tp` | `total_precipitation_6hr` | Target Only | 2D (surface) | m | Accumulated precipitation over last 6 hours |
| `lsm` / `land_sea_mask` | `land_sea_mask` | Input Static | 2D (surface) | Fraction [0, 1] | Fractional land-sea mask |
| `z` (surface) | `geopotential_at_surface` | Input Static | 2D (surface) | m² s⁻² | Orography / surface geopotential |
| `tisr` | `toa_incident_solar_radiation` | Forcing Only | 2D (surface) | W m⁻² | Top-of-atmosphere incident solar radiation |
| `day_progress` | `day_progress_sin`/`_cos` | Forcing Only | 2D (surface) | (dimensionless) | Daily calendar progress sin/cos components |
| `year_progress` | `year_progress_sin`/`_cos` | Forcing Only | 2D (surface) | (dimensionless) | Annual calendar progress sin/cos components |

---

## Unit Conversions

* **Precipitation**: Raw precipitation `tp` is downloaded directly in meters (`m`). The preprocessing pipeline renames it to `total_precipitation_6hr` representing the accumulated precipitation over the 6-hour time window.
* **Geopotential**: Raw geopotential height `z` is downloaded directly in standard physical units (`m^2 s^-2`).
* **Specific Humidity**: Raw specific humidity `q` is downloaded directly in kilograms per kilogram (`kg kg^-1`).
