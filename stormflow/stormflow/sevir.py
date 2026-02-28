
from __future__ import annotations
import pathlib
from typing import Optional, List
import pandas as pd
import fsspec
from rich import print
import re

CATALOG_S3_DEFAULT = "s3://sevir/CATALOG.csv"

def fetch_catalog(out: str, s3_url: str = CATALOG_S3_DEFAULT) -> str:
    """Download the SEVIR catalog CSV via anonymous S3 and save locally."""
    fs = fsspec.filesystem("s3", anon=True)
    with fs.open(s3_url, "rb") as fsrc:
        data = fsrc.read()
    outp = pathlib.Path(out)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_bytes(data)
    return str(outp)

def load_catalog(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    cols = {c.lower(): c for c in df.columns}
    if "event_id" not in df.columns and "id" in cols:
        df.rename(columns={cols["id"]: "EVENT_ID"}, inplace=True)
        
    if "S" not in df.columns and "s" in cols:
        df.rename(columns={cols["s"]: "S"}, inplace=True)
    
    # NEW: map img_type -> S if S missing
    if "S" not in df.columns and "img_type" in cols:
        df.rename(columns={cols["img_type"]: "S"}, inplace=True)

    if "time_utc" not in df.columns and "time" in cols:
        df.rename(columns={cols["time"]: "time_utc"}, inplace=True)
    return df


def save_catalog(df: pd.DataFrame, out: str) -> None:
    pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)

def filter_catalog(
    df: pd.DataFrame,
    sensor: Optional[str] = None,
    year: Optional[int] = None,
    storm_type: Optional[str] = None,
    limit: Optional[int] = None
) -> pd.DataFrame:
    z = df.copy()
    if sensor:
        z = z[z["S"].astype(str).str.lower() == sensor.lower()]
    if year:
        tcol = None
        for c in z.columns:
            if "time" in c.lower():
                tcol = c; break
        if tcol is None:
            raise ValueError("No time column in catalog")
        z = z[pd.to_datetime(z[tcol]).dt.year == year]
    if storm_type:
        poss = [c for c in z.columns if "type" in c.lower()]
        if poss:
            z = z[z[poss[0]].astype(str).str.contains(storm_type, case=False, na=False)]
    if limit:
        z = z.head(limit)
    return z.reset_index(drop=True)

# def get_event_row(df: pd.DataFrame, event_id: str) -> pd.Series:
#     tmp = df.copy()
#     # Try to find a matching event id column
#     poss = [c for c in tmp.columns if "event" in c.lower() and "id" in c.lower()]
#     if poss:
#         tmp = tmp[tmp[poss[0]].astype(str).str.upper() == event_id.upper()]
#     else:
#         tmp = tmp[tmp[tmp.columns[0]].astype(str).str.upper().str.contains(event_id.upper())]
#     if tmp.empty:
#         raise ValueError(f"Event {event_id} not found in catalog")
#     order = ["vil", "ir107", "ir069", "vis", "lght"]
#     tmp["__rank"] = tmp["S"].astype(str).str.lower().map({k:i for i,k in enumerate(order)}).fillna(999)
#     row = tmp.sort_values("__rank").iloc[0].drop(labels="__rank", errors="ignore")
#     return row

# THIS WORKS
def get_event_row(df: pd.DataFrame, event_id: str) -> pd.Series:
    tmp = df.copy()
    q = str(event_id).strip()
    q_upper = q.upper()

    # 1) Prefer exact match on S/R-prefixed 'id'
    if "id" in tmp.columns:
        mask = (tmp["id"].astype(str).str.strip().str.upper() == q_upper)
    else:
        mask = pd.Series(False, index=tmp.index)

    # 2) If not found, try numeric match on event_id (strip optional S/R + leading zeros)
    if not mask.any() and "event_id" in tmp.columns:
        m = re.match(r'^[sSrR]?\s*0*(\d+)$', q_upper)
        if m:
            qnum = int(m.group(1))
            evnum = pd.to_numeric(tmp["event_id"], errors="coerce").astype("Int64")
            mask = (evnum == qnum)

    # 3) If still nothing, last resort: substring on 'id' (helps typos/partial)
    if not mask.any() and "id" in tmp.columns:
        mask = tmp["id"].astype(str).str.upper().str.contains(q_upper, regex=False)

    # 4) Fail clearly if no match
    tmp = tmp[mask]
    if tmp.empty:
        raise ValueError(f"Event {event_id} not found in catalog")

    # 5) Choose preferred sensor when multiple rows
    order = ["vil", "ir107", "ir069", "vis", "lght"]
    if "S" in tmp.columns:
        rank_map = {k: i for i, k in enumerate(order)}
        tmp = tmp.assign(__rank=tmp["S"].astype(str).str.lower().map(rank_map).fillna(999))
        row = tmp.sort_values("__rank").iloc[0].drop(labels="__rank", errors="ignore")
    else:
        row = tmp.iloc[0]

    # 6) Optional: sanity-check bbox columns to avoid “empty rectangle”
    for col in ("llcrnrlat", "llcrnrlon", "urcrnrlat", "urcrnrlon"):
        if col not in row or pd.isna(row[col]):
            raise ValueError(f"Catalog row missing bbox field: {col}")

    return row


def sync_filtered(s3_root: str, dest_root: str, includes: List[str], do_copy: bool = False, limit: int = 100) -> None:
    fs = fsspec.filesystem("s3", anon=True)
    if not includes:
        print("[yellow]No --include patterns provided. Showing top-level contents:[/yellow]")
        for p in fs.ls(s3_root)[:50]:
            print(" ", p)
        print("\nAdd --include globs to filter and --run to actually copy.")
        return
    found = []
    for pattern in includes:
        pat = s3_root.rstrip("/") + "/" + pattern.lstrip("/")
        hits = fs.glob(pat)
        for h in hits:
            if h.endswith("/"):
                for f in fs.find(h):
                    found.append(f)
            else:
                found.append(h)
    uniq, seen = [], set()
    for f in found:
        if f not in seen:
            uniq.append(f); seen.add(f)
    if len(uniq) > limit:
        print(f"[red]Refusing to process {len(uniq)} objects (> limit={limit}). Use --limit to raise.[/red]")
        uniq = uniq[:limit]
    print(f"[bold]{len(uniq)}[/bold] object(s) matched")
    for f in uniq[:20]:
        print(" ", f)
    if len(uniq) > 20:
        print("  ...")
    if do_copy:
        import os
        dest_root_path = pathlib.Path(dest_root)
        dest_root_path.mkdir(parents=True, exist_ok=True)
        for s3path in uniq:
            rel = s3path.replace(s3_root.rstrip('/')+'/', '')
            local = dest_root_path / rel
            local.parent.mkdir(parents=True, exist_ok=True)
            with fs.open(s3path, "rb") as src, open(local, "wb") as dst:
                dst.write(src.read())
        print(f"[green]Copied[/green] {len(uniq)} files under {dest_root}")
