"""Build a standalone HTML score, optionally export a film from its canvas."""
from fetch import ROOT
from pathlib import Path
import argparse,base64,subprocess,json,tempfile,os
from playwright.sync_api import sync_playwright
B=ROOT/'src'
def encode(b):return base64.b64encode(b).decode()
def page(interactive):
    audio=[]
    if interactive:
        audio.append(encode((ROOT/'audio/八日.mp3').read_bytes()))
        for path in sorted((ROOT/'audio/stems').glob('*.wav')):
            # A file lets ffmpeg write exact sample counts in the MP3 header.
            with tempfile.TemporaryDirectory() as tmp:
                dst=Path(tmp)/'stem.mp3'
                subprocess.run(['ffmpeg','-loglevel','error','-i',str(path),'-c:a','libmp3lame','-b:a','112k',str(dst)],check=True)
                audio.append(encode(dst.read_bytes()))
        assert len(audio)==14
    src=(B/'player.html').read_text()
    for s,f in [('SCORE','score/score.json'),('FIELDS','score/fields.json'),('COAST','src/geo/coast.json')]:
        src=src.replace('__'+s+'__',(ROOT/f).read_text())
    return src.replace('__AUDIO__',json.dumps(audio))
def film(target,still=None):
    fps=24
    with sync_playwright() as p, tempfile.TemporaryDirectory() as td:
        browser=p.chromium.launch(channel='chrome',headless=True)
        screen=browser.new_page(viewport=dict(width=1600,height=900))
        screen.on('pageerror',lambda e:print('browser error',e,flush=True))
        tmp=Path(td)/'view.html';tmp.write_text(page(False))
        screen.goto(tmp.as_uri());screen.wait_for_load_state('networkidle')
        if still is not None:
            screen.evaluate('(t)=>draw(t)',still)
            screen.locator('canvas').screenshot(path=str(target))
        else:
            cmd=['ffmpeg','-y','-loglevel','error','-f','image2pipe','-c:v','mjpeg','-framerate',str(fps),'-i','-','-i',str(ROOT/'audio/八日.wav'),'-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-vf','scale=out_color_matrix=bt709:out_range=tv','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-c:a','aac','-b:a','256k','-movflags','+faststart','-metadata','title=八日 · 大气交响曲',str(target)]
            with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
                for i in range(132*fps):
                    frame=screen.evaluate("t=>{draw(t);return cv.toDataURL('image/jpeg',.96).split(',')[1]}",i/fps)
                    proc.stdin.write(base64.b64decode(frame))
                    if i%(fps*10)==0:print('seconds',i//fps,flush=True)
                proc.stdin.close();assert proc.wait()==0
        browser.close()
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--still',type=float)
    p.add_argument('--output')
    p.add_argument('--video',action='store_true')
    a=p.parse_args()
    if a.video or a.still is not None:film(Path(a.output) if a.output else ROOT/'八日.mp4',a.still)
    else:(ROOT/'互动总谱.html').write_text(page(True))
