# dark-tech-flat · 暗黑科技扁平风 · 选型与调用手册

给 AI 剪辑看的单页手册：先按口播内容选组件，再到展厅复制对应演示的 build 函数改文案、坐标、时间。代码在 `components.js`，样式在 `theme.css`，演示在 `demos.js`（共 19 个）。构图、零重叠、圆窗与渲染红线、字幕、音效与交付 QA 等跨风格通用规范见 [`../../DESIGN.md`](../../DESIGN.md)，本文件只管本风格独有的审美与组件。

## 一、6 条铁律

1. **字幕**：双语白字 + 粗黑描边，**严禁黑色底条**。中文约 52px / 800 / 描边 6px，英文约 30px / 700 / 描边 3.8px（`core/stage.css` 里的 `--mk-sub-*` 变量）。重点词用 `[ ]` 标出，字幕出现那一帧就直接是金沙黄 `#F4BD36`，中英对应词同步；每条结束彻底隐藏。按句精准标记，不做全局关键词匹配，并列词成套标齐。中文与英文/数字之间不加空格。
2. **材质分工**：大画布内的卡片、导轨、门卡、柱图一律扁平哑光纯色（`#2A292F` / `#38373F` / `#464650`），零 `backdrop-filter`、零镜面高光、零 1px 亮白边、零外发光、零单卡摇摆；只有当前唯一焦点亮 `2px` 实线框（`#65AFE3`，结论类可用 `#F4BD36`）。叠在实拍角落的段落主题卡 / 数据小卡用无 `backdrop-filter` 的实体液态玻璃渐变（`.dt-glass`）。
3. **海岛三色**：海天蓝 `#65AFE3`（交互 / AI / 连线 / 导轨 / 实心胶囊，块内字 `#101720`）；金沙黄 `#F4BD36`（结论大卡 / 重点数字 / 字幕重点词，块内字 `#1A1A1A`）；浅海青 `#66BEB1`（完成 / 对勾）；功能红 `#FF5A67`（警告 / 痛点，克制使用）。
4. **水印**：30° 银金斜排「金尘马」（实心渐变 `#2e2c29 → #3d3729 → #2e2c29`）与「JinchenMa」（斜体描边 `2px #4f493a`）交替，`blur(2.5px)`、四周轻暗角、匀速缓移 + 0.3× 镜头视差，`inset:-900px` 防露边。由 `createStage` 自动生成，不要自己再画。
5. **2.5D**：所有图解共面贴在 `#world-plane`（z = 0），由 `moveCam` 施加统一透视轻倾（`perspective:1600px`，`ry ±4°~7°`、`rx 2°~5°`）。只有白底 macOS 证据窗（`translateZ(52px)`）和 3D 爆炸叠层使用 Z 轴。
6. **人物**：`full` 全屏实拍；`corner-left / corner-right` 底角 ~38% 画高抠像；`corner-center` 底部居中 ~34% 抠像（左右双栏对比）；`pip-left / pip-right` 直径 220px 圆形小窗，只在伴随真实录屏 / 网页截图 / B-roll 讲解时用，外圈 2px 细白边 + 柔和暗投影、无发光；`behind` 约 4/7 画高居中（配身后大字）；满屏高密度图解、门卡全景、3D 叠层时 `off` 平滑退场。默认模特为静音循环动态视频（`assets/model-room.mp4` + `assets/model-person.webm`）。

## 二、选型速查（口播 → 组件 → 展厅演示）

