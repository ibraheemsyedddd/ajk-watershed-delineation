"""
Watershed + river shapefiles from a DEM and a boundary shapefile.
Put this file in the same folder as your data and run it.

Install once:  pip install whitebox rasterio geopandas numpy
"""
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import shapes
from rasterio.warp import Resampling, calculate_default_transform, reproject
from shapely.geometry import shape
from whitebox import WhiteboxTools

# ---------------- SETTINGS ----------------
FOLDER = Path(__file__).resolve().parent
DEM = FOLDER / "Muzaffarabad_DEM_clipped.tif"
BOUNDARY = FOLDER / "Muzaffarabad_boundary.shp"
OUT = FOLDER / "output"

UTM = "EPSG:32643"     # UTM zone 43N (metres)
RIVER_KM2 = 1.0        # smaller value = more small streams
WATERSHED_KM2 = 25.0   # smaller value = more, smaller watersheds
NODATA = -9999.0
# ------------------------------------------

OUT.mkdir(exist_ok=True)
wbt = WhiteboxTools()
wbt.set_verbose_mode(False)


def run(tool, output, *args, **kwargs):
    """Run a Whitebox tool and stop if it fails."""
    output.unlink(missing_ok=True)
    print("Running:", tool.__name__)
    code = tool(*args, **kwargs)
    if code != 0 or not output.exists():
        raise SystemExit(f"{tool.__name__} failed. Close ArcMap and try again.")


# 1. Reproject DEM to UTM
dem_utm = OUT / "dem_utm.tif"
with rasterio.open(DEM) as src:
    if src.crs is None:
        raise SystemExit("DEM has no coordinate system. Define it first.")
    data = src.read(1, masked=True).astype("float32").filled(NODATA)
    data[~np.isfinite(data) | (data <= 0)] = NODATA   # remove empty cells
    transform, width, height = calculate_default_transform(
        src.crs, UTM, src.width, src.height, *src.bounds)
    result = np.full((height, width), NODATA, dtype="float32")
    reproject(data, result,
              src_transform=src.transform, src_crs=src.crs, src_nodata=NODATA,
              dst_transform=transform, dst_crs=UTM, dst_nodata=NODATA,
              resampling=Resampling.bilinear)

with rasterio.open(dem_utm, "w", driver="GTiff", width=width, height=height,
                   count=1, dtype="float32", crs=UTM, transform=transform,
                   nodata=NODATA) as dst:
    dst.write(result, 1)

cell_area = abs(transform.a * transform.e)
river_cells = RIVER_KM2 * 1e6 / cell_area
watershed_cells = WATERSHED_KM2 * 1e6 / cell_area

# 2. Hydrology
filled = OUT / "dem_conditioned.tif"
pointer = OUT / "flow_direction.tif"
accum = OUT / "flow_accumulation.tif"
streams = OUT / "streams.tif"
order = OUT / "stream_order.tif"
major = OUT / "major_streams.tif"
sub = OUT / "subbasins.tif"
basin = OUT / "basins.tif"
raw_rivers = OUT / "rivers_raw.shp"

run(wbt.breach_depressions_least_cost, filled,
    str(dem_utm), str(filled), dist=100, fill=True)
run(wbt.d8_pointer, pointer, str(filled), str(pointer))
run(wbt.d8_flow_accumulation, accum, str(filled), str(accum), out_type="cells")
run(wbt.extract_streams, streams, str(accum), str(streams), river_cells)
run(wbt.strahler_stream_order, order, str(pointer), str(streams), str(order))
run(wbt.raster_streams_to_vector, raw_rivers,
    str(order), str(pointer), str(raw_rivers))
run(wbt.extract_streams, major, str(accum), str(major), watershed_cells)
run(wbt.subbasins, sub, str(pointer), str(major), str(sub))
run(wbt.basins, basin, str(pointer), str(basin))

boundary = gpd.read_file(BOUNDARY)
if boundary.crs is None:
    raise SystemExit("Boundary has no .prj coordinate system.")
