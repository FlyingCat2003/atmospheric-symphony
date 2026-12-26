"""Cyclone PAM (2015), IBTrACS v4r01, SP main track.
Standard library only. Offline: python3 extract.py. Source check: python3
extract.py --source /path/to/ibtracs.SP.list.v04r01.csv (or --download).
Use --write to export a new dataset in a fresh directory.
"""
from pathlib import Path
from datetime import datetime, timedelta
from bisect import bisect_left
import io, csv, json, hashlib, argparse, subprocess, tempfile
ROOT = Path(__file__).resolve().parent
BASE = "https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r01/access/csv/ibtracs.SP.list.v04r01.csv"
SID = "2015066S08170"
F = "ibtracs.PAM.2015.raw.csv"
def digest(b):return hashlib.sha256(b).hexdigest()
def extract(data):
    lines=data.splitlines(keepends=True)
    return b"".join(lines[:2]+[s for s in lines[2:] if s.startswith(SID.encode()+b",")])
def table(rows):
    f=io.StringIO()
    w=csv.DictWriter(f,rows[0].keys(),lineterminator="\n")
    w.writeheader();w.writerows(rows)
    return f.getvalue().encode('utf-8')
def fmt(t):return t.strftime('%Y-%m-%dT%H:%MZ')
def project(raw):
    rdr=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    units=next(rdr)
    assert units['WMO_WIND']=='kts' and units['WMO_PRES']=='mb'
    src=[{k:v.strip() for k,v in row.items()} for row in rdr]
    assert len(src)==110 and all(r['SID']==SID and r['NAME']=='PAM' and r['TRACK_TYPE']=='main' and r['SEASON']=='2015' for r in src)
    names='SID ISO_TIME BASIN NATURE TRACK_TYPE LAT LON IFLAG WMO_AGENCY WMO_WIND WMO_PRES NADI_LAT NADI_LON NADI_CAT NADI_WIND NADI_PRES WELLINGTON_LAT WELLINGTON_LON WELLINGTON_WIND WELLINGTON_PRES BOM_WIND BOM_PRES USA_AGENCY USA_STATUS USA_ATCF_ID USA_WIND USA_PRES STORM_SPEED STORM_DIR'.split()
    clean=[{k:r[k] for k in names} for r in src]
    index={datetime.fromisoformat(r['ISO_TIME']):r for r in src}
    assert len(index)==len(src)
    reports=sorted(t for t,r in index.items() if r['WMO_WIND'] and r['WMO_PRES'])
    assert len(reports)==77
    for t in reports:
        r=index[t];a=r['WMO_AGENCY'].upper()
        assert a in ['NADI','WELLINGTON']
        assert r[a+'_WIND']==r['WMO_WIND'] and r[a+'_PRES']==r['WMO_PRES']
        assert r['IFLAG'][8+(a=='WELLINGTON')]=='O'
    regular=[]
    for i in range(103):
        t=reports[0]+timedelta(hours=3*i)
        r=index[t];j=bisect_left(reports,t)
        b=reports[j];a=t if t==b else reports[j-1]
        f=0 if t==b else (t-a)/(b-a)
        def val(k):return round((1-f)*int(index[a][k])+f*int(index[b][k]),6)
        agency=index[a]['WMO_AGENCY']
        if agency!=index[b]['WMO_AGENCY']:agency+='+'+index[b]['WMO_AGENCY']
        regular.append(dict(i=i,time_utc=fmt(t),lat=r['LAT'],lon=r['LON'],wind_kt=val('WMO_WIND'),pres_hpa=val('WMO_PRES'),nature=r['NATURE'],source=agency,interpolated=int(t!=b),from_utc=fmt(a),to_utc=fmt(b),iflag=r['IFLAG'],track_type=r['TRACK_TYPE']))
    assert t==reports[-1] and sum(x['interpolated'] for x in regular)==33
    assert regular[50]['wind_kt']==max(x['wind_kt'] for x in regular)==135
    assert regular[54]['pres_hpa']==min(x['pres_hpa'] for x in regular)==896
    assert regular[66]['nature']=='ET'
    return {F:raw,'pam_agencies.csv':table(clean),'pam_3h.csv':table(regular)}
def main():
    p=argparse.ArgumentParser()
    group=p.add_mutually_exclusive_group();group.add_argument('--source',type=Path);group.add_argument('--download',action='store_true')
    p.add_argument('--write',action='store_true')
    args=p.parse_args()
    full=None
    if args.source:full=args.source.read_bytes()
    if args.download:
        full=subprocess.check_output(['curl','-fsSL','--retry','3','--max-time','240',BASE])
    res=project(extract(full) if full else (ROOT/F).read_bytes())
    meta=dict(url=BASE,access_local='2026-12-27 Asia/Shanghai',SID=SID,source_sha256=digest(full) if full else None,sha256={k:digest(v) for k,v in res.items()})
    man=ROOT/'pam_manifest.json'
    if args.write:
        if full is None: p.error('--write requires --download or --source')
        for name,b in res.items():
            with (ROOT/name).open('xb') as f:f.write(b)
        with man.open('x') as fp:json.dump(meta,fp,indent=2)
    ref=json.loads(man.read_text())
    for name,b in res.items():
        assert b==(ROOT/name).read_bytes() and digest(b)==ref['sha256'][name],name
    if full and digest(full)!=ref['source_sha256']:
        print("Source updated, but selected rows unchanged")
    print("PASS. 110 rows (main), 77 reported WMO pairs. 103 regular points including 33 linear intensity fills.")
if __name__=='__main__':main()
