"""Concert edition. Keep sibling 02 and 03 projects intact. Python 3.12, UTF-8."""
import json, sys, importlib.util, math, subprocess, tempfile
from pathlib import Path
import numpy as np
from scipy.signal import oaconvolve, resample_poly, butter, sosfilt
import soundfile as sf
HERE=Path(__file__).resolve().parent
# End points in seconds, level relative to the original playing velocity in dB.
CURVES={
'pam':[(0,-7.4),(7,-7.1),(18,-3.4),(29,-7.7),(32,-6.4),(44,-3.3),(51,-6.3),(56,-3.1),(63,-6.4),(69,-2.9),(75,-.8),(81,-5.3),(85,-5.3),(91,-4),(95.8,-2.8),(99,-.9),(104,.45),(107.7,-.3),(108,-1.2),(112,-5.8),(118,-3.3),(125,-5.5),(131,-8),(132,-4.5),(139,-3.6),(146,-5.9),(152,-3.1),(158,-.4),(163,-1.5),(169,-4.5),(174,-3.1),(181,-6.7),(190,-8.3),(196,-9.4),(203,-12.5)],
'variations':[(0,-9.4),(5,-7.8),(11,-5.9),(15.8,-8),(20,-4.1),(24,-2.4),(31.6,-7.2),(36,-4.3),(43,-1.9),(47.8,-3.6),(51,-2.5),(57,-5.2),(63,-8.7),(66,-6),(72,-4.2),(76,-2.7),(79.7,-3.9),(83,-1.2),(89,.9),(91.7,-1.5),(95.8,-9.1),(99,-8.1),(104,-5.9),(110,-3.8),(114,-2.6),(119,-5.5),(124,-10.4),(127.8,-14)]}
def source(key):
    pam=key=='pam'
    root=next(HERE.parent.glob('03_*' if pam else '02_*'))
    base='帕姆' if pam else '八日变奏'
    spec=importlib.util.spec_from_file_location('orchestra',root/'src/orchestra.py')
    o=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(o)
    o.OUT=HERE/base/'score'
    o.A=HERE/base/'audio'
    return o,root,base
def concert(key):
    pam=key=='pam'
    o,root,base=source(key)
    for d in [o.OUT,o.A/'stems']:d.mkdir(parents=True,exist_ok=True)
    s=json.loads((root/'score/performance.json').read_text(encoding='utf8'))
    sec,dbs=zip(*CURVES[key])
    main=lambda t:float(np.interp(t,sec,dbs))
    begin,end=(78,102) if pam else (64,88)
    s['edition']='演奏修订'
    s['dynamic_dB']=CURVES[key]
    s['dynamic_parameters']='vel_input = original MIDI velocity, vel = concert velocity. Audio uses extra envelopes and timbre.'
    for a in s['notes']:
        i,t,d,r=a['i'],a['start'],a['dur'],a['role']
        # Maintain a foreground even when the whole group plays pianissimo.
        depth=min(1,max(0,-main(t)/7))
        extra=0
        if r=='theme':extra=.65*depth
        elif r in ('piano','ostinato','pulse'):extra=-.85-2.7*depth
        elif r in ('reinforce','brass','gust'):extra=-3.4*depth
        elif r=='weather':extra=-.55*depth
        else:extra=-1.4*depth
        # The reeds and bow lead the rise. Brass and percussion retain headroom until later.
        delay=1 if i in [3,12,15,16,17] else .56 if i in [8,5,9,10,14] else 0
        if begin<=t<end:
            rise=(t-begin)/(end-begin)
            extra-=delay*3.7*(1-rise**2.6)
        if pam and 112<=t<132 and i in [3,12,15,16,17]:extra-=2.3
        if i==13 and r=='theme' and t<16:extra-=1.2 if not pam else .4
        # Two- or four-bar breath, with a lightly stressed pickup and tapered last beat.
        phase=(t%8)/8
        extra+=float(np.interp(phase,[0,.18,.52,.78,.97,1],[-.32,.17,.83,.04,-1.47,-.32]))*(1 if r=='theme' else .66)
        if r in ('pulse','ostinato','piano') and t%1>.42:extra-=1.15
        level=main(t)+extra
        a['vel_input']=a['vel']
        a['vel']=int(np.clip(round(a['vel']*10**(level/(20*1.67))),1,127))
        # The high register keeps its direct sound even when playing softly.
        a['soft_mix']=round(.34*min(1,max(0,-level/9)),5)
        a['swell_dB']=round(min(2.6,d*1.85)*(1-.2*depth),4) if i not in o.PERC else 0
        a['slope_dB']=round(float(np.clip(main(t+d)-main(t),-3,3)),4) if i not in o.PERC else 0
    o.export(s,base+'_演奏版',bpm=s['bpm'],signature=s['signature'],key='Em' if pam else 'Dm')
    def play(a):
        x=o.sound(a)
        if a['swell_dB']:
            z=np.minimum(np.arange(len(x),dtype='float32')/(a['dur']*o.S),1)
            peak=.61 if a['slope_dB']>0 else .42
            e=np.interp(z,[0,peak,1],[-.62,.3,-.91])*a['swell_dB']+z*a['slope_dB']
            x*=10**(e/20)
        if a['soft_mix']>.001:
            c=a['soft_mix']
            cutoff=min(7800,1700+1.6*440*2**((a['m']-69)/12))
            mellow=sosfilt(butter(1,cutoff,fs=o.S,output='sos'),x)
            x[:]=x*(1-c)+mellow*c
        return x
    N=round(s['length']*o.S)
    wet=[o.ir(j) for j in range(2)]
    mix=np.zeros((N,2),'float32')
    # Temporary float stems keep the summation exact until final gain is known.
    with tempfile.TemporaryDirectory() as temp:
        stems=[]
        for i,inst in enumerate(o.INST):
            mono=np.zeros(N,'float32')
            for a in s['notes']:
                if a['i']!=i:continue
                x=play(a)
                st=round(o.S*a['start'])
                mono[st:st+len(x)]+=x
            angle=(o.PAN[i]+1)*math.pi/4
            part=np.stack([mono*g+oaconvolve(mono,wet[j])[:N]*.76 for j,g in enumerate((math.cos(angle),math.sin(angle)))],axis=1)
            part[-o.S:]*=np.linspace(1,0,o.S)[:,None]
            mix+=part
            tmp=Path(temp)/('%02d.wav'%i)
            sf.write(tmp,part,o.S,subtype='FLOAT')
            stems.append((tmp,o.A/'stems'/('%02d_%s.flac'%(i+1,inst))))
            print(key,i+1,inst,flush=True)
        # A single constant for all instruments and all frames. No gain riding or limiter.
        scale=.793/max(abs(resample_poly(mix[:,j],4,1)).max() for j in range(2))
        mix*=scale
        for tmp,target in stems:
            v=sf.read(tmp,dtype='float32')[0]*scale
            assert abs(v).max()<1
            sf.write(target,v,o.S,subtype='PCM_24')
        wav=o.A/(base+'_演奏版.wav')
        sf.write(wav,mix,o.S,subtype='PCM_24')
        o.encode(wav,HERE/(base+'_演奏版.mp3'))
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(root/(base+'.mp4')),'-i',str(wav),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',str(HERE/(base+'_演奏版.mp4'))],check=True)
    print('Finished',base,'gain',scale)
if __name__=='__main__':
    for name in sys.argv[1:] or CURVES:concert(name)
