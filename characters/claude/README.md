# Claude 娘 · 观星书房

![正常版与 Q 版口播和眨眼](compare.jpg)

[口播动图](compare.gif) · [正常版讲解画面](normal/preview/lesson.jpg) · [Q 版讲解画面](chibi/preview/lesson.jpg) · [口型](audit/vowels.png) · [转头](audit/comparison.jpg)

角色参考 [tim4431/claude_chan_model 的主设定图](https://github.com/tim4431/claude_chan_model/blob/main/references/01-primary/claude-cute-design-sheet.png)。两版都保留橙色卷发、雏菊发饰、金色流苏和怀里的书。立绘初稿与干净的脸部底图用内置 ImageGen 制作，见[绘图记录](prompts.md)。初稿在各自的 `art/concept.png`，原始参考图未收录。

成片的眼睛由 `src/amber.mjs` 重新绘制。眼睑细长，虹膜从深茶色过渡到浅琥珀色，最亮的反光缩成一个小点。眉毛、睫毛、眼白、虹膜、瞳孔和高光分别运动。每个版本的 `art/rig.json` 记录眉眼、嘴部、下颌和流苏位置。

正常版有 25 个网格和 27 个参数，Q 版有 24 个网格和 25 个参数。两版都适合正面讲解、小幅转头和眨眼。手与书共用躯干底图，无法单独翻页。正常版在衣领和书之间加了胸部回弹，见[同帧开关对照](normal/preview/motion.gif)。[风力对照](normal/preview/wind.gif)中两边使用相同动作，留意头顶发束和侧发。

## 离线渲染

在项目根目录准备好环境与 SenseVoice 权重。两版共用 27.63 秒 Kokoro 合成旁白，以下命令会渲染样例口播、横屏讲解和透明角色。

```bash
for variant in normal chibi; do
    dest=characters/claude/$variant/preview
    .venv/bin/python src/studio.py --character claude --variant "$variant" --cues art/stage-cues.json --out "$dest/talk.mp4"
    .venv/bin/python src/studio.py --character claude --variant "$variant" --lesson --out "$dest/lesson.mp4"
    .venv/bin/python src/studio.py --character claude --variant "$variant" --cues art/stage-cues.json --out "$dest/alpha.webm"
done
.venv/bin/python src/studio.py --character claude --wind 1 --cues art/stage-cues.json --out characters/claude/normal/preview/wind.mp4
.venv/bin/python src/motion_preview.py --character claude
bash src/collection-preview.sh characters/claude
```

换成自己的旁白时省略样例时间轴，按需设置风力与回弹。以下命令默认选择正常版。

```bash
.venv/bin/python src/studio.py --character claude --audio "旁白.wav" --wind -0.5 --bust 1 --out output/claude.webm
```

## 分层与模型

工程包包含 PSD、SVG、模型构建脚本和 Cubism 运行时文件。没有 Cubism Editor 的 `.cmo3`。通过 Git 获取时，用 Node.js 22 和 Python 构建依赖重建分层稿。已有手动修改的 SVG 时跳过 `parts.mjs`，以免覆盖。

```bash
uv pip install -r requirements-build.txt
for variant in normal chibi; do
    node src/parts.mjs --character claude --variant "$variant"
    .venv/bin/python src/rig.py --character claude --variant "$variant"
    .venv/bin/python src/check.py --character claude --variant "$variant"
done
.venv/bin/python src/pose_audit.py --character claude --out characters/claude/audit
.venv/bin/python src/pack.py --character claude --media
```
