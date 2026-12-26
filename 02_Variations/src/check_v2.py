"""Read-only checks for Eight Days, edition 2. Run with Python 3.12, ffmpeg, ffprobe."""
from collections import Counter
from pathlib import Path
import json, csv, sys, subprocess
import numpy as np, soundfile as sf, mido
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
score=root/'score'; audio=root/'audio'
def check(ok,issue):
    if not ok:raise ValueError(issue)
def read(name):
    with (score/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
s=json.loads((score/'performance.json').read_text())
ns=s['notes']; ev=read('events.csv')
orig={e['id']:e for e in ev if e['selected']=='1'}
changed=[n for n in ns if n['role']=='weather']
check(len(ev)==1664 and len(orig)==len(changed)==182 and {n['id'] for n in changed}==set(orig),'event identity')
theme=[n for n in ns if n['role']=='theme']
print('《八日 · 主题变奏》离线验收')
print(f"全谱 {len(ns)} 音，主题 {len(theme)} 音，气象 {len(changed)} 音，其他 {len(ns)-len(theme)-len(changed)} 音。")
for a in changed:
    e=orig[a['id']]
    check((a['w'],a['i'],a['k'],a['instrument'])==(int(e['w']),int(e['r']),int(e['k']),e['instrument']),a['id'])
err1=max(abs(a['start']-float(orig[a['id']]['onset_s'])) for a in changed)
err2=max(abs(a['dur']-float(orig[a['id']]['duration_s'])) for a in changed)
check(max(err1,err2)<5.01e-8,'event onset/duration mismatch')
print(f'通过　182 个气象音的编号、地区、现象及乐器一一对应。入点最大差 {err1:.3g} 秒，持音最大差 {err2:.3g} 秒，在 JSON 保存 7 位小数的精度内一致。')
pairs=[]
for i in range(13):
    row=sorted((a for a in changed if a['i']==i),key=lambda a:a['start'])
    pairs+=list(zip(row,row[1:]))
print(f"复算　同区相邻的 {len(pairs)} 对气象音中，同音对数从 {sum(orig[a['id']]['midi']==orig[b['id']]['midi'] for a,b in pairs)} 降到 {sum(a['m']==b['m'] for a,b in pairs)}。")
def midi_read(name,ids):
    mf=mido.MidiFile(score/name)
    check(len(mf.tracks)==len(ids)+1 and mf.type==1 and mf.ticks_per_beat==960,name)
    t=[m.tempo for m in mf.tracks[0] if m.type=='set_tempo']
    check(t==[mido.bpm2tempo(s['bpm'])],'tempo')
    tick=lambda x:round(mido.second2tick(x,mf.ticks_per_beat,t[0]))
    actual=Counter();ports=set()
    for i,tr in zip(ids,mf.tracks[1:]):
        at=0;bus=None;live={};addresses=set()
        for m in tr:
            at+=m.time
            if m.type=='midi_port':bus=m.port
            if m.type not in ('note_on','note_off'):continue
            addr=(bus,m.channel);addresses.add(addr);key=(addr,m.note)
            if m.type=='note_on' and m.velocity:
                check(key not in live,'same pitch overlap')
                live[key]=(at,m.velocity)
            else:
                start,v=live.pop(key)
                actual[(i,start,at,m.note,v)]+=1
        check(not live and len(addresses)==1 and not (addresses&ports),'end/port')
        ports.update(addresses)
    expected=Counter((n['i'],tick(n['start']),tick(n['start']+n['dur']),n['m'],n['vel']) for n in ns if n['i'] in ids)
    check(actual==expected,name)
    print(f'通过　{name}，{len(ids)} 条乐器轨，{actual.total()} 个音的音高、力度、按键及松键时刻均与 performance.json 相符。')
midi_read('八日变奏.mid',range(19))
midi_read('A_弦乐木管与钢琴.mid',range(15))
midi_read('B_铜管补充与节奏.mid',range(15,19))
def pcm(f,seconds=132):
    info=sf.info(f);check(info.subtype=='PCM_24' and info.samplerate==44100 and info.channels==2 and info.frames==seconds*44100,str(f))
    a=sf.read(f)[0]
    check(0<np.max(abs(a))<1,str(f)+' clipped or silent')
    return a
check(len(list((audio/'stems').glob('*.flac')))==19,'FLAC count')
mix=pcm(audio/'八日变奏.wav')
for i,instrument in enumerate(s['instruments']):
    mix-=pcm(audio/'stems'/f'{i+1:02}_{instrument}.flac')
peak=np.max(abs(mix));rms=np.sqrt(np.mean(mix**2))
check(peak<3e-6,'stem mismatch')
print(f'通过　19 条 44.1 kHz、24 位立体声 FLAC 逐样本求和，与母带的最大绝对差为 {peak:.3g}，残差均方根为 {20*np.log10(rms):.1f} dBFS。')
pcm(audio/'主题独奏.wav')
print('通过　合奏与主题独奏 WAV 均为 132 秒，44.1 kHz、24 位立体声。')
if (audio/'同窗对比.wav').exists():
    pcm(audio/'同窗对比.wav',33)
    print('通过　同窗对比 WAV 为 33 秒。')
for path in [audio/'八日变奏.mp3',audio/'主题独奏.mp3',root/'八日变奏.mp4']:
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams']
    check(any(s['codec_type']=='audio' for s in streams),path)
    check(all(abs(float(s['duration'])-132)<.06 for s in streams),path)
    v=[s for s in streams if s['codec_type']=='video']
    if path.suffix=='.mp4':check(v and v[0]['width']==1600 and v[0]['height']==900 and int(v[0]['nb_frames'])==3168,path)
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(path),'-f','null','-'],check=True)
    print(f"通过　{path.name} 全程解码，"+'，'.join(f"{x['codec_name']} {float(x['duration']):.3f} 秒" for x in streams)+('，1600 × 900，3168 帧。' if v else '。'))
