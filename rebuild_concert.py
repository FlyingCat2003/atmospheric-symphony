"""Build the concert edition in a new folder. Requires Python 3.12 and 04_Concert dependencies."""
from pathlib import Path
import sys, subprocess, re, shutil, json, csv, os
ROOT=Path(__file__).resolve().parent
def refresh(dst):
    page=dst/'对照聆听.html'
    body=page.read_text(encoding='utf8')
    for name in ('帕姆','八日变奏'):
        with (dst/name/'响度测量.csv').open(encoding='utf-8-sig',newline='') as file:
            rows=list(csv.DictReader(file))
        whole=rows[0]
        dur=int(whole['to_s'])
        old,new=[float(whole[p+'_LUFS']) for p in ('old','new')]
        lra=[float(whole[p+'_LRA_whole']) for p in ('old','new')]
        if new>old:raise ValueError('新版本响度超过原版，请核对对照页的衰减方向。')
        seg=[]
        end=0
        for r in rows[1:]:
            a,b=int(r['from_s']),int(r['to_s'])
            if name=='帕姆' and (a,b)==(0,16):continue
            if a!=end or b<=a:raise ValueError('响度测量时间轴不连续')
            seg.append([a,float(r['old_LUFS']),float(r['new_LUFS'])])
            end=b
        if end!=dur:raise ValueError('时长不匹配')
        start=body.index("{name:'"+name+"'")
        stop=body.index('hint:',start)
        part=body[start:stop]
        if ('len:'+str(dur)+',') not in part:raise ValueError('曲长已改变')
        part,n=re.subn(r'cut:.*?lra:\[.*?\]',f'cut:{old-new:.1f},total:{new:.1f},lra:{json.dumps(lra)}',part)
        part,m=re.subn(r'seg:\[\[.*?\]\]','seg:'+json.dumps(seg,allow_nan=False),part)
        if (n,m)!=(1,1):raise ValueError('对照播放器模板不匹配')
        body=body[:start]+part+body[stop:]
    body=body.replace("includes('04_Concert')", "includes('Concert_Rebuilt')")
    page.write_text(body,encoding='utf-8')
def main():
    from check_package import verify
    verify(ROOT)
    dst=ROOT/'Concert_Rebuilt'
    if dst.exists():raise SystemExit('Concert_Rebuilt 已存在，请另存后重试。原件未修改。')
    src=ROOT/'04_Concert'
    dst.mkdir()
    for f in src.iterdir():
        if f.is_file() and f.suffix in ('.py','.html','.txt','.md'):
            shutil.copy2(f,dst/f.name)
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
    for script in ('perform.py','compare.py','diagnose.py','guide.py'):
        print('运行',script,flush=True)
        subprocess.run([sys.executable,'-X','utf8',str(dst/script)],cwd=dst,env=env,check=True)
    refresh(dst)
    print('演奏版、MIDI、分轨、响度测量、对照页与 PDF 已生成。',dst)
if __name__=='__main__':main()