| 口播在说 | 组件 | 展厅演示 |
|---|---|---|
| 章节点题 / 「以前 X 小时，现在 Y 分钟」（实拍中） | `createGlassCard` + `createDataChip` | `glass-hud` |
| 「我给 AI 下了一句指令，它就去…」 | `createTerminal` → `createWire` + `createPacket` → `createAccountCard` → `createPillGrid` | `terminal-xmind` |
| 流程顺序「第一步…最后等你确认」 | `createRail(...).run()` + `createMacWindow` | `timeline-rail` |
| 一段的结论句 | `createTakeaway`（每屏 ≤ 1 块） | `takeaway-gold` |
| 「这么多平台，只有 X 先开了门 / 第一个」 | `createPlatformDoors` + 终端连线 + `createTakeaway` | `platform-doors` |
| 「这个系统有好几层…打包成你的工作流」 | `createExplodedStack` | `exploded-stack` |
| 章节名 / 开场标题 / 金句 | `createBehindTitle` + `setPersonState('behind')` | `behind-title` |
| 一个关键数字 | `createHeroNumber` + 两张 `createFlatCard` | `hero-number` |
| 「问得最多的是… / 前五名是…」 | `createBarRanking` | `bar-ranking` |
| 「以前只能靠X，现在有了Y」/ 传统 vs 官方 | `createComparePair` + `setPersonState('corner-center')` | `dual-compare` |
| 「会蹦出一堆名词…各类工具按需选用」 | `createConceptMatrix(...).cycle()` | `concept-matrix` |
| 先拆几个环节，再「今天只讲这一步」 | `createFocusSplit(...).spotlight().expand()` | `focus-split` |
| 「评论区问得最多的是…让AI先起草回复」 | `createChatFeed(...).spotlight().draft()` | `chat-spotlight` |
| 按年份 / 阶段讲演进 | `createVerticalTimeline(...).run()` | `vertical-timeline` |
| 「接上AI后一路往上走，第X周出现拐点」 | `createTrendChart(...).draw()` | `trend-chart` |
| 边看真实后台 / 截图 / 录屏边讲「重点看这个数」 | `createFocusFrame(...).focus()` + `setPersonState('pip-right')` | `screenshot-focus` |
| 一个占比 / 渗透率「接近八成」「50个里有39个」 | `createRatioPanel(...).fill().light()` | `ratio-rings` |
| 一条连续讲完整链路 | 以上组合，一张画布一镜到底 | `full-flow` |

## 三、组件参数

坐标：画布组件用世界坐标（`createStage({ world })` 定画布大小）；`hud` / `backdrop` 组件用 1920×1080 屏幕坐标。时间单位都是秒。所有方法返回 `this`，可链式调用。

| 工厂 | 主要参数 | 时间方法 / 锚点 |
|---|---|---|
| `createGlassCard` | `x=64, y=60, tag, title, sub, parent, scale` | `.enter(t)` `.exit(t)` |
| `createDataChip` | `x, y, label, value, unit, tone:'red'\|'sea'\|'sky', decimals, w=380` | `.enter(t)` `.exit(t)` |
| `createTerminal` | `x, y, w=760, h=204, title` | `.enter(t)` `.type(t, dur, text)` `.respond(t, html)`；`.out` |
| `createAccountCard` | `x, y, w=540, h=150, name, en, sub, badge` | `.enter(t)` `.badgeIn(t)` `.focus(t0, t1)`；`.left/.right/.bottom` |
| `createWire` | `d, tone:'sky'\|'mute'\|'track'\|'sand', width, dashed` | `.draw(t, dur)`；`.path` |
| `createPacket` | `label, code, tone` | `.glide(wire, t, dur, { from, to, hold })` |
| `createPillGrid` | `x, y, cols=3, items:[[label, icon]], w, h, gx, gy` | `.enter(t, stagger)` |
| `createRail` | `x, y, gap=390, steps:[[no, title, desc]], lead, cardW, cardDy` | `.enter(t)` `.run({ start, step, move, label, until })` `.arrive(i)` |
| `createMacWindow` | `x, y, w, h, title, rows:[{ text, tag, wait }], z=52` | `.enter(t)` `.check(i, t)` |
| `createTakeaway` | `x, y, w, h, kicker, title, pill, size=76` | `.enter(t)`；`.left/.bottom` |
| `createFlatCard` | `x, y, w, h, kicker, title, body, level:1\|2\|3, layer` | `.enter(t)` `.exit(t)` `.focus(t0, t1, 'sky'\|'sand')` |
| `createPlatformDoors` | `x, y, platforms, active, head:{ tag, text }, ride, w=160, h=340, gap=30` | `.enter(t)` `.dimOthers(t)` `.open(t)` `.rideIn(t)`；`.door`（连线入口）`.rightEdge` |
| `createExplodedStack` | `x, y, w=720, h=420, layers, gap=118, rotX=50, rotZ=-8, pillX, boxH, title, chips` | `.enter(t)` `.highlight(i, t0, t1)` `.collapse(t)` `.pack(t)` |
| `createBehindTitle` | `text, sub, maxW=1460, size=250, baseline=480` | `.show(t0, t1)` |
| `createHeroNumber` | `x, y, value, unit, decimals, kicker, size=300` | `.land(t)` `.dock(t, { x, y, scale })` |
| `createBarRanking` | `x, y, w, kicker, title, items:[[label, value]], accent:'sky'\|'sand'` | `.enter(t)` `.grow(t, stagger)` |
| `createComparePair` | `x=150, y=170, w=620, h=430, gap=380, left/right:{ tag, title, items }, pills` | `.enter(t)` `.focus(t0, t1)` `.link(t)`；`.hub` |
| `createConceptMatrix` | `x, y, rows:[[类名, [词…]]], cardW=250, cardH=92, gap=22, labelW=170` | `.enter(t)` `.cycle({ t0, step, until, order })`；`.center` |
| `createFocusSplit` | `x, y, root, items, focus, details, rowY, focusTo:{ x, y }, detailY, tone:'sand'\|'sky'` | `.enter(t)` `.spotlight(t)` `.expand(t)` |
| `createChatFeed` | `x, y, w=860, items:[{ name, time, text, hot, tag, count }], reply:{ title, text, tag }` | `.enter(t)` `.spotlight(t)` `.draft(t, dur)`；`.hotCenter` `.replyCenter` |
| `createVerticalTimeline` | `x, y, head, items:[[年份, 标题, 说明, 标签?]], gap=190, cardW=620` | `.enter(t)` `.run(t0, { step, move })`；`.reach[i]` `.nodeY` |
| `createTrendChart` | `x, y, w=1240, h=640, labels, base, main, max, unit, knee:{ i, label }` | `.enter(t)` `.draw(t, dur)`；`.knee` `.kneeAt` |
| `createFocusFrame` | `x, y, w=1500, h=760, focusKpi=3, target, label, kpis, rows` | `.enter(t)` `.focus(t, { pad, sel })`；`.focusPoint` `.focusRect` |
| `createRatioPanel` | `x, y, value=78, cols=10, rows=5, on=39, ringTitle, dotTitle, dotCaption` | `.enter(t)` `.fill(t, dur)` `.light(t, dur)` |
| `createSwatchRow` / `createHeading` / `createLabel` / `createShotFrame` | 规范页小件 | `.enter(t)` |

