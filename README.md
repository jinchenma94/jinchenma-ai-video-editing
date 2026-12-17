<p align="center">
  <img src="docs/media/readme-banner.svg" width="100%" alt="金尘马 AI 视频剪辑 · 像改文档一样剪口播">
</p>

<p align="center">
  <a href="https://github.com/jinchenma94/jinchenma-ai-video-editing/stargazers"><img src="https://img.shields.io/github/stars/jinchenma94/jinchenma-ai-video-editing?style=flat-square&amp;color=F4BD36" alt="GitHub Stars"></a>
  <a href="SKILL.md"><img src="https://img.shields.io/badge/Agent-Skill-F4BD36?style=flat-square" alt="Agent Skill"></a>
  <a href="#快速开始"><img src="https://img.shields.io/badge/macOS-Apple%20Silicon-555963?style=flat-square" alt="macOS · Apple Silicon"></a>
  <a href="templates/motion-kits/README.md"><img src="https://img.shields.io/badge/Motion%20Kits-19%20demos-555963?style=flat-square" alt="19 个动效演示"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-36856B?style=flat-square" alt="MIT License"></a>
</p>

<p align="center"><strong>一套在本地剪中文口播的开源 AI Agent Skill</strong></p>
<p align="center">
  <a href="#快速开始"><strong>快速开始</strong></a> ·
  <a href="docs/media/showcase.gif">看 24 秒演示</a> ·
  <a href="#项目亮点">项目亮点</a> ·
  <a href="#动效展厅">动效展厅</a> ·
  <a href="#制作指南">文档</a> ·
  <a href="#常见问题">FAQ</a>
</p>

把原片交给 AI，在逐字稿里划掉重录，再用一句「第 38 秒接得太急」调整节奏。定剪后，普通口播可直接导出纯字幕成片，想突出重点就加黑金风格的章节卡。做精品教程时，还能让讲者移入圆窗，给录屏和图解腾出空间。

![暗黑科技风演示，讲者从全屏移到左下角，为逐步展开的流程图让出空间](docs/media/presenter-transition.gif)

## 项目亮点

- **按文字剪原声**　多段录音按顺序转写，AI 标出重录和存疑专名。你在飞书或本地 Markdown 里决定保留哪一遍。
- **按时间码改节奏**　报出审核版里的时间，AI 就能反查原片，定位接缝、调整气口。原片保持只读，工程留在本地。
- **一版粗剪，两条路线**　普通口播默认纯字幕，可选中英双语和黑金风格。精品口播复用已确认的切点，加上 16:9 暗黑科技风包装。
- **从展厅直接用到成片**　19 个演示和正式制作共用组件。换上你的截图和原声，就能在浏览器里按分镜审片、前后跳转 5 秒、切换原声与混音。
- **从原片选封面**　按时间抽取候选帧，给同一张照片排出 3:4、4:3 和 16:9 三种封面，检查标题和人脸保护区。
- **原生 4K 整体渲染**　用浏览器逐帧合成人物、字幕和动效，直接编码 HEVC。支持 1080p 审核版，优先使用 Mac 硬件编码，也可选软件编码。
- **交付前检查最终 MP4**　检查解码、黑帧、静止画面、响度和真峰值，支持扫描闪帧。可疑位置留给人工看听复核。

## 快速开始

**已验证环境为 Apple 芯片 Mac。** 基础剪辑使用 uv、MLX Whisper 和 FFmpeg。首次转写需要下载模型，之后语音转写在本机完成。可全程用本地 Markdown 审稿，飞书为可选项。

### 1. 安装 Skill

把下面这段发给能读取本地文件、运行终端命令的 Agent。

```text
请帮我安装金尘马 AI 视频剪辑 Skill：https://github.com/jinchenma94/jinchenma-ai-video-editing
把整个仓库安装到你的 Skills 目录；如果已经安装，请先检查现有位置。
阅读 SKILL.md，配好基础剪辑环境，运行 scripts/th --help 检查安装。
```

### 2. 剪第一条口播

把原片拖进会话，或提供本地文件路径。多段素材请注明录制顺序。

```text
帮我粗剪这段口播。先给我一份逐字稿，把重录的句子用删除线标出来。
等我确认保留哪一遍，再剪一版带时间码的视频，我想先听听节奏。
```

### 3. 确认节奏，选择成片

收到带时间码的审核版后，先听开头、结尾和重录接缝。节奏确认后，选一句发给 Agent。

**普通口播**

```text
这版节奏可以。沿用现在的切点，去掉时间码，导出纯字幕 MP4。
检查成片后，把视频和工程路径发给我。
```

**普通口播 · 可选黑金风格**

```text
沿用这版字幕，加黑金风格。开头用一句原话点题，后面三个观点依次编号。
每张只在开讲时出现，别挡住眼睛。
```

**精品口播**

```text
沿用这版粗剪，打开暗黑科技风动效展厅。
先给我看分镜和需要补的素材，确认后用我的原声做一段带动效的预览。
```

<details>
<summary>推荐的 Agent 和模型</summary>

1. Codex + GPT-6.3 Astra
2. Claude Code + Claude Opus 5.5
3. Google Antigravity + Gemini 4 Neon
4. MiniMax Code + MiniMax M4
5. DeepSeek Harness + DeepSeek-V4.1-Flash-1214

