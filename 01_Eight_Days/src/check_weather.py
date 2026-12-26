"""Offline audit of the 2021-07-17 to 2021-07-25 UTC edition.
Reads cached Zarr blocks directly, without importing fetch or analyse.
Uses the published seating mask. Geometry tests are in geo/test_regions.py.
"""
from pathlib import Path
from datetime import datetime, timedelta, timezone
import base64
import csv
import hashlib
import json

import numcodecs
import numpy as np

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE if (HERE / 'data/manifest.json').is_file() else HERE / 'outputs/大气交响曲'
DATA, SCORE = ROOT / 'data', ROOT / 'score'
STORE = DATA / 'zarr'
T0 = datetime(2021, 7, 17, tzinfo=timezone.utc)
T1 = datetime(2021, 7, 25, tzinfo=timezone.utc)
EPOCH = datetime(1959, 1, 1, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)
H = (T1 - T0) // HOUR
NX, NY, NR = 240, 121, 13
REGIONS = ['亚洲','欧洲','非洲','北美洲','南美洲','大洋洲','南极洲',
           '西太平洋','东太平洋','大西洋','印度洋','北冰洋','南大洋']
KINDS = ['升温','降温','风','降水']
UNITS = ['K/h','K/h','m/s','mm/h']
COLUMNS = ['t2m_K','delta_K','warm_K_h','cool_K_h','wind_m_s','precip_mm',
           'sensible_signed_W_m2','warm_J_m2','cool_J_m2','wind_J_m2','precip_J_m2']

def require(ok, message):
    if not ok:
        raise ValueError(message)

def stamp(i):
    return (T0 + i * HOUR).strftime('%Y-%m-%dT%H:%MZ')

