# 用画板模板包装已剪好的口播

## 先确认画面

先读[视觉叙事、三级跳切和七项检查](../../references/visual-storytelling.md)。沿用审定稿和 cuts.json。模板使用 1920×1080 横屏画板。竖屏原片先确认横屏构图。打开[展厅](../../templates/motion-kits/README.md)，按[选型表](../../templates/motion-kits/styles/dark-tech-flat/SPEC.md)给每一段选效果。分镜写在本期飞书审稿文档末尾，或项目里的本地 Markdown。

| 哪句话 | 什么时候出现与退场 | 画面与人物 | 画面增量和素材 |
| --- | --- | --- |
| 「以前要三个小时，现在只要十分钟」 | 到「三个小时」出第一栏，到「十分钟」出第二栏，讲完判断再撤 | 左右双栏，人物底部中间或退场 | 对比量级。提供真实数字、单位及条件 |
| 「看后台这个位置」 | 到「后台」进圆窗，停留说明目标，交代完回到全屏 | 脱敏截图在右，人物默认左下圆窗 | 看见实际操作位置。提供截图、框选区域和干净底片 |
| 「先听两句话之间的停顿」 | 到「停顿」出卡，听完第二句话后撤卡 | 保持全屏实拍，卡放人物对侧 | 提示观众注意气口。使用定稿字幕和原声 |

按审核版实听关键词起音，写清入场、内容变化和退场完成的成片时间。卡片先藏后显，退场比入场短，按段拼接时留两帧完全归零。工具名、数字、列举、对比、步骤、界面和金句优先给有信息的画面，缺少可靠数字或真实素材时用原理示意或全屏口播。每章用一个主要画面贯穿，连续说明优先让同一主体变化。

全屏实拍的 HUD 优先放左侧。人物占左侧时换右侧，右缘保持在 1740px 内。抠像左下时内容在右侧留白区居中，抠像右下时内容在左侧。圆窗默认左下，可改左上或右上，整片统一；画面重点与字幕都要避开它。人物退出后把画布主元素移回中轴，目标宽度占 50–70%。真人站位、抠像边缘与无遮挡须按本期画面确认。

横屏知识口播可用画布和录屏覆盖率约 60%、平均 2–3 秒出现一次可见变化、正文纯实拍空镜不超过约 6 秒作为节奏目标。固定机位的粗剪跳帧可在精确切点以固定脸部中心做 1.0× 与 1.15× 景别跳切。快推只在需要强调时用，通常全片不超过 5 次。分镜记录例外和实际测得的节奏，开场、结尾和必要的完整表达可放宽。

## 用本期素材做样片

以下命令在仓库根目录执行，project 指向用户的视频项目。先确认已用带字幕的审核版生成与切点对应的 subs.json，然后导出去掉字幕和时间码的同版底片。

```sh
./scripts/th render "$project" "$project/临时/干净底片.mp4" --no-timecode
```

选择一段有代表性的完整表达，从干净底片截取该段，保留 AAC 音轨。下面从成片第 3 秒起截 6 秒。分镜时间从段内 0 秒开始，`--start` 用于重算整片字幕与显示成片时间。

```sh
work=$(mktemp -d)
ffmpeg -v error -ss 3 -i "$project/临时/干净底片.mp4" -t 6 \
  -c:v libx264 -r 30 -g 30 -movflags +faststart -c:a aac -ar 48000 "$work/本段.mp4"
python3 scripts/build_motion.py --scene styles/dark-tech/stage-scene.js --video "$work/本段.mp4" \
  --duration 6 --start 3 --captions "$project/工程文件/work/subs.json" \
  --asset "$project/素材/截图/截图.png" "$work/工程"
node scripts/check_motion.mjs "$work/工程" > "$work/舞台检查.json"
node scripts/check_motion.mjs --serve "$work/工程"
```

[生产分镜示例](stage-scene.js)使用 `cueHud` 与 `cueScreenshot`。复制后改文案、站位、截图和段内起止时间。HUD 的 `side` 选 `left` 或 `right`；截图的 `target` 是原图比例坐标 `[左, 上, 宽, 高]`，框与目标共用位置。录屏和复杂图解可以从展厅复制组件，利用同一舞台编排；逐一替换演示的文字、账号、数据和素材，并在要检查的元素上加 `data-motion-check="画面名称"`。任意镜头校时可加 `stage.marks.push({ label, start, end })`，预览可一键跳到该分镜。人物退场需要镜头跟着回中时，用 `centerOnDeparture(stage, t, {cx, cy, cs})`，坐标取主元素的世界坐标中心。

