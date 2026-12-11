# 剪辑与字幕

以下命令中的 th 指 Skill 内 scripts/th 的绝对路径；project 是用户的视频项目根目录。引号保留以支持带空格的路径。

```sh
th init "$project" --clip "/path/to/first.mov" --clip "/path/to/second.mov"
th proxy "$project"
th transcribe "$project"
th draft "$project"
```

素材按录制顺序给出。init 后配置位于 `工程文件/work/edit.json`，待审稿位于 `工程文件/work/口播逐字稿-待审.md`，调色代理和分析音轨写入 `工程文件/work/制作素材/`。项目根的 `临时/` 只放可整目录删除的预览，edit.json 引用的输入指向那里时 th 会停止。代理默认 gamma 为 1，可在 init 时用 `--gamma 片段ID=1.3` 单独指定，或由调用方设环境变量 TH_DEFAULT_GAMMA 统一改默认值。默认 1080×1920，保持画面比例并补边。其他画幅在 proxy 前设 size、sub_top 和 sub_font_size（像素）。专名提示填 prompt。proxy 和 transcribe 会复用缓存；修改代理参数应另建工程或只重建受影响的代理副本。

批准稿保留分隔线、片段标题、逐句正文和删除线。编号引用行只用于定位。AI 可拆分转写段、补回标点，把连续重录分别标出。同一句优先用最后一遍完整录音。用 `{词}` 可保留原声并隐藏字幕。只改字幕拼写时对照原音验证，尤其留意术语长度变化。完成审稿后运行：

```sh
th cut "$project"
th report "$project"
th check "$project"
th render "$project" "$project/临时/粗剪-v1.mp4" --subs
th verify "$project/临时/粗剪-v1.mp4"
```

默认使用 `cut_mode: "relaxed"`。需要更快的节奏时可在 `edit.json` 设 `"cut_mode": "strict"`。只要求删段时设 `"tighten": false`。具体阈值见[剪辑规则](editing-rules.md#气口)。

检查每个可疑接口的前后完整句。先处理后句多余吸气，复听前句自然尾音和呼气。用户报时间时用 `th map "$project" 0:38` 定位原片。内容删改回到审定稿。噪声可用 `exclude` 的 `["片段ID", 原片起秒, 原片止秒]`。ASR 混淆重录时，复听小段，再在 `takes` 写入 `{"clip":"片段ID","text":"审定句","in":1.2,"out":3.7}`。修完重跑检查，审核视频另存版本。

纯字幕定稿命令如下。渲染同时把字幕时间和样式保存到工程内的 subs.json、subs.ass。动效路线另用不带 --subs 的 render 命令配合 --no-timecode 导出干净底片，在画板中挂载同一时间线的 subs.json。定稿后保留该版切点，改动字幕大小或位置只需重新 render。

```sh
th render "$project" "$project/成品/纯字幕-v1.mp4" --subs --no-timecode
```
