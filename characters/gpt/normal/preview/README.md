# 白龙半身试稿

![A、D、E 三版比较](compare.jpg)

D 的侧身和抬手跟随全身立绘，是一张[透明静态设定稿](D.png)。E 为正面讲解模型，缩小头部和星瞳、收窄眼型，画面延伸到腰部。上排 A、E 截取同一条旁白的第 0.1 秒，下排为第 4.3 秒。D 两排都使用同一张静态图。

[E 口播近景](E-Talk.png) · [动态预览](E.gif) · [横屏讲解](lesson.jpg) · [九方向检查](audit/GPTChan-Classic-angles.jpg) · [绘图提示词](prompts.md)

E 的运行时模型在 `characters/gpt/normal/model`。分层稿为 `characters/gpt/normal/art/layers.psd` 和同名 SVG。脸底、发束、衣领及翅膀有共用底图的区域，适合正面讲解和小幅转头。眼部反光、星瞳、睫毛、上牙、龙牙、舌头和流苏可独立运动。工程未生成 Cubism Editor 的 .cmo3。

## 使用方法

在项目根目录按项目 README 准备 Linux、Python 3.12、OpenGL 和本地 SenseVoice 模型。作为独立工程包使用时，先执行下列命令安装依赖。还需系统字体 Noto Sans CJK SC 和 DejaVu Sans Mono。

```bash
uv venv --python 3.12 .venv
uv pip install -r requirements.txt
mkdir -p .work
curl -fL https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17.tar.bz2 -o .work/sense-voice.tar.bz2
tar -xjf .work/sense-voice.tar.bz2 -C .work
```

使用 E 时需保留 `--classic`。以下三条依次导出横屏带字幕课程、方形口播、透明角色。使用自己的录音时请省略示例讲稿的时间点，参照最后一行。

```bash
.venv/bin/python src/studio.py --classic --lesson --out characters/gpt/normal/preview/E-Lesson.mp4
.venv/bin/python src/studio.py --classic --cues art/stage-cues.json --out characters/gpt/normal/preview/E.mp4
.venv/bin/python src/studio.py --classic --cues art/stage-cues.json --out characters/gpt/normal/preview/E.webm
.venv/bin/python src/studio.py --classic --audio "旁白.wav" --out output/新口播.mp4
```

仅重建模型时需要 Node.js 和构建依赖。手动编辑过 SVG 后请跳过生成 SVG 的命令。以下命令不修改原有 A 版模型。

```bash
uv pip install -r requirements-build.txt
node src/parts.mjs --classic
.venv/bin/python src/rig.py --classic
.venv/bin/python src/check.py --model characters/gpt/normal/model
```

模型参考[蓝色大肥鱼档案馆的 ChatGPT 娘](https://fisharchive.cc/characters#chatgpt-full)，为非官方同人试作。使用内置 ImageGen 制作设定稿与分层底图，采用 image2live2d 的 .moc3 写入器生成运行时模型。语音沿用项目的 Kokoro 合成旁白。
