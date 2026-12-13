# GPT 娘的口型与转头试验

**建议保留常态四芒星瞳，先把嘴里的细节独立绑定，再处理大幅度转头。** 对半身讲解，最常看到的是五官在说话时的变化。现在可以用同一条中文配音比较两套模型。

![同一组发音和转头参数，上为原版，下为试验版](../output/study/comparison.jpg)

## 两个项目分别教会了我们什么

| 问题 | 查到的实现 | 对 GPT 娘的选择 |
| --- | --- | --- |
| 单图拆件怎么保留原脸 | Forge 的 [NB3 规划器](https://github.com/pengx17/live2d-forge/blob/8eb3263ec6c018914943b1b5990ae52e54ea810f/src/nb3_forge_plan.pion) 借助语义图与结构引导规划要拆的内容，遮挡重的衣物可多做一轮补全。LangCore 的 [四轮模板](https://github.com/Misakago/langcore-live2d-studio/blob/51470564a6ac89043e51c69b62cb7f3486311e92/scripts/nb3-batch-split/README.md) 从全身定位头部，分别拆五官和头发，再放大拆眼睛。它还检查位置漂移、脸后空洞和长鬓发截断。 | 现成的星瞳和眼睑可以继续用。将来拆头发时，先检查脸后暗发、耳根和颈部是否补齐，再把视线移到两边检查遮挡。 |
| 龙牙为什么会扁 | Forge 的 [嘴部变形](https://github.com/pengx17/live2d-forge/blob/8eb3263ec6c018914943b1b5990ae52e54ea810f/packages/k2d/src/mouth_morph.pion#L592-L616) 让嘴唇遮住口腔。LangCore 实际的 [GPT 娘配置](https://github.com/Misakago/langcore-live2d-studio/blob/51470564a6ac89043e51c69b62cb7f3486311e92/public/characters/ai-gpt/rig.json) 有 41 件，其中口腔、舌头、牙齿、开口唇线、嘟嘴和闭嘴分别对应独立部件。 | 试验版把口腔当作遮罩，上牙、龙牙、舌头各自运动，唇线最后画。闭口保持旧版轮廓。 |
| 转头怎样有远近感 | Forge 的 [头部投影](https://github.com/pengx17/live2d-forge/blob/8eb3263ec6c018914943b1b5990ae52e54ea810f/stage/k2d/head3d_k2d.js#L651-L701) 把眼睛与鼻尖放到不同深度。LangCore 的 [WebGL 变形](https://github.com/Misakago/langcore-live2d-studio/blob/51470564a6ac89043e51c69b62cb7f3486311e92/src/engine/webglRenderer.ts#L520-L619) 会根据部件和朝向调整投影。[九方向网格](https://github.com/Misakago/langcore-live2d-studio/blob/51470564a6ac89043e51c69b62cb7f3486311e92/src/engine/head9Axis.ts) 是另一项可选能力。 | 把眼白、睫毛、星瞳和眉毛作为一组投影，远侧眼睛略收窄。鼻尖和下颌在原底图上局部位移，向刘海和衣领逐渐减弱。 |
| 怎样避免破坏原有表演 | LangCore 的 [发音时间轴](https://github.com/Misakago/langcore-live2d-studio/blob/51470564a6ac89043e51c69b62cb7f3486311e92/src/engine/viseme.ts#L165-L245) 处理声母闭口和韵母过渡。Forge 的 [表演控制](https://github.com/pengx17/live2d-forge/blob/8eb3263ec6c018914943b1b5990ae52e54ea810f/stage/k2d/acting_director.js) 把视线、呼吸和情绪分开。 | 沿用工作区已有的 SenseVoice、拼音口型和台词提示。模型保留原来的 22 个参数，口型仍用 `MouthOpenY`、`MouthForm`、`Round` 驱动。 |
| 怎么发现动画才有的问题 | LangCore [固定姿势检查](https://github.com/Misakago/langcore-live2d-studio/blob/51470564a6ac89043e51c69b62cb7f3486311e92/src/export/poseChecks.ts) 在不同方向组合眨眼和说话。Forge [三角形检测](https://github.com/pengx17/live2d-forge/blob/8eb3263ec6c018914943b1b5990ae52e54ea810f/scripts/mesh_strain.mjs) 还检查翻面和局部拉伸。 | 新增 [pose_audit.py](../src/pose_audit.py)，从 Cubism 读取实际顶点，比较三角形朝向和眼白网格宽度，检查闭眼后移动视线造成的像素变化。没有移植完整的拉伸检测。 |

以上为源码调研和本地独立实现。没有运行两个上游工程、调用 Nano Banana 或把人物素材传给外部图像服务。试验沿用本项目已有底图及绘制的部件，没有引入 LangCore 的人物贴图或绑定数据。其角色包另有[素材说明](https://github.com/Misakago/langcore-live2d-studio/blob/51470564a6ac89043e51c69b62cb7f3486311e92/public/characters/ai-gpt/LICENSE.md)。

## 观察结果

![闭口和五个元音，原版与试验版](../output/study/vowels.png)

最容易看出差异的是 U 和 O。两者均收圆，U 的开口更小。A 会露出龙牙，I 只露出少量牙尖。两行使用同一组固定参数，排除了音频识别误差。

| Cubism 实测 | 星瞳原版 | 讲解试验版 |
| --- | ---: | ---: |
| 网格数 | 19 | 23 |
| 输入参数数 | 22 | 22 |
| 向右转到 +15 时远侧眼白网格宽度占正面宽度 | 96.23% | 88.29% |
| 向右转到 +30 时远侧眼白网格宽度占正面宽度 | 92.47% | 76.57% |
| 向右转到 +30 时近侧眼白网格宽度占正面宽度 | 105.90% | 95.50% |
| 90 组姿势中，翻面的三角形次数 | 0 | 0 |
| 15 组闭眼测试中，眼区最大平均色差，按 0 到 255 计 | 0.00081 | 0.00079 |

测试组合为五个 `AngleX` 值、三个 `AngleY` 值和六种口型。角度指模型的参数值，眼白宽度用网格横向跨度计算。闭眼测试固定开口和星瞳强度，将眼球横向参数从 −1 切换到 +1，比较两帧眼区 RGB 的平均绝对差。数值来自[本次检查](../output/study/audit.json)。没有翻面仍可能出现局部拉伸。

[原版九宫格](../output/study/GPTChan-Dragon-angles.jpg) · [试验版九宫格](../output/study/GPTChan-Speech-angles.jpg) · [实际口播截图](../output/study/narration.jpg)

这次仍用正面胸像。刘海、角、耳根和头颈尚未完整分层，极端转向时颈部会随下颌拉伸。讲解时建议主要用 ±15 的小幅转头，±30 用来找问题。若继续扩大动作范围，优先拆脸底、后发暗面、左右鬓发、刘海和颈影，再对照九宫格检查发际线与下颌。

## 本地复现

在项目根目录运行。已有 `output/GPTChan-Speech` 时，可以跳过前两条构建命令。构建需要 Node.js 和 `requirements-build.txt` 所列依赖。默认模型、两套旧版运行时目录和原始参考图均保持原样。

```bash
node src/parts.mjs --speech
.venv/bin/python src/rig.py --speech
.venv/bin/python src/check.py --model output/GPTChan-Speech
.venv/bin/python src/pose_audit.py
```

试验模型入口为 `output/GPTChan-Speech/GPTChan-Speech.model3.json`。分层稿在 `art/GPTChan-Speech.svg` 和 `art/GPTChan-Speech.psd`。本项目生成 Cubism 运行时模型，未生成编辑器的 .cmo3 文件。

要复现 27.63 秒的口播，请按项目 README 准备好本地 SenseVoice 权重，再运行下列命令。若只需要对照图，运行上面的 `pose_audit.py` 即可，无需识别器。

```bash
.venv/bin/python src/narrate.py --audio art/story.wav --model output/GPTChan-Speech \
  --cues output/study/cues.json --out output/GPTChan-Speech.webm
```
