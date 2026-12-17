import json, csv
import numpy as np, rasterio
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import unary_union
from shapely.prepared import prep
from shapely import contains_xy

from paths import ROOT, GIS
WS = GIS / "watershed_poly.geojson"

gj = json.load(open(WS))
geoms = [shape(f["geometry"]) for f in gj["features"]]
ws26904 = unary_union(geoms)
to_ll = Transformer.from_crs("EPSG:26904", "EPSG:4326", always_xy=True)
from shapely.ops import transform
ws = transform(to_ll.transform, ws26904)

with rasterio.open(f"{ROOT}/data/ref/hcdp250_rain_20260102.tif") as d:
    t = d.transform
    rows, cols = np.meshgrid(np.arange(d.height), np.arange(d.width), indexing="ij")
    minx, miny, maxx, maxy = ws.bounds
    xs, ys = t * (cols + 0.5, rows + 0.5)
    box = (xs >= minx - 0.01) & (xs <= maxx + 0.01) & (ys >= miny - 0.01) & (ys <= maxy + 0.01)
    r, c = rows[box], cols[box]
    x, y = xs[box], ys[box]
    inside = contains_xy(ws, x, y)
    ref = d.read(1)
    vals = ref[r[inside], c[inside]]

from pyproj import Geod
proj = Transformer.from_crs("EPSG:4326", "EPSG:26904", always_xy=True)
out = f"{ROOT}/data/hcdp_cells/cells.csv"
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["cell_id", "row", "col", "lng", "lat", "rain_ref_20260102_mm"])
    for i, (rr, cc, xx, yy, v) in enumerate(zip(r[inside], c[inside], x[inside], y[inside], vals)):
        w.writerow([i, int(rr), int(cc), f"{xx:.6f}", f"{yy:.6f}", f"{float(v):.4f}"])
print("cells inside watershed:", int(inside.sum()), "of bbox", int(box.sum()))
print("cell centre bounds:", float(x[inside].min()), float(x[inside].max()), float(y[inside].min()), float(y[inside].max()))
print("ws area km2 (26904):", round(ws26904.area / 1e6, 3))
