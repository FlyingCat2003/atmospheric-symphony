"""Estimate fundamental pitches around spectrally checked candidate notes. C4=60."""
import json
from pathlib import Path
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent
# Concert pitch initial integer candidates for the ordered source list.
CANDIDATES = [
 [62,66,72,76,79],
 [52,59,65,69,72],
 [55,59,65,72,79],
 [43,50,53,57,60],
 [40,47,50,57,60],
 [62,65,70,74,77],
 [30,34,38,42,45],
 [52,59,62,69,79],
 [64,69,72,76,84],
 [53,58,62,65,70],
 [41,45,48,55,60],
 [79,84,91,96,103],
 [37,41,46,50,53]
]

def analyze(a, sr, note, r):
    # Use early decay for plucked/struck tones, settled attack for winds and bows.
    perc = r in [2,7,11]
    loc = (.03, .48) if perc else (.15, 1.65)
    x = a[int(sr*loc[0]):int(sr*loc[1])]
    n = 2**18
    p = np.abs(np.fft.rfft(x * np.hanning(len(x)), n)) ** 2
    f0 = 440 * 2**((note-69)/12)
    out = []
    for k in range(1, 2 if perc else 9):
        center = f0 * k
        if center>9000:
            break
        J = np.arange(int(center*.968*n/sr), int(center*1.032*n/sr)+1)
        power = p[J]
        # Weighted local centroid per harmonic, then amplitude weighted average.
        offset = 12*np.log2(np.average(J,weights=power)*sr/n/center)
        out.append((offset,np.sqrt(np.sum(power)),np.sqrt(power.max()/p.max())))
    offset = np.average([z[0] for z in out],weights=[z[1] for z in out])
    return note + offset, max(z[2] for z in out)

if __name__ == '__main__':
    import sys
    inputs=json.loads((ROOT/'sources.json').read_text())
    idx=[0]*13; bank=[]
    for s in inputs:
        r = s['region']
        note=CANDIDATES[r][idx[r]]
        idx[r]+=1
        fn = ROOT/s['file']
        if not fn.exists():
            continue
        a,f=sf.read(fn)
        pitch,conf=analyze(a,f,note,r)
        item=dict(region=r,midi=round(float(pitch),4),file=s['file'],source=s['source'])
        bank.append(item)
        y=a[:len(a)//441*441].reshape(-1,441)
        rms=np.sqrt(np.mean(y*y,axis=1))
        db=lambda x:20*np.log10(x+1e-10)
        print(f"{s['file']:12} {pitch:6.2f}  strength {conf:.2f}  attack {np.argmax(rms>.20*rms.max())*10:3} ms  level {db(rms.max()):4.0f} dB   2s {db(np.mean(rms[185:215])/rms.max()):4.0f}")
    if '--write' in sys.argv:
        assert len(bank)==len(inputs)
        (ROOT/'bank.json').write_text(json.dumps(bank,indent=2)+'\n')
