"""Render the MIDI-equivalent performance from the original event list.
44.1 kHz, 24-bit PCM. Stems are wet, time-aligned, pre-master-gain only.
"""
from pathlib import Path
import numpy as np
import json,subprocess,shutil
import soundfile as sf
from scipy.signal import butter,sosfilt,oaconvolve,resample_poly
from functools import lru_cache
from fetch import ROOT
S=44100
LEN=132
A=ROOT/'audio'
V=ROOT/'voices'
score=json.loads((ROOT/'score/score.json').read_text())
bank=json.loads((V/'bank.json').read_text())
# Relative compensations after normalizing the loudest 100 ms RMS of each sample.
gain=np.array([.66,.80,1.15,.88,1.06,.51,1.08,1.40,.66,.72,.93,.36,.78])
@lru_cache(None)
def raw(name):
    a,sr=sf.read(V/name)
    assert sr==S
    return sosfilt(butter(2,33,'highpass',fs=S,output='sos'),a)
@lru_cache(120)
def instrument(r,m):
    rec=min((b for b in bank if b['region']==r),key=lambda b:abs(b['midi']-m))
    ratio=2**((rec['midi']-m)/12)
    a=resample_poly(raw(rec['file']),round(ratio*2400),2400)
    top=np.sqrt(np.mean(a[:(len(a)//4410)*4410].reshape(-1,4410)**2,axis=1))
    return a/max(np.max(top),.00001)
def voice(a):
    r=a['r'];percussive=r in (2,7,11)
    rel=.17 if percussive else (.32 if a['dur']>.55 else .145)
    d=a['dur']; dur=d+rel
    y=instrument(r,a['m'])[:round(S*dur)].copy()
    t=np.arange(len(y))/S
    # Trim the slow onset of very short graces via a gentle gain envelope only.
    attack=.002 if percussive else min(d*.28,.08 if r in (0,1,4,6) else .044)
    env=np.sin(np.minimum(1,t/attack)*np.pi/2)**2
    env*=np.sin(np.clip((t[-1]-t)/rel,0,1)*np.pi/2)**2
    if not percussive:
        z=np.minimum(t/d,1)
        if a['role']=='main':
            if a['k']==2:env*=.57+.56*np.sin(np.pi*z)**1.5
            if a['k']==0:env*=.69+.42*z
            if a['k']==1:env*=1.06-.36*z
            if a['k']==3:env*=.75+.32*np.exp(-3*z)
        if a['role']=='pedal':env*=.82
    return y*env*(a['vel']/85)**1.65*gain[r]
def impulse(ch):
    rng=np.random.default_rng(80109+ch)
    t=np.arange(round(3.7*S))/S
    x=rng.standard_normal(len(t))*np.exp(-t*2.35)*np.clip((t-.025)/.09,0,1)
    x=sosfilt(butter(2,[145,5500],'bandpass',fs=S,output='sos'),x)
    x=x/np.linalg.norm(x)*.20
    for ms,v in zip([23,39,48,71,87,97],[.095,-.085,.064,.05,-.045,.04]):
        x[round((ms+ch*(ms%7))*S/1000)]+=v
    return x.astype('float32')
def main():
    (A/'stems').mkdir(parents=True,exist_ok=True)
    ir=[impulse(i) for i in range(2)]
    tot=LEN*S
    mix=np.zeros((tot,2),np.float32)
    stems=[]
    for r,p in enumerate(score['pans']):
        dry=np.zeros(tot,np.float32)
        for a in score['notes']:
            if a['r']!=r:continue
            buf=voice(a);i=round(a['start']*S)
            dry[i:i+len(buf)]+=buf
        theta=(p+1)*np.pi/4
        stereo=np.stack([dry*g+oaconvolve(dry,ir[i])[:tot]*.65 for i,g in enumerate((np.cos(theta),np.sin(theta)))],axis=1)
        stereo[-S:]*=np.linspace(1,0,S)[:,None]
        path=A/'stems'/f"{r+1:02d}_{score['regions'][r]}_{score['inst'][r]}.wav"
        stems.append(path);mix+=stereo
        sf.write(path,stereo,S,subtype='FLOAT')
        print(path.name,'RMS dB',round(20*np.log10(np.mean(stereo**2)**.5),1),flush=True)
    # A single static gain on all exported tracks; no compressor alters weather dynamics.
    peak=max(abs(resample_poly(mix[:,i],4,1)).max() for i in range(2))
    scale=10**(-1.9/20)/peak
    for path in stems:
        stem=sf.read(path,dtype='float32')[0]
        assert abs(stem).max()*scale<1
        sf.write(path,stem*scale,S,subtype='PCM_24')
    sf.write(A/'八日.wav',mix*scale,S,subtype='PCM_24')
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(A/'八日.wav'),'-c:a','libmp3lame','-b:a','256k','-metadata','title=八日 · 大气交响曲','-metadata','comment=Contains modified Copernicus Climate Change Service information 2021. Neither the European Commission nor ECMWF is responsible for use of this information.',str(A/'八日.mp3')],check=True)
    print('mix scale',scale)
if __name__=='__main__':main()
