"""Cross-check the exported MIDI files, normalized data, stem sum, sample rates, film, and audio."""
from fetch import ROOT
import mido, json, numpy as np, soundfile as sf, subprocess
from pathlib import Path
from collections import Counter, defaultdict
from math import floor,log1p
S=ROOT/'score'; A=ROOT/'audio'
q=json.loads((S/'score.json').read_text())
ev=q['events'];notes=q['notes']
def audit_score(f):
    mid=mido.MidiFile(S/f)
    assert len(mid.tracks)==14 and mid.ticks_per_beat==960
    keys=Counter()
    for r,tr in enumerate(mid.tracks[1:]):
        ticks=0;live={}
        for x in tr:
            ticks+=x.time
            if x.type=='note_on':
                assert x.note not in live
                live[x.note]=(ticks,x.velocity)
            if x.type=='note_off':
                t,v=live.pop(x.note);keys[r,t,ticks-t,x.note,v]+=1
        assert not live
    return keys
assert audit_score('八日.mid')==Counter((a['r'],round(1920*a['start']),round(1920*a['dur']),a['m'],a['vel']) for a in notes)
assert audit_score('数据全谱.mid')==Counter((a['r'],7680*(a['w']+32*a['k']),round(1920*a['duration_s']),a['midi'],74) for a in ev)
assert len(ev)==1664 and len(set(e['id'] for e in ev))==1664
assert len(notes)==454 and len({x['r'] for x in notes})==13
for r in range(13):
    for k in range(4):
        col=[a for a in ev if a['r']==r and a['k']==k]
        E=np.array([a['energy_J_m2'] for a in col]);L=np.log1p(E/np.median(E));P=np.array([a['peak'] for a in col])
        assert len(col)==32 and min(E)>0
        for i,a in enumerate(col):
            assert abs(a['duration_s']-(.5+2.5*(L[i]-min(L))/np.ptp(L)))<=.50001/1920
            assert abs(a['y']-(P[i]-min(P))/np.ptp(P))<1e-9
            pair=[n for n in notes if n['role']=='main' and n['id']==a['id']]
            assert len(pair)==a['selected']
            if pair:assert (pair[0]['m'],pair[0]['start'],pair[0]['dur'])==(a['midi'],a['onset_s'],a['duration_s'])
        assert min(np.diff([a['midi'] for a in sorted(col,key=lambda z:z['peak'])]))>=0
print('PASS  52 monotone calibrations, MIDI note-on/off/velocity/timing, all performance anchors')
def wav(f):
    assert sf.info(f).subtype=='PCM_24'
    a,sr=sf.read(f)
    assert a.shape==(132*44100,2) and sr==44100 and 0<abs(a).max()<1
    return a
mix=wav(A/'八日.wav')
stems=sorted((A/'stems').glob('*.wav'))
assert len(stems)==13
diff=abs(mix-sum(wav(i) for i in stems)).max()
assert diff<2e-6
print('PASS  13 stereo stems at 44100 Hz, 24-bit; max absolute difference to mix',diff)
for path in [A/'八日.mp3',ROOT/'八日.mp4']:
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams']
    assert any(s['codec_type']=='audio' for s in streams)
    assert all(abs(float(s['duration'])-132)<.06 for s in streams)
    if path.suffix=='.mp4':assert streams[0]['width']==1600 and streams[0]['height']==900 and int(streams[0]['nb_frames'])==3168
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(path),'-f','null','-'],check=True)
    print('PASS  decode',path.name)
