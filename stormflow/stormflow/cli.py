
from __future__ import annotations

import pathlib
import typer
from rich import print
from rich.table import Table
from datetime import datetime

from . import sevir as sevir_mod
from . import mrms as mrms_mod

app = typer.Typer(add_completion=False)
sevir_app = typer.Typer(help="SEVIR utilities")
mrms_app = typer.Typer(help="MRMS utilities")

app.add_typer(sevir_app, name="sevir")
app.add_typer(mrms_app, name="mrms")

@sevir_app.command("fetch-catalog")
def fetch_catalog(
    out: str = typer.Option("data/SEVIR_CATALOG.csv", help="Where to write catalog CSV"),
    s3: str = typer.Option("s3://sevir/CATALOG.csv", help="S3 URL for catalog"),
):
    """
    Download the SEVIR catalog as a CSV (small).
    """
    path = sevir_mod.fetch_catalog(out, s3_url=s3)
    print(f"[bold green]Wrote[/bold green] {path}")

@sevir_app.command("filter")
def filter_catalog(
    catalog: str = typer.Option("data/SEVIR_CATALOG.csv", help="Catalog CSV path"),
    sensor: str = typer.Option(None, help="One of {vis, ir069, ir107, vil, lght}"),
    year: int = typer.Option(None, help="Filter by event year (UTC center time)"),
    storm_type: str = typer.Option(None, help="Filter by storm type (for S-events)"),
    out: str = typer.Option("data/SEVIR_CATALOG_filtered.csv", help="Output CSV"),
    limit: int = typer.Option(None, help="Keep only the first N rows"),
):
    df = sevir_mod.load_catalog(catalog)
    df = sevir_mod.filter_catalog(df, sensor=sensor, year=year, storm_type=storm_type, limit=limit)
    sevir_mod.save_catalog(df, out)
    print(f"[bold green]Wrote[/bold green] {out} ({len(df)} rows)")

@sevir_app.command("plot-event")
def plot_event(
    catalog: str = typer.Option("data/SEVIR_CATALOG.csv"),
    event_id: str = typer.Option(..., help="SEVIR event id (e.g., S123456 or R000001)"),
    out: str = typer.Option(None, help="PNG path; if omitted, shows window"),
):
    df = sevir_mod.load_catalog(catalog)
    row = sevir_mod.get_event_row(df, event_id)
    from .viz import plot_event_bbox
    plot_event_bbox(row, output_png=out)

@sevir_app.command("sync")
def sevir_sync(
    s3: str = typer.Option("s3://sevir", help="SEVIR bucket URL"),
    dest: str = typer.Option("data/sevir", help="Local destination directory"),
    include: list[str] = typer.Option(
        [], "--include", help="Glob(s) to include. If empty: dry-run list only."
    ),
    run: bool = typer.Option(False, help="Actually copy files. Default lists only."),
    limit: int = typer.Option(100, help="Max objects to process (safety)"),
):
    """
    Filtered copy from the SEVIR bucket using fsspec+s3fs (no AWS creds needed).
    """
    sevir_mod.sync_filtered(s3_root=s3, dest_root=dest, includes=include, do_copy=run, limit=limit)

@mrms_app.command("list-products")
def mrms_list_products(
    s3: str = typer.Option("s3://noaa-mrms-pds", help="MRMS S3 bucket"),
    topk: int = typer.Option(50, help="Show at most this many folders"),
):
    rows = mrms_mod.list_product_prefixes(s3)
    table = Table(title="MRMS product folders")
    table.add_column("#", justify="right")
    table.add_column("prefix")
    for i, pref in enumerate(rows[:topk], start=1):
        table.add_row(str(i), pref)
    print(table)

@mrms_app.command("download")
def mrms_download(
    product: str = typer.Option(..., "--product", help="e.g., MRMS_VIL, MRMS_ReflectivityAtLowestAltitude"),
    start: str = typer.Option(..., help="UTC ISO start, e.g. 2019-06-01T00:00:00"),
    end: str = typer.Option(..., help="UTC ISO end,   e.g. 2019-06-01T02:00:00"),
    dest: str = typer.Option("data/mrms", help="Local root folder"),
    s3: str = typer.Option("s3://noaa-mrms-pds", help="MRMS S3 bucket"),
    limit: int = typer.Option(9999, help="Safety limit on number of files"),
):
    t0 = datetime.fromisoformat(start)
    t1 = datetime.fromisoformat(end)
    n = mrms_mod.download_time_range(product, t0, t1, dest_root=dest, s3_bucket=s3, limit=limit)
    print(f"[bold green]Downloaded[/bold green] {n} files under {dest}")

@mrms_app.command("info")
def mrms_info(file: str = typer.Option(..., help="Path to a GRIB2 file")):
    ds, varname = mrms_mod.open_grib(file)
    print(ds)
    print(f"[bold]Suggested variable:[/bold] {varname}")
    ds.close()

@app.command("align")
def align_mrms_to_sevir(
    catalog: str = typer.Option("data/SEVIR_CATALOG.csv"),
    event_id: str = typer.Option(..., help="SEVIR event id"),
    mrms_product: str = typer.Option(..., help="MRMS product name"),
    mrms_root: str = typer.Option("data/mrms", help="Local MRMS root"),
    timestep_minutes: int = typer.Option(5, help="Temporal step to sample MRMS time series"),
    out: str = typer.Option(..., help="Output NetCDF path"),
):
    import xarray as xr
    df = sevir_mod.load_catalog(catalog)
    row = sevir_mod.get_event_row(df, event_id)
    from .geo import grid_from_sevir_row
    lat2d, lon2d, times = grid_from_sevir_row(row, minutes=timestep_minutes)
    ds = mrms_mod.open_time_series_local(
        product=mrms_product, root=mrms_root, start=times[0].astype("M8[ms]").astype("O"), end=times[-1].astype("M8[ms]").astype("O")
    )
    varname = [v for v in ds.data_vars][0]
    da_interp = ds[varname].interp(latitude=(("y","x"), lat2d), longitude=(("y","x"), lon2d), time=times)
    outp = pathlib.Path(out)
    outp.parent.mkdir(parents=True, exist_ok=True)
    da_interp.to_netcdf(outp)
    print(f"[bold green]Wrote[/bold green] {outp}  (dims: {dict(da_interp.dims)})")


@sevir_app.command("list")
def list_events(
    catalog: str = typer.Option("data/SEVIR_CATALOG.csv", help="Catalog CSV path"),
    sensor: str = typer.Option(None, help="Filter by sensor (vis, ir069, ir107, vil, lght)"),
    year: int = typer.Option(None, help="Filter by event year (UTC center time)"),
    limit: int = typer.Option(20, help="Show first N rows after filtering"),
):
    df = sevir_mod.load_catalog(catalog)
    df2 = sevir_mod.filter_catalog(df, sensor=sensor, year=year, limit=limit)
    cols = [c for c in df2.columns if ("EVENT" in c.upper() and "ID" in c.upper())]
    evcol = cols[0] if cols else df2.columns[0]
    table = Table(title="SEVIR events")
    for c in [evcol, "S", "time_utc"]:
        if c in df2.columns:
            table.add_column(c)
    shown = 0
    for _, r in df2.iterrows():
        row = []
        for c in [evcol, "S", "time_utc"]:
            if c in df2.columns:
                row.append(str(r[c]))
        table.add_row(*row)
        shown += 1
        if shown >= limit:
            break
    print(table)


def main():
    app()

if __name__ == "__main__":
    main()
