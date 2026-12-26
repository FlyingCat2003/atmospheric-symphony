"""Independent read-only audit for Pam. No downloads. No imports from composition code."""
import csv, hashlib, json, sys, math, statistics, subprocess
from datetime import datetime, timedelta
from collections import Counter
from pathlib import Path
import numpy as np, soundfile as sf, mido
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
score=root/'score'; audio=root/'audio'; data=root/'data'
def check(ok,issue):
    if not ok:raise ValueError(issue)
def rows(path):
    with path.open(encoding='utf-8-sig') as f:return [{k:v.strip() for k,v in r.items()} for r in csv.DictReader(f)]
def text(t):return t.strftime('%Y-%m-%dT%H:%MZ')
s=json.loads((score/'performance.json').read_text())
ns=s['notes']
print('《帕姆 · 南太平洋》数据与音频离线核验')
manifest=json.loads((data/'pam_manifest.json').read_text())
for name,h in manifest['sha256'].items():check(hashlib.sha256((data/name).read_bytes()).hexdigest()==h,name)
raw=rows(data/'ibtracs.PAM.2015.raw.csv')
units=raw.pop(0)
check((units['WMO_WIND'],units['WMO_PRES'])==('kts','mb'),'input units')
check(len(raw)==110 and all(r['SID']=='2015066S08170' and r['NAME']=='PAM' and r['TRACK_TYPE']=='main' and r['BASIN']=='SP' for r in raw),'identity')
archive={datetime.fromisoformat(r['ISO_TIME']):r for r in raw}
check(len(archive)==110,'duplicate times')
reports={}
for t,r in archive.items():
    check(bool(r['WMO_WIND'])==bool(r['WMO_PRES']),'missing WMO field')
    if not r['WMO_WIND']:continue
    a=r['WMO_AGENCY']
    check(r['IFLAG'][{'nadi':8,'wellington':9}[a]]=='O',('report flag',t))
    check(all(float(r['WMO_'+k])==float(r[a.upper()+'_'+k]) for k in ('WIND','PRES')),t)
    reports[t]=r
check(Counter(r['WMO_AGENCY'] for r in reports.values())=={'nadi':55,'wellington':22},'source counts')
print('通过　三份本地 CSV 校验和与清单一致。原始主轨迹共 110 行，WMO 机构原报 77 对，其中 Nadi 55 对、Wellington 22 对。')
t0=min(archive);ts=[t0+timedelta(hours=i*3) for i in range(103)]
grid=rows(data/'pam_3h.csv');tr=s['track']
check(ts[-1]==max(archive) and len(grid)==len(tr)==103,'time axis')
V=[];P=[];filled=[]
for i,t in enumerate(ts):
    g=grid[i];r=archive[t]
    left=max(u for u in reports if u<=t);right=min(u for u in reports if u>=t)
    a,b=reports[left],reports[right]
    ratio=(t-left)/(right-left) if left!=right else 0
    src='+'.join(dict.fromkeys([a['WMO_AGENCY'],b['WMO_AGENCY']]))
    def value(key):return float(a[key])*(1-ratio)+float(b[key])*ratio
    V.append(value('WMO_WIND'));P.append(value('WMO_PRES'));filled.append(int(left!=right))
    expect=dict(i=i,time_utc=text(t),lat=float(r['LAT']),lon=float(r['LON']),wind_kt=V[-1],pres_hpa=P[-1],nature=r['NATURE'],source=src,interpolated=filled[-1],from_utc=text(left),to_utc=text(right),iflag=r['IFLAG'],track_type='main')
    for row in (g,tr[i]):
        for k,v in expect.items():
            check(row[k]==v if isinstance(v,str) else abs(float(row[k])-v)<1e-6,(i,k,row[k],v))
check(sum(filled)==33,'fill count')
print(f'通过　{text(ts[0])} 至 {text(ts[-1])}，103 点间隔 3 小时，逐点比对路径、时间、性质、风压、标志及来源。70 对直用原报，33 对按相邻原报实际时间间隔插值，包含跨机构交接。')
def first(k,v):return ts.index(min(t for t,r in archive.items() if r[k]==v))
ix=[first('NADI_CAT','1'),first('NADI_CAT','5'),V.index(max(V)),P.index(min(P)),first('NATURE','ET')]
check(ix==[16,41,50,54,66] and max(V)==135 and min(P)==896 and V[-1]==50,'milestones')
check([a[0] for a in s['chapters']]==[0,16,41,54,66,78,90] and s['markers']==[[i*2,name] for i,_,name in s['chapters']],'chapters')
check(max(V[66:])==V[78]==80 and min(P[66:])==P[88]==941,'late fluctuations')
for j,label in zip(ix+[78,88,102],['首次 Nadi 1 级','首次 Nadi 5 级','首次风峰','最低中心气压','首次 ET','后段风速回升','后段气压低点','档案末点']):
    print(f'{j*2//60:02d}:{j*2%60:02d}　{text(ts[j])}　{label}　{V[j]:g} kt，{P[j]:g} hPa')
