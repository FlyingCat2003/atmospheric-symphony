"""Natural Earth land v5.1.1, southwest Pacific window (requires pyshp, shapely >= 2.1)."""
import argparse,hashlib,json,subprocess,tempfile
from pathlib import Path
import shapefile
from shapely import Polygon, Point, box, unary_union, get_parts, segmentize, set_precision
from shapely.affinity import translate
URL='https://naturalearth.s3.amazonaws.com/10m_physical/ne_10m_land.zip'
HASH='e547d749445eaa0964aba76738090ec88f5e63c4585122170f98c67a7ea922dc'
ROOT=Path(__file__).resolve().parent
def make(src):
    assert hashlib.sha256(src.read_bytes()).hexdigest()==HASH
    pieces=[]
    # Keep outer rings only. ESRI shapefiles use clockwise exterior rings.
    with shapefile.Reader(str(src)) as source:
        for sh in source.iterShapes():
            pos=list(sh.parts)+[len(sh.points)]
            for u,v in zip(pos,pos[1:]):
                p=Polygon(sh.points[u:v])
                if p.exterior.is_ccw:continue
                l,b,r,t=p.bounds
                if b>0 or t<-58 or (l>-140 and r<145):continue
                for lo,hi,shift in [(145,180,0),(-180,-140,360)]:
                    if l>hi or r<lo:continue
                    cut=p.intersection(box(lo,-58,hi,0))
                    if not cut.is_empty:pieces.append(translate(cut,shift))
    surface=unary_union(pieces,grid_size=1e-6)
    polygons=[]
    for p in get_parts(surface):
        if p.geom_type!='Polygon' or p.is_empty:continue
        tol=.008 if p.intersects(box(166,-21,171,-12)) else .02
        geom=segmentize(p.simplify(tol,preserve_topology=True),1)
        geom=set_precision(geom,.00001)
        if geom.is_empty:continue
        assert geom.is_valid
        for part in get_parts(geom):
            ring=[[round(x,5),round(y,5)] for x,y in part.exterior.coords]
            assert ring[0]==ring[-1] and len(ring)>3
            assert all(145<=x<=220 and -58<=y<=0 for x,y in ring)
            assert all(abs(a[0]-b[0])<=1.0001 for a,b in zip(ring,ring[1:]))
            polygons.append(ring)
    polygons.sort(key=lambda r:-Polygon(r).area)
    for city in [(168.362,-17.7206),(178.441,-18.141),(174.76,-36.85)]:
        assert any(Polygon(r).distance(Point(city))<.025 for r in polygons),city
    e=next(r for r in polygons if Polygon(r).contains(Point(168.362,-17.7206)))
    print('Outer rings / vertices / Efate vertices',len(polygons),sum(map(len,polygons)),len(e))
    dst=ROOT/'land.json'
    dst.write_text(json.dumps(polygons,separators=(',',':'))+'\n')
    print('sha256',hashlib.sha256(dst.read_bytes()).hexdigest())
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--zip',type=Path)
    opt=p.parse_args()
    if opt.zip:make(opt.zip)
    else:
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'ne_10m_land.zip'
            subprocess.run(['curl','-fsSL','--retry','3','--max-time','180',URL,'-o',str(src)],check=True)
            make(src)
