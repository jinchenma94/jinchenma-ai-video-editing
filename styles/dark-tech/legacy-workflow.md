# 已有 scenes.json 工程的制作步骤

设计要求见[风格规范](STYLE.md)，自己改组件或写工程时遵守[渲染红线](render-rules.md)，交付前跑[交付自查](qa.md)。

## 1. 跟着口播选动作

先看已确认的审核版，沿用其时间线。用[组件目录](components.md)选每段需要的画面，按[编排规则](STYLE.md)安排连续动作。分镜给用户看实际效果描述，例如「讲到导出时，镜头推近到按钮」，组件编号另列供制作。缺素材的行同时列替代方案。

| 成片时间 | 对应口播 | 画面与人物 | 组件、触发点与声音 | 用户补的素材 |
| --- | --- | --- | --- | --- |
| 4–7 秒 | 导入、校对、导出 | 人物进左下圆窗，三个词按说话顺序出现 | B7；三词各有一个时间点，首个动作轻 pop | 可直接制作 |
| 8–10 秒 | 点这里导出 | 保留圆窗，推近并框住按钮 | B16；按下时 click | 导出界面截图；缺图可改用结论卡 |

飞书追加到本期原文档；本地使用「动效剪辑脚本.md」。问用户是否要改某一行、补哪份素材。把确认过的行落实为 scenes.json。可查阅[组件参数示例](../../examples/components.json)。

## 2. 用定稿切点准备底片和字幕

用 `th render "$project" "$base" --no-timecode` 导出干净口播。此前用 --subs 导出的审核版会同时生成工程内的 subs.json；确认它对应同一组切点。新组件让人物、字幕分别上轨，字幕在圆窗和全屏图解时仍保持正常字号。字幕时间使用成片秒数，可选 highlight 标出本句一个重点词。不加 --captions 即输出无字幕动效。早期只含 text 和 media 的基础字卡工程仍可直接使用带字幕底片。

## 3. 填写分镜配置

| 字段 | 用法 |
| --- | --- |
| id、start、end、text | 组件编号、成片起止秒数、场景文字。数组按时间排序，场景不能重叠。场景之间播放原片。 |
| items、values、unit | 可替换的短标签、对应数值、单位。每个组件的最小示例见[参数全集](../../examples/components.json)。用 2–8 个简短标签概括长句，完整原话留在字幕。 |
| beats | 每项动作相距本场景起点的秒数，按实听关键词填。未指定的项目会在本段内自动排列。 |
| person、side | studio 全屏原片、corner 原片圆窗、cutout 小抠像、headline 人物身后标题。side 填 left 或 right。A1、A6 使用 headline。结合实际脸的位置选边并抽帧。 |
| foreground | cutout、headline 需要单独的透明 PNG/WebP 或带透明通道的 WebM/MOV。使用者的口播用与该场景起点同步、时长足够的透明视频。静态抠像适用于插画或照片。 |
| media、region | B16 的截图或已截好的静音录屏片段，及素材内归一化的 [左,上,宽,高]。例如 [0.66,0.72,0.28,0.18]。素材路径相对于 JSON。 |
| focus、highlights、pattern | focus 从 0 数。C5b 可用 highlights 逐项点亮多个词。C5a/C5b 的 focus 模式清场并聚焦目标，cycle 模式轮流强调。 |
| sfx | 事件数组。每条填 name、at（场景内秒数），可选 volume（0–1）。空数组表示静音。查看[音效用法](sound.md)。 |

人物身后大字需要透明前景时，在 Mac 上按该段原声取帧并用 Vision 生成人物遮罩。需要 Swift 命令行工具和带 libvpx-vp9 的 FFmpeg。先检查轮廓和快速动作处；原片遮挡或光线导致结果不稳时，改用圆窗。

```sh
"$skill/scripts/person-matte" "$base" 8.0 2.5 "$project/临时/人物-8秒.webm"
```

## 4. 先出样片，再渲染全片

skill 是本仓库根目录；base 是干净底片，plan 是审定的 JSON，caps 是定稿字幕。输出工程使用新的目录名。样片按场景序号截取，同步重算字幕、声音和画面时间。

```sh
npm exec --yes --package=hyperframes@0.10.14 -- python3 "$skill/scripts/dark_tech.py" "$base" "$plan" "$sample_dir" --sample 1 --captions "$caps"
npx -y hyperframes@0.10.14 render "$sample_dir" --sdr -q delivery -o "$sample_mp4"
```

问用户「全片按这段的字卡、节奏和声音做可以吗？」把调整写回分镜参数；直接改 HTML 的，须在全片对应场景保留相同改动。去掉 --sample，用新目录生成全片，同一条 render 命令导出成品 MP4。逐处核对圆窗/抠像、字幕、推近后的目标边界、音效与原声；抽看返回人物前后的帧，避免跳切和闪黑。
