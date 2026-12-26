"""Orchestral sampler and MIDI exporter for the two original weather scores."""
from pathlib import Path
import json, subprocess, csv, math
import numpy as np, soundfile as sf, mido
from scipy.signal import butter,sosfilt,oaconvolve,resample_poly
from functools import lru_cache
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'score'; A=ROOT/'audio'; V=ROOT/'voices'
INST=['小提琴','中提琴','马林巴','圆号','大提琴','双簧管','低音提琴','竖琴','长笛','单簧管','巴松','钟琴','长号','钢琴','短笛','小号','大号','定音鼓','弦乐拨奏']
EN=['Violins','Violas','Marimba','Horn','Celli','Oboe','Contrabass','Harp','Flute','Clarinet','Bassoon','Glockenspiel','Trombone','Piano','Piccolo','Trumpet','Tuba','Timpani','Pizzicato']
GM=[40,41,12,60,42,68,43,46,73,71,70,9,57,0,72,56,58,47,45]
PAN=[-.51,-.36,.57,-.42,.37,.24,.47,-.68,-.22,.09,.27,.68,.18,-.035,-.32,.28,.15,-.20,-.18]
GAIN=[.69,.82,1.05,.96,1.05,.56,1.19,1.27,.75,.76,1.00,.43,.76,1.43,.39,.62,1.12,1.45,1.04]
PERC=(2,7,11,13,17,18)
S=44100
def name(m):return 'C C# D Eb E F F# G Ab A Bb B'.split()[m%12]+str(m//12-1)
def closest(m,chord,lo,hi):
    return min((n for n in range(lo,hi+1) if n%12 in {x%12 for x in chord}),key=lambda n:abs(n-m))
def table(file,rows):
    with open(OUT/file,'w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for a in rows for k in a)));w.writeheader();w.writerows(rows)
def export(score,base,bpm=90,signature=(6,8),key='Dm',port=False):
    ns=score['notes'];ns.sort(key=lambda a:(a['start'],a['i'],a['m']))
    slot={}
    for a in ns:
        a['start']=round(float(a['start']),7);a['dur']=round(float(a['dur']),7)
        k=(a['i'],a['m'])
        if k in slot:
            p=slot[k];dt=a['start']-p['start']
            if dt<p['dur']+.002:
                if 'weather' in (a['role'],p['role']):raise ValueError((p,a))
                assert dt>.04,(p,a)
                p['dur']=round(dt-.006,7)
        slot[k]=a
        a['instrument']=INST[a['i']];a['pitch']=name(a['m'])
        assert 0<a['vel']<128 and 0<a['dur'] and 0<=a['start']<score['length']
    score.update(instruments=INST,pans=PAN,bpm=bpm,signature=list(signature))
    (OUT/'performance.json').write_text(json.dumps(score,ensure_ascii=False,separators=(',',':')))
    table('notes.csv',ns)
    for subset,label in [(list(range(19)),base),([i for i in range(15)],'A_弦乐木管与钢琴'),([15,16,17,18],'B_铜管补充与节奏')]:
        mf=mido.MidiFile(type=1,ticks_per_beat=960)
        ctl=mf.add_track('Weather | %g bpm'%bpm)
        tempo=mido.bpm2tempo(bpm)
        ctl.append(mido.MetaMessage('set_tempo',tempo=tempo));ctl.append(mido.MetaMessage('key_signature',key=key))
        ctl.append(mido.MetaMessage('time_signature',numerator=signature[0],denominator=signature[1]))
        tick=lambda x:round(x*960*1000000/tempo)
        last=0
        for m in score['markers']:
            t=tick(m[0]);ctl.append(mido.MetaMessage('marker',text=m[1],time=t-last));last=t
        for i in subset:
            tr=mf.add_track('%02d '%(i+1)+EN[i]);bus=i//15;num=i%15;ch=num+(num>=9)
            tr.append(mido.MetaMessage('midi_port',port=bus if len(subset)>15 else 0))
            tr.append(mido.Message('program_change',channel=ch,program=GM[i]))
            tr.append(mido.Message('control_change',channel=ch,control=10,value=round(64+63*PAN[i])))
            buf=[];last=0
            for a in ns:
                if a['i']==i:
                    start=tick(a['start']);end=tick(a['start']+a['dur'])
                    buf.extend([(start,1,a['m'],a['vel']),(end,0,a['m'],0)])
            for t,on,n,v in sorted(buf):
                tr.append(mido.Message('note_on' if on else 'note_off',channel=ch,note=n,velocity=v,time=t-last));last=t
        mf.save(OUT/(label+'.mid'))
    print('score',len(ns),'notes',len({n['i'] for n in ns}),'instruments')
@lru_cache(None)
def samples(i):
    d=V/('core' if i<=12 else 'extra')
    return [(a['midi'],d/a['file']) for a in json.loads((d/'bank.json').read_text()) if a['region']==i]
@lru_cache(None)
def raw(f):
    a,sr=sf.read(f)
    if a.ndim>1:a=a.mean(axis=1)
    if sr!=S:a=resample_poly(a,S,sr)
    return sosfilt(butter(2,29,'highpass',fs=S,output='sos'),a)
@lru_cache(160)
def instrument(i,m):
    freq,f=min(samples(i),key=lambda a:abs(a[0]-m))
    r=2**((freq-m)/12);a=resample_poly(raw(f),round(1600*r),1600)
    env=np.sqrt(np.mean(a[:len(a)//3528*3528].reshape(-1,3528)**2,axis=1))
    return (a/max(.00001,np.max(env))).astype('float32')
def sound(a):
    i=a['i'];d=a['dur'];per=i in PERC;role=a['role']
    tail=(.38 if i==13 else .24) if per else min(.32,d*.4)
    y=instrument(i,a['m'])[:round((d+tail)*S)].copy()
    t=np.arange(len(y),dtype='float32')/S
    attack=.001 if per else min(d*.16,.063 if i in (0,1,4,6) else .039)
    env=np.sin(np.minimum(1,t/attack)*np.pi/2)**2
    env*=np.sin(np.clip((t[-1]-t)/tail,0,1)*np.pi/2)**2
    if not per:
        z=np.minimum(t/d,1)
        env*=.79+.24*np.sin(np.pi*z)
        if role=='weather' and a.get('k')==2:env*=.55+.57*np.sin(np.pi*z)**2
        if role=='weather' and a.get('k')==0:env*=.67+.45*z
        if role=='weather' and a.get('k')==1:env*=1.12-.48*z
    return y*env*(a['vel']/80.)**1.67*GAIN[i]
def ir(ch):
    rng=np.random.default_rng(55139+ch)
    t=np.arange(round(3.9*S))/S
    h=rng.standard_normal(len(t))*np.exp(-t*2.13)*np.clip((t-.02)/.058,0,1)
    h=sosfilt(butter(2,[125,7000],'bandpass',fs=S,output='sos'),h)
    h=h/np.linalg.norm(h)*.235
    for ms,v in [(19,.075),(31,-.08),(42,.086),(59,.076),(81,-.072),(92,.045)]:h[round((ms+ch*(ms%7))*S/1000)]+=v
    return h.astype('float32')
def encode(f,target):
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(f),'-c:a','libmp3lame','-b:a','256k',str(target)],check=True)
def render(score,base):
    (A/'stems').mkdir(exist_ok=True,parents=True)
    N=round(score['length']*S);wet=[ir(0),ir(1)];mix=np.zeros((N,2),np.float32);theme=np.zeros_like(mix)
    stems=[]
    def room(x,pan):
        theta=(pan+1)*np.pi/4
        return np.stack([x*g+oaconvolve(x,wet[j])[:N]*.76 for j,g in enumerate((np.cos(theta),np.sin(theta)))],axis=1).astype('float32')
    for i,ins in enumerate(INST):
        stem=A/'stems'/('%02d_'%(i+1)+ins+'.flac')
        mono=np.zeros(N,np.float32);solo=np.zeros_like(mono)
        for a in score['notes']:
            if a['i']!=i:continue
            x=sound(a);st=int(round(a['start']*S));mono[st:st+len(x)]+=x
            if a['role']=='theme':solo[st:st+len(x)]+=x
        if not np.any(mono):continue
        if np.any(solo):theme+=room(solo,PAN[i])
        part=room(mono,PAN[i]);part[-S:]*=np.linspace(1,0,S)[:,None]
        mix+=part;stems.append(stem)
        sf.write(stem.with_suffix('.tmpwav'),part,S,format='WAV',subtype='FLOAT')
    # Shared, slowly varying level compensation for orchestral peaks, identical on all stems.
    peak=np.max(abs(mix),axis=1)
    from scipy.ndimage import maximum_filter1d,uniform_filter1d
    guide=maximum_filter1d(peak,size=round(.25*S))
    gain=np.minimum(1,(np.quantile(peak,.992)/np.maximum(guide,1.e-6))**.58)
    gain=uniform_filter1d(gain,size=round(S*.19))
    mix*=gain[:,None]
    gain0=.793/max(abs(resample_poly(mix[:,j],4,1)).max() for j in range(2))
    mix*=gain0
    for st in stems:
        f=st.with_suffix('.tmpwav');v=sf.read(f,dtype='float32')[0]*(gain*gain0)[:,None]
        assert np.max(abs(v))<1
        sf.write(st,v,S,subtype='PCM_24');f.unlink()
    sf.write(A/(base+'.wav'),mix,S,subtype='PCM_24');encode(A/(base+'.wav'),A/(base+'.mp3'))
    theme*=gain[:,None];theme*=.75/np.max(abs(theme))
    sf.write(A/'主题独奏.wav',theme,S,subtype='PCM_24');encode(A/'主题独奏.wav',A/'主题独奏.mp3')
    print('rendered',base,len(stems),'stems')
