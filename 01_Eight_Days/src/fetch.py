"""Fetch the exact public, hourly WeatherBench 2 / ERA5 chunks. No credentials."""
from pathlib import Path
import datetime as dt, json, hashlib, concurrent.futures, subprocess
import numpy as np
import numcodecs
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'data'
RAW=D/'zarr'
BASE='https://storage.googleapis.com/weatherbench2/datasets/era5/1959-2023_01_10-1h-240x121_equiangular_with_poles_conservative.zarr'
START=dt.datetime(2021,7,17)
HOURS=192
V={'t':'2m_temperature','u':'10m_u_component_of_wind','v':'10m_v_component_of_wind','h':'mean_surface_sensible_heat_flux','p':'total_precipitation','lsm':'land_sea_mask','lon':'longitude','lat':'latitude','time':'time'}
def download(key):
    f=RAW/key
    if not f.exists():
        f.parent.mkdir(parents=True,exist_ok=True)
        tmp=f.with_suffix(f.suffix+'.part')
        subprocess.run(['curl','-fsSL','--connect-timeout','15','--retry','4','--retry-all-errors','--max-time','360',BASE+'/'+key,'-o',str(tmp)],check=True)
        tmp.replace(f)
        print(key,f.stat().st_size,flush=True)
    return f
def load():
    z=json.loads(download('.zmetadata').read_bytes())['metadata']
    assert z['time/.zattrs']['units']=='hours since 1959-01-01'
    h0=int((START-dt.datetime(1959,1,1)).total_seconds()/3600)
    wanted={}
    for code,n in V.items():
        a=z[n+'/.zarray']
        c=a['chunks'][0]
        if code in ('lon','lat','lsm'):
            keys=[n+'/'+'0' + '.0'*(len(a['shape'])-1)]
        else:
            keys=[n+'/'+str(i)+'.0'*(len(a['shape'])-1) for i in range(h0//c,(h0+HOURS)//c+1)]
        wanted[code]=keys
    files=['.zmetadata']+sum(wanted.values(),[])
    with concurrent.futures.ThreadPoolExecutor(7) as ex:
        list(ex.map(download,files))
    def read(code):
        a=z[V[code]+'/.zarray']
        dec=numcodecs.get_codec(a['compressor'])
        arrays=[np.frombuffer(dec.decode((RAW/key).read_bytes()),dtype=a['dtype']).reshape(a['chunks']) for key in wanted[code]]
        if code in ('lon','lat','lsm'): return arrays[0]
        idx=h0%a['chunks'][0]
        return np.concatenate(arrays)[idx:idx+HOURS+1]
    o={k:read(k) for k in V}
    assert np.array_equal(o['time'],np.arange(h0,h0+HOURS+1))
    for k,v in o.items():
        assert np.isfinite(v).all(),(k,'missing data')
    return o,files
if __name__=='__main__':
    result,files=load()
    for k,v in result.items():print(k,v.shape,v.min(),v.mean(),v.max())
    meta=dict(base=BASE,first_utc=START.isoformat()+'Z',hours=HOURS,sha256={f:hashlib.sha256((RAW/f).read_bytes()).hexdigest() for f in files})
    (D/'manifest.json').write_text(json.dumps(meta,indent=2))
