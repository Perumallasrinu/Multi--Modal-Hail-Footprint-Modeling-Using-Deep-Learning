
from __future__ import annotations
import matplotlib.pyplot as plt
import math

# def plot_event_bbox(row, output_png: str | None = None):
#     print("****")
#     print(row[["id","event_id","S","llcrnrlat","llcrnrlon","urcrnrlat","urcrnrlon"]])
#     def pick(name):
#         for c in row.index:
#             if c.lower() == name:
#                 return float(row[c])
#         return None
#     ll_lat = pick("ll_lat") or pick("lat_ll") or pick("llclat")
#     ll_lon = pick("ll_lon") or pick("lon_ll") or pick("llclon")
#     ur_lat = pick("ur_lat") or pick("latur") or pick("tr_lat") or pick("urclat")
#     ur_lon = pick("ur_lon") or pick("lonur") or pick("tr_lon") or pick("urclon")

#     xs = [ll_lon, ur_lon, ur_lon, ll_lon, ll_lon]
#     ys = [ll_lat, ll_lat, ur_lat, ur_lat, ll_lat]

#     plt.figure(figsize=(5,5))
#     plt.plot(xs, ys, lw=2)
#     plt.title(f"SEVIR Event {row.get('EVENT_ID', '')}")
#     plt.xlabel("Longitude"); plt.ylabel("Latitude")
#     plt.grid(True)
#     if output_png:
#         plt.savefig(output_png, dpi=150, bbox_inches="tight")
#     else:
#         plt.show()


# THIS WORKS
def plot_event_bbox(row, output_png: str | None = None):
    print(row[["id","event_id","S","llcrnrlat","llcrnrlon","urcrnrlat","urcrnrlon"]])

    # Build a case-insensitive lookup once
    lower_map = {c.lower(): c for c in row.index}

    def pick_any(*names):
        """Return float value for the first matching column name (case-insensitive)."""
        for name in names:
            key = name.lower()
            if key in lower_map:
                val = row[lower_map[key]]
                try:
                    return float(val)
                except (TypeError, ValueError):
                    pass
        return None

    # Accept multiple aliases INCLUDING the SEVIR canonical names
    ll_lat = pick_any("llcrnrlat", "ll_lat", "lat_ll", "llclat")
    ll_lon = pick_any("llcrnrlon", "ll_lon", "lon_ll", "llclon")
    ur_lat = pick_any("urcrnrlat", "ur_lat", "latur", "tr_lat", "urclat")
    ur_lon = pick_any("urcrnrlon", "ur_lon", "lonur", "tr_lon", "urclon")

    # Validate we found all four corners
    missing = [n for n, v in {"ll_lat": ll_lat, "ll_lon": ll_lon, "ur_lat": ur_lat, "ur_lon": ur_lon}.items() if v is None]
    if missing:
        raise ValueError(f"Missing bbox fields in row (tried aliases). Missing: {', '.join(missing)}")

    xs = [ll_lon, ur_lon, ur_lon, ll_lon, ll_lon]
    ys = [ll_lat, ll_lat, ur_lat, ur_lat, ll_lat]

    plt.figure(figsize=(6, 6))
    plt.plot(xs, ys, lw=2)

    # Nice margins
    dx = (max(xs) - min(xs)) or 1e-3
    dy = (max(ys) - min(ys)) or 1e-3
    pad_x = dx * 0.1
    pad_y = dy * 0.1
    plt.xlim(min(xs) - pad_x, max(xs) + pad_x)
    plt.ylim(min(ys) - pad_y, max(ys) + pad_y)

    title_id = str(row.get("EVENT_ID", row.get("event_id", row.get("id", ""))))
    plt.title(f"SEVIR Event {title_id}")
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.grid(True)

    if output_png:
        plt.savefig(output_png, dpi=150, bbox_inches="tight")
    else:
        plt.show()
