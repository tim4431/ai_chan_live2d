# 星图讲师 · 从试镜到讲解视频

![横屏成片与四个时刻](../characters/gpt/chibi/preview/A.jpg)

选定的 **A 星图讲师** 用淡紫色虹膜和暖白四芒星瞳，脸颊不加鳞片。笑时露出两颗小龙牙。讲解中让眼睛先看图，头部稍后跟上，结尾在“眨眼啦”时单眼眨眼。书房的望远镜放在画面边缘，横屏时左侧给示意图和标题。

视频保存在本地工程包中。从 Git 克隆后，可用下方的渲染命令生成相同文件。

| 本地文件与预览 | 用途 |
| --- | --- |
| [横屏讲解](../characters/gpt/chibi/preview/lesson.png) · `characters/gpt/chibi/preview/GPTChan-A-Lesson.mp4` | 1920 × 1080，中文旁白、字幕和动态示意图 |
| [方形口播](../characters/gpt/chibi/choices/A.png) · `characters/gpt/chibi/preview/A.mp4` | 1080 × 1080，观星书房背景，可加自己的字幕 |
| 透明角色 · `characters/gpt/chibi/preview/GPTChan-A.webm` | 1080 × 1080，VP9 Alpha 和 Opus，适合叠加在课件上 |
| [字幕](../characters/gpt/chibi/preview/GPTChan-A.srt) · [动图](../characters/gpt/chibi/preview/A.gif) · [高清截图](../characters/gpt/chibi/preview/lesson.png) | 字幕与样例旁白配套。动图节选讲解和收尾两段 |

## 哪些设计来自源码调研

先做的[拆件、嘴形、转头与遮罩实验](forge-langcore.md)保留在 Speech 版。Stage 版在此基础上关注说话时的动作协调。调研使用 Forge 提交 `8eb3263` 和 LangCore 提交 `5147056`，本地独立实现。未运行上游工程或引入其角色贴图、绑定数据。书房、山亭和露台为 ImageGen 生成的静态背景，角色由现有底图和分层部件构建。本次未调用 Gemini 或 Nano Banana 自动拆图。

