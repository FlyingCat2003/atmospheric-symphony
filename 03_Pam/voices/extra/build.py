"""Download CC0 VSCO 2 CE individual tones listed in sources.json and render WAV."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib,io,json,subprocess,sys,time

import numpy as np
import requests,soundfile as sf
from scipy.signal import resample_poly

ROOT=Path(__file__).resolve().parent
FS=44100

def render(raw,r,fn):
    x,sr=sf.read(io.BytesIO(raw),always_2d=True)
    y=resample_poly(x.mean(axis=1),FS,sr)
    step=220
    rms=np.mean(y[:len(y)//step*step].reshape(-1,step)**2,axis=1)**.5
    blown=r in (14,15,16)
    idx=np.argmax(rms>rms.max()*(.16 if blown else .03))
    start=max(0,int(idx-(9 if blown else 2))*step)
    z=y[start:start+FS*(7 if r==13 else 5)].copy()
    fade=661 if blown else 80
    z[:fade]*=np.sin(np.linspace(0,np.pi/2,fade))**2
    fade=min(len(z)//6,3600)
    z[-fade:]*=np.cos(np.linspace(0,np.pi/2,fade))**2
    sf.write(fn,z,FS,subtype='PCM_24')

def obtain(rec):
    dest=ROOT/rec['file']
    if dest.is_file():return
    for k in range(5):
        try:
            resp=requests.get(rec['source'],timeout=75)
            resp.raise_for_status()
            raw=resp.content
            if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=rec['blob']:
                raise ValueError('wrong upstream Git blob')
            render(raw,rec['region'],dest)
            print('OK',dest.name,flush=True)
            break
        except (requests.RequestException,ValueError) as e:
            if k==4:raise
            print('RETRY',dest.name,e,flush=True);time.sleep(k+1)

if __name__=='__main__':
    recs=json.loads((ROOT/'sources.json').read_text())
    with ThreadPoolExecutor(6) as ex:list(ex.map(obtain,recs))
    if '--download' not in sys.argv:
        subprocess.run([sys.executable,str(ROOT/'measure.py'),'--write'],check=True)
