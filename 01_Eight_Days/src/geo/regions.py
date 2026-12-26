"""Thirteen mutually exclusive weather-ensemble masks. See GEOGRAPHY.md."""
from functools import lru_cache
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import json
import numpy as np
from scipy.spatial import cKDTree
import shapely as shp
from shapely.geometry import shape, Polygon
import shapefile

BASE = Path(__file__).resolve().parent
NAMES = ("亚洲", "欧洲", "非洲", "北美洲", "南美洲", "大洋洲", "南极洲",
         "西太平洋", "东太平洋", "大西洋", "印度洋", "北冰洋", "南大洋")
_CODES = dict(zip(("Asia", "Europe", "Africa", "North America", "South America",
                   "Oceania", "Antarctica"), range(7)))
_CODES["Seven seas (open ocean)"] = 6   # Kerguelen, grouped with subantarctic land


def _reader(name):
    with ZipFile(BASE / (name + ".zip")) as archive:
        streams = {k: BytesIO(archive.read(name + "." + k)) for k in ("shp", "shx", "dbf")}
    return shapefile.Reader(**streams)


def export_coast():
    lines = []
    with _reader("ne_110m_coastline") as reader:
        for item in reader.iterShapes():
            for part in shp.get_parts(shape(item)):
                points = np.round(shp.get_coordinates(part), 3)
                points[:, 0] = np.clip(points[:, 0], -180, 180)
                assert (abs(np.diff(points[:, 0])) < 180).all()
                lines.append(points.tolist())
    (BASE / "coast.json").write_text(json.dumps(lines, separators=(",", ":")) + "\n",
                                     encoding="utf-8")


def _xyz(x, y):
    x, y = np.radians(x), np.radians(y)
    return np.column_stack((np.cos(y)*np.cos(x), np.cos(y)*np.sin(x), np.sin(y)))


@lru_cache(maxsize=1)
def _land_sources():
    # Some country-level CONTINENT values cover several land masses.
    urals = Polygon([(50, 40), (51, 47), (58, 53), (60, 60), (67, 68),
                     (70, 78), (70, 90), (181, 90), (181, 40)])
    sinai = Polygon([(32.3, 32), (32.5, 30), (34, 27.7), (37, 32)])
    parts = []
    with _reader("ne_110m_admin_0_countries") as reader:
        for rec in reader.iterShapeRecords():
            country = rec.record.ADMIN
            for geom in shp.get_parts(shape(rec.shape)):
                region = _CODES[rec.record.CONTINENT]
                x, y = geom.representative_point().coords[0]
                if country == "Russia":
                    if x < 0:  # Chukotka and Wrangel Island west of 180° W on the map
                        region = 0
                    else:
                        parts.extend([(geom.intersection(urals), 0), (geom.difference(urals), 1)])
                        continue
                elif country == "Egypt":
                    parts.extend([(geom.intersection(sinai), 0), (geom.difference(sinai), 2)])
                    continue
                elif country == "France" and x < -45:
                    region = 4  # French Guiana
                elif country == "United States of America" and y < 24:
                    region = 5  # Hawaii
                elif country == "Turkey" and geom.bounds[2] < 29:
                    region = 1  # East Thrace
                elif country == "Indonesia" and x > 130:
                    region = 5  # western New Guinea
                parts.append((geom, region))
    polygons, vertices, labels = [], [], []
    for geom, label in parts:
        if geom.is_empty:
            continue
        shp.prepare(geom)
        polygons.append((geom, label))
        xy = shp.get_coordinates(shp.segmentize(geom.boundary, max_segment_length=0.1))
        vertices.append(_xyz(*xy.T))
        labels.extend([label] * len(xy))
    return polygons, cKDTree(np.vstack(vertices)), np.array(labels, dtype=np.int8)


def _land(x, y):
    polygons, tree, labels = _land_sources()
    ids = np.full(x.shape, -1, dtype=np.int8)
    for geom, label in polygons:
        x0, y0, x1, y1 = geom.bounds
        pos = np.flatnonzero((x >= x0) & (x <= x1) & (y >= y0) & (y <= y1) & (ids < 0))
        if pos.size:
            ids[pos[shp.intersects_xy(geom, x[pos], y[pos])]] = label
    # A coarse ERA5 land cell can be centred outside the Natural Earth polygons.
    unknown = ids < 0
    if unknown.any():
        indices = tree.query(_xyz(x[unknown], y[unknown]))[1]
        ids[unknown] = labels[indices]
    return ids


def _edge(y, points):
    lat, lon = zip(*points)
    return np.interp(y, lat, lon)


def _water(x, y):
    # x in [-180,180). These artistic basin limits are not official boundaries.
    ids = np.full(x.shape, 9, dtype=np.int8)  # Atlantic, including adjacent seas
    americas = _edge(y, [(-60,-67),(-54,-68),(-45,-71),(-30,-69),(-18,-68),
                         (-5,-77),(2,-76),(7,-77),(8.7,-79),(9.3,-81),
                         (10,-84),(15,-89),(20,-100),(30,-107),(40,-110),
                         (50,-116),(60,-132),(66,-145)])
    indonesia = _edge(y, [(-60,147),(-38,147),(-14,143),(-11,142),
                          (-8.5,117),(-6,107),(-1,103),(5,101),(15,99),(35,101)])
    africa = _edge(y, [(-60,20),(10,20),(24,31),(30,32.5),(33,44),(37,55)])
    ids[(x >= africa) & (x < indonesia) & (y <= 37)] = 10
    ids[x >= indonesia] = 7
    ids[x < americas] = 8
    ids[y >= 66] = 11
    ids[y <= -60] = 12
    return ids


def assign(lon, lat, lsm):
    """Return int8 IDs on axes (lon, lat). Longitude is east-positive degrees."""
    lon, lat, lsm = (np.asarray(a, dtype=float) for a in (lon, lat, lsm))
    if lon.ndim != 1 or lat.ndim != 1 or lsm.shape != (lon.size, lat.size):
        raise ValueError("Expected lon[n], lat[m], lsm[n,m]")
    if not all(np.isfinite(a).all() for a in (lon, lat, lsm)) or np.any(abs(lat) > 90):
        raise ValueError("Check for missing coordinates, invalid latitude or missing lsm")
    x, y = np.meshgrid((lon + 180) % 360 - 180, lat, indexing="ij")
    ids = _water(x, y)
    land = lsm >= 0.5
    if land.any():
        ids[land] = _land(x[land], y[land])
    return ids


if __name__ == "__main__":
    export_coast()
