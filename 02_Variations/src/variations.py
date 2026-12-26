"""Eight Days II. 32 weather windows. Each contains two measures of 6/8."""
from orchestra import *
from collections import Counter
import sys
BASE='八日变奏'
# Each phrase contains a written call and an answer. 12 eighths per window.
# (pitches, lengths in eighths), negative pitch = a rest.
CELLS=[
([62,65,64,69,74,72],[2,1,2,3,2,2]),
([69,67,65,62,60,62],[3,1,2,3,1,2]),
([60,65,67,69,72,76,74],[1,2,1,2,3,1,2]),
([67,64,62,60,64,67,-1],[3,1,2,2,1,2,1]),
([62,65,64,69,74,72],[2,1,2,3,2,2]),
([70,69,67,65,64,62],[3,1,2,2,1,3]),
([65,69,74,77,76,74,72],[2,1,2,2,1,2,2]),
([70,69,67,64,61,-1],[3,1,2,3,2,1]),
([67,70,69,74,79,77],[2,1,2,3,2,2]),
([76,74,72,67,69,70],[3,1,2,3,1,2]),
([69,72,76,77,76,72,69],[2,1,2,1,2,2,2]),
([67,69,71,72,76,74,-1],[1,2,1,2,2,3,1]),
([64,67,65,72,76,74],[2,1,2,3,2,2]),
([69,67,65,62,65,69],[3,1,2,3,1,2]),
([58,62,65,67,69,70,74],[1,2,1,2,2,1,3]),
([69,67,64,65,64,61,-1],[2,1,2,1,2,2,2]),
([62,65,64,69,74,72],[2,1,2,3,2,2]),
([67,70,69,74,77,74],[2,1,2,3,2,2]),
([72,70,69,67,65,62,65,69],[1,1,2,1,1,2,1,3]),
([70,67,64,60,64,67,70,73],[2,1,2,1,1,2,1,2]),
([74,77,76,81,79,77],[2,1,2,3,2,2]),
([76,72,67,64,67,70],[3,1,2,2,1,3]),
([62,65,64,69,74,72],[2,1,2,3,2,2]),
([70,69,67,64,61,-1],[2,1,2,2,2,3]),
([62,65,64,69,74,72],[2,1,2,3,2,2]),
([69,67,65,62,60,62],[3,1,2,3,1,2]),
([69,72,74,76,77,72,69],[2,1,2,2,1,2,2]),
([67,64,62,60,64,-1],[3,1,2,3,2,1]),
([62,65,64,69,74,72],[2,1,2,3,2,2]),
([70,69,67,65,64,62],[3,1,2,2,1,3]),
([64,67,69,70,69,67,64],[2,1,2,1,2,2,2]),
([62,65,64,69,62],[2,1,2,2,5])]
# Ordered pitch classes and independent bass note
H={
 'Dm9':(38,[2,5,9,0,4]),'Bbmaj7':(34,[10,2,5,9]),'F/A':(33,[5,9,0,4]),'Cadd9':(36,[0,4,7,2]),
 'Dm/F':(41,[2,5,9,0,4]),'Gm9':(31,[7,10,2,5,9]),'A7':(33,[9,1,4,7]),
 'C7':(36,[0,4,7,10]),'Fmaj7':(41,[5,9,0,4]),'G6':(43,[7,11,2,4]),
 'Am7':(33,[9,0,4,7]),'Dm/A':(33,[2,5,9,0]),'Ebmaj7':(39,[3,7,10,2]),
 'Bb6':(34,[10,2,5,7]),'A7b9':(33,[9,1,4,7,10]),'Dm':(38,[2,5,9]),
 'Fmaj9':(41,[5,9,0,4,7]),'Gm/Bb':(34,[7,10,2,5]),'D5':(38,[2,9,5])}
