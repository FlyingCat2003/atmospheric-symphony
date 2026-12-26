"""Area-weighted ERA5 scores. Time: end of each hourly interval (UTC)."""
import datetime as dt, csv, json, base64
import numpy as np
from fetch import load, ROOT, START,HOURS
from geo.regions import assign,NAMES
OUT=ROOT/'score'
K=['升温','降温','风','降水']
UNIT=['K/h','K/h','m/s','mm/h']
RHO=1.225
LV=2.5e6
def utc(h):return (START+dt.timedelta(hours=int(h))).strftime('%Y-%m-%dT%H:00Z')
def table(name,rows):
    with (OUT/name).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,rows[0].keys()); w.writeheader();w.writerows(rows)
def grid(d):
    lat,lon=d['lat'],d['lon']
    assert np.allclose(lon,np.arange(240)*1.5) and np.allclose(np.abs(np.diff(lat)),1.5)
    mask=assign(lon,lat,d['lsm'])
    area=np.broadcast_to((np.sin(np.radians(np.minimum(90,lat+.75)))-np.sin(np.radians(np.maximum(-90,lat-.75))))/480,mask.shape)
    assert np.isclose(area.sum(),1) and set(mask.ravel())==set(range(13))
    return mask,area
def compute():
    d,_=load()
    mask,area=grid(d)
    t=np.diff(d['t'].astype(float),axis=0)
    H=abs(d['h'][1:].astype(float))
    V=np.hypot(d['u'][1:].astype(float),d['v'][1:].astype(float))
    P=d['p'][1:].astype(float)*1000
    print('negative precipitation',np.sum(P<0),P.min(),'mm')
    assert np.min(P)>-1e-5
    P=np.maximum(P,0)
    def pack(x):
        y=x[...,np.argsort((d['lon']+180)%360),:][...,np.argsort(-d['lat'])]
        return base64.b64encode(np.ascontiguousarray(y.swapaxes(-2,-1),dtype='uint8').tobytes()).decode()
    maps=[pack(np.clip(np.rint(t.reshape(-1,6,240,121).sum(1)*10)+120,0,240)),
          pack(np.clip(np.rint(V.reshape(-1,6,240,121).mean(1)*10),0,250)),
          pack(np.clip(np.rint(P.reshape(-1,6,240,121).sum(1)*10),0,250))]
    (OUT/'fields.json').write_text(json.dumps(dict(maps=maps,mask=pack(mask))))
    stats=[];events=[];hours=[]
    for r,name in enumerate(NAMES):
        m=mask==r
        weights=area[m]/area[m].sum()
        stats.append(dict(region=r,name=name,cells=int(m.sum()),area_fraction=area[m].sum()))
        a,b,c,e=[x[:,m] for x in (t,H,V,P)]
        def avg(x):return np.sum(x*weights,axis=-1)
        q=np.array([avg(np.maximum(a,0)),avg(np.maximum(-a,0)),avg(c),avg(e)])
        J=np.array([avg(b*(a>0))*3600,avg(b*(a<0))*3600,avg(.5*RHO*c**3)*3600,avg(e)*LV])
        for h in range(HOURS):
            hours.append(dict(end_utc=utc(h+1),r=r,region=name,t2m_K=avg(d['t'][h+1,m]),delta_K=avg(a[h]),warm_K_h=q[0,h],cool_K_h=q[1,h],wind_m_s=q[2,h],precip_mm=q[3,h],sensible_signed_W_m2=avg(d['h'][h+1,m]),warm_J_m2=J[0,h],cool_J_m2=J[1,h],wind_J_m2=J[2,h],precip_J_m2=J[3,h]))
        for w in range(HOURS//6):
            sl=slice(w*6,w*6+6)
            for k in range(4):
                peak_idx=int(np.argmax(q[k,sl]))+w*6
                events.append(dict(id=f'{w:02}-{r:02}-{k}',w=w,start_utc=utc(w*6),end_utc=utc(w*6+6),r=r,region=name,k=k,phenomenon=K[k],energy_J_m2=float(J[k,sl].sum()),peak=float(q[k,peak_idx]),unit=UNIT[k],peak_end_utc=utc(peak_idx+1),peak_hour=1+peak_idx%6))
    table('areas.csv',stats);table('hourly.csv',hours);table('windows.csv',events)
    print(stats); return events
if __name__=='__main__':compute()