print('说明　命名乐章以首次 Nadi 1 级为创作锚点。ET 后档案标为 NR，不能据此判定已消散。')
horns=sorted((n for n in ns if n['role']=='weather'),key=lambda n:n['id'])
wind=rows(score/'wind_notes.csv')
check(len(wind)==len(s['windNotes'])==len(horns)==102 and len(s['windows'])==51,'phrases')
flux=[1.225/2*(v*1852/3600)**3 for v in V]
E=[(p+q)*5400 for p,q in zip(flux,flux[1:])]
med=statistics.median(E);z=[math.log1p(e/med) for e in E]
maxError=0;numfill=0
for j,n in enumerate(horns):
    x=(z[j]-min(z))/(max(z)-min(z));d=.36+1.52*x
    win=s['windows'][j//2]
    check(n['id']==j and n['i']==3 and n['instrument']=='圆号' and n['w']==j//2 and n['start']==j*2,j)
    maxError=max(maxError,abs(n['dur']-d))
    fill=max(filled[j:j+2]);numfill+=fill
    for row in (wind[j],s['windNotes'][j]):
        check(row['start_utc']==text(ts[j]) and row['end_utc']==text(ts[j+1]) and row['chord']==win['chord'],j)
        for k,v in dict(i=j,start_s=j*2,wind0_kt=V[j],wind1_kt=V[j+1],contains_filled=fill,energy_J_m2=E[j],x=x,duration_s=d,midi=n['m']).items():
            check(math.isclose(float(row[k]),v,rel_tol=1e-10,abs_tol=1e-10),(j,k,v))
check(maxError<=5.01e-8,'duration mismatch')
print(f'通过　独立复算 102 个风通量代理积分及对数时值，圆号入点逐个吻合，最大持音差 {maxError:.3g} 秒。{numfill} 个区间至少一个端点的风压含补值；该量不等于气旋总能量。'.replace('；','。'))
theme=[n for n in ns if n['role']=='theme']
for w,win in enumerate(s['windows']):
    check(win['start']==4*w and win['w']==w and all(n['i']==win['leader'] for n in theme if n['w']==w),w)
    for k,v in dict(wind=(V[w*2+1]-20)/115,depth=(1001-P[w*2+1])/105,change=(P[2*w]-P[2*w+2])/20).items():check(abs(win[k]-v)<1e-8,(w,k))
def motif(w):return [n['m'] for n in theme if n['w']==w and n['variant']=='motif'][:4]
check(motif(0)==motif(4)==motif(8)==motif(49)==[71,64,66,67] and motif(24)==[83,76,78,79],'motif')
print(f"通过　全曲 {len(ns)} 音，主题 {len(theme)} 音。51 窗的气象控制量与领奏乐器吻合，主题四音在 0、16、32、196 秒所在段落出现，96 秒所在段落升一八度。")
def midi_read(name,ids):
    mf=mido.MidiFile(score/name)
    check(len(mf.tracks)==len(ids)+1 and mf.type==1 and mf.ticks_per_beat==960,name)
    t=[m.tempo for m in mf.tracks[0] if m.type=='set_tempo']
    check(t==[mido.bpm2tempo(s['bpm'])],'tempo')
    tick=lambda x:round(mido.second2tick(x,mf.ticks_per_beat,t[0]))
    at=0;markers=[]
    for msg in mf.tracks[0]:
        at+=msg.time
        if msg.type=='marker':markers.append([at,msg.text])
    check(markers==[[tick(v),name] for v,name in s['markers']],'MIDI markers')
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
midi_read('帕姆.mid',range(19))
midi_read('A_弦乐木管与钢琴.mid',range(15))
midi_read('B_铜管补充与节奏.mid',range(15,19))
def pcm(f,seconds=208):
    info=sf.info(f);check(info.subtype=='PCM_24' and info.samplerate==44100 and info.channels==2 and info.frames==seconds*44100,str(f))
    a=sf.read(f)[0]
    check(0<np.max(abs(a))<1,str(f)+' clipped or silent')
    return a
check(len(list((audio/'stems').glob('*.flac')))==19,'FLAC count')
mix=pcm(audio/'帕姆.wav')
for i,instrument in enumerate(s['instruments']):
    mix-=pcm(audio/'stems'/f'{i+1:02}_{instrument}.flac')
peak=np.max(abs(mix));rms=np.sqrt(np.mean(mix**2))
check(peak<3e-6,'stem mismatch')
print(f'通过　19 条 44.1 kHz、24 位立体声 FLAC 逐样本求和，与母带的最大绝对差为 {peak:.3g}，残差均方根为 {20*np.log10(rms):.1f} dBFS。')
pcm(audio/'主题独奏.wav')
print('通过　合奏与主题独奏 WAV 均为 208 秒，44.1 kHz、24 位立体声。')
for path in [audio/'帕姆.mp3',audio/'主题独奏.mp3']:
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams']
    check(any(x['codec_type']=='audio' for x in streams) and all(abs(float(x['duration'])-208)<.06 for x in streams),path)
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(path),'-f','null','-'],check=True)
    print(f"通过　{path.name} 全程解码，{float(streams[0]['duration']):.3f} 秒。")
