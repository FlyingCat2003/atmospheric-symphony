"""Offline score player and optional MP4 export. Run in the edition's src directory or its parent."""
from pathlib import Path
import argparse,base64,subprocess,json,tempfile
from playwright.sync_api import sync_playwright
B=Path(__file__).resolve().parent
ROOT=B.parent
W,H,FPS=1600,900,24
def page(playable):
    score=json.loads((ROOT/'score/performance.json').read_text())
    assert len(score['track'])==103 and score['length']==208
    banks=[]
    if playable:
        for name in ['帕姆','主题独奏','风能圆号']:
            banks.append(base64.b64encode((ROOT/('audio/'+name+'.mp3')).read_bytes()).decode('ascii'))
    html=(B/'player.html').read_text().replace('__SCORE__',json.dumps(score,ensure_ascii=False)).replace('__LAND__',(ROOT/'geo/land.json').read_text())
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
            cmd=['ffmpeg','-y','-loglevel','error','-f','image2pipe','-c:v','mjpeg','-framerate',str(FPS),'-i','-','-i',str(ROOT/'audio/帕姆.wav'),'-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-vf','scale=out_color_matrix=bt709:out_range=tv','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-c:a','aac','-b:a','256k','-movflags','+faststart','-metadata','title=帕姆 · 南太平洋','-metadata','comment=NOAA IBTrACS v4r01 SP 2015066S08170. Natural Earth. VSCO 2 CE.',str(target)]
            with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
                for i in range(208*FPS):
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
        film(Path(a.output) if a.output else ROOT/('帕姆.mp4' if a.still is None else '总谱截帧.png'),a.still)
    else:
        target=Path(a.output) if a.output else ROOT/'帕姆互动地图.html'
        target.write_text(page(True))
