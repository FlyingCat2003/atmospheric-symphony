"""PAM · 169°E. A 102-bar through-composed movement at 120 bpm, 1 bar=3 UTC hours."""
from orchestra import *
import sys
BASE='帕姆'
# Open voicings of the six-hour harmonies. Root/inversion, third, fifth, colour.
H={'Em':(40,[4,7,11]),'Cmaj7':(36,[0,4,7,11]),'G/B':(35,[7,11,2]),'D6':(38,[2,6,9,11]),
   'Am9':(33,[9,0,4,7,11]),'Em/G':(43,[4,7,11,2]),'F#ø7':(42,[6,9,0,4]),
   'B7':(35,[11,3,6,9]),'Gmaj7':(31,[7,11,2,6]),'D/F#':(42,[2,6,9]),
   'C':(36,[0,4,7]),'Bm7':(35,[11,2,6,9]),'B7b9':(35,[11,3,6,9,0]),
   'Fmaj7':(41,[5,9,0,4]),'Am':(33,[9,0,4]),'Em/B':(35,[4,7,11]),'E5':(40,[4,11]),
   'Gm':(31,[7,10,2]),'Ebmaj7':(39,[3,7,10,2]),'Bb/D':(38,[10,2,5]),
   'F':(41,[5,9,0]),'Cm':(36,[0,3,7]),'Abmaj7':(32,[8,0,3,7]),'D7':(38,[2,6,9,0]),
   'G':(43,[7,11,2]),'C/E':(40,[0,4,7]),'A/C#':(37,[9,1,4,7]),'Em9':(40,[4,7,11,2,6])}
# Counts are in eighths (0.25 s). Each tuple spans two bars. The leading fifth is retained.
A=([71,64,66,67,71,69,67,66],[3,1,2,4,1,1,2,2])
B=([64,67,72,71,67,64,-1],[4,1,3,2,2,2,2])
C=([67,62,64,67,71,74,72,71],[3,1,2,3,1,2,2,2])
D=([69,66,62,64,66,69,-1],[4,1,2,1,3,3,2])
E=([69,64,67,72,71,69,67,64],[3,1,2,4,1,1,2,2])
F=([67,71,76,74,71,69,67,66],[2,2,3,1,2,3,1,2])
G=([66,69,72,76,74,72,69,66],[2,1,2,3,2,2,2,2])
J=([63,66,71,72,71,69,66,63,-1],[2,1,3,1,1,2,2,2,2])
K=([71,64,66,67,71,76,74,71],[3,1,2,3,1,2,2,2])
L=([76,71,74,79,78,76,74],[3,1,2,4,2,2,2])
M=([74,67,69,70,74,72,70,69],[3,1,2,4,1,1,2,2])
N=([67,70,75,74,70,67,-1],[4,1,3,2,2,2,2])
P=([71,64,66,67,-1],[4,2,2,5,3])
Q=([71,64,66,67,71,-1],[3,1,3,3,4,2])
REST=([-1],[16])
# Harmony, melody instrument ID, phrase, octave displacement, dynamic arc.
SHEET=[
 ('Em',13,P,0,.76),('Cmaj7',13,([67,64,60,62,64,-1],[4,2,3,1,3,3]),0,.72),
 ('G/B',9,C,0,.77),('D6',9,D,0,.76),
 ('Em',5,A,0,.84),('Cmaj7',5,B,0,.83),('Am9',8,E,0,.86),('B7',8,J,0,.80),
 ('Em',13,A,0,.91),('Cmaj7',13,B,0,.88),('G/B',0,C,0,.94),('D6',0,D,0,.91),
 ('Am9',4,E,-12,1),('Em/G',4,F,-12,.96),('F#ø7',9,G,0,.93),('B7',9,J,0,.97),
 ('Gmaj7',0,C,0,1.03),('D/F#',0,([74,69,71,74,78,76,74,69],[3,1,2,4,1,1,2,2]),0,1.02),
 ('Em',0,L,0,1.05),('Cmaj7',0,([76,74,72,71,67,69,72,76],[2,1,3,2,2,2,2,2]),0,1.02),
 ('Am',15,E,0,1.02),('Fmaj7',15,([72,65,67,69,72,71,69,65],[3,1,2,4,1,1,2,2]),0,1.03),
 ('F#ø7',15,G,0,1.07),('B7b9',15,J,0,1.11),
 ('Em',0,A,12,1.09),('Cmaj7',0,B,12,1.11),
 ('B7b9',0,([83,81,78,75,78,81,83,-1],[2,1,2,1,2,1,4,3]),0,1.13),
 ('E5',13,([71,64,-1],[5,5,6]),0,.74),
 ('Em',4,A,-12,.92),('Cmaj7',4,B,-12,.89),('Am9',9,E,0,.87),('F#ø7',9,G,0,.85),
 ('B7b9',13,([71,63,66,69,72,71,-1],[3,1,2,2,2,2,4]),0,.76),
 ('Gm',5,M,0,.87),('Ebmaj7',5,N,0,.83),
 ('Bb/D',8,([70,65,67,70,74,77,75,74],[3,1,2,3,1,2,2,2]),0,.86),
 ('F',8,([72,69,65,67,69,72,-1],[4,1,2,1,3,3,2]),0,.85),
 ('Cm',0,([79,72,74,75,79,77,75,74],[3,1,2,4,1,1,2,2]),0,.94),
 ('Abmaj7',0,([72,75,80,79,75,72,70,68],[2,1,3,2,2,2,2,2]),0,.97),
 ('D7',15,([69,62,66,69,72,71,69,66],[3,1,2,4,1,1,2,2]),0,.97),('Gm',15,M,0,.99),
 ('Ebmaj7',4,N,-12,.91),('G',4,C,-12,.87),
 ('D6',9,D,0,.87),('A/C#',9,([69,64,66,69,73,71,69,67],[3,1,2,4,1,1,2,2]),0,.89),
 ('Am9',8,E,0,.87),('Em/G',5,F,0,.82),
 ('Cmaj7',13,B,0,.81),('B7',13,J,0,.76),
 ('Em9',13,A,0,.78),('E5',13,([71,64,66,71,-1],[4,2,3,5,2]),0,.69)]
