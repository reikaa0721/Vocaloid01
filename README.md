# 刹那、夏が終わっていく　｜　こはならむ

[在线播放](https://vocaloid01.vercel.app/) · [1080p MP4](https://vocaloid01.vercel.app/august.mp4) · [美术设计与参考片研究](DESIGN.md)

![八月標本](web/print.jpg)

同一首歌，两种演绎。播放器可在同一时间点切换。均为非官方创作。

| 版本 | 画面 | 渲染程序 |
|---|---|---|
| [02 八月標本](https://vocaloid01.vercel.app/) | 1920 × 1080，黑白手绘风插画、玫红套色、竖排歌词与蝉翼意象 | august.py |
| [01 夏の海岸](https://vocaloid01.vercel.app/#coast) | 1280 × 720，彩色海岸与水下叙事，[初版说明](COAST.md) | movie.py |

## 复现

Linux、Python 3.12、FFmpeg（libx264）和系统字体 fonts-noto-cjk。仓库包含生成式插画原稿、音频、双语歌词、分析数据、程序和成片。复现无需调用生成模型。

```sh
python -m pip install -r requirements.txt
python analyze.py
python august.py proof
python august.py
python tools/check_film.py
python tools/review_sheets.py web/august.mp4 --step 1.8 --out /tmp/review
python -m http.server 8080 --directory web
```

运行 movie.py 可另行重建初版。Vercel 使用 web 静态目录。原始录音和工具不在网站发布目录内。

## 来源与权利

- 演唱为こはならむ。录音、日文歌词及中文译文由委托人提供并确认具备发布授权。请勿据此推断获得第三方作品的其他使用权。
- 画稿为项目生成，角色与道具重新设计。系统 Noto CJK 字体使用 SIL OFL 1.1 许可，未随源码分发字体文件。
- 参考 NikusonP 的 [vocaloid-style-mv-pipeline](https://github.com/EGSECDA/vocaloid-style-mv-pipeline/tree/1b13be4d16691efec540ef6aee25ed8a0ca5c317) 的分镜和抽帧复检方法。tools 中的工具源自该项目，保留 MIT 许可及作者署名。