def records(name, n):
    with (SCORE / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        table = list(csv.DictReader(f))
    require(len(table) == n, name + ' record count')
    return table

def read_source():
    manifest = json.loads((DATA / 'manifest.json').read_text())
    require(datetime.fromisoformat(manifest['first_utc'].replace('Z','+00:00')) == T0
            and manifest['hours'] == H, 'manifest time range')
    hashes = manifest['sha256']
    for key, expected in hashes.items():
        actual = hashlib.sha256((STORE / key).read_bytes()).hexdigest()
        require(actual == expected, 'checksum mismatch: ' + key)
    require('.zmetadata' in hashes, 'missing metadata in manifest')
    meta = json.loads((STORE / '.zmetadata').read_bytes())['metadata']
    def read(name, dims, units=None):
        attr, spec = meta[name + '/.zattrs'], meta[name + '/.zarray']
        require(attr['_ARRAY_DIMENSIONS'] == dims, 'unexpected axes: ' + name)
        if units:
            require(attr['units'] == units, 'unexpected units: ' + name)
        blocks = sorted([k for k in hashes if k.startswith(name + '/')],
                        key=lambda k:int(k.split('/')[1].split('.')[0]))
        size = spec['chunks'][0]
        slices = np.arange((T0-EPOCH)//HOUR, (T1-EPOCH)//HOUR + 1)
        if dims[0] == 'time':
            result = np.empty((H+1, *spec['shape'][1:]), dtype=spec['dtype'])
            seen = np.zeros(H+1, dtype=int)
        else:
            require(len(blocks) == 1, name + ' static chunks')
        codec = numcodecs.get_codec(spec['compressor'])
        for key in blocks:
            indices = list(map(int, key.split('/')[1].split('.')))
            require(len(indices) == len(dims) and not any(indices[1:]), key)
            buf = codec.decode((STORE / key).read_bytes())
            values = np.frombuffer(buf, dtype=spec['dtype']).reshape(spec['chunks'],order=spec['order'])
            if dims[0] != 'time':
                require(indices[0] == 0, key)
                result = values
                break
            offsets = slices - size * indices[0]
            hit = (offsets >= 0) & (offsets < size)
            result[hit] = values[offsets[hit]]
            seen[hit] += 1
        if dims[0] == 'time':
            require(np.all(seen == 1), name + ' missing or duplicate time')
        require(np.isfinite(result).all(), name + ' invalid data')
        return result
    time = read('time', ['time'], 'hours since 1959-01-01')
    for i, hour in enumerate(time):
        require(EPOCH + int(hour)*HOUR == T0 + i*HOUR, 'time mismatch')
    x, y = read('longitude', ['longitude']), read('latitude', ['latitude'])
    np.testing.assert_allclose(x, np.arange(NX)*1.5, atol=1e-9, rtol=0)
    np.testing.assert_allclose(y, np.linspace(-90,90,NY), atol=1e-9, rtol=0)
    dims = ['longitude','latitude']
    land = read('land_sea_mask', dims)
    fields = [read(name, ['time']+dims, unit) for name, unit in [
        ('2m_temperature','K'), ('10m_u_component_of_wind','m s**-1'),
        ('10m_v_component_of_wind','m s**-1'), ('mean_surface_sensible_heat_flux','W m**-2'),
        ('total_precipitation','m')]]
    print(f'PASS  {len(hashes)} SHA-256 checks against local manifest, {H+1} UTC samples, units and axes')
    return y, land, fields

def unpack(encoded, count):
    # Turn the published north-first, 180W-first map back into source order.
    value = np.frombuffer(base64.b64decode(encoded,validate=True), dtype='u1').reshape(count, NY, NX)
    return np.roll(value[:, ::-1, :], NX//2, axis=2).transpose(0,2,1)

def geography(y, land, maps):
    seat = unpack(maps['mask'], 1)[0]
    require(np.array_equal(np.unique(seat), np.arange(NR)), 'mask values')
    require(np.array_equal(seat < 7, land >= .5), 'land/sea mismatch')
    for x, lat, region in [(120,30,0),(15,51,1),(18,18,2),(-96,39,3),(-60,-15,4),
                           (135,-27,5),(15,-84,6),(156,30,7),(-135,15,8),
                           (-33,30,9),(75,-15,10),(90,87,11),(30,-63,12)]:
        require(seat[round(x%360/1.5),round((lat+90)/1.5)] == region, REGIONS[region])
    # Integrate each latitude band by its midpoint and exact angular width,
    # including the half-width polar caps, then normalise over the whole sphere.
    edges = np.deg2rad(np.r_[-90.,(y[1:]+y[:-1])/2,90.])
    band = np.cos((edges[1:]+edges[:-1])/2)*np.sin(np.diff(edges)/2)
    mass = np.tile(band/NX, NX)
    ids = seat.ravel()
    counts, weights = np.bincount(ids), np.bincount(ids,weights=mass)
    np.testing.assert_allclose(weights.sum(), 1., atol=1e-12, rtol=0)
    table = sorted(records('areas',NR), key=lambda z:int(z['region']))
    for i,row in enumerate(table):
        require((i,REGIONS[i],counts[i]) == (int(row['region']),row['name'],int(row['cells'])), 'area row')
    np.testing.assert_allclose(weights,[float(z['area_fraction']) for z in table], atol=1e-13, rtol=0)
    print(f'PASS  {counts.sum()} cells, 13 reference locations, land/sea mask, area sum {weights.sum():.12f}')
    return lambda a: np.bincount(ids,weights=mass*a.ravel()) / weights

def audit():
    y, land, (t,u,v,flux,p) = read_source()
    layers = json.loads((SCORE/'fields.json').read_text())
    average = geography(y,land,layers)
    require(len(layers['maps'])==3, 'weather layer count')
    maps = [unpack(z,H//6) for z in layers['maps']]
    require(1000.*p[1:].min() >= -1e-5, 'negative precipitation outside tolerance')
    print(f'INFO  {np.count_nonzero(p[1:]<0)} negative values set to 0, min {1000.*p[1:].min():.9g} mm')
    hourly = np.empty((H,NR,len(COLUMNS)), dtype=float)
    for i in range(1,H+1):
        if i%6 == 1:
            wind, water = np.zeros_like(land,dtype=float), np.zeros_like(land,dtype=float)
        T = t[i].astype(float)
        d = T - t[i-1]
        f = flux[i].astype(float)
        vel = np.sqrt(u[i].astype(float)**2 + v[i].astype(float)**2)
        mm = np.maximum(0.,p[i].astype(float)*1000.)
        wind += vel
        water += mm
        signed, absolute = average(d), average(abs(d))
        hourly[i-1] = np.array([average(T),signed,(absolute+signed)/2,(absolute-signed)/2,
                               average(vel),average(mm),average(f),
                               3600*average(np.where(d>0,abs(f),0.)),
                               3600*average(np.where(d<0,abs(f),0.)),
                               2205*average(vel**3),2_500_000*average(mm)]).T
        if i%6 == 0:
            expected = [np.clip(np.rint((T-t[i-6])*10)+120,0,240),
                        np.minimum(np.rint((wind/6)*10),250), np.minimum(np.rint(water*10),250)]
            for k, values in enumerate(expected):
                np.testing.assert_array_equal(maps[k][i//6-1],values)
    csv_hours = sorted(records('hourly',H*NR),key=lambda z:(z['end_utc'],int(z['r'])))
    for n,z in enumerate(csv_hours):
        i,r = divmod(n,NR)
        require((z['end_utc'],int(z['r']),z['region'])==(stamp(i+1),r,REGIONS[r]), 'hourly keys')
    actual = np.array([[float(z[col]) for col in COLUMNS] for z in csv_hours]).reshape(hourly.shape)
    np.testing.assert_allclose(actual,hourly,rtol=1e-11,atol=1e-10)
    print(f'PASS  {len(csv_hours)} hourly rows, {len(COLUMNS)} fields each, {3*H//6} weather maps')
    csv_windows = sorted(records('windows',H//6*NR*4),key=lambda z:z['id'])
    err = []
    for n,z in enumerate(csv_windows):
        w, rk = divmod(n, NR*4)
        r,k = divmod(rk,4)
        key = f'{w:02}-{r:02}-{k}'
        require((z['id'],int(z['w']),int(z['r']),int(z['k']),z['region'],z['phenomenon'],z['unit'])
                == (key,w,r,k,REGIONS[r],KINDS[k],UNITS[k]), 'window ID or units '+key)
        start, end = 6*w, 6*(w+1)
        s = hourly[start:end,r]
        i = int(np.argmax(s[:,2+k]))
        require((z['start_utc'],z['end_utc'],z['peak_end_utc'],int(z['peak_hour']))
                == (stamp(start),stamp(end),stamp(start+i+1),i+1), 'window time '+key)
        observed = np.array([float(z['peak']),float(z['energy_J_m2'])])
        expected = [s[i,2+k],s[:,7+k].sum()]
        np.testing.assert_allclose(observed,expected,rtol=1e-11,atol=1e-10,err_msg=key)
        err.append(abs(observed-expected))
    pmax,emax = np.max(err,axis=0)
    print(f'PASS  {len(csv_windows)} six-hour events (start, end], all peak times, max abs error {pmax:.3g} native / {emax:.3g} J m^-2')
    print(f'PASS  {stamp(0)} -> {stamp(H)}')
if __name__=='__main__':
    audit()
