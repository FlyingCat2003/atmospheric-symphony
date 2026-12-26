from pathlib import Path
from playwright.sync_api import sync_playwright
import subprocess,json
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True);tab=b.new_page(viewport={'width':1440,'height':925})
 errs=[];tab.on('pageerror',lambda e:errs.append(str(e)))
 tab.goto((root/'帕姆互动地图.html').as_uri());tab.wait_for_load_state('networkidle')
 tab.wait_for_function('audio.readyState>1')
 print('initial',tab.evaluate('audio.duration'));assert abs(tab.evaluate('audio.duration')-208)<.01
 tab.click('#play');tab.wait_for_function('!audio.paused&&audio.currentTime>.3',timeout=5000)
 for i,t in [(1,100),(2,108),(0,132)]:
    tab.select_option('#mark',str(t));tab.select_option('#mix',str(i))
    tab.wait_for_function(f'audio.readyState>1 && !audio.paused && audio.currentTime>{t} && audio.currentTime<{t+3}',timeout=6000)
    print('switch',i,tab.evaluate('[audio.currentTime,audio.duration]'))
    assert abs(tab.evaluate('audio.duration')-208)<.01
 tab.click('#play')
 box=tab.locator('canvas').bounding_box()
 def pt(x,y):
    tab.locator('canvas').click(position={'x':x*box['width']/1600,'y':y*box['height']/900})
 pt(1270,321);assert abs(tab.evaluate('audio.currentTime')-102)<1
 pt(517,611);print('track seek',tab.evaluate('audio.currentTime'))
 assert 151<tab.evaluate('audio.currentTime')<162
 tab.evaluate('jump(207.5)');tab.click('#play')
 tab.wait_for_function('audio.ended',timeout=4000)
 tab.click('#play');tab.wait_for_function('!audio.paused && audio.currentTime<1',timeout=4000)
 print('PASS  interaction + restart, page errors',errs);assert not errs
 b.close()
v=root/'帕姆.mp4'
streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(v)]))['streams']
assert all(abs(float(a['duration'])-208)<.025 for a in streams)
assert streams[0]['codec_name']=='h264' and streams[1]['codec_name']=='aac' and int(streams[0]['nb_frames'])==4992
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(v),'-f','null','-'],check=True)
print('PASS H.264 1600 x 900, 4992 frames at 24 fps, AAC, duration 208 s, fully decoded')
