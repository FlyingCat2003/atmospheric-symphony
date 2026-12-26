from pathlib import Path
from playwright.sync_api import sync_playwright
import csv,json,statistics
root=Path(__file__).resolve().parents[1]
s=json.loads((root/'score/performance.json').read_text())
data=s['track']
en=[n['energy_J_m2']/1e6 for n in s['windNotes']]
style="""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>帕姆 · 南太平洋 ｜ 路径与乐谱</title>
<style>
@page{size:A4;margin:0}*{box-sizing:border-box}body{font:15px/1.68 "PingFang SC","Microsoft YaHei",sans-serif;margin:0;color:#132e3b;background:#d1dfe1}
article{height:297mm;width:210mm;padding:14mm 16.5mm 16mm;position:relative;background:#fbfaf6;margin:auto;break-after:page}article:last-child{break-after:auto}
header,footer{display:flex;align-items:center;justify-content:space-between;color:#146758;font:12px/1.6 Menlo,monospace;letter-spacing:.05em}
header{border-bottom:1px solid #96b5ab;margin-bottom:20px;padding-bottom:11px}
footer{position:absolute;left:16.5mm;right:16.5mm;bottom:13mm;border-top:1px solid #96b5ab;padding-top:9px}
h1,h2,h3,p{margin:0}h1,h2{font-family:"Songti SC",serif;font-size:37px;line-height:1.35;color:#0d303d;margin-bottom:12px}
h3{margin:15px 0 5px;font-size:18px;font-weight:600;color:#076558}p{margin:6px 0 9px}
.lead{font-size:17.5px;line-height:1.68}strong,a{color:#0a665c}
table{font-size:14px;border-collapse:collapse;width:100%;margin:8px 0 9px;text-align:left;line-height:1.5;font-variant-numeric:tabular-nums}
th,td{padding:4px 8px;text-align:left;border-bottom:1px solid #c8d8d5}th{background:#dfeee8;font-size:13px}
td:first-child{color:#0c6b5a;white-space:nowrap} small,.small{font-size:13px;line-height:1.58;color:#415d69}
img{display:block;width:100%;margin:13px 0 4px}
figure{background:#0b2733;color:#e7f6f1;padding:15px 18px;margin:15px 0;font:14px/1.85 Menlo,"PingFang SC",monospace}
aside{border-left:3px solid #509d90;background:#e2efea;margin:15px 0;padding:12px 16px}
@media print{*{print-color-adjust:exact}}
</style>"""
def article(i,heading,body):
    return f'<article><header><span>大 气 交 响 曲　 /　 PAM　·　2015</span><span>0{i}　 /　 {heading}</span></header><main>{body}</main><footer><span>NOAA  IBTrACS  v4r01　 /　 2015066S08170</span><span>帕姆　 /　 0{i}　·　02</span></footer></article>'
