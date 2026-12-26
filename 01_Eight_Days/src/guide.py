"""Build the six-page printable listening guide for this edition from score data."""
from fetch import ROOT
from playwright.sync_api import sync_playwright
import csv,json
from pathlib import Path
def read(file):return list(csv.DictReader((ROOT/'score'/file).open(encoding='utf-8-sig')))
s=json.loads((ROOT/'score/score.json').read_text())
ev={a['id']:a for a in s['events']}
style="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>八日 ｜ 大气交响曲 · 聆听与算法</title>
<style>
@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;color:#162d38;background:#d9e2e5;font:15px/1.68 "PingFang SC","Microsoft YaHei",sans-serif}
article{width:210mm;height:297mm;background:#fafaf6;position:relative;margin:0 auto;padding:15mm 17mm 16mm;break-after:page}article:last-of-type{break-after:auto}
header,footer{display:flex;justify-content:space-between;color:#386260;font:12px/1.5 Menlo,monospace;letter-spacing:.07em}
header{padding-bottom:10px;border-bottom:1px solid #91aca7;margin-bottom:23px}
footer{position:absolute;bottom:13mm;left:17mm;right:17mm;border-top:1px solid #adc2bb;padding-top:9px}
h1,h2,h3,p{margin:0}h1,h2{font-family:"Songti SC","STSong",serif;color:#112c38;font-weight:700}
h1{font-size:56px;line-height:1.3}h2{font-size:34px;line-height:1.45;margin-bottom:12px}h3{margin:19px 0 5px;font-size:18px;color:#0c6962}
p{margin:6px 0 9px}table{border-collapse:collapse;width:100%;margin:12px 0 10px;text-align:left;font-size:14px;line-height:1.54}
th,td{padding:6px 7px;border-bottom:1px solid #c8d6d2;font-variant-numeric:tabular-nums}
th{font-size:13px;background:#deede8;color:#254b4b;font-weight:600}
b{font-weight:600}aside{background:#e2efea;padding:14px 18px;margin:15px 0;line-height:1.72;border-left:3px solid #398a7a}
i{font:12.5px Menlo,monospace;color:#166256}a{color:#09695e;text-decoration:underline;text-underline-offset:3px}
img{width:100%;display:block;margin:18px 0 7px}small,.small{font-size:13px;line-height:1.55;color:#43606a}
.lead{font-size:17px;line-height:1.75;margin-bottom:14px}.big{font-size:23px;line-height:1.5;color:#206b69}
.eq{font:14px/1.85 Menlo,"PingFang SC",monospace;background:#102a36;color:#e3f5f2;padding:12px 16px;margin:9px 0 12px;border-radius:3px}
.num{font:13px/1.4 Menlo,monospace}.shrink td{padding:5px 7px}.refs p{font-size:14px;line-height:1.65;margin:6px 0 9px}
.bars{display:flex;align-items:flex-end;gap:3px;width:105px;position:relative;border-bottom:1px solid #496760;height:48px;background:linear-gradient(#a8bcb455 1px,transparent 1px) 0 0/100% 24px}
.bars span{background:#629a90;width:15px}.bars .peak{background:#bf5932}
@media screen{article{margin:12px auto}}@media print{*{print-color-adjust:exact}}
article:nth-of-type(2) .shrink td{padding:3px 7px}
article:nth-of-type(2) main,article:nth-of-type(5) main{line-height:1.55}
article:nth-of-type(2) h3,article:nth-of-type(5) h3{margin-top:13px}
article:nth-of-type(2) aside,article:nth-of-type(5) aside{font-size:14px;line-height:1.50;padding:9px 14px;margin-top:10px}
article:nth-of-type(5) table{margin:7px 0}
</style>"""
pages=[]
def page(title,body):
    n=len(pages)+1
    pages.append(f'<article><header><span>八 日　 /　 ATMOSPHERIC SYMPHONY</span><span>{title}</span></header><main>{body}</main><footer><span>2021.07.17 – 24　·　ERA5　 /　 UTC</span><span>0{n}　 /　 06</span></footer></article>')
page('聆听指南　 /　 01',"""
<h1>八日　<span class="big">大气交响曲</span></h1>
<p class="lead">如果一场雨落得更急，却没有落得更多，它听起来会怎样？</p>
<p>这首作品给出的答案是，音会升高，持音时间几乎不变。西太平洋的竖琴奏出第一颗雨滴，亚洲的小提琴向上走，南美洲的大提琴向下走。三件乐器共享同一段世界时，海上有降水，陆地上同时发生着升温与降温。</p>
<img src="总谱截帧.png" alt="演出 89.5 秒，全球六小时降水场与十三个声部的谱面">
<small>第 23 窗 · 7 月 22 日 12–18 时，全部 13 个声部进入。地图呈现降水，彩条标出各自主音。</small>
<h3>第一遍听合奏，第二遍追一个声部</h3>
<table><tr><th>片内时间</th><th>乐章</th><th>聆听线索</th></tr>
<tr><td>00:00–00:32</td><td>Ⅰ　日照</td><td>听西太平洋竖琴的颗粒与两边弓弦的相反走向。</td></tr>
<tr><td>00:32–01:04</td><td>Ⅱ　风带</td><td>从印度洋巴松出发，追随长笛与单簧管的起伏。</td></tr>
<tr><td>01:04–01:36</td><td>Ⅲ　雨幕</td><td>马林巴和钟琴把水滴分开。01:28 进入全奏。</td></tr>
<tr><td>01:36–02:12</td><td>Ⅳ　夜航</td><td>听弦乐回归，竖琴和低音提琴把余响留到最后。</td></tr></table>
<p class="small">打开「互动总谱」，点击地图或右侧乐器切换独奏。按“下一次进入”可跳过休止。演出为 128 秒，另留 4 秒尾音。乐章名和声部进入次序是创作设计。</p>""")
rows=''
for i,a in enumerate(read('areas.csv')):
    p=s['pans'][i]
    reg=[e for e in ev.values() if e['r']==i and e['selected']]
    cal=read('calibration.csv')[4*i]['pitches'].split()
    rows+=f"""<tr><td>{a['name']}</td><td>{s['inst'][i]}</td><td>{'左' if p<0 else '右'} {abs(p)*100:.0f}</td><td>{float(a['area_fraction'])*100:.2f}%</td><td>{cal[0]}–{cal[-1]}</td><td>{len(reg)}</td></tr>"""
page('空间编制　 /　 02',f"""
<h2>让耳朵记住地理位置</h2>
<p class="lead">地区决定乐器和声像，天气决定音高、时值与奏法。太平洋沿 180° 经线分成两席。</p>
<table class="shrink"><tr><th>区域</th><th>乐器</th><th>声像</th><th>全球面积占比</th><th>主音 MIDI</th><th>入选窗数</th></tr>{rows}</table>
<p class="small">声像以中间为 0，左右极端为 100。主音音域标出八档音的上下限，编配音可越出范围。入选窗数为该声部在 32 个六小时窗口中实际演奏的次数。</p>
<h3>一个网格只坐一个席位</h3>
<p>全球网格为 240 × 121，格距 1.5°。ERA5 陆地比例达到 0.5 的格点归陆地，按 Natural Earth 陆地面与洲界近似线分配。其余归水域，66°N 及以北归北冰洋，60°S 及以南归南大洋，其余按海盆折线归组。完整规则和可替换的控制点在 <i>src/geo</i>。</p>
<h3>同一个舞台，三个图层</h3>
<p>地图依次显示六小时气温净差、风速平均值、累计降水，终章回到气温。每格独立着色，温差在 ±12 K 截色，风速及降水在 25 m/s、25 mm 截色。降水色阶用平方根拉开小值。图层不决定当窗能听到哪些天气。</p>
<aside>圆点表示区域声部，光圈随音符发声。主音是粗条，装饰音和低音是细线。底栏选取当窗的一件乐器，列出从数据到谱面的两次转换。</aside>""")
page('气象计算　 /　 03',"""
<h2>让六个小时生成一个主音</h2>
<p>从 2021 年 7 月 17 日 00 时到 25 日 00 时 UTC，每隔一小时读一次，共 193 个时点。每窗使用左开右闭的六个小时。初始气温只作差分基线，通量与降水按截止小时对齐。每窗的四类现象各有一个候选音。</p>
<h3>第一步　先按格点计算，再按面积汇总</h3>
<p>用 ⟨·⟩ 表示区域内面积加权平均。等经度间隔下，每格权重正比于纬度上下界正弦之差，边界截在两极，并在每个区域内归一。每小时先算温差、风速及能量，再平均，保留区内相反方向的变化。</p>
<div class="eq">ΔT = T₂(t) − T₂(t−1h)　　 V = √(u₁₀² + v₁₀²)<br>p = max(0, 1000 × tp)　　 H = |msshf|</div>
<p class="small">T₂ 为 2 米气温，u₁₀、v₁₀ 为 10 米风分量。tp 为一小时累计总降水深度（米），p 是同一小时的水当量毫米数。H 为平均地表感热通量的绝对值，单位 W/m²。</p>
<h3>第二步　分开计算时段总量与最强一小时</h3>
<table><tr><th>现象</th><th>小时强度 q</th><th>小时能量或等效量 e　/　J·m⁻²</th></tr>
<tr><td>升温</td><td>⟨max(ΔT, 0)⟩ / 1 h</td><td>3600 × ⟨H × 1[ΔT &gt; 0]⟩</td></tr>
<tr><td>降温</td><td>⟨max(−ΔT, 0)⟩ / 1 h</td><td>3600 × ⟨H × 1[ΔT &lt; 0]⟩</td></tr>
<tr><td>风</td><td>⟨V⟩</td><td>3600 × ⟨½ ρ V³⟩</td></tr>
<tr><td>降水</td><td>⟨p⟩ / 1 h</td><td>Lᵥ × ⟨p⟩</td></tr></table>
<p>1[条件] 在条件成立时取 1，其余取 0。空气密度取 1.225 kg/m³，汽化潜热近似取 2.5 × 10⁶ J/kg，1 mm 水当量对应 1 kg/m²。风速用每小时末值做矩形积分。降水已按小时累计，无需再乘 3600。</p>
<div class="eq">E = Σ e(t)　　P = max q(t)　　t* = 首个达到 P 的小时末</div>
<p>每个窗口存下这三个量。E 决定音有多长，P 决定音有多高，t* 参与安排主音进入的拍点。降温的 P 取降幅，下降得越剧烈，目标音越高；下行装饰提示方向。</p>
<p class="small">可查 <i>score/hourly.csv</i> 的 2,496 条区域小时记录和 <i>score/windows.csv</i> 的 1,664 条窗口记录。每条窗口编号依次为零起始的窗口号、地区号和现象号。</p>""".replace('越高；','越高。'))
page('声音映射　 /　 04',"""
<h2>从数据全谱到四个乐章</h2>
<p>每个地区的每种现象各用一把标尺，共 52 把。取这八天的 32 个 E 值，最小值、最大值、中位数分别记作 L、Hₑ、M。对同组 32 个峰值记下最小值 P₀ 和最大值 P₁。把结果限制在 0 到 1 之间。</p>
<div class="eq">f(z) = ln(1 + z/M)<br>x = [f(E) − f(L)] / [f(Hₑ) − f(L)]<br>y = (P − P₀) / (P₁ − P₀)<br>持音秒数 = 0.50 + 2.50x　　音级序号 = floor(7y + 0.5)</div>
<p>积分取对数压缩。时值就近取到 1/1920 秒。若 E 为零则休止，标尺上下界相等则用中点，M 最小取 10⁻⁹。每件乐器从第 2 页的下限出发，循环使用 D、F、G、A、C 中的连续八档，序号从 0 开始。全谱分四段依次播放升温、降温、风、降水，每段 13 轨同步，力度固定为 74。</p>
<aside><b>复算第一声　西太平洋的 G4</b><br>7 月 17 日 00–06 时，累计降水 1.6671 mm，折合 4.1678 MJ/m²，x = 0.5502，持音 1.876 秒。峰值 0.2966 mm/h，y = 0.5228，落到序号 4。该席位八档 MIDI 是 57、60、62、65、67、69、72、74，所取的 67 即 G4。</aside>
<h3>演出选择哪些音</h3>
<p>每窗的乐器名单预先写在 <i>compose.py / PARTS</i>。每个在场席位取分数最高的一个现象。分数为 (x + y) / 2 加下表的乐章权重。马林巴、竖琴、钟琴的降水再加 0.34，圆号、长笛、单簧管、巴松和长号的风再加 0.15。同分取表中靠左的现象。</p>
<table class="shrink"><tr><th>创作权重</th><th>升温</th><th>降温</th><th>风</th><th>降水</th></tr>
<tr><td>Ⅰ　日照</td><td>0.31</td><td>0.11</td><td>0.02</td><td>0.08</td></tr>
<tr><td>Ⅱ　风带</td><td>0.03</td><td>0.06</td><td>0.34</td><td>0.09</td></tr>
<tr><td>Ⅲ　雨幕</td><td>0.03</td><td>0.04</td><td>0.13</td><td>0.36</td></tr>
<tr><td>Ⅳ　夜航</td><td>0.06</td><td>0.32</td><td>0.08</td><td>0.12</td></tr></table>
<p>120 BPM，4/4 拍，两小节对应一窗。182 个主音保留原始音高和时值，另写 272 个装饰音、回声或支撑低音。演出版中主音的力度和进入次序服务于乐句。具体拍点、力度及各类音符均记入 <i>score/notes.csv</i>。</p>""")
def compare(ids,offset):
    table='<table><tr><th>时刻 UTC</th><th>六个小时</th><th>累计 mm</th><th>峰值 mm/h</th><th>音高</th><th>时长 s</th></tr>'
    for i,key in enumerate(ids):
        a=ev[key]
        u=[float(x['precip_mm']) for x in read('hourly.csv') if int(x['r'])==a['r']][6*a['w']:6*a['w']+6]
        bars='<div class="bars">'+''.join(f'<span class="{"peak" if x==max(u) else ""}" style="height:{x*300:.3f}px"></span>' for x in u)+'</div>'
        table+=f"""<tr><td>7 月 {a['start_utc'][8:10]} 日　{a['start_utc'][11:13]}–{a['end_utc'][11:13]} 时<br><small>合奏 {a['onset_s']:.3f} 秒</small></td><td>{bars}</td><td>{sum(u):.4f}</td><td>{max(u):.4f}</td><td>{a['note']}</td><td>{a['duration_s']:.3f}</td></tr>"""
    return table+'</table>'
page('真实对照　 /　 05',"""
<h2>用十六秒听懂两条规则</h2>
<p class="lead">播放 <b>audio / 降水对照.wav</b>。四个主音都来自演出版。这里单独重放，力度统一为 76，省去装饰音和混响，方便听出差别。</p>
<h3>00:00 与 00:04　北冰洋的钟琴</h3>
<p>两窗的累计降水只差约千分之一，持音时间相差不到 6 毫秒。第二窗的峰值高了约 10%，钟琴从 F6 上到 A6。</p>"""+compare(['21-11-3','30-11-3'],0)+"""
<h3>00:08 与 00:12　东太平洋的长笛</h3>
<p>两窗峰值很接近，量化后均为 G5。第二窗的累计降水更多，长笛多吹约 0.48 秒。累计量的差距经本地标尺放大，因而容易听见。</p>"""+compare(['17-08-3','22-08-3'],8)+"""
<small>四行小图从左到右为各窗的第 1 至 6 小时，统一纵轴为 0–0.16 mm/h，水平线间隔 0.08 mm/h。橙色标出最高柱。峰值和累计量均为区域平均意义下的值。</small>
<h3>由演示进入检验</h3>
<p>这两对天气过程并非严格控制变量。项目内的「听辨实验」另用 8 组合成降水、固定音色和响度的纯音，四组保持总量不变，四组保持峰值不变。先听再作答。答后才看每小时降水、计算结果和正确答案。</p>
<aside>若用于研究，可随机化题序，记录独奏与合奏下两类判断各自的正确率，对比 50% 随机基线，按听众重采样给出置信区间。把“好听吗”单列问题。现阶段没有听众实验结论。</aside>""")
page('依据与边界　 /　 06',"""
<h2>已有研究支持什么</h2>
<div class="refs">
<p><b>地理分声部。</b> <a href="https://doi.org/10.1175/BAMS-D-15-00223.1">St. George 等，2017</a> 把北半球四个纬带的年温度变化交给弦乐四重奏。<a href="https://www.icad.org/websiteV2.0/Conferences/ICAD2004/papers/polli.pdf">Polli，2004</a> 将风暴模拟位置分配到多声道装置。两者分别启发固定乐器和稳定声像。</p>
<p><b>保留数据与编配的分界。</b> <a href="https://gc.copernicus.org/articles/3/263/2020/">de Mora 等，2020</a> 把地球系统模式的海洋变量写入分轨 MIDI，并配合图形。<a href="https://pubmed.ncbi.nlm.nih.gov/38799074/">Nagai，2024</a> 在极地观测数据作品中分阶段增加作曲介入。因此本作同时交付分析全谱与演出版。</p>
<p><b>听众需要校准。</b> <a href="https://doi.org/10.1037/1076-898X.8.4.211">Walker，2002</a> 研究数据概念与听觉维度的匹配。<a href="https://doi.org/10.3389/fdata.2023.1206081">Middleton 等，2023</a> 用风速和云量研究听觉参与。音高和时值能否在多声部中分别传递峰值和积分量，仍是本项目待检验的假设。</p>
</div>
<h3>科学解释的边界</h3>
<p><b>温度。</b> 温变定方向，地表感热通量的绝对值衡量同时段的交换强度。取绝对值会舍去通量方向，平流与辐射也能改变温度，不能由此推断升降温的成因。</p>
<p><b>风与降水。</b> 风对应垂直于来流的单位截面可用动能通量积分。降水含雨雪水当量，按液态相变折算，未分辨再蒸发、输送和结冰。三类能量含义不同，彼此不求和，也不能据此建立区域能量收支。</p>
<p><b>尺度。</b> 区域平均和逐小时采样会抹平局地极值。重网格、海岸分组与再分析同化也会影响峰值。标尺用本期数据拟合，只能在同区同现象内比较。跨年研究应固定独立基准期并报告饱和率。强度映射单调，八档量化允许并列。</p>
<p><b>听感。</b> 竖琴与钟琴会自然衰减，混响会延长尾声。MIDI 记录的是持音指令，乐器实际可听时长会受频谱、衰减和掩蔽影响。各段音符密度也受编曲影响。</p>
<h3>如何复核</h3><p>本版从缓存的 30 个原始数据文件独立复算全部小时值、峰值和积分量，并逐音核对两份 MIDI。原始降水中有 123,232 个微小负格点小时值，最低为 −0.000001863 mm。计算时统一置零，原始文件未修改。</p>
<p>若要研究一次台风，可以把西太平洋拆成随风暴中心移动的近区和远区，保留其余声部与固定标尺，再检验听众能否听出风雨峰值的先后关系。</p>
<h3>数据、材料与工具</h3>
<p class="small"><a href="https://doi.org/10.1002/qj.3803">Hersbach 等，ERA5</a>　·　<a href="https://weatherbench2.readthedocs.io/en/latest/data-guide.html">WeatherBench 2</a>　·　<a href="https://confluence.ecmwf.int/pages/viewpage.action?pageId=185081924">ECMWF 时次说明</a>　·　<a href="https://www.energy.gov/documents/1jimenezsolarpdf#page=22">风功率</a>　·　<a href="https://quantum.esu.edu/physics/cohen/phys305/textbook/textbook_305.pdf#page=173">潜热</a><br>Made with <a href="https://www.naturalearthdata.com/about/terms-of-use/">Natural Earth</a>.　<a href="https://github.com/sgossner/VSCO-2-CE">VSCO 2 CE</a> / Versilian Studios, Sam Gossner, Ivy Audio, Simon Dalzell. 图形检查参考 <a href="https://doi.org/10.48550/arXiv.2609.00065">Kassis, Agarwal, He, Patel &amp; Brueckner (2026), Scientific Agent Skills</a>.</p>
<p class="small">Contains modified Copernicus Climate Change Service information 2021. Neither the European Commission nor ECMWF is responsible for any use that may be made of this information.</p>""")
out=ROOT/'docs/聆听与算法.html';out.write_text(style+''.join(pages)+'</html>')
with sync_playwright() as playwright:
    b=playwright.chromium.launch(channel='chrome',headless=True)
    p=b.new_page();p.goto(out.as_uri());p.emulate_media(media='print')
    p.evaluate('document.fonts.ready')
    margins=p.evaluate("""Array.from(document.querySelectorAll('article')).map(a=>a.querySelector('footer').getBoundingClientRect().top-a.querySelector('main').getBoundingClientRect().bottom)""")
    print('remaining px',margins)
    assert min(margins)>9
    p.pdf(path=str(ROOT/'聆听与算法.pdf'),format='A4',prefer_css_page_size=True,print_background=True)
    b.close()
