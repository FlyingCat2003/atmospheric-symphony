"""Original data-driven score. All pitches are concert MIDI (C4=60)."""
import numpy as np, mido, json, csv
from analyse import OUT,table,K,UNIT,NAMES,utc
INST=['小提琴','中提琴','马林巴','圆号','大提琴','双簧管','低音提琴','竖琴','长笛','单簧管','巴松','钟琴','长号']
EN=['Asia | Violins','Europe | Violas','Africa | Marimba','North America | Horn','South America | Celli','Oceania | Oboe','Antarctica | Contrabass','W Pacific | Harp','E Pacific | Flute','Atlantic | Clarinet','Indian | Bassoon','Arctic | Glockenspiel','Southern | Trombone']
GM=[40,41,12,60,42,68,43,46,73,71,70,9,57]
PAN=[-.63,-.32,.54,-.43,.35,.23,.52,-.74,-.20,.05,.33,.77,.16]
LOW=[62,53,55,45,41,62,31,57,65,53,41,79,38]
SCALE=[n for n in range(15,112) if n%12 in [2,5,7,9,0]]
PITCHES=[SCALE[SCALE.index(i):SCALE.index(i)+8] for i in LOW]
FLOW=['日照','风带','雨幕','夜航']
# Music direction, not a weather diagnosis. The section changes the chance of
# hearing a phenomenon and the orchestral density, never the pitch calibration.
BIAS=[[.31,.11,.02,.08],[.03,.06,.34,.09],[.03,.04,.13,.36],[.06,.32,.08,.12]]
PARTS=[
 [7,4,0],[7,1,0,4],[0,7,9,4,11],[0,1,4,2,7,6],
 [7,0,1,2,5,4],[1,4,7,3,9],[0,4,7,2,1,3,8],[1,9,4,11],
 [10,8,9,6],[9,5,8,7,10],[8,10,3,1,4,7],[5,9,8,10,2,12],
 [3,9,10,0,4,8,6],[3,5,1,10,8,7],[12,0,1,3,9,8,2,6],[10,9,11,7],
 [7,2,11,4],[7,2,1,8,6],[0,2,7,11,9,10],[0,1,7,2,5,10,4],
 [3,12,7,2,0,1,8,4],[0,7,2,3,9,10,11,6],[0,1,4,3,5,6,7,8,9,10,11,12,2],[7,2,11,9,4],
 [4,0,6,9,11],[1,4,7,8,10,6],[0,4,1,5,7,3],[9,4,10,8,11],
 [4,0,1,3,7,6],[1,8,9,4,7],[7,0,4,11],[4,7,6]]