CHAPTERS=[(0,'未命名的低压','A disturbance'),(16,'获得名字','Named'),(41,'逼近瓦努阿图','Vanuatu'),(54,'最低气压','Minimum pressure'),(66,'转为温带气旋','Transition'),(78,'第二次起伏','Resurgence'),(90,'向东远去','Eastward')]
def compile_piece():
    track=list(csv.DictReader((ROOT/'data/pam_3h.csv').open()))
    for a in track:
        for k in ('i','interpolated'):a[k]=int(a[k])
        for k in ('lat','lon','wind_kt','pres_hpa'):a[k]=float(a[k])
    assert len(track)==103 and len(SHEET)==51
    V=np.array([a['wind_kt']*1852/3600 for a in track])
    P=np.array([a['pres_hpa'] for a in track])
    flux=.5*1.225*V**3
    integral=10800*(flux[1:]+flux[:-1])/2
    x=np.log1p(integral/np.median(integral));x=(x-x.min())/np.ptp(x)
    ns=[];windows=[];rows=[]
    def add(i,t,d,m,v,role,**kw):
        ns.append(dict(i=i,w=w,start=round(max(0,w*4+t),6),dur=float(d),m=int(m),vel=round(float(v)),role=role,**kw))
    last=47
    for w,(harm,leader,(line,dur),shift,dyn) in enumerate(SHEET):
        assert sum(dur)==16,(w,dur)
        a,b,c=track[2*w:2*w+3];root,ch=H[harm];wind=(b['wind_kt']-20)/115
        depth=(1001-b['pres_hpa'])/105
        intens=(a['pres_hpa']-c['pres_hpa'])/20
        fast=w in range(16,27) or 37<=w<=40
        windows.append(dict(w=w,leader=leader,chord=harm,start=4*w,wind=wind,depth=depth,change=intens))
        # 3 h wind notes. Do not rubato these timestamps.
        for h in range(2):
            j=w*2+h;v=track[j]['wind_kt'];s=(v-20)/115
            d=.36+1.52*x[j]
            target=43+16*s+.09*(track[j+1]['wind_kt']-v)
            avail=[m for m in range(41,63) if m%12 in ch[:3]]
            m=min(avail,key=lambda m:(m-target)**2+.14*(m-last)**2+1.8*(m==last))
            last=m
            add(3,2*h,d,m,(32+26*s)*dyn,'weather',k=2,id=j)
            rows.append(dict(i=j,start_utc=track[j]['time_utc'],end_utc=track[j+1]['time_utc'],start_s=2*j,wind0_kt=v,wind1_kt=track[j+1]['wind_kt'],contains_filled=int(track[j]['interpolated'] or track[j+1]['interpolated']),energy_J_m2=integral[j],x=x[j],duration_s=d,midi=m,chord=harm))
        # Composed head. Pressure tendency selects appoggiaturas and phrase energy.
        for j,(p,l) in enumerate(zip(line,dur)):
            if p<0:continue
            m=p+shift; onset=sum(dur[:j])*.25
            base=l*.25;dt=.018*np.sin(1.67*j+.43*w)
            gate=.966 if j!=len(line)-1 else .86
            vel=dyn*([85,72,75,83,74,70,76,66,66][j]+3*intens)
            if w==50 and j==3:base=1.76;vel=49
            if j==3 and l>=3 and intens>.3 and w!=27:
                neighbor=closest(m+2,[4,6,7,9,11,0,2] if w<33 else ch,m+1,m+4)
                add(leader,onset+base-.166,.134,neighbor,vel*.7,'theme',variant='pressure')
                base-=.157
            add(leader,onset+dt,base*gate,m,vel,'theme',variant='motif')
            if w in (24,25,26) and j in (0,2,3,6):
                add(15,onset+.024,base*.9,m-12,vel*.71,'reinforce')
        if w==27:
            add(11,.18,2,83,35,'reflection')
            continue
        bassV=(42+19*depth)*dyn
        if w>=2 and w<50:
            add(6,.017,2.45+.97*depth,root,bassV,'bass')
        if w in [17,19,20,21,22,23,24,25,26,38,39,40]:
            add(16,.015,1.5+1.28*depth,root,42+17*depth,'bass')
            add(12,2.014,1.56,closest(root+9,ch[:3],38,55),40+15*wind,'brass')
        # Inner string lines and bassoon echo with held upper colours.
        if w>=3 and w<49:
            add(1,.117,2.23+.95*depth,closest(57+3*wind,ch,50,65),dyn*(36+14*depth),'harmony')
        if w in [3,7,9,10,11,14,15,19,22,23,29,30,34,36,38,39,40,43,45,46]:
            add(10,2.1,1.5,closest(51,ch,44,58),dyn*45,'harmony')
        if leader!=0 and (11<=w<=23 or 28<=w<=32 or 36<=w<=45):
            add(0,1.04,2.53,closest(67+round(9*depth),ch[:3],62,81),dyn*(32+11*depth),'harmony')
        # Pendular ostinato. The wind changes the number of pulses, the
        # signed E–W displacement reverses the broken chord.
        pool=[m for m in range(47,71) if m%12 in ch]
        step=1 if c['lon']>=a['lon'] else -1
        pulse=[0,6,10] if wind<.18 else [0,3,6,8,12,14] if wind<.53 else list(range(0,16,2)) if wind<.78 else [0,1,2,3,5,6,8,9,10,11,13,14,15]
        if w in (26,32,48,49):pulse=[0,3,6,8]
        if w==50:pulse=[0,8]
        for j,eighth in enumerate(pulse):
            off=[1,3,4,2,3,5,4,2][j%8]
            m=pool[off if step>0 else 6-off]
            instrument_id=7 if leader==13 else 13
            if w>=33 and w<=41 and j%3!=0:instrument_id=2
            add(instrument_id,eighth/4+.01+.009*np.cos(3*j),.45 if fast else .74,m,(41+10*wind+7*(j==0))*dyn,'ostinato')
        if w<2 or 7<=w<=26 or 33<=w<=50:
            add(13,0,1.8,root,dyn*52,'piano')
            if w<50 and w!=46:add(13,2.01,1.27,closest(root+7,ch[:3],root+4,root+10),dyn*40,'piano')
        if 8<=w<=26 or 34<=w<=42:
            for t in ([0,.75,1.5,2,2.75,3.5] if fast else [.5,1.5,2.5,3.5]):
                add(18,t+.012,.27,closest(53+(t>=2)*4,ch[:3],50,62),dyn*(39+14*wind),'pulse')
        if w in (5,8,12,16,19,22,25,31,33,37,40,46,49):
            add(11,2.52,.98,closest(87,ch[:3],81,94),dyn*38,'reflection')
        if w in (18,21,23,24,25,26,37,39):
            for j in range(3):
                m=closest(82+j*2,ch[:3],79,93)
                add(14,2.5+j*.375,.31,m,dyn*(31+4*j),'gust')
        if w in (8,12,15,16,18,19,20,21,22,23,24,25,26,32,37,38,39,40,44):
            for t in ([0,1.5,2.75] if depth>.73 else [0]):
                add(17,t,.78,closest(root+8,ch[:3],41,54),(42+28*depth)*(1 if not t else .77),'pulse')
    obj=dict(title='帕姆 · 南太平洋',length=208,track=track,windNotes=rows,windows=windows,notes=ns,chapters=CHAPTERS,markers=[[i*2,b] for i,a,b in CHAPTERS])
    table('wind_notes.csv',rows);table('windows.csv',windows)
    export(obj,BASE,120,(4,4),'Em')
    return obj
if __name__=='__main__':
    s=compile_piece()
    if '--audio' in sys.argv:render(s,BASE)
