# GPT 娘 · 白蔷薇

[![同一段旁白的第 5.9 秒，左为原版，右为白蔷薇](compare.jpg)](talk.png)

白蔷薇沿用 GPT 娘正常版的四芒星瞳、双角和结饰，换上心形领白缎上衣、细肩带和蔷薇颈饰。两侧的龙翼随呼吸和转身展开。上牙沿唇线微微拱起，张嘴时两侧露出尖牙。

[口播动图](talk.gif) · [元音与闭口对照](audit/vowels.png) · [转头特写](audit/comparison.jpg) · [九方向转头](audit/GPTChan-Rose-angles.jpg) · [横屏讲解](lesson.jpg)

## 使用

直接加载 [GPTChan-Rose.model3.json](../model/GPTChan-Rose.model3.json)，同目录的贴图、动作、表情和物理文件需一起保留。工程提供 33 层 PSD、SVG 和 Cubism 运行时文件，未生成 Cubism Editor 的 `.cmo3`。

在项目根目录按 README 准备环境后运行。前两条命令用示例旁白生成口播和透明视频，最后一条换用自己的录音。

```bash
.venv/bin/python src/studio.py --character gpt --variant rose --cues art/stage-cues.json --out characters/gpt/rose/preview/talk.mp4
.venv/bin/python src/studio.py --character gpt --variant rose --cues art/stage-cues.json --out characters/gpt/rose/preview/talk.webm
.venv/bin/python src/studio.py --character gpt --variant rose --audio "旁白.wav" --out output/白蔷薇.mp4
```

## 分层和重建

- [底图](../art/base.png) 只含人物、头发和服装。眉眼、嘴和翅膀由分层脚本补上。
- `WingL` 和 `WingR` 在人物背后，翼根随肩移动，翼尖由 `ParamBreath` 和 `ParamBodyAngleX` 驱动。
- `MouthTeeth` 和 `MouthFangs` 分层绘制，共用 `MouthOpen` 遮罩。完全闭口和噘嘴时看不到尖牙。
- `Bodice` 沿用 `ParamBustX` 和 `ParamBustY`，垂链和吊坠附近减弱形变。白蔷薇和正常版的回弹幅度均下调了 30%。[关闭回弹与默认幅度对照](motion.gif)

底图与脚本可重建 `characters/gpt/rose/art/layers.svg` 和 `layers.psd`。已有手工修改的 SVG 时跳过第一行。最后一行把工程和已有视频打包到 `output/gpt-rose-live2d.zip`。

```bash
node src/parts.mjs --character gpt --variant rose
.venv/bin/python src/rig.py --character gpt --variant rose
.venv/bin/python src/check.py --character gpt --variant rose
.venv/bin/python src/pack.py --character gpt --variant rose --media
```

## 底图绘制记录

使用内置 ImageGen 编辑正常版的透明底图。第二张输入图为用户提供的白龙截图，作为领口和颈饰参考。龙翼与牙齿由 `src/rose.mjs` 绘制。

```text
Use case: identity-preserve. Edit image 1, the square transparent, BLANK-FACED Live2D texture of an adult white dragon woman. Image 2 is reference ONLY for the new clothing neckline, straps, choker and necklace. Return the SAME square transparent game asset as 1 at identical scale, same alignment. Make just two edits:
1. Replace the high closed chest panel and broad crossed bands with the refined ivory satin sweetheart-neck gown of image 2. Open space of visible collarbones above the curved heart-shaped top edge of the fitted opaque white bodice. Thin, elegant double silver-white halter straps from the outer top of the bodice up to a tiny sculpted white rose centered on a scalloped lace standing choker. A delicate necklace of draped silver chains with a single hanging faceted pale lavender diamond crystal pendant over the upper chest. Keep the original detached flounced sleeves, fitted white corset waist, original anatomy and proportions. Intricate clean couture detailing, pale lavender folds and soft cel shading matching image 1, crisp fine original outlines.
2. Erase the two tiny bat wings at the very bottom corners and leave that space transparent, because wings are a separate layer. No wings anywhere.
Everything else unchanged. Preserve image 1's EXACT straight-on centered upright neutral pose, framing from horn tips through waist with torso touching bottom edge, silhouette, both segmented horns, hair, curl, knot hair ornament with tassel, ears, face area, nose highlight. No eyes, no brows, no mouth, no other facial features; face must stay completely BLANK as in image 1 for rigging. No text, no curtain, no scenery. Genuine RGBA transparent background including hair gaps.
```
