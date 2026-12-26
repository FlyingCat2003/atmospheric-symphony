"""Run from this directory with python test_regions.py."""
import json
import numpy as np
from regions import assign, BASE

# Sample the diagonal of a Cartesian mesh. Entries are (lon°E, lat°N, ID).
LAND = [
    (116.4, 39.9, 0), (90, 60, 0), (-172, 65.7, 0), (37.6, 55.7, 1),
    (2.3, 48.9, 1), (17, 17, 2), (-112, 40, 3), (-44, 73, 3),
    (-55, -15, 4), (-53.2, 4, 4), (133, -25, 5), (138, -5, 5),
    (-155.6, 19.6, 5), (0, -90, 6), (35, -79, 6), (121.6, 31.3, 0),
]
WATER = [
    (151, 30, 7), (179.9, 0, 7), (-179.9, 0, 8), (180, 0, 8),
    (-90, -10, 8), (-95, 25, 9), (-77, 15, 9), (-82, 6, 8),
    (-40, 0, 9), (20, 35, 9), (80, -10, 10), (64, 15, 10),
    (90, 90, 11), (5, 66, 11), (-150, -60, 12), (120, -65, 12),
]
for examples, fill in [(LAND, .5), (WATER, .499)]:
    x, y, expected = np.array(examples).T
    lsm = np.full((len(x), len(y)), fill)
    ids = assign(x % 360, y, lsm)
    np.testing.assert_array_equal(ids.diagonal(), expected)
    np.testing.assert_array_equal(ids, assign(x, y[::-1], lsm[:, ::-1])[:, ::-1])
x, y = np.arange(0, 360, 1.5), np.arange(90, -90.1, -1.5)
mask = np.random.default_rng(2026).random((len(x), len(y)))
a = assign(x, y, mask)
assert a.shape == (240, 121) and a.dtype == np.int8
assert np.array_equal(np.unique(a), np.arange(13))
assert np.array_equal(a < 7, mask >= 0.5)
np.testing.assert_array_equal(a, assign(x, y[::-1], mask[:, ::-1])[:, ::-1])
for invalid in (mask.T, np.full_like(mask, np.nan)):
    try:
        assign(x, y, invalid)
    except ValueError:
        continue
    raise AssertionError("Invalid shape or NaN did not raise ValueError")
lines = json.loads((BASE / "coast.json").read_text(encoding="utf-8"))
for line in lines:
    xy = np.array(line)
    assert xy.shape[1] == 2 and len(line) >= 2
    assert (np.abs(xy) <= [180, 90]).all()
    assert (np.abs(np.diff(xy[:, 0])) < 180).all()
print(f"PASS: {len(LAND) + len(WATER)} anchors, global mesh, input checks, {len(lines)} coastlines.")
