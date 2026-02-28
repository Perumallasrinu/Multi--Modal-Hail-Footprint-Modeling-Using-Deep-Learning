
# StormFlow: SEVIR & MRMS Ops Starter

**Goal:** give analysts a simple, repeatable way to *get* the data, *open* it, *align* it on a common grid, and *save* ready-to-use files for modeling and analysis.

This starter covers two tracks:

1) **SEVIR** (storm-event imagery on AWS) — download the catalog and data (optionally filtered), peek at events, and prep “nowcast-ready” tensors.
2) **MRMS** (NOAA Multi‑Radar/Multi‑Sensor) — list products, download GRIB2 files from AWS or NCEP HTTP, read with `xarray`/`cfgrib`, clip to an area, and resample to a SEVIR event grid.

> **You don’t need an AWS account**. Both datasets allow anonymous (no-sign) access.

---

## Quick Start (most users)

### 0) Install with **Conda** (recommended)

```bash
# Install Miniconda or Anaconda first
conda env create -f environment.yml
conda activate stormflow
```

Conda gives you `eccodes` + `cfgrib` so GRIB2 opens cleanly.

### 1) Or install with **pip** (minimal)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

> Pip install is fine for SEVIR. For MRMS GRIB2 reading you’ll likely need `eccodes/cfgrib`, which is easiest with Conda.

### 2) Command-line sanity checks

```bash
python -m stormflow.cli --help
python -m stormflow.cli sevir --help
python -m stormflow.cli mrms --help
```

### 3) Small demo (no big downloads)

Fetch only the SEVIR catalog and draw one event’s bounding box.

```bash
# Download the catalog only (a few MB)
python -m stormflow.cli sevir fetch-catalog --out data/SEVIR_CATALOG.csv

# List + filter (example filters; adjust to your needs)
python -m stormflow.cli sevir filter   --catalog data/SEVIR_CATALOG.csv   --sensor vil --year 2019 --out data/SEVIR_2019_VIL.csv --limit 25
```

Plot an event footprint (replace with an ID that exists in your filtered CSV):

```bash
python -m stormflow.cli sevir plot-event   --catalog data/SEVIR_2019_VIL.csv   --event-id S123456
```

### 4) Download **some** SEVIR data

> **Full SEVIR is ~1 TB**. Start small: one modality and a date window.

```bash
# Example: only VIL for 2019-06
python -m stormflow.cli sevir sync   --s3 s3://sevir   --dest data/sevir   --include "sevir/*vil*2019*06*"   --run --limit 50
```

### 5) Try MRMS

List MRMS product folders (from the AWS bucket).

```bash
python -m stormflow.cli mrms list-products
```

Download a small time range for one product (e.g., **VIL** or **ReflectivityAtLowestAltitude**).

```bash
python -m stormflow.cli mrms download   --product MRMS_VIL   --start 2019-06-01T00:00:00   --end   2019-06-01T00:20:00   --dest  data/mrms   --limit 10
```

Open one GRIB2 and see summary:

```bash
python -m stormflow.cli mrms info --file data/mrms/MRMS_VIL/2019/06/01/MRMS_MRMS_VIL_20190601-000000.grib2.gz
```

> The exact file path will vary; check `data/mrms/MRMS_VIL/2019/06/01/`

### 6) Align MRMS to a SEVIR event grid

```bash
python -m stormflow.cli align   --catalog data/SEVIR_CATALOG.csv   --event-id S123456   --mrms-product MRMS_VIL   --mrms-root data/mrms   --out data/aligned/S123456_mrms_vil.nc
```

The output is a NetCDF (xarray) matching the SEVIR patch (same lat/lon box and pixel shape).

---

## SEVIR notes

- Events are **384 km × 384 km**, 4 hours long at 5‑min steps (49 frames).  
- Modalities: **vis (0.64 μm)**, **ir069 (6.9 μm)**, **ir107 (10.7 μm)**, **vil (1 km)**, **lght**.  
- Data are stored in **HDF5** with a CSV catalog. The AWS Registry page has the official sync command and tutorial links.

## MRMS notes

- 100+ operational products (GRIB2). Common ones: **VIL**, **MESH**, **RotationTrack[30..1440]min**, **ReflectivityAtLowestAltitude**, **MergedReflectivityComposite**, **MultiSensor_QPE_01H_Pass2**.
- Real‑time cadence is typically **2 minutes**, spatial resolution ~**1 km** over CONUS.
- **AWS** bucket: `s3://noaa-mrms-pds/` (anonymous). Some products also via **NCEP HTTP**.

---

## Troubleshooting

- If `xarray.open_dataset(..., engine='cfgrib')` fails, confirm you are in the **Conda** env and `eccodes` is installed (`conda list | grep eccodes`).
- Windows users: prefer the Conda route. Pip + cfgrib is possible but painful.
- Downloads slow? Filter aggressively and start with one day/hour and one product.
- Memory errors? Use smaller time windows or products with coarser cadence (e.g., hourly QPE).

---

## License

This starter is MIT-licensed. You are responsible for complying with the licenses and attribution requirements of the source datasets.
