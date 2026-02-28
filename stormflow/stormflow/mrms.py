
from __future__ import annotations
import pathlib
from datetime import datetime, timedelta
from typing import Iterable, List
import fsspec
import xarray as xr

S3_DEFAULT = "s3://noaa-mrms-pds"

def list_product_prefixes(s3_bucket: str = S3_DEFAULT) -> list[str]:
    fs = fsspec.filesystem("s3", anon=True)
    out = []
    for obj in fs.ls(s3_bucket):
        name = obj.split("/")[-1]
        if name and not name.endswith(".txt"):
            out.append(obj)
    more = []
    for prefix in out[:100]:
        try:
            for k in fs.ls(prefix):
                if k.endswith("/"):
                    more.append(k)
        except Exception:
            pass
    out = sorted(set(out + more))
    return out

def _date_range(start: datetime, end: datetime, step: timedelta):
    t = start
    while t <= end:
        yield t
        t += step

def _s3_key_for(product: str, t: datetime) -> list[str]:
    stamp = t.strftime("%Y%m%d-%H%M%S")
    y, m, d = t.strftime("%Y"), t.strftime("%m"), t.strftime("%d")
    return [
        f"{product}/{y}/{m}/{d}/MRMS_{product}_{stamp}.grib2.gz",
        f"{product}/{y}/{m}/{d}/MRMS_{product}_00.50_{stamp}.grib2.gz",
        f"{product}/MRMS_{product}_{stamp}.grib2.gz",
    ]

def download_time_range(product: str, start: datetime, end: datetime, dest_root: str = "data/mrms", s3_bucket: str = S3_DEFAULT, limit: int = 9999) -> int:
    fs = fsspec.filesystem("s3", anon=True)
    dest_root = pathlib.Path(dest_root); dest_root.mkdir(parents=True, exist_ok=True)
    n = 0
    for t in _date_range(start, end, timedelta(minutes=2)):
        hit = None
        for key in _s3_key_for(product, t):
            s3url = f"{s3_bucket.rstrip('/')}/{key}"
            if fs.exists(s3url):
                hit = s3url; break
        if not hit:
            continue
        rel = pathlib.Path(key)
        local = dest_root / rel
        local.parent.mkdir(parents=True, exist_ok=True)
        with fs.open(hit, "rb") as src, open(local, "wb") as dst:
            dst.write(src.read())
        n += 1
        if n >= limit:
            break
    return n

def open_grib(path: str):
    ds = xr.open_dataset(path, engine="cfgrib", backend_kwargs={"indexpath": ""})
    varname = [v for v in ds.data_vars][0]
    return ds, varname

def open_time_series_local(product: str, root: str, start: datetime, end: datetime) -> xr.Dataset:
    rootp = pathlib.Path(root) / product
    paths = []
    for t in _date_range(start, end, timedelta(minutes=2)):
        stamp = t.strftime("%Y%m%d-%H%M%S")
        candidates = [
            rootp / t.strftime("%Y/%m/%d") / f"MRMS_{product}_{stamp}.grib2.gz",
            rootp / t.strftime("%Y/%m/%d") / f"MRMS_{product}_00.50_{stamp}.grib2.gz",
            rootp / f"MRMS_{product}_{stamp}.grib2.gz",
        ]
        for c in candidates:
            if c.exists():
                paths.append(str(c)); break
    if not paths:
        raise FileNotFoundError("No local MRMS files found for the requested window")
    dsets = [xr.open_dataset(p, engine="cfgrib", backend_kwargs={"indexpath": ""}) for p in paths]
    out = xr.concat(dsets, dim="time")
    return out