引擎（`core/engine.js`）：`createStage(host, { duration, world, cam, person, assets })`、`moveCam(stage, t, dur, to, ease)`、`setPersonState(stage, t, state, dur)`、`shotZoom(stage, t, dur, from, to)`、`scheduleSubtitles(stage, cues)`、`setMetaFooter(stage, items)`、`at(stage, target, from, to, t, dur, ease)`。原语（`core/primitives.js`）：`fadeIn / fadeOut / drawPath / glideAlongPath / typeText / countNumber / toggleClass / sCurve / vCurve / hvCurve / EASE`。

## 四、禁忌红线

- 画布内出现 `backdrop-filter`、镜面高光、1px 亮白边、外发光、单卡 drift 摇摆。
- 同一屏出现两块及以上金沙黄大卡；两个及以上同时亮框的焦点。
- 字幕加黑色底条、字幕重点词加底色块、全局关键词盲目匹配。
- 圆形小窗用在纯图解段落（圆窗只配真实录屏 / 截图 / B-roll）；圆窗外圈加发光或粗边；讲解时人物放大占一侧；人物停角落时内容压进人物头肩区域。
- 元素进入字幕区（画面 y > 880）；离左右边缘 < 96px、上边缘 < 80px（拉远全景时按画面实测核对）。
- 单独给卡片做 Z 轴浮动（只允许证据窗与 3D 叠层）。
- 复刻平台商标：门卡平台图标用 `ICONS` 里的通用矢量示意。
- 编造数据：展厅数字是示例，成片里的数字、平台事实逐条按来源核实。

## 五、版式提醒

- 人物在左下时，内容组在右侧空白区（约 x 600–1920、y 0–860）上下左右居中；人物在右下时同理放左侧；人物 `corner-center` 时两卡左右对称、卡片底边高于人物头顶。
- 圆窗在右下时，框选后的解读胶囊与关键内容放在圆窗上方或左侧，不压进圆窗。
- 金沙黄结论卡在主位或右上；连线收束到它的左侧中点。
- 3D 叠层右侧胶囊列在屏幕空间（`pillX`），引线自动对齐每层右缘；左侧说明条自动避开左边界。
