"""Estimate the real sounding pitch around spectrally verified candidates."""
from pathlib import Path
import json, sys
import numpy as np
import soundfile as sf

ROOT=Path(__file__).resolve().parent
# Initial estimates after harmonic inspection, A4=440 Hz, middle C=60.
A={
 13:[31,36,43,48,55,60,67,72,79,84,91],
 14:[79,84,91,96,103],
 15:[53,57,63,67,70,74],
 16:[29,34,39,41,46,50],
 17:[41.5,46.9,49.5,52.4,54.5],
 18:[52,55,59,62,69,76]
}
def inspect(y,sr,r,note):
    begin,end={13:(.03,1.00),17:(.035,.79),18:(.02,.28)}.get(r,(.18,1.7))
    y=y[int(sr*begin):int(sr*end)]
    n=2**18
    x=np.abs(np.fft.rfft(y*np.hanning(len(y)),n))**2
    f=440*2**((note-69)/12)
    # Fewer partials for stretched piano strings. Timpani are inharmonic;
    # align their lowest prominent ringing mode rather than the strongest partial.
    nh={13: (4 if note<=50 else 2),17:1,18:2}.get(r,7)
    offsets=[]; weights=[]
    for h in range(1,nh+1):
        c=f*h*n/sr
        if f*h>9200:break
        a=np.arange(int(c*.972),int(c*1.028)+1)
        xf=x[a]
        offsets.append(12*np.log2(np.average(a,weights=xf)/c))
        weights.append(np.sqrt(xf.sum())/(h**.5))
    return float(note+np.average(offsets,weights=weights))

if __name__=='__main__':
    sources=json.loads((ROOT/'sources.json').read_text())
    idx={r:0 for r in A}
    bank=[]
    for rec in sources:
        r=rec['region']
        n=A[r][idx[r]];idx[r]+=1
        y,sr=sf.read(ROOT/rec['file'])
        assert sr==44100 and y.ndim==1 and .0001<np.max(np.abs(y))<1
        pitch=inspect(y,sr,r,n)
        assert abs(pitch-n)<.3
        z=y[:len(y)//441*441].reshape(-1,441)
        rms=np.mean(z*z,axis=1)**.5
        onset=int(np.argmax(rms>.2*rms.max())*10)
        assert onset<=80
        bank.append(dict(region=r,midi=round(pitch,4),file=rec['file'],source=rec['source']))
        print(f"{rec['file']:15} {pitch:7.3f} onset20 = {onset} ms")
    assert all(idx[r]==len(A[r]) for r in A)
    if '--write' in sys.argv:
        (ROOT/'bank.json').write_text(json.dumps(bank,indent=2)+'\n')