</details>

## 黑金风格与实拍封面

<table>
<tr><th>黑金风格 · 章节卡</th><th>实拍大字 · 3:4 封面</th></tr>
<tr>
<td width="50%" align="center"><img src="docs/media/card-preview.jpg" height="320" alt="黑金编号信息卡，关键词两句话标金"></td>
<td width="50%" align="center"><img src="docs/media/cover-preview.jpg" height="320" alt="实拍大字封面，像改文档一样剪口播"></td>
</tr>
</table>

两张示例都用随库短片制作。左图展示[黑金风格](styles/black-gold/STYLE.md)的编号和关键词高亮。右图从原片选帧，按[封面指南](references/cover.md)排字。封面也可以单独制作，另有暗黑科技、真人创意摄影两种构图方案。

## 动效展厅

暗黑科技风提供 **19 个可播放的演示**。展厅和正式制作共用同一套组件。选中一个效果后，Agent 可以换上你的截图、文案和人物素材，按讲解的节奏安排动作。

| 两个方案怎么选？ | 观众该看哪个数字？ |
| :--- | :--- |
| ![两张方案卡并排，讲者位于下方中央](docs/media/dual-compare.gif) | ![镜头推近截图中的完播率，讲者移入右下角圆窗](docs/media/screenshot-focus.gif) |
| **左右双栏对比** · 左边放原方案，右边放新方案。讲到哪一边，就突出哪一边。 | **截图聚焦** · 讲到完播率时，推近后台截图，框出数字，把人物移到右下角。 |

还有身后大字、流程演进、趋势图等效果。安装后，告诉 Agent「打开这个仓库的动效展厅」，就能逐个播放、拖动查看。

[观看 24 秒完整演示](docs/media/showcase.gif) · [本地展厅使用说明](templates/motion-kits/README.md) · [按讲解内容选效果](templates/motion-kits/styles/dark-tech-flat/SPEC.md)

## 常见问题

### 我在逐字稿里改一个字，声音也会变吗？

改错别字只改字幕。要剪掉一段原声，给对应的文字加删除线。例如，录了两遍开场，想保留第二遍，可以这样审稿。

> ~~今天我想……~~ 今天聊聊 AI 剪辑。我试了三个方法，最后只留下了一个。

如果想听见语气词，又不想在字幕里显示它，可以写成 `{嗯}`。

### 原片分成多个文件，怎么告诉 AI 改哪里？

直接报审核版的时间，例如「0:38 这两句接得太急，给上一句留一点换气」。AI 会根据剪辑记录找到对应的原片和时间段。

### 必须用飞书吗？

可以全程用本地 Markdown 审稿。若选择飞书，按[飞书审稿指南](references/feishu.md)配置，逐字稿会写入你指定的文档。

## 制作指南

- **剪口播** · [逐字稿与剪辑命令](references/editing.md) · [重录、气口与接缝](references/editing-rules.md) · [字幕规范](references/captions.md)
- **加动效** · [从分镜到成片](styles/dark-tech/workflow.md) · [按口播内容选模板](templates/motion-kits/styles/dark-tech-flat/SPEC.md) · [动作音效](styles/dark-tech/sound.md)
- **检查和交付** · [成片检查](references/qa.md) · [Agent 执行指南](SKILL.md)
- **设计与复核** · [视觉叙事与跳切](references/visual-storytelling.md) · [工程与逐字稿留存](references/delivery.md)
- **示例配置** · [黑金风格](examples/cards.json) · [三比例封面](examples/cover.json) · [动效分镜](styles/dark-tech/stage-scene.js)

### 运行环境

| 任务 | 依赖 |
| --- | --- |
| 基础剪辑 | Apple 芯片 Mac、uv、FFmpeg（含字幕与文字滤镜）、ffprobe |
| 黑金风格 | 另需本机 Chrome |
| 封面排版 | 本机 Chrome、Playwright、FFmpeg。创意底图由用户提供或经授权另行制作 |
| 暗黑科技风 | Node.js、本机 Chrome、Playwright、FFmpeg。支持 VideoToolbox 和 libx265，保留 HyperFrames 兼容导出 |

首次安装依赖需要联网。4K 导出需准备同尺寸 SDR 底片，1080p 工程按原尺寸输出。软件编码已在 Mac 测试，其他系统的完整工作流尚未验证。

## 许可证

代码和文档使用 [MIT 许可证](LICENSE)。展厅的人物短片、透明前景和预览图随仓库提供。GSAP 适用其[独立许可](https://gsap.com/standard-license/)，模型、字体和渲染器遵循各自的许可。

## 关于作者

我是金尘马，AI 内容创作者、企业 AI 实战讲师，也是[尘AI派](https://chenaipai.com)社群的主理人。

- X：[@jinchenma_ai](https://x.com/jinchenma_ai)
- 抖音：[金尘马](https://v.douyin.com/n51hDk8pmGs)
- 小红书：[金尘马](https://xhslink.com/m/8KZ5NO7DW29)
- B 站：[金尘马](https://space.bilibili.com/3690985529805565)
- 微信公众号、微信视频号：在微信对应入口搜索「金尘马」。
