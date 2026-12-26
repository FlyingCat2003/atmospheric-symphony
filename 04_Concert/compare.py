"""Matched programme loudness for A/B, segment statistics and independent score checks."""
from perform import HERE,source,CURVES
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,subprocess,re,csv,math,mido
import numpy as np
import soundfile as sf
def stats(arg):
    file,start,end=arg
    log=subprocess.run(['ffmpeg','-hide_banner','-nostdin','-ss',str(start),'-t',str(end-start),'-i',str(file),'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True,encoding='utf8',errors='replace',check=True).stderr.split('Summary:')[-1]
    return tuple(float(re.search(p,log)[1]) for p in [r'I:\s+([-\d.]+) LUFS',r'Peak:\s+([-\d.]+) dBFS',r'LRA:\s+([-\d.]+) LU'])
def verify(key):
    pam=key=='pam'
    o,root,base=source(key)
    get=lambda f:json.loads((f/'performance.json').read_text(encoding='utf-8'))
    prev=get(root/'score');curr=get(o.OUT)
    old=prev['notes'];new=curr['notes']
    assert all(prev[k]==curr[k] for k in prev if k!='notes')
    assert len(new)==len(old)
    for a,b in zip(old,new):
        assert all(b[k]==v for k,v in a.items() if k!='vel') and a['vel']==b['vel_input']
    weather=sum(n['role']=='weather' for n in new)
    assert weather==(102 if pam else 182)
    changed=sum(a['vel']!=b['vel'] for a,b in zip(old,new))
    mf=mido.MidiFile(o.OUT/(base+'_演奏版.mid'))
    assert len(mf.tracks)==20
    for i,tr in enumerate(mf.tracks[1:]):
        time=0;notes=[]
        for msg in tr:
            time+=msg.time
            if msg.type=='note_on' and msg.velocity:notes.append((time,msg.note,msg.velocity))
        assert sorted(notes)==sorted((round(a['start']*960*1000000/mido.bpm2tempo(curr['bpm'])),a['m'],a['vel']) for a in new if a['i']==i)
    wavs=[root/'audio'/(base+'.wav'),o.A/(base+'_演奏版.wav')]
    data,sr=sf.read(wavs[1],dtype='float64')
    assert data.shape==(curr['length']*44100,2) and sr==44100
    stems=sorted((o.A/'stems').glob('*.flac'))
    assert len(stems)==19
    for st in stems:
        assert sf.info(st).subtype=='PCM_24'
        data-=sf.read(st,dtype='float64')[0]
    err=abs(data).max()
    assert err<3.e-6
    ranges=([(0,208),(0,16),(0,32),(32,64),(64,82),(82,96),(96,108),(108,112),(112,132),(132,156),(156,164),(164,180),(180,196),(196,204),(204,208)] if pam else
        [(0,132),(0,16),(16,32),(32,48),(48,64),(64,80),(80,92),(92,96),(96,112),(112,124),(124,128),(128,132)])
    with ThreadPoolExecutor(4) as pool:
        values=[list(pool.map(stats,[(f,i,j) for i,j in ranges])) for f in wavs]
    with (HERE/base/'响度测量.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(['from_s','to_s','old_LUFS','old_dBTP','old_LRA_whole','new_LUFS','new_dBTP','new_LRA_whole'])
        for n,((i,j),v1,v2) in enumerate(zip(ranges,*values)):
            w.writerow([i,j,*v1[:2],v1[2] if n==0 else '',*v2[:2],v2[2] if n==0 else ''])
    loud=[v[0][0] for v in values]
    clips=[]
    for wav,level in zip(wavs,loud):
        x=sf.read(wav,dtype='float32')[0]
        x*=10**((min(loud)-level)/20)
        for a,b in ([(4,10),(98,106),(184,190)] if pam else [(4,10),(83,91),(120,126)]):
            clip=x[a*sr:b*sr].copy()
            fade=np.sin(np.linspace(0,np.pi/2,round(sr*.093)))[:,None]**2
            clip[:len(fade)]*=fade
            clip[-len(fade):]*=fade[::-1]
            clips.append(clip)
    ab=np.concatenate(clips)
    assert len(ab)==40*sr
    demo=HERE/(base+'_力度对照.mp3')
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ac','2','-ar',str(sr),'-i','pipe:0','-c:a','libmp3lame','-b:a','256k',str(demo)],input=ab.astype('<f4').tobytes(),check=True)
    report=[f'{base} · 对照复核',f'逐项相同的音高、时间、长度、配器与功能 {len(old)} 个音，其中气象音 {weather} 个。起音力度改变 {changed} 个。',f'MIDI 轨数及起音时刻、力度与音高均符合新谱。19 个 24 bit FLAC 叠加后与 WAV 最大绝对误差 {err:.2e}，满幅为 1。',f'整曲原版与新版的积分响度、真峰值、LRA 分别为 {values[0][0]}、{values[1][0]}，单位 LUFS、dBTP、LU。',f'试听原版增益 {min(loud)-loud[0]:.1f} dB，新版增益 {min(loud)-loud[1]:.1f} dB，只对原始整曲进行匹配，各片段边缘淡入淡出 93 毫秒。']
    for ext in ['.mp3','.mp4']:
        v=stats((HERE/(base+'_演奏版'+ext),0,curr['length']))
        assert v[1]<0
        report.append(f'{ext} 复测 {v}')
    report.append('40 秒试听 MP3 真峰值 %.1f dBTP'%stats((demo,0,40))[1])
    (HERE/base/'校验.txt').write_text('\n'.join(report),encoding='utf-8-sig')
    print('\n'.join(report))
if __name__=='__main__':
    for name in CURVES:verify(name)
