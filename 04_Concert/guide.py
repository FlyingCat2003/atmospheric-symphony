"""Render the A4 listening guide. --preview reuses the originals as placeholders."""
import argparse, csv, math, io
from pathlib import Path
from playwright.sync_api import sync_playwright
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent
DEST = ROOT / '演奏修订说明.pdf'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--preview', action='store_true', help='watermarked layout test with original data only')
parser.add_argument('--proof', action='store_true', help='typeset real measurements only to work/win/preview.pdf')
args = parser.parse_args()
preview = args.preview

def read(name, total):
    title='帕姆' if name.startswith('pam') else '八日变奏'
    label='new_' if name.endswith('_new') else 'old_'
    with (ROOT/title/'响度测量.csv').open(encoding='utf-8-sig', newline='') as src:
        data = {(int(d['from_s']),int(d['to_s'])): (float(d[label+'LUFS']),float(d[label+'LRA_whole'] or '0')) for d in csv.DictReader(src)}
    assert (0,total) in data and (total-4,total) in data and all(math.isfinite(x) for pair in data.values() for x in pair), name
    return data

def tm(s):return f'{s//60:02}:{s%60:02}'
def num(x):return f'{x:.1f}'.replace('-','−')

def load(key):
    n=208 if key=='pam' else 132
    old=read(key,n)
    new=old if preview else read(key+'_new',n)
    assert old.keys()==new.keys(), f'{key} original and revised segment mismatch'
    ranges=sorted(k for k in old if k not in [(0,n),(n-4,n)] and (key!='pam' or k!=(0,16)))
    assert ranges[0][0]==0 and ranges[-1][1]==n-4 and all(a[1]==b[0] for a,b in zip(ranges,ranges[1:])), ranges
    return n, old,new,ranges
pieces={key:load(key) for key in ['variations','pam']}
values=[src[k][0]-src[0,n][0] for n,old,new,ranges in pieces.values() for src in (old,new) for k in ranges]
low=min(-12,4*math.floor((min(values)-.5)/4))
high=max(8,4*math.ceil((max(values)+.5)/4))

