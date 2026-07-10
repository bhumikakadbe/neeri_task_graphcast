# NetCDF Structure Report — ERA5 January 2016
**Generated:** 2026-07-08 12:55:37

This report documents the complete structure of the ERA5 datasets
used as input for GraphCast_small fine-tuning.

---

## Pressure-Level Dataset

### File: `era5_pressure_2016_01.nc`

| Property | Value |
|----------|-------|
| Path | `C:\Users\Asus\Clone files\neeri_task_graphcast\datasets\era5\2016\era5_pressure_2016_01.nc` |
| Size | 1272.7 MB |
| Format | NetCDF4 |

#### Dimensions

| Dimension | Size |
|-----------|------|
| `valid_time` | 124 |
| `pressure_level` | 13 |
| `latitude` | 181 |
| `longitude` | 360 |

#### Coordinates

| Name | dtype | Shape | Units | Sample Values |
|------|-------|-------|-------|---------------|
| `number` | `int64` | `()` | 1 | 0 |
| `valid_time` | `datetime64[ns]` | `(124,)` | — | [2016-01-01T00:00:00.000000000, 2016-01-01T06:00:00.000000000, 2016-01-01T12:00:00.000000000, 2016-01-01T18:00:00.000000000, 2016-01-02T00:00:00.000000000, …, 2016-01-31T18:00:00.000000000] |
| `pressure_level` | `float64` | `(13,)` | hPa | [1000.0, 925.0, 850.0, 700.0, 600.0, …, 50.0] |
| `latitude` | `float64` | `(181,)` | degrees_north | [90.0, 89.0, 88.0, 87.0, 86.0, …, -90.0] |
| `longitude` | `float64` | `(360,)` | degrees_east | [0.0, 1.0, 2.0, 3.0, 4.0, …, 359.0] |
| `expver` | `<U4` | `(124,)` | — | [0001, 0001, 0001, 0001, 0001, …, 0001] |

#### Data Variables

| Variable | dims | dtype | Shape | long_name | units | standard_name |
|----------|------|-------|-------|-----------|-------|---------------|
| `t` | `valid_time, pressure_level, latitude, longitude` | `float32` | `124 × 13 × 181 × 360` | Temperature | K | air_temperature |
| `q` | `valid_time, pressure_level, latitude, longitude` | `float32` | `124 × 13 × 181 × 360` | Specific humidity | kg kg**-1 | specific_humidity |
| `u` | `valid_time, pressure_level, latitude, longitude` | `float32` | `124 × 13 × 181 × 360` | U component of wind | m s**-1 | eastward_wind |
| `v` | `valid_time, pressure_level, latitude, longitude` | `float32` | `124 × 13 × 181 × 360` | V component of wind | m s**-1 | northward_wind |
| `z` | `valid_time, pressure_level, latitude, longitude` | `float32` | `124 × 13 × 181 × 360` | Geopotential | m**2 s**-2 | geopotential |
| `w` | `valid_time, pressure_level, latitude, longitude` | `float32` | `124 × 13 × 181 × 360` | Vertical velocity | Pa s**-1 | lagrangian_tendency_of_air_pre |

#### Encoding / Compression

| Variable | dtype | chunks | fill_value | compression |
|----------|-------|--------|------------|-------------|
| `t` | `float32` | (42, 5, 61, 120) | nan | zlib=True, level=1 |
| `q` | `float32` | (42, 5, 61, 120) | nan | zlib=True, level=1 |
| `u` | `float32` | (42, 5, 61, 120) | nan | zlib=True, level=1 |
| `v` | `float32` | (42, 5, 61, 120) | nan | zlib=True, level=1 |
| `z` | `float32` | (42, 5, 61, 120) | nan | zlib=True, level=1 |
| `w` | `float32` | (42, 5, 61, 120) | nan | zlib=True, level=1 |

#### Global Attributes

| Attribute | Value |
|-----------|-------|
| `GRIB_centre` | ecmf |
| `GRIB_centreDescription` | European Centre for Medium-Range Weather Forecasts |
| `GRIB_subCentre` | 0 |
| `Conventions` | CF-1.7 |
| `institution` | European Centre for Medium-Range Weather Forecasts |
| `history` | 2026-07-07T16:16 GRIB to CDM+CF via cfgrib-0.9.15.1/ecCodes-… |

