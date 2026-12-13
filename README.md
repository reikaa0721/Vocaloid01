# 刹那、夏が終わっていく　｜　こはならむ

[在线播放](https://vocaloid01.vercel.app/)
[高清 MP4](https://raw.githubusercontent.com/reikaa0721/Vocaloid01/main/web/summer.mp4) · 03:32 · 1280 × 720 · 24 fps · 日中双语

![海边的夏末](web/poster.jpg)

原创非官方插画式音乐 PV。保留原唱录音，画面以 24 幅生成式插画、逐字动画和程序绘制的动态元素合成。人物姿态通过切镜变化。

## 复现

使用 Linux、Python 3.12、带 libx264 的 FFmpeg 和系统字体 fonts-noto-cjk。字体路径位于 movie.py 的 glyph 函数。仓库已经包含渲染输入和成片。

```sh
python -m pip install -r requirements.txt
python analyze.py
python movie.py test  # /tmp/check.jpg
python movie.py       # 覆盖 web/summer.mp4
python tools/review_sheets.py web/summer.mp4 --step 1.8 --out /tmp/review
python -m http.server 8080 --directory web
```

Vercel 静态目录为 web，无需在部署时生成影片。

## 分镜与实现

- 00:00–00:37 落花。用鞋底、柏油路和远方的人影建立空间关系。高亮天空上的白字加深色轮廓。
- 00:37–01:16 第一次追赶。橙红夕照跳切到蓝色水下，指尖差一点相触。将「愛」「夏」等字印在朱红方块上。
- 01:16–01:46 回到白昼。重复的电车道口与前景立柱形成横向运动。
- 01:46–02:30 下沉。花瓣变为气泡，间奏用扩散的圆环串联回忆。
- 02:30–03:23 冲刺。红场大字回应第一次渴望见面的念头。终句回到人物近景。
- 03:23–03:32 余音。入夜后重新出现海边道口。

analyze.py 以 10 毫秒步长测量正向频谱通量。hits.txt 给出瞬态时间和强度。movie.py 的 cuts 列表记录秒数和画面编号，编号为图集序号乘四再加从左上开始按行读取的格号。以测得的约 153 BPM 细化切点，独立保留歌词时间。lyrics.txt 每行依次为起始秒、日文和中文，句内用全角空格。中文与对应的日文同屏。随机粒子参数固定种子，以绝对时间计算位置。

## 来源与权利

- 录音由项目委托方提供，演唱为こはならむ。歌词、译文与录音由提供方确认具备发布授权。发布不授予其他人独立转载、再许可或商用这些材料的权利。
- 0.png 至 5.png 为本作生成的插画图集。使用系统 Noto CJK 字体（SIL OFL 1.1），未打包字体文件。
- 制作流程参考 NikusonP 的 [vocaloid-style-mv-pipeline](https://github.com/EGSECDA/vocaloid-style-mv-pipeline/tree/1b13be4d16691efec540ef6aee25ed8a0ca5c317)，借鉴按拍分镜、时间驱动图层、文字特写和抽帧复检。渲染器为 Python 实现。tools 下复用了该仓库的复检工具，MIT 许可见 tools/LICENSE。未使用示范作品的音乐和角色。
