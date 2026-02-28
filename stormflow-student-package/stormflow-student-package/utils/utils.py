
import os, re, io, sys, math, glob, gzip, shutil, pathlib, datetime as dt, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

def ensure_dir(p):
    os.makedirs(p, exist_ok=True)
    return p

def print_env():
    import platform
    print("Python:", sys.version)
    print("Platform:", platform.platform())
    try:
        import stormflow, importlib
        print("stormflow:", getattr(stormflow, "__version__", "unknown"))
    except Exception as e:
        print("stormflow not importable:", e)

def read_catalog_s3_or_local(local_csv="data/SEVIR_CATALOG.csv"):
    """
    Load SEVIR catalog, preferring local file; if missing, try S3 (s3://sevir/CATALOG.csv).
    """
    if os.path.exists(local_csv):
        return pd.read_csv(local_csv, low_memory=False)
    try:
        import s3fs
        fs = s3fs.S3FileSystem(anon=True)
        with fs.open("s3://sevir/CATALOG.csv", "rb") as f:
            df = pd.read_csv(f, low_memory=False)
        os.makedirs(os.path.dirname(local_csv), exist_ok=True)
        df.to_csv(local_csv, index=False)
        return df
    except Exception as e:
        raise RuntimeError(f"Could not load catalog from local '{local_csv}' or S3 (need internet). {e}")

def pick_vil_files(df, root="data/sevir", year=None, n=3):
    import h5py
    q = df[df["img_type"].str.lower()=="vil"].copy()
    if year is not None:
        q = q[q["time_utc"].str.startswith(str(year))]
    # Construct candidate paths and pick those that exist AND are valid
    paths = []
    checked_files = set()  # Track which unique files we've already validated

    for _, r in q.iterrows():  # Check ALL rows, not just first 1000
        file_name = r["file_name"]

        # Skip if we've already validated this file (avoids redundant checks)
        if file_name in checked_files:
            p = os.path.join(root, file_name)
            if os.path.exists(p):
                try:
                    with h5py.File(p, "r") as h5:
                        if "vil" in h5:
                            paths.append((p, int(r["file_index"])))
                            if len(paths) >= n:
                                break
                except (OSError, IOError):
                    pass
            continue

        checked_files.add(file_name)
        p = os.path.join(root, file_name)

        if os.path.exists(p):
            # Validate file can be opened
            try:
                with h5py.File(p, "r") as h5:
                    if "vil" in h5:
                        paths.append((p, int(r["file_index"])))
                        if len(paths) >= n:
                            break
            except (OSError, IOError):
                continue  # Skip corrupted files
    return paths

def plot_frames(frames, cols=5, vmin=0, vmax=255, cmap="viridis", title=None):
    T = len(frames)
    rows = int(math.ceil(T/cols))
    fig, axes = plt.subplots(rows, cols, figsize=(3*cols, 3*rows))
    axes = axes.ravel() if isinstance(axes, np.ndarray) else [axes]
    for i in range(rows*cols):
        ax = axes[i]
        if i < T:
            im = ax.imshow(frames[i], vmin=vmin, vmax=vmax, cmap=cmap, origin="lower")
            ax.set_title(f"t={i}")
            ax.set_xticks([]); ax.set_yticks([])
        else:
            ax.axis("off")
    if title:
        fig.suptitle(title)
    plt.tight_layout()
    return fig

def glob_mrms_files(dest="data/mrms", region="CONUS", product="ReflectivityAtLowestAltitude_00.50", ymd=None):
    """
    Find MRMS GRIB2 files under the mirror layout used by stormflow (with 'noaa-mrms-pds').
    """
    if ymd is None:
        return sorted(glob.glob(f"{dest}/noaa-mrms-pds/{region}/{product}/*/*.grib2"))
    return sorted(glob.glob(f"{dest}/noaa-mrms-pds/{region}/{product}/{ymd}/*.grib2"))