one=article(1,'路径与乐句',"""
<h1>帕姆 · 南太平洋</h1>
<p class="lead">开头钢琴从 B4 落到 E4，随后向上走到 F♯4、G4。这一句先在海面上徘徊，随着风力增强升高八度，转为温带气旋时又换了调性。</p>
<img src="路径截帧.png" alt="2015 年 3 月 13 日 12 UTC 的路径与风压曲线，靠近瓦努阿图的局部放大图">
<small>01:41　发光标记沿相邻位置移动，风压读数保留本区间起点值。光圈是音乐提示，无法指示气旋大小。</small>
<h3>沿着最佳路径听一次</h3>
<table><tr><th>播放时间</th><th>3 月 UTC</th><th>档案事件与配器</th></tr>
<tr><td>00:00</td><td>07 日 06 时</td><td>记录从 20 节开始。钢琴引出下行五度。</td></tr>
<tr><td>00:32</td><td>09 日 06 时</td><td>Nadi 首次记作 1 级。钢琴完整重述，拨弦加入。</td></tr>
<tr><td>01:22</td><td>12 日 09 时</td><td>Nadi 首次记作 5 级。小号领奏，密集伴奏推进。</td></tr>
<tr><td>01:40</td><td>13 日 12 时</td><td>首达 135 节。高音弦乐、铜管与定音鼓叠合。</td></tr>
<tr><td>01:48</td><td>14 日 00 时</td><td>最低 896 hPa，仍有 135 节。只留钢琴、钟琴和圆号。</td></tr>
<tr><td>02:12</td><td>15 日 12 时</td><td>首次标为温带气旋。双簧管从 D5 起句，进入 G 小调。</td></tr>
<tr><td>02:36</td><td>17 日 00 时</td><td>持续风回升至 80 节。小号接过变调后的主题。</td></tr>
<tr><td>03:24</td><td>20 日 00 时</td><td>记录止于 50 节。以空五度的余响再延续四秒。</td></tr></table>
<p class="small">全长 3 分 28 秒。打开「帕姆互动地图」切换合奏、主题与圆号。钢琴在最低气压时的留白是作曲选择，不表示实测无风，也不意味着某地恰好处在风眼。</p>""")
two=article(2,'数据与配器',f"""
<h2>一条路径，三种听法</h2>
<p>作品取自 <a href="https://doi.org/10.25921/82ty-9e16">NOAA IBTrACS v4r01</a> 的南太平洋主路径。3 月 7 日 06 时至 20 日 00 时 UTC 共 306 小时。每 3 小时压缩成两秒，一小节 4/4 正好容纳一个区间，120 BPM，102 小节。</p>
<h3>一　跟随圆号，听风力如何持续</h3>
<p>取 Nadi 与 Wellington 的 10 分钟最大持续风 v，节数乘 1852 / 3600 换为 m/s。用固定空气密度 1.225 kg/m³，先计算风功率密度，再按相邻端点作梯形积分。E 是单位迎风截面的能量代理。</p>
<figure>Fᵢ = 0.5 × 1.225 × vᵢ³<br>Eᵢ = 10,800 × (Fᵢ + Fᵢ₊₁) / 2<br>zᵢ = ln(1 + Eᵢ / median(E))<br>持音秒数 = 0.36 + 1.52 × (zᵢ − min(z)) / (max(z) − min(z))</figure>
<p>102 个区间的 E 中位数为 {statistics.median(en):.1f} MJ/m²。起始窗为 {en[0]:.1f} MJ/m²，圆号持音 0.36 秒。第 51 窗为 {en[50]:.1f} MJ/m²，持音 1.88 秒。圆号音高围绕最大风速给出的目标，在和弦中兼顾前一个音及风势变化。</p>
<h3>二　跟随主题，听一次转向</h3>
<p>四音动机、和弦走向和乐器交接由作曲者设计。气旋强盛时，小提琴把开头主题抬高八度，最低气压时收掉大部分织体。温带转化后，原来 B–E–F♯–G 的轮廓移成 D–G–A–降 B。最后钢琴回到原调，观测记录有了终点，音乐保留未完全解决的张力。</p>
<h3>三　听伴奏怎样回应资料</h3>
<p>每六小时取中间时刻的风速和气压。风越强，分解音型通常越密，分为 3、6、8、13 次。经度位移方向控制音型的上下翻转。气压越低，低音与中提琴延长，六小时降压幅度还参与调整主奏力度和装饰音。过门、留白与结尾有单独编排。</p>
<aside>110 条原始记录中有 77 对 WMO 风压。等距时间轴直接采用 70 对，另 33 对由邻近原报按时间线性补齐，图上用空心点表示。62 个积分区间至少有一端使用补值。风能代理未纳入风圈面积和空间分布，不能解释为整场气旋的总能量。</aside>
<p class="small"><a href="https://www.ncei.noaa.gov/sites/default/files/2025-09/IBTrACS_v04r01_column_documentation.pdf">NOAA 字段说明</a> · <a href="https://www.met.gov.fj/aifs_prods/ACS-2015.pdf#page=14">斐济气象局年报</a> · Natural Earth 1:10m · UNGEGN · VSCO 2 CE。ET 为首次温带标记，后续 NR 表示性质未报告。最佳路径的首尾不同于物理生成和完全消散时刻。</p>""")
out=root/'docs/帕姆_路径与乐谱.html';out.write_text(style+one+two+'</html>')
with sync_playwright() as playwright:
    b=playwright.chromium.launch(channel='chrome',headless=True)
    p=b.new_page();p.goto(out.as_uri());p.emulate_media(media='print');p.evaluate('document.fonts.ready')
    margins=p.evaluate("""Array.from(document.querySelectorAll('article')).map(a=>a.querySelector('footer').getBoundingClientRect().top-a.querySelector('main').getBoundingClientRect().bottom)""")
    print(margins);assert min(margins)>10
    p.pdf(path=str(root/'帕姆_路径与乐谱.pdf'),format='A4',prefer_css_page_size=True,print_background=True)
    b.close()