css="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>大气交响曲 · 演奏修订说明</title>
<style>
@page{size:A4;margin:0}*{box-sizing:border-box;print-color-adjust:exact}
body{font:15px/1.72 "PingFang SC","Microsoft YaHei",sans-serif;color:#163641;margin:0;background:#faf9f4}
article{width:210mm;height:297mm;position:relative;padding:13.8mm 16.5mm 15mm;background:#faf9f4;break-after:page}article:last-child{break-after:auto}
header,footer,.strap,.legend,.meta{display:flex;justify-content:space-between;align-items:center;font:12px/1.55 Menlo,"PingFang SC","Microsoft YaHei",sans-serif;letter-spacing:.06em;color:#136958}
header{padding-bottom:12px;border-bottom:1px solid #7eaa9e;margin-bottom:23px}
footer{position:absolute;left:16.5mm;right:16.5mm;bottom:12.5mm;border-top:1px solid #7eaa9e;padding-top:10px}
h1,h2,h3,p,figure{margin:0}h1,h2{font:700 38px/1.34 "Songti SC","SimSun",serif;letter-spacing:.02em;color:#0b303d}
h2{font-size:35px}h3{font-size:18px;line-height:1.5;margin:17px 0 5px;font-weight:600;color:#076554}
p{margin:6px 0 9px}.intro{margin-top:12px;font-size:17.5px;line-height:1.72}
strong,a,b{color:#096658}a{text-decoration:underline;text-underline-offset:3px;text-decoration-color:#589887}
.hero{margin:18px 0 19px;background:#0b303d;padding:17px 20px 15px;color:#f7f6f1}
.hero .strap{color:#b8e2d4;margin-bottom:10px}.hero p{margin:11px 0 0;font-size:14px;color:#e2efeb}
.track{display:grid;grid-template-columns:3fr 4fr 3fr 3fr 4fr 3fr;gap:2px}
.track span{display:block;background:#f1dec0;color:#72411c;padding:7px 0;text-align:center;font-size:14px}
.track span:nth-child(n+4){background:#b4e3d6;color:#0b4a45}
table{font-size:14px;line-height:1.62;border-collapse:collapse;width:100%}td,th{text-align:left;padding:8px 7px;border-bottom:1px solid #c8d7d1}
th{font-weight:500;color:#176354;background:#e1eee8}td:nth-child(2),td:nth-child(3){font:13px Menlo;white-space:nowrap}
.policy{display:grid;grid-template-columns:1fr 1fr;gap:30px}.policy p{margin-top:1px}
.note{font-size:13.5px;line-height:1.65;color:#435f68}.sources{margin-top:14px;border-top:1px solid #c8d7d1;padding-top:11px}
.meta{margin:13px 0 12px;color:#a25b31;font-size:13.5px;letter-spacing:.04em;justify-content:flex-start;gap:16px}
.meta span+span{border-left:1px solid #bfcac2;padding-left:16px}
.kpi{display:grid;grid-template-columns:1fr 1fr 1.2fr;gap:12px;background:#0b303d;color:#c3e3d9;font-size:13px;padding:15px 18px;margin:17px 0 16px}
.kpi div+div{border-left:1px solid #3a6067;padding-left:17px}.kpi span{white-space:nowrap;font:19px/1.3 Menlo;color:#fff;display:block;margin:8px 0 2px}
.kpi i{font-size:13px;color:#9bd9c7;font-style:normal}
.legend{font-size:13px;letter-spacing:0;margin-top:15px}.legend b{font-size:15px;font-weight:600}
.legend em{display:inline-block;width:24px;vertical-align:middle;margin-right:6px;border-top:3px solid #06796b}
.legend em:first-child{border-top:2px dashed #b76b34}
svg{display:block;width:100%;margin:4px 0 0}
.stops{display:grid;grid-template-columns:88px auto;margin-top:8px;align-items:baseline;gap:9px 6px}
.stops time{font:15px Menlo;color:#a4562c}.stops span{font-size:15px;line-height:1.6}
.preview{position:absolute;right:75px;top:80px;color:#b04d25;font-size:13px}
</style><body>"""

def page(i, title, text):
    mark='<div class="preview">排版预览 · 两线均为原版数据</div>' if preview else ''
    return f"""<article><header><span>大 气 交 响 曲　 /　 演 奏 修 订</span><span>{title}　 /　 0{i}</span></header>{mark}
    <main>{text}</main><footer><span>ATMOSPHERIC SYMPHONY　 /　 LISTENING NOTES</span><span>演奏修订说明　 ·　 0{i} / 03</span></footer></article>"""

def plot(key):
    n,old,new,ranges=pieces[key]
    scale=lambda t:47+597*t/(n-4)
    y=lambda v:16+162*(high-v)/(high-low)
    out=['<svg viewBox="0 0 669 210" xmlns="http://www.w3.org/2000/svg" font-family="Menlo" font-size="12" fill="#415f68">']
    for v in range(low, high+1, 4):
        c='#899f9b' if v==0 else '#d0dfd9'
        lab=str(v).replace('-','−') if v<=0 else f'+{v}'
        out.append(f'<path d="M47 {y(v)}H644" stroke="{c}" stroke-width="1"/><text x="35" y="{y(v)+4}" text-anchor="end">{lab}</text>')
    for t in ([0,32,64,96,132,164,204] if key=='pam' else [0,16,32,48,64,80,96,112,128]):
        x=scale(t)
        out.append(f'<path d="M{x} 16V182" stroke="#d4ddd7" stroke-dasharray="2 4"/><text x="{x}" y="201" text-anchor="middle">{tm(t)}</text>')
    for d,col,dash,w in [(new,'#06796b','',3),(old,'#b76b34','6 4',2.1)]:
        line='M47 '+str(y(d[ranges[0]][0]-d[0,n][0]))
        for k in ranges:
            line+=f' V{y(d[k][0]-d[0,n][0]):.2f} H{scale(k[1]):.2f}'
        attr=f'stroke-dasharray="{dash}"' if dash else ''
        out.append(f'<path d="{line}" stroke="{col}" fill="none" stroke-width="{w}" {attr}/>')
    out.append('</svg>')
    return ''.join(out)

def board(key):
    n,old,new,ranges=pieces[key]
    peak=(96,108) if key=='pam' else (80,92)
    gap=lambda a:num(a[peak][0]-a[ranges[0]][0])
    def metric(label,a,b,unit):return f'<div>{label}<span>{a} <i>→</i> {b} <i>{unit}</i></span></div>'
    return f"""<div class="kpi">{metric('整曲响度范围 LRA',num(old[0,n][1]),num(new[0,n][1]),'LU')}
    {metric('高潮与开篇的响度差',gap(old),gap(new),'LU')}
    {metric('整曲积分响度',num(old[0,n][0]),num(new[0,n][0]),'LUFS')}</div>
    <figure><div class="legend"><b>各段相对整曲的响度　/　LU</b><span><em></em>原版　　 <em></em>演奏版</span></div>
    {plot(key)}
    <figcaption class="note">横轴为原曲时间。每级台阶表示该段比整曲响或轻多少，0 线代表各自的整曲积分响度。比较开篇 {tm(0)}–{tm(ranges[0][1])} 与高潮 {tm(peak[0])}–{tm(peak[1])}。末尾 4 秒混响只计入整曲。</figcaption></figure>"""

intro=page(1,'对照试听',"""
<h1>同一句旋律，怎样走向高潮</h1>
<p class="intro">先记住开头的钢琴，再听它怎样让出位置。整支乐队最响的时候，是否还能辨认最初那句话？等音乐退远了，试着哼一遍。</p>
<div class="hero"><div class="strap"><span>A　原版　00:00–00:20</span><span>B　演奏版　00:20–00:40</span></div>
<div class="track"><span>开头 6″</span><span>高潮 8″</span><span>回落 6″</span><span>开头 6″</span><span>高潮 8″</span><span>回落 6″</span></div>
<p>每首各有一段 40 秒的对照音频。两版按整曲响度匹配，各小段保留原有强弱。试听时保持音量不变，先听完整的 40 秒，再跳到同一位置复听。</p></div>
<table><tr><th>对照文件中的时刻</th><th>《八日》原曲</th><th>《帕姆》原曲</th><th>留意什么</th></tr>
<tr><td>00:00 和 00:20</td><td>00:04–00:10</td><td>00:04–00:10</td><td>钢琴轻下来，旋律还清楚吗？</td></tr>
<tr><td>00:06 和 00:26</td><td>01:23–01:31</td><td>01:38–01:46</td><td>铜管把乐句推到了哪里？</td></tr>
<tr><td>00:14 和 00:34</td><td>02:00–02:06</td><td>03:04–03:10</td><td>回落时，哪些声音先退到远处？</td></tr></table>
<h3>为什么原版听起来一直很响</h3>
<p>原版的伴奏常常填满句间空隙。《八日》第一段离高潮只有 2.7 LU。《帕姆》在风峰前已经很响，01:22–01:36 与紧接着的十二秒只差 0.1 LU。旋律本身容得下更大的起伏。</p>
<p>混音也缩小了反差。用原谱重算，加入自动压峰后，《八日》的整曲响度范围从 4.9 降至 3.7 LU，《帕姆》从 9.2 降至 6.7 LU。这是可以单独测量的影响。</p>
<div class="policy"><section><h3>长渐强，分给不同乐器</h3>
<p><a href="https://www.gutenberg.org/files/33900/33900-h/33900-h.htm">里姆斯基-科萨科夫《配器法原理》</a>第 112 页把逐步加入声部写成一种渐强手法。这里保留原谱的音高、入点和时值，让弦乐先涨起来，木管跟进，铜管和定音鼓稍后才充分发力。</p></section>
<section><h3>短渐强，藏在一个音里</h3>
<p>参考<a href="https://www.vsl.co.at/tutorials/guides/orchestration-recipes/intro">维也纳交响音源配器教程</a>，钢琴用触键轻重分句，弦乐和管乐的长音在中途起伏。弱奏时稍收高频。合奏取消自动压峰，每首只用一个固定增益，保留句间的强弱关系。</p></section></div>
<p class="note sources">后两页的数据均按原版 → 演奏版排列。LUFS 表示响度，LU 表示响度差。按 <a href="https://tech.ebu.ch/docs/tech/tech3342.pdf">EBU Tech 3342</a>，LRA 取通过门限筛选的短时响度分布第 95 与第 10 百分位之差。这个数字描述全曲有多大起伏。高潮是否来得合时，还得听完整首。</p>""")

v=page(2,'全球气象',f"""
<h2>八日 · 主题变奏</h2>
<div class="meta"><span>D 小调</span><span>6/8 拍</span><span>每两小节 6 小时</span><span>02:12</span></div>
<p class="intro">试着跟钢琴一起数「一二三、四五六」。每小节有两次摇摆，旋律先往上跳，退一步，再向上跳得更远。把这三个动作记住，就能一路跟着它换乐器。</p>
{board('variations')}
<h3>为什么从 D 小调出发</h3>
<p>钢琴用 D、F、E、A 四音开场。D 到 F 的小三度点出底色，第四个音落在 A，像一句话还在等回答。途中穿插大和弦，主题听上去有了明暗变化。每到熟悉的音程再次出现，就能在不同地区交叠的气象声部里找到主线。</p>
<div class="stops"><time>00:16</time><span>长笛接过钢琴的句子。到 00:32，小提琴把起点移到 G，试着听出同样的起伏。</span>
<time>01:20</time><span>双簧管在高八度重述。八秒后小号接过来。听这次交接有没有带来第二次推动。</span>
<time>01:36</time><span>钢琴重回前景。等最后一句回到 D，听一听伴奏和主旋律各自在何时收轻。</span></div>
<p class="note sources">本页原版指《八日 · 主题变奏》。13 个地区的 182 个气象音沿用原来的出现时刻和积分时长。<a href="https://peretzlab.ca/wp-content/uploads/2020/12/dalla_bella_et_al_2001.pdf">Dalla Bella 等（2001）</a>发现调式和速度都会影响成人对音乐情绪的判断。把 D 小调和6/8 拍的摆动放在一起，是这首变奏曲的创作选择。</p>""")

p=page(3,'南太平洋',f"""
<h2>帕姆 · 南太平洋</h2>
<div class="meta"><span>E 小调 → G 小调</span><span>4/4 拍</span><span>每小节 3 小时</span><span>03:28</span></div>
<p class="intro">钢琴从 B 下落到 E，再经升 F 走到 G。记住这一落、两步上行。风暴越过巅峰，换了一种气旋形态，双簧管会用同样的轮廓把它带回来。</p>
{board('pam')}
<h3>最强的风里，为什么会安静四秒</h3>
<p>01:40，档案中的最大持续风首次达到 135 节。八秒后中心气压降至 896 百帕，风仍有 135 节。乐队此时退到只剩钢琴、钟琴与圆号。四秒的留白让人听清风暴内部的声音，也给下一句留下空间。这段停顿属于音乐叙事。</p>
<div class="stops"><time>01:22</time><span>小号领奏。留意高音弦乐、铜管与定音鼓合在一起前，乐队还能涨多少。</span>
<time>02:12</time><span>进入温带气旋阶段。双簧管把原来的旋律移高小三度，转到 G 小调。开头的下落动作还在，熟悉的乐句已经换了颜色。</span>
<time>02:36</time><span>持续风回升到 80 节，小号接句。听第二次起伏和第一次的距离。结尾回到 E，省略决定大小调的三音，只让空五度慢慢消散。</span></div>
<p class="note sources">路径与风压来自 <a href="https://doi.org/10.25921/82ty-9e16">NOAA IBTrACS v4r01</a>。圆号的 102 个音保留风功率密度积分决定的时长。<a href="https://philharmonia.co.uk/resources/instruments/horn/">英国爱乐乐团的圆号教学</a>介绍了它在弱奏时的融合感与强奏时的穿透力。这里用单音采样模拟，力度和音色变化仍有限。</p>""")

target=(Path(__file__).resolve().with_name('preview.pdf') if preview or args.proof else DEST)
with sync_playwright() as engine:
    browser=engine.chromium.launch(channel='chrome',headless=True)
    pg=browser.new_page()
    pg.emulate_media(media='print')
    pg.set_content(css+intro+v+p+'</body></html>')
    pg.evaluate('document.fonts.ready')
    margins=pg.evaluate("""Array.from(document.querySelectorAll('article')).map(a=>Math.round(a.querySelector('footer').getBoundingClientRect().top-a.querySelector('main').getBoundingClientRect().bottom))""")
    print('Content clearance (px)',margins)
    assert min(margins)>8
    assert pg.evaluate('Array.from(document.querySelectorAll(".kpi span")).every(e=>e.scrollWidth <= e.clientWidth+1)')
    pdf=pg.pdf(prefer_css_page_size=True,print_background=True)
    browser.close()
r=PdfReader(io.BytesIO(pdf))
assert len(r.pages)==3, len(r.pages)
links={str(ann.get_object().get('/A',{}).get('/URI','')) for pg in r.pages for ann in pg.get('/Annots',[])}
assert len(links-{''})>=6,links
target.write_bytes(pdf)
print(target,len(pdf),'bytes',len(links),'links')