boundary = boundary.to_crs(UTM)

# 3. River shapefile
rivers = gpd.read_file(raw_rivers).set_crs(UTM, allow_override=True)
rivers = gpd.clip(rivers, boundary)
rivers = rivers[rivers.geom_type.isin(["LineString", "MultiLineString"])].copy()
rivers["ORDER"] = rivers["STRM_VAL"].astype(int)
rivers["LENGTH_KM"] = rivers.length / 1000
rivers[["ORDER", "LENGTH_KM", "geometry"]].to_file(OUT / "rivers.shp")


# 4. Watershed shapefile
def read_ids(path):
    with rasterio.open(path) as src:
        ids = src.read(1, masked=True).filled(0).astype("int32")
    ids[ids < 0] = 0
    return ids


ids = read_ids(sub)
other = read_ids(basin)
# areas not draining to a major stream keep their own basin (no gaps)
ids = np.where(ids > 0, ids, np.where(other > 0, other + ids.max(), 0))
ids = ids.astype("int32")
ids[result == NODATA] = 0

polygons = [{"geometry": shape(geom), "ID": int(value)}
            for geom, value in shapes(ids, mask=ids > 0, connectivity=4,
                                      transform=transform)]
watersheds = gpd.GeoDataFrame(polygons, crs=UTM).dissolve("ID", as_index=False)
watersheds = gpd.clip(watersheds, boundary).explode(index_parts=False)
watersheds = watersheds[watersheds.geom_type == "Polygon"]
watersheds = watersheds.dissolve("ID", as_index=False)
watersheds["WS_ID"] = range(1, len(watersheds) + 1)
watersheds["AREA_KM2"] = watersheds.area / 1e6
watersheds[["WS_ID", "AREA_KM2", "geometry"]].to_file(OUT / "watersheds.shp")

print(f"\nDone: {len(rivers)} river segments, {len(watersheds)} watersheds")
print("Files saved in:", OUT)

# ---------- MERGE TINY WATERSHEDS ----------
import heapq

MIN_KM2 = 10.0   # bigger value = fewer watersheds

ws = watersheds.reset_index(drop=True)
ws["geometry"] = ws.geometry.make_valid()
areas = list(ws.area / 1e6)
neighbours = {i: {} for i in range(len(ws))}
parent = {}

print("Finding neighbours...")
for a, b in zip(*ws.sindex.query(ws.geometry, predicate="intersects")):
    a, b = int(a), int(b)
    if a < b:
        shared = ws.geometry[a].boundary.intersection(ws.geometry[b].boundary).length
        if shared > 0:
            neighbours[a][b] = neighbours[b][a] = shared

print("Merging small polygons...")
queue = [(area, i) for i, area in enumerate(areas)]
heapq.heapify(queue)
while queue:
    area, i = heapq.heappop(queue)
    if i in parent or area != areas[i] or area >= MIN_KM2 or not neighbours[i]:
        continue
    j = max(neighbours[i], key=neighbours[i].get)
    parent[i] = j
    areas[j] += areas[i]
    for k, shared in neighbours.pop(i).items():
        del neighbours[k][i]
        if k != j:
            total = neighbours[j].get(k, 0) + shared
            neighbours[j][k] = neighbours[k][j] = total
    heapq.heappush(queue, (areas[j], j))


def root(i):
    while i in parent:
        i = parent[i]
    return i


ws["GROUP"] = [root(i) for i in range(len(ws))]
clean = ws.dissolve("GROUP").reset_index(drop=True)
clean["WS_ID"] = range(1, len(clean) + 1)
clean["AREA_KM2"] = clean.area / 1e6
clean[["WS_ID", "AREA_KM2", "geometry"]].to_file(OUT / "watersheds_clean.shp")

print("Watersheds:", len(ws), "->", len(clean))
print("Watershed area km2:", round(clean["AREA_KM2"].sum(), 1))
print("Boundary area km2: ", round(boundary.area.sum() / 1e6, 1))
