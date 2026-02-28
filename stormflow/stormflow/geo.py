
from __future__ import annotations
import numpy as np
import pandas as pd
from datetime import timedelta

def _find_corner_cols(row):
    candidates = {
        "ll_lat": ["ll_lat","lat_ll","lat_llcorner","llclat"],
        "ll_lon": ["ll_lon","lon_ll","lon_llcorner","llclon"],
        "ur_lat": ["ur_lat","lat_ur","latur","urclat","ul_lat","tr_lat"],
        "ur_lon": ["ur_lon","lon_ur","lonur","urclon","ul_lon","tr_lon"],
    }
    out = {}
    for key, opts in candidates.items():
        for o in opts:
            for c in row.index:
                if c.lower() == o:
                    out[key] = row[c]; break
            if key in out: break
    if len(out) < 4:
        lats = [row[c] for c in row.index if 'lat' in c.lower()]
        lons = [row[c] for c in row.index if 'lon' in c.lower()]
        if lats and lons:
            out["ll_lat"] = float(np.min(lats)); out["ur_lat"] = float(np.max(lats))
            out["ll_lon"] = float(np.min(lons)); out["ur_lon"] = float(np.max(lons))
    return out

def grid_from_sevir_row(row, minutes: int = 5, vil_pixels: int = 384):
    corners = _find_corner_cols(row)
    ll_lat, ur_lat = float(corners["ll_lat"]), float(corners["ur_lat"])
    ll_lon, ur_lon = float(corners["ll_lon"]), float(corners["ur_lon"])
    ys = np.linspace(ll_lat, ur_lat, vil_pixels)
    xs = np.linspace(ll_lon, ur_lon, vil_pixels)
    lon2d, lat2d = np.meshgrid(xs, ys)
    tcol = None
    for c in row.index:
        if "time" in c.lower():
            tcol = c; break
    t_center = np.datetime64(pd.to_datetime(row[tcol]).to_datetime64())
    half = (49 // 2)
    times = t_center + np.arange(-half, (49 - half)) * np.timedelta64(minutes, "m")
    return lat2d, lon2d, times
