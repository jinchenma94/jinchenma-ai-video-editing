# Motion Kits · 工程化动效组件库与统一展厅

精品口播动效的**真实代码组件库**。展厅（`showcase/`）和生产工程 import 的是同一份 `core/` + `styles/<style>/` 代码：展厅里看到的每一帧，复制 build 函数到生产工程就能原样跑出来。

- **所有风格共用的底层实战规范**（构图与零重叠、圆窗 / 渲染红线、字幕、音效、交付 QA）：[`DESIGN.md`](DESIGN.md)。做全片设计、写动效脚本或审片前先读。
- 第 1 套标准风格：`styles/dark-tech-flat/`（暗黑科技扁平风，19 个演示；选型、色板与风格红线见 [`SPEC.md`](styles/dark-tech-flat/SPEC.md)）。

## 打开展厅

```bash
cd templates/motion-kits
python3 -m http.server 8790 --bind 127.0.0.1
# 浏览器打开 http://127.0.0.1:8790/showcase/
# 直达某一帧：http://127.0.0.1:8790/showcase/?style=dark-tech-flat&demo=full-flow&t=15.5
```

必须用 HTTP 打开（ES Modules 不能走 `file://`）。零构建、零网络：GSAP 3.15 在 `vendor/gsap.min.js`。

展厅：顶栏切风格（读 `styles/registry.js`）；左栏分组列出演示；中间是 16:9 舞台（内部固定 1920×1080 等比缩放）；播放条有空格播放/暂停、重播、0.5×/1×/1.5× 倍速、可拖进度条、3D 透视开关；下方是「适用口播场景」和「直接复用代码」两栏（可一键复制为分镜 .js 文件，自带工程所需的导入与调用）。

## 目录与职责

```text
motion-kits/
├── DESIGN.md                 所有风格共用的底层实战规范
├── vendor/gsap.min.js        GSAP 3.15（本地）
├── assets/model-room.mp4     默认静音循环画板人物（后续所有风格共用；生产工程换成本期素材）
├── assets/model-person.webm  默认静音循环透明抠像（与 model-room 同帧同位对齐）
├── core/                     所有风格共用的底座，新增风格时不要复制
│   ├── stage.css             舞台、30° 银金水印、3D 视口、人物层、正式双语字幕、meta 角标
│   ├── engine.js             createStage / moveCam / setPersonState / shotZoom /
│   │                         scheduleSubtitles / setMetaFooter / at
│   └── primitives.js         fadeIn / fadeOut / drawPath / glideAlongPath / typeText /
│                             countNumber / toggleClass / sCurve / vCurve / hvCurve / EASE
├── styles/
│   ├── registry.js           STYLES 注册表（展厅动态读取）
│   └── dark-tech-flat/         theme.css · components.js · demos.js · SPEC.md
└── showcase/                 index.html + app.js（统一展厅）
```

## 架构原理

1. **一切都是时间 t 的纯函数。** `createStage()` 创建一条暂停的 GSAP 主时间轴 `stage.tl`；所有组件方法（`enter / open / glide …`）都往这条时间轴上写 `fromTo`（`immediateRender:false`），连续量（路径进度、打字、数字、3D 叠层间距）写在代理对象上，再由每帧 renderer 落到 DOM。`stage.seek(t)` 可任意跳转、倒放、逐帧导出，结果与顺播一致。
2. **外部驱动也能渲染。** 时间轴挂了 `onUpdate`，HyperFrames 或任何渲染器直接 `stage.tl.time(t)` 也会完整渲染该帧。
3. **分层**（自下而上）：水印 `.namebg` → 2.5D 视口 `#viewport-3d > #camera-rig > #world-plane`（所有图解共面贴在大画布上）→ 实拍 `#shot`（圆窗时被圆形裁切）→ 圆窗外圈 `#pip-ring` → 身后层 `#backdrop`（身后大字）→ 人物 `#person` → 屏幕空间 `#hud`（实拍角落玻璃卡、叠层引线标签）→ meta 角标 → 字幕。
4. **镜头**：`moveCam(stage, t, dur, {cx, cy, cs, rx, ry, rz})` 把世界坐标 `(cx, cy)` 推到画面中心；水印自动做 0.3× 视差；水印沿行方向缓移并按一组「金尘马 + JinchenMa」的周期取模，任意时长都无缝、不露底（`renderWatermark(stage, t)` 可单独调用做覆盖自检）。同一属性的调用按时间先后写。
5. **人物**：`setPersonState(stage, t, state)`，state 为：
   - `'full'` 全屏实拍；`'corner-left' / 'corner-right'` 底角约 38% 画高抠像；`'corner-center'` 底部居中约 34% 画高抠像（`s: 0.48`，左右双栏对称对比用）；
   - `'pip-left' / 'pip-right'` 直径 220px 圆形小窗（左下 `left:56 bottom:155` / 右下 `right:56 bottom:155`，避开字幕），内部是静音循环实拍本身，以脸部为中心取景（默认 `pip: { face: [905, 470], r: 250 }`，相当于 `object-position: 45% 22%` 的头肩近景，可在 `createStage(host, { pip })` 覆盖）；外圈 2px `rgba(255,255,255,.72)` 细白边 + `0 18px 40px rgba(0,0,0,.52)` 投影；
   - `'behind'` 约 4/7 画高居中（配身后大字）；`'off'` 原位平滑退场；`'off-left' / 'off-right'` 初始化隐藏位；
   - **自定义站位**：`setPersonState(stage, t, personAt({ cx, foot, s }))`，人像中心 x=`cx`、脚底 y=`foot`、缩放 `s`（如 `personAt({cx:960, foot:640, s:0.3})` 让本人抠像站进画布当「你 / 老板」）；人像几何默认中心 x=863、齐底 y=1020，素材不同时改 `PERSON_GEOM`。
   离开实拍先淡房间再移动，回实拍先归位再淡入房间，零重影；全屏 ↔ 圆窗由实拍圆形裁切两段式连续收放，圆窗 ↔ 抠像先淡出圆窗再放开抠像，任何中间帧都不露方形房间边角。人物（抠像或圆窗）在右下时 meta 角标自动让位。