- 全屏实拍、纯图解和圆窗可只传 `--video`。圆窗在 macOS 可加 `--auto-face`，也可在 `createStage` 的 `...options` 后传 `pip: {face: [x, y], r, d: 220}` 手动构图。取景参数以本期 1920×1080 底片坐标为准，逐段确认头肩完整。做底角抠像或身后大字时，可在 macOS 运行 `./scripts/person-matte "$work/本段.mp4" 0 6 "$work/本段人物.webm"`，打包时传 `--matte "$work/本段人物.webm"`。遇到抠像进出闪亮或错帧，先用干净段落运行 `qa_check.py --video ... --matte ...`。正式分镜默认关闭字墙，可用 `watermark: {zh: '中文名', en: 'English name'}` 启用指定署名。
- 附加图片等文件用 --asset 传入，分镜内以 `./assets/文件名` 引用。数据和截图内容先核对、脱敏。中文字幕来自 subs.json；要做双语，可在每行加入审定的 en 字段，以方括号标明中英对应重点词。
- 音效选用[随库 WAV](sound.md)。按分镜时间把音效、可选 BGM 和本段原声混成一条等长 AAC/M4A，传 `--mix`。底片保留 AAC 原声时，预览可在「含配乐音效」与「仅人声」之间切换。导出使用已传入的混音轨。

打开脚本打印的本地地址，用前后 5 秒按钮、进度条或分镜下拉跳转。样片让用户连看连听完整的进出场与混音。已有确认风格时，统一发编号关键帧和段落预览，收集点名修改。可另用固定版本的 HyperFrames 看工程或导出关键帧，例如 `npx -y hyperframes@0.10.46 snapshot "$work/工程" --at 0.6,1.9,3.5,5.35,5.8 --no-end -o "$work/关键帧"`。确认后导出本段，必要时同步生成审片 MP4。

```sh
python3 scripts/render_motion.py "$work/工程" "$work/本段成片.mp4" \
  --preview-output "$project/临时/渲染进度/01-3秒到9秒.mp4"
```

脚本保留本段已确认的音轨。全片可用一个分镜脚本，也可按章节分别建工程。按时间顺序拼接画面时，统一为同一编码、分辨率和帧率，最终一次封装整条审定原声或整条混音，以免各段 AAC 接头引入空隙。只重做修改的章节。在最终 MP4 上运行 `python3 scripts/qa_check.py --video 成片.mp4 --ref-audio 干净底片.mp4 --flash-scan --out 成片QA.json`，再按[动效检查](../../templates/motion-kits/DESIGN.md#六成片交付前必检清单qa-sop)复核抽帧、进出圆窗、字幕和段落接口。

已有按组件编号编写 scenes.json 的项目可继续使用[原工程入口](legacy-workflow.md)。

## 整体渲染与 4K 交付

精品口播新工程优先采用整体渲染。上面的 HyperFrames 命令供兼容导出。两条路径共用 build_motion.py 打包的工程和本地舞台。先完成静帧、带声预览和逐镜审核。浏览器手动刷新，前后 5 秒可连按，暂停时跳转保持暂停，播放时继续，到片尾停止。

1. 审核版用 1080p。需要 4K 时，先从真实 UHD 原片按同一 cuts.json 制作 3840×2160、30 fps、BT.709 SDR 干净底片。用 th 时在独立工程副本中设置 size 为 [3840,2160]，从原片重建制作素材，避免复用旧代理。HDR 先转 SDR。只拿到 1080p 时按原尺寸交付。
2. 按上文 --scene 打包，透明 WebM 与底片同尺寸、同时间，布局坐标始终按 1920×1080。原声或混音用等长 AAC。全片可作为一个工程。网页和导出共用同一套分镜、字幕、人物和音轨。
3. 需 Node.js、本机 Chrome、Playwright、FFmpeg 与 ffprobe。以下命令在仓库根目录运行。只在用户确认后导出正式版。

```sh
uv run --with playwright python scripts/render_full.py "$work/工程" "$work/审核.mp4" --preview
uv run --with playwright python scripts/render_full.py "$work/工程" "$work/正式.mp4"
```

Chrome 在素材和字体就绪后按 30 fps 捕获完整画面，JPEG 质量 98，按序直接送入 FFmpeg。默认试编码后选择 hevc_videotoolbox 或 libx265，可用 --encoder libx265 指定软件编码。4K 目标平均视频码率 15 Mbps，1080p 为 8 Mbps，音频另计。检查实际码率、帧数、混音、字幕、人物边缘和接缝，短片码率可能偏离目标。每次使用新文件名。已打包的旧工程需要重新打包才能获得新审片控件。