DYN=[.74,.78,.82,.89,.96,.86,.98,.68, .75,.85,.94,.96,1.00,.89,1.06,.74, .72,.81,.90,.96,1.04,1.06,1.11,.82, .86,.90,.92,.80,.86,.77,.68,.62]
def note(n):return 'C C# D D# E F F# G G# A A# B'.split()[n%12]+str(n//12-1)
def normalize(v,L,H):
    return float(np.clip((v-L)/(H-L),0,1)) if H>L else .5
def encode(E,P,ref):
    M=ref['median_J_m2']
    log=lambda a:np.log1p(a/max(M,1e-9))
    x=normalize(log(E),log(ref['min_J_m2']),log(ref['max_J_m2']))
    y=normalize(P,ref['min_peak'],ref['max_peak'])
    pitch=PITCHES[ref['r']][int(np.floor(7*y+.5))]
    # 120 bpm and 960 ticks per beat -> 1920 ticks per second
    return x,y,pitch,round((.5+2.5*x)*1920)/1920 if E>0 else 0
def read():
    ev=list(csv.DictReader((OUT/'windows.csv').open(encoding='utf-8-sig')))
    for e in ev:
        for key in ('w','r','k','peak_hour'):e[key]=int(e[key])
        for key in ('energy_J_m2','peak'):e[key]=float(e[key])
    return ev
def calibrate(ev):
    ref=[]
    for r in range(13):
        for k in range(4):
            sub=[a for a in ev if a['k']==k and a['r']==r]
            E=[a['energy_J_m2'] for a in sub];P=[a['peak'] for a in sub]
            par=dict(r=r,region=NAMES[r],k=k,phenomenon=K[k],min_J_m2=min(E),max_J_m2=max(E),median_J_m2=float(np.median(E)),min_peak=min(P),max_peak=max(P),pitches=' '.join(map(str,PITCHES[r])))
            ref.append(par)
            for a in sub:
                x,y,m,d=encode(a['energy_J_m2'],a['peak'],par)
                a.update(x=x,y=y,midi=m,note=note(m),duration_s=d,salience=.5*(x+y),instrument=INST[r],selected=0,onset_s='',velocity='')
    table('calibration.csv',ref)
def midi(notes,filename,full=False):
    mf=mido.MidiFile(type=1,ticks_per_beat=960)
    conductor=mf.add_track('Eight Days | ERA5 | UTC')
    conductor.append(mido.MetaMessage('set_tempo',tempo=500000))
    conductor.append(mido.MetaMessage('time_signature',numerator=4,denominator=4))
    conductor.append(mido.MetaMessage('key_signature',key='Dm'))
    for w in range(128 if full else 32):
        label=(['WARM','COOL','WIND','PRECIP'][w//32] if full else ['Light','Wind','Rain','Nocturne'][w//8])
        conductor.append(mido.MetaMessage('marker',text=f'{label} | {utc(w%32*6)}',time=7680 if w else 0))
    for r in range(13):
        tr=mf.add_track(EN[r]);c=r+(r>=9)
        tr.append(mido.Message('program_change',program=GM[r],channel=c))
        tr.append(mido.Message('control_change',control=10,value=round(64+63*PAN[r]),channel=c))
        times=[]
        for a in notes:
            if a['r']!=r:continue
            on=round(a['start']*1920);off=on+round(a['dur']*1920)
            times.extend([(on,1,a['m'],a['vel']),(off,0,a['m'],0)])
        last=0;stack=set()
        for t,on,m,v in sorted(times):
            if on:
                assert m not in stack,(r,t,m)
                stack.add(m)
            else:stack.remove(m)
            tr.append(mido.Message('note_on' if on else 'note_off',note=m,velocity=v,channel=c,time=t-last));last=t
        assert not stack
    mf.save(OUT/filename)
def arrange():
    ev=read();calibrate(ev);notes=[];full=[]
    by_id={(a['w'],a['r'],a['k']):a for a in ev}
    for a in ev:
        if a['duration_s']>0:full.append(dict(r=a['r'],start=(a['k']*32+a['w'])*4,m=a['midi'],dur=a['duration_s'],vel=74))
    for w,rs in enumerate(PARTS):
        for j,r in enumerate(rs):
            fav=BIAS[w//8]
            def priority(k):
                a=by_id[w,r,k]
                return a['salience']+fav[k]+(.34 if r in [7,2,11] and k==3 else .15 if r in [8,9,10,12,3] and k==2 else 0)
            k=max((i for i in range(4) if by_id[w,r,i]['duration_s']>0),key=priority,default=None)
            if k is None:continue
            a=by_id[w,r,k]
            m=a['midi'];d=a['duration_s'];idx=SCALE.index(m)
            short=r in [7,2,11]
            strength=(62+28*a['salience']+(9 if j==0 else 0))*DYN[w]
            vel=round(strength)
            # Arpeggiated entries. A peak in the last hour arrives later within the available space.
            room=min(2.50,3.875-d)
            delay=0 if j==0 else .125*round(room*min(1,.56*((j*5+w)%9)/8+.44*(a['peak_hour']-1)/5)/.125)
            if k<2 and j>0: delay=max(.5,delay)
            if r in [6,12]:delay=min(delay,.50)
            if w==31:delay={4:0,7:.75,6:.25}[r]
            a.update(selected=1,onset_s=4*w+delay,velocity=vel)
            def add(t,p,dur,v,role):
                if dur<.08 or t<0 or t+dur>4.001:return
                notes.append(dict(id=a['id'],w=w,r=r,k=k,region=NAMES[r],instrument=INST[r],role=role,start=w*4+t,dur=dur,m=p,note=note(p),vel=int(round(v)),pan=PAN[r]))
            add(delay,m,d,vel,'main')
            if k in [0,1] and delay>=.5:
                sign=-1 if k==0 else 1
                add(delay-.5,SCALE[idx+sign],.435,vel*.72,'approach')
            if short:
                # Displaced ripples, shaped by the region's normalized peak.
                stride=.25 if k==3 and a['y']>.42 else .5
                steps=[[2,4,1,3,-1,2,1],[-1,-3,-2,1,-1,2,-2],[2,-1,1,3,2,1,-2],[2,1,4,-1,2,1,3]][k]
                count=2+int(a['y']*5) if r!=11 else 1+int(a['y']*2)
                for h,step in enumerate(steps[:count]):
                    if r==11:step=-abs(step)
                    if r==2 and m>=67:step=-step
                    add(delay+(h+1)*stride,SCALE[idx+step],stride*.89,vel*(.72-.05*h),'ripple')
            elif k==3 and delay>=.625:
                add(delay-.625,SCALE[idx-2],.22,vel*.67,'drop')
                add(delay-.3125,SCALE[idx-1],.22,vel*.72,'drop')
            elif k==2 and j<3 and delay+d<2.75:
                add(2.875,SCALE[idx+(-1 if w%2 else 1)],.82,vel*.64,'echo')
            if r in (6,4) and (r==6 or 6 not in rs):
                # Soft pedal. Keep the data note audible, avoid same-note overlap.
                target=[38,33,36,38,41,36,33,38][w%8]
                if not any(n['r']==r and n['m']==target and n['w']==w for n in notes) and w!=0:add(0,target,3.75,vel*(.62 if w!=31 else .87),'pedal')
    notes.sort(key=lambda a:(a['start'],a['r']))
    table('events.csv',sorted(ev,key=lambda a:a['id']));table('notes.csv',notes)
    midi(notes,'八日.mid');midi(full,'数据全谱.mid',True)
    obj=dict(events=ev,notes=notes,regions=NAMES,inst=INST,kinds=K,units=UNIT,sections=FLOW,pans=PAN,parts=PARTS)
    (OUT/'score.json').write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')))
    print(len(notes),len(full),'selected',sum(e['selected'] for e in ev))
    for w in range(32):print(w,' '.join(f"{INST[r]}{K[k]}{e['note']}/{e['duration_s']:.1f}" for r in PARTS[w] for k in range(4) if (e:=by_id[w,r,k])['selected']))
if __name__=='__main__':arrange()