#### Storage Summary

| Metric | Value |
|--------|-------|
| Total Variables | 6 |
| Total Elements | 630,227,520 |
| Uncompressed Size | 2.521 GB |
| On-disk Size | 1272.7 MB |
| Compression Ratio | 2.0x |

---

## Surface Dataset

### File: `era5_surface_2016_01.nc`

| Property | Value |
|----------|-------|
| Path | `C:\Users\Asus\Clone files\neeri_task_graphcast\datasets\era5\2016\era5_surface_2016_01.nc` |
| Size | 73.1 MB |
| Format | NetCDF4 |

#### Dimensions

| Dimension | Size |
|-----------|------|
| `valid_time` | 124 |
| `latitude` | 181 |
| `longitude` | 360 |

#### Coordinates

| Name | dtype | Shape | Units | Sample Values |
|------|-------|-------|-------|---------------|
| `number` | `int64` | `()` | 1 | 0 |
| `valid_time` | `datetime64[ns]` | `(124,)` | — | [2016-01-01T00:00:00.000000000, 2016-01-01T06:00:00.000000000, 2016-01-01T12:00:00.000000000, 2016-01-01T18:00:00.000000000, 2016-01-02T00:00:00.000000000, …, 2016-01-31T18:00:00.000000000] |
| `latitude` | `float64` | `(181,)` | degrees_north | [90.0, 89.0, 88.0, 87.0, 86.0, …, -90.0] |
| `longitude` | `float64` | `(360,)` | degrees_east | [0.0, 1.0, 2.0, 3.0, 4.0, …, 359.0] |
| `expver` | `<U4` | `(124,)` | — | [0001, 0001, 0001, 0001, 0001, …, 0001] |

#### Data Variables

| Variable | dims | dtype | Shape | long_name | units | standard_name |
|----------|------|-------|-------|-----------|-------|---------------|
| `tp` | `valid_time, latitude, longitude` | `float32` | `124 × 181 × 360` | Total precipitation | m | unknown |
| `t2m` | `valid_time, latitude, longitude` | `float32` | `124 × 181 × 360` | 2 metre temperature | K | unknown |
| `u10` | `valid_time, latitude, longitude` | `float32` | `124 × 181 × 360` | 10 metre U wind component | m s**-1 | unknown |
| `v10` | `valid_time, latitude, longitude` | `float32` | `124 × 181 × 360` | 10 metre V wind component | m s**-1 | unknown |
| `msl` | `valid_time, latitude, longitude` | `float32` | `124 × 181 × 360` | Mean sea level pressure | Pa | air_pressure_at_mean_sea_level |

#### Encoding / Compression

| Variable | dtype | chunks | fill_value | compression |
|----------|-------|--------|------------|-------------|
| `tp` | `float32` | (62, 91, 180) | nan | zlib=True, level=1 |
| `t2m` | `float32` | (62, 91, 180) | nan | zlib=True, level=1 |
| `u10` | `float32` | (62, 91, 180) | nan | zlib=True, level=1 |
| `v10` | `float32` | (62, 91, 180) | nan | zlib=True, level=1 |
| `msl` | `float32` | (62, 91, 180) | nan | zlib=True, level=1 |

#### Global Attributes

| Attribute | Value |
|-----------|-------|
| `GRIB_centre` | ecmf |
| `GRIB_centreDescription` | European Centre for Medium-Range Weather Forecasts |
| `GRIB_subCentre` | 0 |
| `Conventions` | CF-1.7 |
| `institution` | European Centre for Medium-Range Weather Forecasts |
| `history` | 2026-07-07T16:52 GRIB to CDM+CF via cfgrib-0.9.15.1/ecCodes-… |

#### Storage Summary

| Metric | Value |
|--------|-------|
| Total Variables | 5 |
| Total Elements | 40,399,200 |
| Uncompressed Size | 0.162 GB |
| On-disk Size | 73.1 MB |
| Compression Ratio | 2.2x |

---

## Compatibility Notes

| Check | Status |
|-------|--------|
| Pressure levels: 13 | ✅ |
| Latitude points: 181 | ✅ |
| Longitude points: 360 | ✅ |
| Time steps: 124 | ✅ |

> [!NOTE]
> GraphCast_small requires exactly 13 pressure levels, 181 latitudes,
> 360 longitudes, and 6-hourly timesteps.