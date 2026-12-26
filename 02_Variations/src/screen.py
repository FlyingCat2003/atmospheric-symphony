"""Offline score player and optional MP4 export. Run in the edition's src directory or its parent."""
from pathlib import Path
import argparse,base64,subprocess,json,tempfile
from playwright.sync_api import sync_playwright
B=Path(__file__).resolve().parent
ROOT=B.parent
W,H,FPS=1600,900,24
def page(playable):
    score=json.loads((ROOT/'score/performance.json').read_text())
    assert len(score['windows'])==32 and len(score['sections'])==4 and score['length']==132
    banks=[]
    if playable:
        for name in ['八日变奏','主题独奏']:
            banks.append(base64.b64encode((ROOT/('audio/'+name+'.mp3')).read_bytes()).decode('ascii'))
    html=(B/'player.html').read_text()
    for label,path in [('SCORE','performance'),('FIELDS','fields'),('COAST','coast')]:
        html=html.replace('__'+label+'__',(ROOT/('score/'+path+'.json')).read_text().replace('</','<\\/'))
    return html.replace('__AUDIO__',json.dumps(banks))
def film(target,still=None):
    with sync_playwright() as p, tempfile.TemporaryDirectory() as td:
        browser=p.chromium.launch(channel='chrome',headless=True)
        screen=browser.new_page(viewport=dict(width=W,height=H))
        screen.on('pageerror',lambda e:print('browser error',e,flush=True))
        tmp=Path(td)/'view.html';tmp.write_text(page(False))
        screen.goto(tmp.as_uri());screen.evaluate('document.fonts.ready')
        if still is not None:
            screen.evaluate('(t)=>draw(t)',still)
            target.write_bytes(base64.b64decode(screen.evaluate("cv.toDataURL().split(',')[1]")))
        else:
            cmd=['ffmpeg','-y','-loglevel','error','-f','image2pipe','-c:v','mjpeg','-framerate',str(FPS),'-i','-','-i',str(ROOT/'audio/八日变奏.wav'),'-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-vf','scale=out_color_matrix=bt709:out_range=tv','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-c:a','aac','-b:a','256k','-movflags','+faststart','-metadata','title=八日 · 主题变奏','-metadata','comment=Contains modified Copernicus Climate Change Service information 2021. Neither the European Commission nor ECMWF is responsible for any use of this information.',str(target)]
            with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
                for i in range(132*FPS):
                    frame=screen.evaluate("t=>{draw(t);return cv.toDataURL('image/jpeg',.962).split(',')[1]}",i/FPS)
                    proc.stdin.write(base64.b64decode(frame))
                    if i%(FPS*16)==0:print('seconds',i//FPS,flush=True)
                proc.stdin.close()
                if proc.wait()!=0:raise RuntimeError('ffmpeg failed')
        browser.close()
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--still',type=float)
    p.add_argument('--output')
    p.add_argument('--video',action='store_true')
    a=p.parse_args()
    if a.video or a.still is not None:
        film(Path(a.output) if a.output else ROOT/('八日变奏.mp4' if a.still is None else '总谱截帧.png'),a.still)
    else:
        target=Path(a.output) if a.output else ROOT/'互动总谱.html'
        target.write_text(page(True))
