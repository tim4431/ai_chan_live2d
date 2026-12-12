# GPT 娘 · Live2D 离线视频渲染

从一段录音或一份中文讲稿生成口播视频。可以输出带字幕的星空背景 MP4，也可以输出带透明通道的 WebM，方便叠加到课件和录屏上。

![角色表情，从平静、好奇到闭眼笑和眨眼](output/stills/expressions.jpg)

[下载分层工程 ZIP](https://github.com/tim4431/ai_chan_live2d/releases/download/v1.0.0/GPTChan-Project.zip) · [全部下载](https://github.com/tim4431/ai_chan_live2d/releases/latest) · [环境安装](#在新机器恢复)

![GPT 娘微笑与眨眼的动态预览](output/stills/preview.gif)

## 龙娘的星瞳

![四芒星瞳正面近景](output/stills/stars.jpg)

默认模型 [`GPTChan-Dragon`](output/stills/dragon.jpg) 在紫色虹膜中央保留暖白色四芒星。星瞳跟随视线，眨眼时由眼睑遮住，强调语气时随 `ParamSparkle` 轻微放大。张嘴说话时可见两颗小尖牙。

![同一时刻的两种瞳孔，左边是椭圆瞳，右边是四芒星瞳](output/stills/pupils.jpg)

上图左边是椭圆瞳版，右边是默认星瞳版。两版共用动作与语音时间轴。渲染时加 `--model GPTChan` 可以切换到椭圆瞳版。

## 样片《星星为什么会眨眼？》

![大气折射示意和角色讲解](output/stills/lesson.jpg)

四条视频共用一段 27.63 秒的中文旁白，每秒 30 帧，共 829 帧。

| 文件 | 用途 |
| --- | --- |
| [GPTChan-Starlight.mp4](https://github.com/tim4431/ai_chan_live2d/releases/download/v1.0.0/GPTChan-Starlight.mp4) | 星瞳版横屏成片，1920 × 1080，H.264 和 AAC |
| [GPTChan-Portrait.mp4](https://github.com/tim4431/ai_chan_live2d/releases/download/v1.0.0/GPTChan-Portrait.mp4) | 星瞳版近景，1080 × 1080，星空底，无字幕 |
| [GPTChan-Oval.mp4](https://github.com/tim4431/ai_chan_live2d/releases/download/v1.0.0/GPTChan-Oval.mp4) | 椭圆瞳版近景，1080 × 1080，星空底，无字幕 |
| [GPTChan-Alpha.webm](https://github.com/tim4431/ai_chan_live2d/releases/download/v1.0.0/GPTChan-Alpha.webm) | 星瞳版透明角色，1080 × 1080，VP9 透明通道和 Opus 配音 |
| [GPTChan-Starlight.srt](https://github.com/tim4431/ai_chan_live2d/releases/download/v1.0.0/GPTChan-Starlight.srt) | 单独字幕，适合叠加到角色近景 |
| [GPTChan-Starlight.png](https://github.com/tim4431/ai_chan_live2d/releases/download/v1.0.0/GPTChan-Starlight.png) | 讲解封面 |
| [story.wav](art/story.wav) | 24 kHz 单声道原始合成旁白 |

透明视频可叠在录屏、课件或其他背景上。部分播放器将透明区域显示为黑色，解码时需要支持 VP9 Alpha，例如 FFmpeg 的 libvpx-vp9 解码器。

仓库已含运行时模型和示例配音。要编辑分层原稿，请下载 [GPTChan-Project.zip](https://github.com/tim4431/ai_chan_live2d/releases/download/v1.0.0/GPTChan-Project.zip)，其中包含两版模型各自的 PSD、SVG、贴图和共用的渲染脚本。视频单独下载。

## 用自己的素材出片

按下方说明安装依赖后在项目根目录运行。使用现成的干声录音可减少背景音乐对口型的影响。

```bash
.venv/bin/python src/perform.py --audio "旁白.wav" --out output/口播.mp4
.venv/bin/python src/perform.py --audio "旁白.wav" --out output/透明角色.webm
```

也可以提供 UTF-8 中文文稿，每行一句，建议每行不超过 22 个汉字。下例使用内置的示例文稿。合成的 WAV 和分句时间 JSON 会写到视频同目录，文件名主干与视频相同。请为新稿选新文件名，已有同名输出会被覆盖。

```bash
.venv/bin/python src/perform.py --text art/story.txt --speaker 9 --speed 1.06 --out output/新口播.mp4
```

普通 MP4 输出为正方形星空底，文稿模式会烧录逐句字幕。普通 WebM 输出为透明角色。若使用自己的录音，程序只分析声音，不转写字幕。下面的命令可以复现四条样片。示意图和动作按原讲稿定时，换主题时需要改 `src/lesson.py` 和 `src/perform.py` 中的表演时间点。

```bash
.venv/bin/python src/perform.py --lesson --out output/GPTChan-Starlight.mp4
.venv/bin/python src/perform.py --character --out output/GPTChan-Portrait.mp4
.venv/bin/python src/perform.py --character --model GPTChan --out output/GPTChan-Oval.mp4
.venv/bin/python src/perform.py --character --out output/GPTChan-Alpha.webm
```

## 文件和制作方法

- 角色参考自[蓝色大肥鱼档案馆的 ChatGPT 娘](https://fisharchive.cc/characters#chatgpt-full)。本项目为非官方同人作品。角色设计及原画归原作者所有。发布或商用时请另行核实相关授权。
- 以全身和 Q 版立绘为参考，用图像生成工具绘制正面胸像并得到无五官的底图 `art/Base.png`。运行 `src/parts.mjs` 生成分层 SVG。眉毛、眼白、虹膜、眼线和口型独立绘制。没有用 Nano Banana 自动拆图。
- `src/rig.py` 从部件生成 19 个网格、22 个参数和 2000 × 2000 的分层 PSD。头和身体使用带区域权重的连续网格，眼白充当虹膜遮罩。SVG 记录部件布局，实际遮罩在 Cubism 里生效。PSD 和 SVG 也随 Release 的工程压缩包提供。
- 星瞳版的入口是 `GPTChan-Dragon/GPTChan-Dragon.model3.json`，椭圆瞳版的入口是 `GPTChan/GPTChan.model3.json`。模型目录含 .moc3、贴图、头发物理参数、四个表情和待机动作。使用 Cubism Core 加载并离屏渲染，针对正面讲解和小角度转头设计。未提供 Cubism Editor 的 .cmo3。
- 表情参考 Live2D 官方 [Mao 表情](https://github.com/Live2D/CubismWebSamples/tree/develop/Samples/Resources/Mao/expressions)与 [Hiyori 动作](https://github.com/Live2D/CubismWebSamples/tree/develop/Samples/Resources/Hiyori/motions)的参数设置。眼睑开合与笑眼弧度可独立调节。讲解时视线先移向示意图，头部稍后跟随。
- `src/perform.py` 根据音量和频段能量估计嘴形及开口幅度，未做逐音素对齐。
- 调研了 [live2d-forge](https://github.com/pengx17/live2d-forge) 的 Nano Banana 3 分层与 .k2d 输出，以及 [image2live2d](https://github.com/Wzhang3912/image2live2d) 的原生二进制导出。此项目使用自定义部件和形变网格，调用后者的 .moc3 写入器。未通过 Gemini 生成素材。中文语音使用 [Kokoro v1.1 中文版](https://k2-fsa.github.io/sherpa/onnx/tts/all/Chinese-English/kokoro-multi-lang-v1_1.html) 的 zf_007。

## 在新机器恢复

测试环境为 Linux x86-64、Python 3.12、EGL 和 Mesa llvmpipe。视频图文使用 Noto Sans CJK SC 粗体和 DejaVu Sans Mono。需要这些字体及支持 OpenGL 的系统环境。FFmpeg 由 imageio-ffmpeg 提供。本项目打包时未附带虚拟环境、语音模型权重或第三方 SDK。

```bash
uv venv --python 3.12 .venv
uv pip install -r requirements.txt
mkdir -p .work output
.venv/bin/python src/check.py
```

仅从文字合成新旁白时需要以下语音模型。使用现有录音或示例 WAV 可跳过。

```bash
curl -fL https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/kokoro-multi-lang-v1_1.tar.bz2 -o .work/kokoro.tar.bz2
tar -xjf .work/kokoro.tar.bz2 -C .work
```

仅修改部件和模型时需要 Node.js 及构建依赖。以下命令会更新星瞳版的部件布局、PSD 和运行时模型。若手工编辑了 SVG，请跳过生成 SVG 的第二条命令。

```bash
uv pip install -r requirements-build.txt
node src/parts.mjs --dragon
.venv/bin/python src/rig.py --dragon
.venv/bin/python src/check.py
```

要单独重建并验证椭圆瞳版，请在安装构建依赖后运行以下命令。

```bash
node src/parts.mjs
.venv/bin/python src/rig.py
.venv/bin/python src/check.py --model GPTChan
```