## 在新视频工程里直接复用

```html
<link rel="stylesheet" href="<motion-kits>/core/stage.css">
<link rel="stylesheet" href="<motion-kits>/styles/dark-tech-flat/theme.css">
<div id="host" style="width:1920px;height:1080px"></div>
<script src="<motion-kits>/vendor/gsap.min.js"></script>
<script type="module">
  import { createStage, moveCam, setPersonState, scheduleSubtitles } from '<motion-kits>/core/engine.js';
  import { sCurve } from '<motion-kits>/core/primitives.js';
  import { createTerminal, createAccountCard, createWire } from '<motion-kits>/styles/dark-tech-flat/components.js';

  const stage = createStage(document.getElementById('host'), {
    duration: 9, world: [2000, 1200], person: 'corner-left',
    cam: { cx: 620, cy: 800, cs: 1.18, rx: 3.2, ry: -5.5 },
    assets: { shot: './assets/本期实拍帧.webp', person: './assets/本期抠像.webp' },
  });
  const term = createTerminal(stage, { x: 160, y: 680 }).enter(0.3).type(0.7, 1.4, '……');
  // ……其余照抄展厅「直接复用代码」面板
  window.__seek = t => stage.seek(t);   // 逐帧导出 / HyperFrames 驱动
</script>
```

要点：

- **优先整段复制展厅里最接近的 build 函数**，改文案、坐标和时间点，不要从零重写组件。
- `<motion-kits>` 可以是相对路径（工程放在本 Skill 旁边时），也可以把整个 `motion-kits/` 拷进工程（保持目录结构，`engine.js` 用 `import.meta.url` 解析默认素材）。
- 生产素材用 `createStage(host, { assets })` 覆盖；`person` 必须是与实拍同位对齐的 1920×1080 透明抠像。
- 字幕：`scheduleSubtitles(stage, [[开始, 结束, '中文[重点]', 'English [key]'], …])`，方括号内为重点词。
- 所有数字、平台事实以真实来源为准；演示里的数据仅为示例，已在角标注明。

## 新增一套风格

1. 复制 `styles/dark-tech-flat/` 为 `styles/<new-id>/`。
2. 改 `theme.css`（令牌与组件皮肤）和 `components.js`（可以新增工厂，接口保持「创建 DOM → 返回带时间方法的句柄」）。
3. 在 `demos.js` 导出 `GROUPS` 与 `DEMOS`（每项 `{ id, group, title, dur, build, scene, params, marks? }`，`build(host)` 返回 stage）。
4. 写 `SPEC.md`（组件表、参数、红线）。
5. 在 `styles/registry.js` 的 `STYLES` 里加一行 `{ id, label, desc, theme, demos, spec }`。

`core/` 不复制、不分叉；确需新增通用能力（例如新的人物状态），改 `core/` 并用 dark-tech-flat 全部 19 个演示回归一遍。

## 新增一个组件

1. 在 `styles/<style>/components.js` 写工厂函数：参数对象带默认值，创建 DOM 挂到 `stage.world`（画布坐标）或 `stage.hud` / `stage.backdrop`（屏幕坐标），初始 `opacity:0`；返回句柄，方法内部只用 `at / fadeIn / drawPath / glideAlongPath / countNumber / stage.onRender` 写时间轴，方法返回 `this` 以便链式调用。
2. 样式写进同目录 `theme.css`，类名用风格前缀（dark-tech-flat 用 `dt-`）。
3. 在 `demos.js` 加一个演示，并在 `SPEC.md` 组件表补一行。
4. 跑一遍展厅自查：每个演示 HTTP 200、0 个 404、控制台 0 报错，seek 到关键帧截图目视检查。

## 自查脚本（Playwright）

```bash
# 需要本机 Chrome；在任意临时目录：npm i playwright@1.49.1
# 起服务后遍历 19 个演示：正向逐 0.25s + 倒放 seek，收集 console error / pageerror / ≥400 请求，并对关键帧截图。
```

参考实现：逐个打开 `showcase/?style=dark-tech-flat&demo=<id>&t=0`，等待 `window.__mk.ready`，用 `window.__mk.seek(t)` 跳帧，截 `#frame`。
