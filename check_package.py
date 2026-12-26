"""Check the offline edition against its SHA-256 list. No network or additional modules."""
from pathlib import Path
from hashlib import sha256
ROOT=Path(__file__).resolve().parent
def digest(path):
    h=sha256()
    with path.open('rb') as fp:
        for chunk in iter(lambda:fp.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()
def verify(folder=ROOT):
    count=0
    errors=[]
    for line in (folder/'CHECKSUMS.sha256').read_text(encoding='utf-8-sig').splitlines():
        expected,rel=line.split('  ',1)
        path=(folder/rel).resolve()
        if folder not in path.parents or not path.is_file() or digest(path)!=expected:
            errors.append(rel)
        count+=1
    if errors:
        raise SystemExit('缺失或内容已变化的文件\n'+'\n'.join(errors))
    if not count:raise SystemExit('校验清单为空')
    print('SHA-256 校验通过。清单内文件共 %d 个。'%count)
if __name__=='__main__':
    verify()
