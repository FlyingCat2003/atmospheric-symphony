# 大气交响曲 · Atmospheric Symphony

从全球 13 个气象区域的八天变化，到南太平洋热带气旋帕姆的生命史。用气象积分决定发音长度，用旋律、配器和演奏力度讲述天气过程。

**[下载完整作品集 · Atmospheric-Symphony.zip](https://github.com/FlyingCat2003/atmospheric-symphony/releases/download/v1.1.0/Atmospheric-Symphony.zip)**　·　[查看 v1.1.0 发行说明](https://github.com/FlyingCat2003/atmospheric-symphony/releases/tag/v1.1.0)

## 开始聆听

1. 在上面的发行页选择 `Atmospheric-Symphony.zip`，文件约 1.49 GB。GitHub 自动生成的 Source code 压缩档只包含代码页中的文件。
2. 在 Windows 或 macOS 完整解压，保留全部目录。用 Chrome 或 Edge 打开 `START.html`，可离线播放。只听音乐、看影片和阅读 PDF 无需安装 Python。
3. 选「同位置切换试听」，按 A 或 B 切换两版。建议从《帕姆》01:22 开始，听到 01:52。两版按整曲平均响度匹配，分段保留演奏起伏。
4. 快速比较可听 40 秒对照片段。前 20 秒为原版，后 20 秒为演奏修订，每次依次听开篇、高潮和回落。

| 完整包目录 | 作品 | 代码入口 |
|---|---|---|
| 01_Eight_Days | 《八日》原始气象映射与听辨实验 | [作曲](01_Eight_Days/src/compose.py) · [合成](01_Eight_Days/src/render.py) |
| 02_Variations | 《八日变奏》D 小调，6/8 拍，19 个声部 | [主题变奏](02_Variations/src/variations.py) · [配器](02_Variations/src/orchestra.py) |
| 03_Pam | 《帕姆》随 2015 年南太平洋气旋路径演进 | [最佳路径数据处理](03_Pam/data/extract.py) · [音乐生成](03_Pam/src/pam.py) |
| 04_Concert | 两首演奏修订、38 条分轨、两套 MIDI 和新旧对照 | [演奏](04_Concert/perform.py) · [对照](04_Concert/compare.py) · [混音复核](04_Concert/diagnose.py) · [导赏](04_Concert/guide.py) |

## 力度修订

保留两首共 1,943 个音的音高、入点与时值，调整声部力度、长音包络和合奏增益。《帕姆》保留 102 个风能代理圆号音。它们表达单位截面风功率密度的时间积分，不能用来估算整个气旋的总能量。转调和高潮位置属于创作选择。

| 整曲响度范围 | 原版 | 演奏修订 |
|---|---:|---:|
| 帕姆 | 6.7 LU | 11.4 LU |
| 八日变奏 | 3.7 LU | 12.8 LU |

[配器研究和文献](04_Concert/配器研究.md) · [帕姆测量表](04_Concert/帕姆/响度测量.csv) · [八日变奏测量表](04_Concert/八日变奏/响度测量.csv)

## 核验与重建

请在完整作品集解压后的根目录运行。代码页提供与发行包一致的脚本，音源、原始资料、影片和乐谱在上方完整包内。解压前可核对整个文件的 SHA-256。

```text
fdc0306ef22db2e5f4810ef7dde2440227f1aa31b83aa9080ecd6b51e687bc1b
```

只校验文件可用 Python 3.12 运行 [check_package.py](check_package.py)。如需在新目录重建演奏版，请先准备 Chrome、FFmpeg 和 ffprobe，再执行以下命令。

```sh
python -X utf8 check_package.py
python -m pip install -r 04_Concert/requirements.txt
python -X utf8 rebuild_concert.py
```

[重建脚本](rebuild_concert.py) 生成 `Concert_Rebuilt`，保留原始项目。已在 macOS 实测独立解压、重建、离线播放和同位置切换。尚未在 Windows 实机运行。字体和媒体工具版本可能影响生成的 PDF 与编码结果。

## 数据与素材

[NOAA IBTrACS v4r01](https://doi.org/10.25921/82ty-9e16) · Made with Natural Earth · VSCO 2 CE。署名、许可、输入资料说明与局限随完整作品集保存。

Contains modified Copernicus Climate Change Service information 2021. Neither the European Commission nor ECMWF is responsible for any use of this information.