| 讲解时的问题 | 上游实现 | 这里的处理 |
| --- | --- | --- |
| 停顿时显得僵硬 | Forge 的[表演控制](https://github.com/pengx17/live2d-forge/blob/8eb3263ec6c018914943b1b5990ae52e54ea810f/stage/k2d/acting_director.js)分开处理呼吸、眼神和说话状态 | A 的呼吸周期为 4.5 秒。先吸气、短暂停留、缓慢呼出，在每句开头叠加吸气。弱化讲话时的嘴角偏移，保留音节决定的张口与收圆。 |
| 普通眨眼盖住结尾的单眼表情 | Forge 的[眼睑控制](https://github.com/pengx17/live2d-forge/blob/8eb3263ec6c018914943b1b5990ae52e54ea810f/stage/k2d/painted_expression.js#L106-L125)协调两种动作 | 离线渲染提前检查整条时间轴。若自然眨眼与指定单眼动作前后 3 帧内相遇，跳过该次自然眨眼。 |
| 强调某个字时打断已有视线 | LangCore 的[独立参数时间轴](https://github.com/Misakago/langcore-live2d-studio/blob/51470564a6ac89043e51c69b62cb7f3486311e92/src/engine/agentTimeline.ts#L30-L61)只在同一参数的关键帧间插值 | `accents` 对每个参数单独平滑叠加。第 1.80 秒放大星瞳，第 3.34 秒单侧挑眉并歪头，两者都保留当前的视线。 |
| 头、发梢和挂坠同时停住 | Forge 的[饰品锚点与分步计算](https://github.com/pengx17/live2d-forge/blob/8eb3263ec6c018914943b1b5990ae52e54ea810f/stage/k2d/ornament_volume.js#L47-L100)和[发丝惯性](https://github.com/pengx17/live2d-forge/blob/8eb3263ec6c018914943b1b5990ae52e54ea810f/stage/k2d/hair_inertia_k2d.js)，LangCore 的[多组发束](https://github.com/Misakago/langcore-live2d-studio/blob/51470564a6ac89043e51c69b62cb7f3486311e92/src/engine/physics.ts#L211-L299) | 每帧做 6 次阻尼计算。肩膀略慢于头，侧发用两段跟随，呆毛和流苏分开回弹。先计算整段轨迹，单帧和整段渲染共用采样结果。 |
| 四芒星像漂浮贴纸 | LangCore 的[分层视线配置](https://github.com/Misakago/langcore-live2d-studio/blob/51470564a6ac89043e51c69b62cb7f3486311e92/src/engine/eyeGazeConfig.ts)区分眼部部件的跟随幅度 | 暖白星核固定在虹膜上，只有独立白色反光随视线略微滞后。眼睑同时遮住三套虹膜与反光。 |
| 看不清究竟是表演还是场景改变了印象 | LangCore 的[预设序列化](https://github.com/Misakago/langcore-live2d-studio/blob/51470564a6ac89043e51c69b62cb7f3486311e92/src/engine/lookPresetIo.ts#L14-L40)保存参数和部件状态，Forge 的[灯光工作台](https://github.com/pengx17/live2d-forge/blob/8eb3263ec6c018914943b1b5990ae52e54ea810f/stage/modules/relight_studio.js)允许改变场景观感 | 外观、表演、背景和鳞片可独立切换。沿用同一段音轨和发音时间轴。此处只更换场景，未模拟动态光照。 |

## 试镜与复用

下载并在浏览器中打开[离线试镜页](../characters/gpt/chibi/choices/choose.html)。页面内嵌 72 张角色帧和三张背景。3 组外观 × 3 组表演 × 3 个场景 × 鳞片开关，共 54 种组合。每种可预览平视、讲解、侧看、眨眼四个时刻，保存 JSON 后可用于视频渲染。

[三版同一时刻](../characters/gpt/chibi/choices/choose.jpg) · [固定场景与动作对照虹膜和鳞片](../characters/gpt/chibi/choices/scales.jpg) · [紫瞳配月夜和颊鳞](../characters/gpt/chibi/choices/AAB-scales.png)

| 代码 | 外观 | 表演 | 背景 |
| --- | --- | --- | --- |
| A 星图讲师 | 淡紫星瞳，无鳞片 | 自然讲解，呼吸周期 4.5 秒 | 观星书房 |
| B 月下白龙 | 冰蓝星瞳，颊鳞 | 沉静，略抬下巴，5.2 秒 | 月下山亭 |
| C 元气小龙 | 桃粉星瞳，红晕 | 微笑和歪头更明显，3.8 秒 | 樱花露台 |

在项目根目录按 [README](../README.md#在新机器恢复) 准备 Python 依赖、字体、OpenGL 和本地 SenseVoice 模型。工程包未附带虚拟环境和语音权重。已有运行时模型时可直接出片。

```bash
.venv/bin/python src/studio.py --lesson --out characters/gpt/chibi/preview/GPTChan-A-Lesson.mp4
.venv/bin/python src/studio.py --preset A --cues art/stage-cues.json --out characters/gpt/chibi/preview/A.mp4
.venv/bin/python src/studio.py --preset A --cues art/stage-cues.json --out characters/gpt/chibi/preview/GPTChan-A.webm
.venv/bin/python src/studio.py --audio "旁白.wav" --settings characters/gpt/chibi/choices/A.json --out output/新片.mp4
.venv/bin/python src/studio.py --look A --motion A --scene B --scales 0.97 --cues art/stage-cues.json --still 4.3 --out output/混搭.png
```

`--lesson` 的示意图和字幕按示例旁白定时。换录音时用 `--audio`，省略示例的 `--cues`，也可以按新稿编写[表演提示](../art/stage-cues.json)。每个强调动作的参数会在首尾关键帧外保持端点值，要回到自然状态，请在动作前后各写一次零偏移。

设置文件为本项目的 JSON 格式，`version` 为 1，`look`、`motion`、`scene` 分别选 A、B、C。`scales` 可指定 0 到 1 的不透明度，空值沿用外观默认值。读取顺序为整套预设、设置文件、单项命令行选项，后者优先。

## 工程与验证

[运行时模型](../characters/gpt/chibi/model/GPTChan-Stage.model3.json)有 30 个网格和 27 个参数。新增的 `IrisTint`、`ScaleMark`、`CatchX`、`CatchY` 和 `DropSwing` 分别控制虹膜色调、颊鳞、反光与流苏。分层稿为 `characters/gpt/chibi/art/layers.psd` 和 `characters/gpt/chibi/art/layers.svg`。生成的是 Cubism 运行时模型，未生成编辑器的 .cmo3。额发、耳根和头颈仍有共用底图的区域，适合正面讲解和小幅转头。

以下前两条命令仅在重建模型时需要，依赖 Node.js 和 `requirements-build.txt`。如果手工修改过 SVG，跳过第一条以保留改动。

```bash
node src/parts.mjs --stage
.venv/bin/python src/rig.py --stage
.venv/bin/python src/check.py --model characters/gpt/chibi/model
.venv/bin/python src/pose_audit.py --model characters/gpt/chibi/model --out characters/gpt/chibi/choices/audit
.venv/bin/python src/gallery.py
```

九种外观和动作组合的张口、收圆轨迹逐帧一致。Stage 模型在 [90 个固定姿势](../characters/gpt/chibi/choices/audit/audit.json) 中没有三角形翻面。15 组闭眼测试里，视线从一侧切到另一侧时，眼区 RGB 平均绝对差最大为 0.0009，取值范围为 0 到 255。这项检查用于发现闭眼漏瞳，无法判断发际线拉伸或动作的自然程度。可结合[转头九宫格](../characters/gpt/chibi/choices/audit/GPTChan-Stage-angles.jpg)观察。