SEQ='Dm9 Bbmaj7 F/A Cadd9 Dm/F Gm9 Bbmaj7 A7 Gm9 C7 Fmaj7 G6 Am7 Dm/A Bb6 A7b9 Dm9 Gm9 Bbmaj7 A7b9 Dm/F C7 Bbmaj7 A7b9 Dm9 Bbmaj7 Fmaj9 Cadd9 Dm9 Gm/Bb A7 D5'.split()
LEAD=[13]*4+[8,8,5,5]+[0,0,0,0,13,13,4,4]+[13,13,15,15,5,5,15,15]+[13,13,8,13,9,13,13,13]
# 14,15 cello an octave lower; w11 violin is unoccupied.
F=['初光','风的回信','骤雨','归来']
TAG=['钢琴陈述','长笛与双簧管应答','小提琴移调','钢琴与大提琴对话','短句模进','高音区再现','原调回望','尾声']
DYN=[.84,.87,.88,.81,.94,.96,1.02,.87,.98,1,1,.92,.95,.98,1,.86,.93,.99,1.03,1.02,1.08,1.12,1.14,.86,.76,.81,.88,.8,.92,.86,.82,.74]
RANGE=[(58,80),(48,70),(50,77),(41,62),(38,59),(59,79),(29,47),(51,79),(61,84),(50,73),(39,60),(78,97),(36,56)]
def compile_piece():
    ev=list(csv.DictReader((OUT/'events.csv').open(encoding='utf-8-sig')))
    for e in ev:
        for k in ['w','r','k','selected','midi','peak_hour']:e[k]=int(e[k])
        for k in ['x','y','duration_s','peak','energy_J_m2']:e[k]=float(e[k])
    ref={(e['w'],e['r'],e['k']):e for e in ev}
    E=[a for a in ev if a['selected']]
    idx=np.array([[np.mean([ref[w,r,k]['y'] for r in range(13)]) for k in range(4)] for w in range(32)])
    norm=(idx-idx.min(0))/np.ptp(idx,axis=0)
    windows=[];ns=[];melodies=[]
    def add(i,t,d,m,v,role,**attrs):
        ns.append(dict(w=w,i=i,start=max(w*4,round(w*4+t,6)),dur=float(d),m=int(m),vel=round(float(v)),role=role,**attrs))
    for w,(pitches,lengths) in enumerate(CELLS):
        rise,fall,wind,rain=norm[w];bass,ch=H[SEQ[w]];D=DYN[w];i=LEAD[w]
        assert sum(lengths)==12
        assert i>12 or i not in [e['r'] for e in E if e['w']==w]
        # Notes 1–4 of each thematic call retain their skeleton. Weather changes the response.
        mm=pitches.copy()
        if w not in (0,1,8,20,22,24,25,30,31):
            j=4 if len(mm)>5 else 3
            target=mm[j]+(2.7*(rise-fall)+2.0*(wind-.5))
            mm[j]=closest(target,ch,mm[j]-3,mm[j]+3)
            if mm[j]==mm[j-1] or mm[j]==mm[j+1]:mm[j]=pitches[j]
        edits=[]
        for j,(m,l) in enumerate(zip(mm,lengths)):
            if m<0:continue
            t=sum(lengths[:j])/3
            human=.016*np.sin(j*1.61+.45*w)+(.023 if j==3 else 0)
            v=[78,69,72,85,80,68,74,66][j]*D
            if i in [8,5,9,15,0]:v*=1.05
            if i==4:m-=12
            if w==31 and j==4:v=64
            # Phrases release for breath. Pre-cadential turns grow with the rainfall index.
            length=l/3
            if j==len(mm)-1 and w!=31:length*=.86
            if j==3 and rain>.53 and length>=.89 and w not in [0,24,31] and mm[j+1]>0:
                dst=mm[j+1]-(12 if i==4 else 0);direction=1 if dst>m else -1
                step=closest(m+direction*2,[2,4,5,7,9,10,0,1] if 'A7' in SEQ[w] else [2,4,5,7,9,10,0],m-3,m+3)
                if step!=dst:
                    add(i,t+length-.194,.163,step,v*.77,'theme',variant='rain_turn');edits.append(step);length-=.19
            add(i,t+human,length*(.94 if i in PERC else .98),m,v,'theme',variant='call' if j<=3 else 'answer')
        melodies.append([a for a in ns if a['w']==w and a['role']=='theme'])
        windows.append(dict(chord=SEQ[w],leader=i,description=TAG[w//4],warm=rise,cool=fall,wind=wind,rain=rain,turns=edits))
        # Piano left hand in open voicings. Keep a clear space under the high melody.
        root=bass
        fifth=closest(root+7,ch[:3],root+4,root+10)
        third=closest(root+16,ch[:3],root+12,root+19)
        if third%12==root%12:third=closest(root+15,[pc for pc in ch[:3] if pc!=root%12],root+10,root+19)
        notes=[root,fifth,third,root+12,third,fifth]
        if w==31:notes=[38,45,53,50,45,38]
        for j,q in enumerate(notes):
            if w in [7,15,23,27] and j>3 or w==31 and j>3:continue
            if j==3 and i==13 and w%2==0 and w<16:continue
            tt=[0,2,3,6,8,9][j]/3+.012*np.cos(j*2.4+w)
            add(13,tt,1.39 if j in [0,3] else .69,q,D*[55,37,42,47,37,40][j],'piano')
        if w==31:
            add(13,7/3,.95,38,54,'cadence');add(13,7/3+.02,1.15,57,48,'cadence')
        if 4<=w<=22 and w not in (7,15):
            p0=closest(51,ch[:3],48,60);p1=closest(60,ch[:3],55,66)
            for j in ([0,3,6,9] if wind<.6 else [0,2,3,6,8,9,11]):
                add(18,j/3+.019,.29,p0 if j%2==0 else p1,D*(46 if j%3==0 else 38),'pulse')
        if w in [7,11,15,16,17,18,19,20,21,22,23,30]:
            arr=[0,6,10.5] if w in [19,21,22] else [0]
            for j in arr:add(17,j/3,.83,closest(root+8,ch[:3],38,53),D*(56 if j==0 else 43),'pulse')
        if w in [10,12,14,18,19,20,21,22,23,30]:
            add(16,.036,min(3.3,1.5+1.8*wind),root,D*(49 if w<20 else 54),'foundation')
        if w in [6,9,10,17,18,20,21,22,26]:
            for j in [6,8,9]:
                con=closest([82,86,88][[6,8,9].index(j)],ch[:3],78,92)
                add(14,j/3+.015,.27 if j<9 else .62,con,34+10*wind,'spark')
    # Constrained, history-dependent path: distance to peak target, register drift,
    # chord support, avoiding parallel repeated notes and adjacent semitone masking.
    ledger=[]
    for r,(lo,hi) in enumerate(RANGE):
        line=sorted([a for a in E if a['r']==r],key=lambda a:a['w']);paths={None:(0,[])}
        for a in line:
            w=a['w'];k=a['k'];x=a['x'];y=a['y'];pc=H[SEQ[w]][1]
            prev=ref[max(0,w-1),r,k]['y'];dy=y-prev
            unit=np.clip(.08+.81*y+.22*dy,.02,.98)
            target=lo+(hi-lo)*unit
            t=float(a['onset_s']);d=a['duration_s']
            pool=[m for m in range(lo,hi+1) if m%12 in pc[:3 if r in (4,6,10,12) else 5]]
            step={}
            for m in pool:
                dissonance=sum(max(0,min(t+d,n['start']+n['dur'])-max(t,n['start'])) for n in melodies[w] if abs(m-n['m']) in [1,11,13])
                local=.13*(m-target)**2+.9*(pc.index(m%12)>=3)+4.9*dissonance
                def cost(item):
                    u,(price,path)=item
                    if u is None:return price+local
                    return price+local+.047*(m-u)**2+1.22*(u==m)+.85*((m-u)*dy<0)
                best=min(paths.items(),key=cost)
                step[m]=(cost(best),best[1][1]+[(m,round(float(target),5),round(dy,6))])
            paths=step
        for a,(m,target,dy) in zip(line,min(paths.values())[1]):
            w=a['w'];k=a['k'];vel=(40+15*a['x']+3*a['y'])*DYN[w]*(.79 if r in [5,8,11] else 1)
            add(r,float(a['onset_s'])-4*w,a['duration_s'],m,vel,'weather',k=k,id=a['id'])
            ledger.append(dict(id=a['id'],window=w,region=a['region'],phenomenon=a['phenomenon'],peak=a['peak'],unit=a['unit'],integral_J_m2=a['energy_J_m2'],y=a['y'],dy=dy,target=target,chord=SEQ[w],original=a['midi'],new=m,onset_s=a['onset_s'],duration_s=a['duration_s']))
    table('weather.csv',ledger);table('windows.csv',[dict(w=w,**a) for w,a in enumerate(windows)])
    for key in ['original','new']:
        counts=Counter(n[key]%12 for n in ledger)
        pairs=[(a[key],b[key]) for a,b in zip(ledger,ledger[1:]) if a['region']==b['region']]
        print(key,counts,'repeated',sum(a==b for a,b in pairs),len(pairs))
    obj=dict(title='八日 · 主题变奏',length=132,sections=F,windows=windows,notes=ns,markers=[[4*w,'July %02d %02d UTC | %s'%(17+w//4,w%4*6,SEQ[w])] for w in range(32)])
    export(obj,BASE)
    return obj
if __name__=='__main__':
    s=compile_piece()
    if '--audio' in sys.argv:render(s,BASE)
