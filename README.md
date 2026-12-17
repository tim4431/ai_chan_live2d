# AI 娘 · Live2D 离线视频渲染

给 GPT 娘或 Claude 娘一段中文旁白，离线渲染带口型、视线和表情的讲解视频。五个模型都能输出带场景的 MP4 或透明背景的 WebM，也可以用 `--lesson` 渲染带字幕和示意图的横屏样例课。

[角色图鉴](#角色图鉴) · [其他形象与早期模型](#其他形象与早期模型) · [安装](#在新机器恢复) · [渲染命令](#按角色出片) · [风速与回弹](#物理与动作)

## 角色图鉴

左列是正常版 `normal`，右列是 Q 版 `chibi`。四张图截自同一段旁白的第 0.1 秒。点击图片查看大图，点击模型名进入对应的 Live2D 文件夹。

| GPT 娘 · 正常版 | GPT 娘 · Q 版 |
| :---: | :---: |
| [![GPT 娘正常版，白龙双角、星瞳和双翼](docs/gallery/gpt-normal.jpg)](characters/gpt/normal/preview/E-Idle.png) | [![GPT 娘 Q 版，淡紫四芒星瞳的星图讲师](docs/gallery/gpt-chibi.jpg)](characters/gpt/chibi/choices/A.png) |
| [GPTChan-Classic](characters/gpt/normal/model) · [讲解画面](characters/gpt/normal/preview/lesson.jpg) · [动图](characters/gpt/normal/preview/E.gif) | [GPTChan-Stage](characters/gpt/chibi/model) · [讲解画面](characters/gpt/chibi/preview/lesson.png) · [动图](characters/gpt/chibi/preview/A.gif) |

白龙保留了四芒星瞳、龙角和尖牙。正常版在腰侧露出小翼，另有双翼展开的[白蔷薇版](#gpt-娘--白蔷薇)。[双版同帧对照](characters/gpt/compare.jpg) · [同步动图](characters/gpt/compare.gif) · [九方向转头](characters/gpt/normal/preview/audit/GPTChan-Classic-angles.jpg)

| Claude 娘 · 正常版 | Claude 娘 · Q 版 |
| :---: | :---: |
| [![Claude 娘正常版，橙色卷发、雏菊发饰和怀里的书](docs/gallery/claude-normal.jpg)](characters/claude/normal/preview/idle.png) | [![Claude 娘 Q 版，琥珀色眼睛和金色流苏](docs/gallery/claude-chibi.jpg)](characters/claude/chibi/preview/idle.png) |
| [ClaudeChan-Normal](characters/claude/normal/model) · [讲解画面](characters/claude/normal/preview/lesson.jpg) · [口播近景](characters/claude/normal/preview/talk.png) | [ClaudeChan-Chibi](characters/claude/chibi/model) · [讲解画面](characters/claude/chibi/preview/lesson.jpg) · [口播近景](characters/claude/chibi/preview/talk.png) |

Claude 的两版都采用橙金色虹膜、细椭圆瞳孔和微挑的眼尾。停顿时嘴角放平，提问时轻抬眉毛。[双版同帧对照](characters/claude/compare.jpg) · [同步动图](characters/claude/compare.gif) · [表情特写](characters/claude/expressions.jpg) · [新旧眼神](characters/claude/eyes.jpg) · [角色说明](characters/claude/README.md)

### GPT 娘 · 白蔷薇

[![同一段旁白第 5.9 秒，左为正常版，右为白蔷薇](characters/gpt/rose/preview/compare.jpg)](characters/gpt/rose/preview/talk.png)

用 `--character gpt --variant rose` 选择 [GPTChan-Rose](characters/gpt/rose/model)。在正常版的基础上换成白缎心形领、蔷薇颈饰和水晶垂链。淡紫龙翼从肩背两侧展开，随呼吸起伏。说话时能看到弧形上牙和两颗小尖牙。

[口播动图](characters/gpt/rose/preview/talk.gif) · [牙齿与口型对照](characters/gpt/rose/preview/audit/vowels.png) · [讲解画面](characters/gpt/rose/preview/lesson.jpg) · [分层与重建](characters/gpt/rose/preview/README.md)

## 其他形象与早期模型

### GPT 娘的三套预设

![从左到右为星图讲师、月下白龙、元气小龙，下排对照虹膜和颊鳞](characters/gpt/chibi/choices/choose.jpg)

| 预设 | 外观与场景 | 渲染选项 |
| --- | --- | --- |
| [A · 星图讲师](characters/gpt/chibi/choices/A.png) | 淡紫星瞳，观星书房 | `--preset A` |
| [B · 月下白龙](characters/gpt/chibi/choices/B.png) | 冰蓝星瞳、颊鳞，月下山亭 | `--preset B` |
| [C · 元气小龙](characters/gpt/chibi/choices/C.png) | 桃粉星瞳、红晕，樱花露台 | `--preset C` |
| [混搭 · 紫瞳与颊鳞](characters/gpt/chibi/choices/AAB-scales.png) | 保留 A 的眼睛与讲解动作，搭配 B 的月夜背景 | `--settings characters/gpt/chibi/choices/AAB-scales.json` |

以上形象共用 GPT 娘 Q 版模型。把表中的选项加到 `--character gpt --variant chibi` 后即可复现。[三版同步动图](characters/gpt/chibi/choices/preview.gif) · [颊鳞对照](characters/gpt/chibi/choices/scales.jpg) · [离线试镜页](characters/gpt/chibi/choices/choose.html) · [预设与制作说明](docs/performance-presets.md)

### 白龙半身设定

![左为 A 版星图讲师，中为 D 版侧身静态稿，右为 E 版正常比例正面模型](characters/gpt/normal/preview/compare.jpg)

中间的 [D 版侧身抬手](characters/gpt/normal/preview/D.png) 是透明静态设定稿。右侧的 [E 版正面讲解](characters/gpt/normal/preview/README.md) 对应当前的 `--character gpt --variant normal`。

### 早期 GPT 模型

![早期椭圆瞳与四芒星瞳特写](output/stills/pupils.jpg)

| 模型 | 特点 | 预览 |
| --- | --- | --- |
| [GPTChan](characters/gpt/legacy/GPTChan) | 最初的椭圆瞳版 | [瞳孔对照左图](output/stills/pupils.jpg) |
| [GPTChan-Dragon](characters/gpt/legacy/GPTChan-Dragon) | 四芒星瞳与龙牙，v1.0.0 样片使用的角色 | [星瞳近景](output/stills/stars.jpg) · [动图](output/stills/preview.gif) |
| [GPTChan-Speech](characters/gpt/legacy/GPTChan-Speech) | 独立上牙、龙牙和舌头，支持分层口型 | [讲解表情](output/study/narration.jpg) · [元音对照](output/study/vowels.png) · [制作记录](docs/forge-langcore.md) |

仓库包含以上 3 个早期模型和图鉴中的 5 个现行模型。[v1.0.0 下载页](https://github.com/tim4431/ai_chan_live2d/releases/tag/v1.0.0) 仅收录早期 GPT 素材。当前两位角色的分层工程可按[工程布局](#工程布局)中的命令在本地生成。

## 按角色出片

按[安装说明](#在新机器恢复)准备依赖和 SenseVoice，在仓库根目录运行。

```bash
.venv/bin/python src/studio.py --list
.venv/bin/python src/studio.py --character claude --variant normal --wind 0.4 --bust 1 --lesson --out output/claude.mp4
.venv/bin/python src/studio.py --character claude --variant chibi --audio "旁白.wav" --out output/claude.webm
.venv/bin/python src/studio.py --character gpt --variant normal --lesson --out output/lesson.mp4
.venv/bin/python src/studio.py --character gpt --variant rose --cues art/stage-cues.json --out output/rose.mp4
.venv/bin/python src/studio.py --character gpt --variant chibi --audio "旁白.wav" --out output/talk.webm
.venv/bin/python src/check.py --character gpt --variant normal
```

指定角色时默认正常版。旧命令 `studio.py` 不指定角色仍选 A 版，`--classic` 对应 E 版。原版 `perform.py` 和 `narrate.py` 的 `--model` 可传完整模型目录。旧路径通过相对符号链接兼容，使用不支持符号链接的文件系统时请传新目录。

## 工程布局

- `characters/<角色>/character.json` 登记角色名和各版模型文件名。每个版型的 `art/` 放底图和分层稿，`model/` 放 Cubism 运行时模型，`preview/` 放该版预览与本地成片。
- `characters/gpt/legacy/` 保留早期模型。`characters/gpt/chibi/choices/` 保留星图讲师的试镜页。
- `art/` 共用场景、样例旁白、表演提示和预设。`src/` 是共用渲染和构建脚本。`output/` 存放本地交付包和临时导出。
- Git 保存底图、脚本、运行时模型和轻量预览。PSD、SVG、视频和工程包留在本地。下载 Git 副本后，使用 Node.js 22 和构建依赖重建可编辑分层稿。已有手工编辑的 SVG 时跳过生成 SVG 的命令。

```bash
uv pip install -r requirements-build.txt
node src/parts.mjs --character gpt --variant normal
.venv/bin/python src/rig.py --character gpt --variant normal
.venv/bin/python src/pack.py --character gpt --variant normal --media
```

打包前要先生成要收录的各版分层稿。打包命令省略 `--variant` 可打包该角色登记的全部版型。省略 `--media` 可排除视频。

## 物理与动作

两位角色的正常版和 GPT 娘白蔷薇版都有独立的胸部横向和纵向回弹。转身、点头和呼吸产生的加速度驱动两组阻尼弹簧。`ParamBustX` 和 `ParamBustY` 控制衣服内部的网格，外沿跟随躯干。Q 版只保留整体呼吸和转身。

GPT 娘正常版和白蔷薇版的横向、纵向回弹幅度均已减小 30%。调整直接作用于模型网格，Cubism 播放和离线渲染都生效。回弹节奏和呼吸幅度保持不变。

| 离线渲染选项 | 默认 | 用法 |
| --- | --- | --- |
| `--bust` | 1 | 正常版和白蔷薇版。0 关闭独立回弹，0.5 减弱，2 最强。 |
| `--wind` | 0 | 各版通用。−1 至 1，负数向画面左吹，正数向右吹。风力随时间起伏，发梢、侧发和挂坠分别响应。 |
| `--wind-speed` | 1 | 各版通用。0 至 3 倍，决定阵风来得多快，0 关闭风效。单独使用这个选项时默认向右吹，风力为 1。 |

[Claude 风速动图](characters/claude/normal/preview/wind-speed.gif) · [GPT 风速动图](characters/gpt/normal/preview/wind-speed.gif) · [Claude 风速静帧](characters/claude/normal/preview/wind-speed.png) · [GPT 风速静帧](characters/gpt/normal/preview/wind-speed.png)

三栏对照固定同一个姿势，依次为无风、0.55 倍慢风、2 倍快风。两组有风画面风力相同，底部曲线显示头顶发束相对无风时的偏移。倍数表示阵风出现的频率，不对应现实中的米每秒。调整时只改变阵风节奏，发束和挂坠仍按原有惯性响应。音频、口型、眨眼与胸部回弹的时间轴保持不变。

在 Cubism 播放器里，`.physics3.json` 的摆锤响应转头和身体动作，环境风力为零。`studio.py` 离线渲染时先算好整条动作曲线，每秒 30 帧，每帧 6 次阻尼积分，逐帧写入对应参数。风力选项只在离线渲染时生效。关闭风力后还有轻微的待机发丝摆动。模型使用局部二维网格，没有逐根发丝或布料碰撞模拟。

[Claude 回弹对照](characters/claude/normal/preview/motion.gif) · [GPT 原版回弹对照](characters/gpt/normal/preview/motion.gif) · [白蔷薇回弹对照](characters/gpt/rose/preview/motion.gif) · [Claude 风力对照](characters/claude/normal/preview/wind.gif)

用同一段旁白对照关闭和开启回弹的画面，或检查不同角度下的眨眼与口型。

```bash
.venv/bin/python src/motion_preview.py --character claude --bust 1
.venv/bin/python src/wind_preview.py --character claude
.venv/bin/python src/studio.py --character gpt --wind 1 --wind-speed 2 --cues art/stage-cues.json --out characters/gpt/normal/preview/wind.mp4
.venv/bin/python src/pose_audit.py --character claude --out characters/claude/audit
bash src/collection-preview.sh characters/claude
```

最后一条命令需要两个版型的本地口播 MP4。两版视频的文件名见 [Claude 娘说明](characters/claude/README.md)。

## 星图讲师 · A 版

![星图讲师的横屏讲解和四个表情近景](characters/gpt/chibi/preview/A.jpg)

新入口 `src/studio.py` 默认使用 A 版的淡紫四芒星瞳、自然讲解动作和观星书房。使用自己的配音时，安装下方的 SenseVoice 识别模型后运行下列命令。

```bash
.venv/bin/python src/studio.py --audio "旁白.wav" --out output/星图讲师.mp4
.venv/bin/python src/studio.py --audio "旁白.wav" --out output/透明星图讲师.webm
```

## 旧版样片与制作记录

<details>
<summary>展开 v1.0.0 的 GPT 娘样片、下载链接、口型与表演参数</summary>

以下命令使用早期 GPT 模型。渲染当前的 GPT 娘或 Claude 娘请使用上方的 [studio.py 命令](#按角色出片)。

![角色表情，从平静、好奇到闭眼笑和眨眼](output/stills/expressions.jpg)

[下载分层工程 ZIP](https://github.com/tim4431/ai_chan_live2d/releases/download/v1.0.0/GPTChan-Project.zip) · [全部下载](https://github.com/tim4431/ai_chan_live2d/releases/latest) · [环境安装](#在新机器恢复)

![GPT 娘微笑与眨眼的动态预览](output/stills/preview.gif)

## 龙娘的星瞳

![四芒星瞳正面近景](output/stills/stars.jpg)

默认模型 [`GPTChan-Dragon`](output/stills/dragon.jpg) 在紫色虹膜中央保留暖白色四芒星。星瞳跟随视线，眨眼时由眼睑遮住，强调语气时随 `ParamSparkle` 轻微放大。张嘴说话时可见两颗小尖牙。

[两种瞳孔对照](output/stills/pupils.jpg)中的两个模型共用动作与语音时间轴。渲染时加 `--model GPTChan` 可以切换到椭圆瞳版。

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

## 给任意配音对口型、按台词表演

`src/narrate.py` 是给新片子用的入口：输入一条配音（任意人声或 TTS），输出透明角色。它不依赖样片的固定时间点。

```bash
# 只有配音：自动分句、对口型、眨眼、点头
.venv/bin/python src/narrate.py --audio "旁白.wav" --out output/透明角色.webm
# 再给一份表演提示（每句的时间、文字、表情，什么时候看画面），输出 540 × 540、不带音轨
.venv/bin/python src/narrate.py --audio "旁白.wav" --cues cues.json --size 540 --no-audio --out output/角色.webm
# 只看几帧：写 PNG，不出视频
.venv/bin/python src/narrate.py --audio "旁白.wav" --cues cues.json --still 3.2 27 --out output/检查.png
```

**口型。** SenseVoice（离线，见下方“口型对齐模型”）把配音转成逐字的时间点，英文字母和数字也有时间。每个字用 pypinyin 拆成声母和韵母：

- **声母**决定嘴唇怎么起头：b/p/m 双唇先闭上（至少一帧完全闭合）；f 下唇贴齿；z/c/s/zh/ch/sh/r/j/q/x 牙齿合拢、嘴角略展。
- **韵母**决定元音口形和收尾：a 张大；i 扁；u/ü/o 圆；-i/-u/-o 收尾时变扁或变圆；-n/-ng 收尾时半合。介音 i/u/ü 在字头先带一下。

口形按时间连成曲线，再做约 20 ms 的平滑（肌肉惯性），开口大小随响度变化（重读字张得更大）。只要人声停下，嘴就合上，不管文字是什么。识别漏掉的字按响度张嘴。GPU 上 540 × 540 每秒约 80 帧。

**表演。** 不再用固定 8 秒循环：

- **眨眼**：随机间隔（平均约 3.6 秒，偶尔连眨两下）。看向画面时也会眨一下。
- **点头**：每个短语开头的重读字点一下，声音越大点得越明显；“！”处再加一下。
- **头和身体**：几个慢正弦叠加，相位随机，整段不重复；说话时多一点摆动。
- **视线**：每 0.5–2 秒有很小的跳动。说话前先吸一口气。

**表演提示**（`--cues`，JSON，都可省略）：

```json
{"duration": 154.5, "seed": 63,
 "look_at": {"x": -0.85, "y": 0.22},
 "lines": [{"start": 0.8, "end": 6.26, "text": "大家好，我是GPT娘！", "mood": "smug"},
           {"start": 147.1, "end": 149.5, "text": "……下次头发能不能少改几轮啊。", "mood": "pout"}],
 "looks": [26.8, {"t": 70.4, "dur": 1.6}]}
```

| 字段 | 作用 |
| --- | --- |
| `lines` | 每句的起止时间（秒）、字幕文字和表情。表情在句子开始前淡入，句末后约 0.5 秒淡出，句间回到平常的浅笑。只对这些时间段做识别 |
| `mood` | `neutral`（默认，浅笑）、`smug`（得意：半眯眼、抬下巴、歪头、嘴角上扬）、`happy`、`excited`（星瞳放大、眉眼上扬）、`think`（视线向左上）、`sad`（垂眼低头、嘴角向下）、`pout`（撒娇：嘟嘴、脸红）、`surprised` |
| `text` | 文中的“！”加一次强调，“？”在句尾歪头挑眉，“……”处神情放软。位置按字数比例对到音节上 |
| `wink` | `true` 时在句末眨一只眼 |
| `looks` | 看画面：眼睛先动，头稍后跟上，停 `dur` 秒（默认 1.2）再看回观众。时间可以直接写秒数 |
| `look_at` | 画面在角色的哪个方向，用眼球参数的单位（x 负 = 画面左，y 正 = 上） |
| `duration`、`seed` | 输出长度（默认等于配音长度）；随机眨眼、晃动用的种子，同一种子结果完全一样 |

识别结果按音频片段缓存在 `.work/lipsync-cache/`，改了表情或视线再渲染时不会重新识别。`src/check.py` 会用固定音节检查双唇闭合、停顿合嘴、a 张 u 圆，以及所有表情下的参数范围。

`src/perform.py` 仍是四条样片的入口，表演时间点按样片讲稿写死，口型只看音量和频段能量。

## 文件和制作方法

- 角色参考自[蓝色大肥鱼档案馆的 ChatGPT 娘](https://fisharchive.cc/characters#chatgpt-full)。本项目为非官方同人作品。角色设计及原画归原作者所有。发布或商用时请另行核实相关授权。
- 以全身和 Q 版立绘为参考，用图像生成工具绘制正面胸像并得到无五官的底图 `art/Base.png`。运行 `src/parts.mjs` 生成分层 SVG。眉毛、眼白、虹膜、眼线和口型独立绘制。没有用 Nano Banana 自动拆图。
- `src/rig.py` 从部件生成 19 个网格、22 个参数和 2000 × 2000 的分层 PSD。头和身体使用带区域权重的连续网格，眼白充当虹膜遮罩。SVG 记录部件布局，实际遮罩在 Cubism 里生效。PSD 和 SVG 也随 Release 的工程压缩包提供。
- 星瞳版的入口是 `GPTChan-Dragon/GPTChan-Dragon.model3.json`，椭圆瞳版的入口是 `GPTChan/GPTChan.model3.json`。模型目录含 .moc3、贴图、头发物理参数、四个表情和待机动作。使用 Cubism Core 加载并离屏渲染，针对正面讲解和小角度转头设计。未提供 Cubism Editor 的 .cmo3。
- 表情参考 Live2D 官方 [Mao 表情](https://github.com/Live2D/CubismWebSamples/tree/develop/Samples/Resources/Mao/expressions)与 [Hiyori 动作](https://github.com/Live2D/CubismWebSamples/tree/develop/Samples/Resources/Hiyori/motions)的参数设置。眼睑开合与笑眼弧度可独立调节。讲解时视线先移向示意图，头部稍后跟随。
- `src/narrate.py` 和 `src/lipsync.py` 负责逐字对口型和按提示表演（见上一节）。`src/perform.py` 只用于样片，按音量和频段能量估计嘴形。
- 调研了 [live2d-forge](https://github.com/pengx17/live2d-forge) 的 Nano Banana 3 分层与 .k2d 输出，以及 [image2live2d](https://github.com/Wzhang3912/image2live2d) 的原生二进制导出。此项目使用自定义部件和形变网格，调用后者的 .moc3 写入器。未通过 Gemini 生成素材。中文语音使用 [Kokoro v1.1 中文版](https://k2-fsa.github.io/sherpa/onnx/tts/all/Chinese-English/kokoro-multi-lang-v1_1.html) 的 zf_007。

</details>

## 在新机器恢复

测试环境为 Linux x86-64、Python 3.12、EGL 和 Mesa llvmpipe。视频图文使用 Noto Sans CJK SC 粗体和 DejaVu Sans Mono。需要这些字体及支持 OpenGL 的系统环境。FFmpeg 由 imageio-ffmpeg 提供。本项目打包时未附带虚拟环境、语音模型权重或第三方 SDK。

```bash
uv venv --python 3.12 .venv
uv pip install -r requirements.txt
mkdir -p .work output
.venv/bin/python src/check.py
```

使用 `src/studio.py` 或 `src/narrate.py` 对口型需要 SenseVoice int8 识别模型，约 230 MB。渲染器读取其中的 `model.int8.onnx` 和 `tokens.txt`。

```bash
curl -fL https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17.tar.bz2 -o .work/sense-voice.tar.bz2
tar -xjf .work/sense-voice.tar.bz2 -C .work
```

仅从文字合成新旁白时需要以下语音模型。使用现有录音或示例 WAV 可跳过。

```bash
curl -fL https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/kokoro-multi-lang-v1_1.tar.bz2 -o .work/kokoro.tar.bz2
tar -xjf .work/kokoro.tar.bz2 -C .work
```

安装完成后，运行 `.venv/bin/python src/studio.py --list` 查看角色和版型，按[渲染命令](#按角色出片)出片。需要修改部件和模型时，再安装 Node.js 及[构建依赖](#工程布局)。

<details>
<summary>重建 v1.0.0 的星瞳版和椭圆瞳版</summary>

以下命令会更新早期星瞳版的部件布局、PSD 和运行时模型。若手工编辑了 SVG，请跳过生成 SVG 的第二条命令。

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

</details>

## 角色与素材来源

GPT 娘参考[蓝色大肥鱼档案馆的 ChatGPT 娘](https://fisharchive.cc/characters#chatgpt-full)，Claude 娘参考 [claude_chan_model 的主设定图](https://github.com/tim4431/claude_chan_model/blob/main/references/01-primary/claude-cute-design-sheet.png)。本项目为非官方同人作品。角色设计与原画归各自作者所有，发布或商用前请核实授权。样例旁白使用 [Kokoro](https://k2-fsa.github.io/sherpa/onnx/tts/all/Chinese-English/kokoro-multi-lang-v1_1.html) 合成。
