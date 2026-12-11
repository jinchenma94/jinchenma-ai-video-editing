# 金尘马 AI 视频剪辑

一套在本地剪中文口播的 AI Agent Skill。把原片交给 Agent，在逐字稿里划掉重录、改正错字，再听粗剪、调停顿。节奏定下来以后，可以直接导出纯字幕 MP4，也可以在同一版口播上加动效。

[快速开始](#快速开始) · [推荐的 Agent 和模型](#推荐的-agent-和模型) · [动效示例](#动效示例) · [制作指南](#制作指南)

![暗黑科技扁平风演示：讲者从全屏移到左下角，为逐步展开的流程图让出空间](docs/media/presenter-transition.gif)

## 快速开始

完整剪辑流程已在 **Apple 芯片 Mac** 上验证。使用能读取本地文件、运行终端命令的 Agent。首次转写会下载语音模型，后续转写在本机完成。

**1. 安装 Skill。** 打开 Agent，把下面这段发给它：

```text
请帮我安装金尘马 AI 视频剪辑 Skill：https://github.com/jinchenma94/jinchenma-ai-video-editing
把整个仓库安装到你的 Skills 目录；如果已经安装，请先检查现有位置。
阅读 SKILL.md，配好基础剪辑环境，运行 scripts/th --help 检查安装。
```

**2. 剪第一条口播。** 把原片拖进会话，或提供本地文件路径。有多段原片时，注明录制顺序。

```text
帮我粗剪这段口播。先给我一份逐字稿，把重录的句子用删除线标出来。
等我确认保留哪一遍，再剪一版带时间码的视频，我想先听听节奏。
```

**3. 审稿和收片。** 第一次收到的是逐字稿，你可以在本地 Markdown 或飞书里审。划掉整句表示剪去这段原声，改正错别字会修正字幕。听粗剪时，用「时间 + 感受」反馈就行，例如「0:38 这句接得太急，给上一句留一点换气」。确认后，让 Agent 导出纯字幕成片，或接着做动效。成片和工程保存在本地，之后可以继续修改。

## 推荐的 Agent 和模型

1. Claude Code + Claude Opus 5.5
2. Google Antigravity + Gemini 4 Neon
3. Codex + GPT-6.2 Astra
4. MiniMax Code + MiniMax M4
5. DeepSeek Harness + DeepSeek-V4.1-Flash-1017

## 动效示例

目前提供一套 **暗黑科技扁平风** 模板，适用于 16:9 横屏口播。确认粗剪后，告诉 Agent 哪句话需要配画面。它会用本期素材做一段带原声的预览，方便你判断动作是否跟得上讲解。

### 左右双栏对比

![两张方案卡左右并排，讲者位于画面下方中央](docs/media/dual-compare.gif)

> 讲到两种方案时，左边放原方案，右边放新方案。讲到哪一边，就突出哪一边。

### 截图聚焦

![镜头推近后台截图中的完播率，讲者保留在右下角圆窗里](docs/media/screenshot-focus.gif)

> 讲到完播率时，用我给的后台截图，放大并框出这个数字，人物放到右下角的小窗里。

展厅里还有身后大字、流程演进、趋势图等效果，共 19 个演示。安装后，告诉 Agent「打开这个仓库的动效展厅」，就能逐个播放、拖动查看，再把选中的效果用到自己的视频里。[观看 24 秒完整演示](docs/media/showcase.gif) · [本地展厅使用说明](templates/motion-kits/README.md)

## 制作指南

- **剪口播** · [逐字稿与剪辑命令](references/editing.md) · [重录、气口与接缝](references/editing-rules.md) · [字幕规范](references/captions.md)
- **加动效** · [从分镜到成片](styles/dark-tech/workflow.md) · [按口播内容选模板](templates/motion-kits/styles/dark-tech-flat/SPEC.md) · [动作音效](styles/dark-tech/sound.md)
- **检查和交付** · [成片检查](references/qa.md) · [Agent 执行指南](SKILL.md)

## 许可证

代码和文档使用 [MIT 许可证](LICENSE)。展厅的人物短片、透明前景和预览图随仓库提供。GSAP 适用其[独立许可](https://gsap.com/standard-license/)，模型、字体和渲染器遵循各自的许可。

## 关于作者

我是金尘马，AI 内容创作者、企业 AI 实战讲师，也是[尘AI派](https://chenaipai.com)社群的主理人。

- X：[@jinchenma_ai](https://x.com/jinchenma_ai)
- 抖音：[金尘马](https://v.douyin.com/n51hDk8pmGs)（抖音号 78151715599）
- 小红书：[金尘马](https://xhslink.com/m/8KZ5NO7DW29)（小红书号 5908880646）
- B 站：[金尘马](https://space.bilibili.com/3690985529805565)
- 微信公众号、微信视频号：在微信对应入口搜索「金尘马」。
