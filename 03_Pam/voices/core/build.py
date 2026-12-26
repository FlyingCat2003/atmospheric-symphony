"""Prepare CC0 individual orchestral notes for the 13-seat ERA5 score.

Use the existing sources.json for pinned URLs and expected upstream blob IDs.
Existing assets are retained. Run in an empty sibling directory with a copy
of build.py, measure.py and sources.json for a clean build.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
import subprocess
import sys
import time

import numpy as np
import requests
import soundfile as sf
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parent
FS = 44100


def shorten_attack(a):
    """Shorten very gradual bowed attacks; preserve a lead-in and fade."""
    step = 441
    rms = np.sqrt(np.mean(a[:len(a)//step*step].reshape(-1,step)**2, axis=1))
    start = max(0, int(np.argmax(rms > .20*rms.max()))*step - 5*step)
    if start:
        a = a[start:].copy()
        a[:1102] *= np.sin(np.linspace(0,np.pi/2,1102))**2
    return a


def render(raw, region, out):
    y, sr = sf.read(io.BytesIO(raw), always_2d=True)
    a = resample_poly(y.mean(axis=1), FS, sr)
    z = 220
    env = np.sqrt(np.mean(a[:len(a)//z*z].reshape(-1,z)**2, axis=1))
    start = max(0, int(np.argmax(env > 0.05*np.max(env)))*z - 3*z)
    a = a[start:start + FS*5]
    a[:80] *= np.linspace(0,1,80)
    a[-1200:] *= np.linspace(1,0,1200)
    if region in (0,1,4,6):
        temp = io.BytesIO()
        sf.write(temp, a, FS, format='WAV', subtype='PCM_24')
        temp.seek(0)
        a = shorten_attack(sf.read(temp)[0])
    sf.write(out, a, FS, subtype='PCM_24')


def download(s):
    out = ROOT / s['file']
    if out.is_file():
        return
    for j in range(4):
        try:
            resp = requests.get(s['source'], timeout=45)
            resp.raise_for_status()
            b = resp.content
            tag = b'blob ' + str(len(b)).encode() + b'\0'
            if hashlib.sha1(tag+b).hexdigest() != s['blob']:
                raise ValueError('unexpected upstream blob ID')
            render(b, s['region'], out)
            print('OK', s['file'], flush=True)
            return
        except (requests.RequestException, ValueError):
            if j==3:
                raise
            time.sleep(2+j)


if __name__=='__main__':
    sources = json.loads((ROOT/'sources.json').read_text())
    with ThreadPoolExecutor(6) as e:
        list(e.map(download,sources))
    subprocess.run([sys.executable,str(ROOT/'measure.py'),'--write'],check=True)
