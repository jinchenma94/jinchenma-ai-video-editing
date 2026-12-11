/* =====================================================================
   dark-tech-flat · demos.js
   注册给 showcase 展厅的 19 个标准演示。每个 build 函数都是一段
   "可以原样复制进生产工程"的真实代码：只调用 core + components.js。
   展厅的「直接复用代码」面板就是 build.toString() 的原文。
   ===================================================================== */
import { createStage, moveCam, scheduleSubtitles, setPersonState, setMetaFooter, shotZoom } from '../../core/engine.js';
import { sCurve, hvCurve } from '../../core/primitives.js';
import {
  createGlassCard, createDataChip, createTerminal, createAccountCard, createWire, createPacket, createPillGrid,
  createRail, createMacWindow, createTakeaway, createFlatCard, createPlatformDoors, createExplodedStack,
  createBehindTitle, createHeroNumber, createBarRanking, createSwatchRow, createHeading, createLabel, createShotFrame,
  createComparePair, createConceptMatrix, createFocusSplit, createChatFeed, createVerticalTimeline, createTrendChart,
  createFocusFrame, createRatioPanel,
} from './components.js';

export const GROUPS = [
  { id: 'flagship', label: '综合一镜到底', en: 'Flagship' },
  { id: 'core', label: '核心XMind与2.5D', en: 'Core' },
  { id: 'signature', label: '招牌高光组件', en: 'Signature' },
  { id: 'classic', label: '经典口播高频', en: 'Classic' },
  { id: 'spec', label: '规范与色板速查', en: 'Spec' },
];

/* ---------------------------------------------------------------------
   1. full-flow · 24s 一镜到底
   --------------------------------------------------------------------- */
export function buildFullFlow(host, options = {}) {
  const stage = createStage(host, { duration: 24, world: [3900, 1400], person: 'full', cam: { cx: 620, cy: 800, cs: 1.22, rx: 3.2, ry: -5.5 }, ...options });

  // 第 1 幕：实拍轻推 + 角落液态玻璃主题卡 → 房间淡出、人物缩到左下 0.38×
  shotZoom(stage, 0, 4.6, 1, 1.05);
  createGlassCard(stage, { tag: '例1', title: 'AI自动化工作流', sub: 'FROM CLI TO FULL PIPELINE' }).enter(0.4).exit(3.9);
  setPersonState(stage, 3.95, 'corner-left', 0.8);

  // 第 2 幕：终端 → 贝塞尔连线 + 数据包 → 账号卡 → 能力胶囊阵
  const term = createTerminal(stage, { x: 160, y: 680 }).enter(4.5)
    .type(4.95, 1.35, '分析我最近发布的作品数据，并起草下一期自动化脚本')
    .respond(6.35, '<b>✓</b> 已连接账号 · 正在拉取作品数据…');
  const acct = createAccountCard(stage, { x: 1240, y: 605 }).enter(6.1).badgeIn(6.7).focus(7.45, 8.7);
  const w1 = createWire(stage, { d: sCurve(term.out.x, 795, acct.left.x, acct.left.y) }).draw(6.4, 0.75);
  createPacket(stage, { label: '数据拉取' }).glide(w1, 6.55, 0.85, { to: 0.93 });
  createWire(stage, { d: 'M1510,757 L1510,818 M1264,818 L1756,818 M1264,818 L1264,850 M1510,818 L1510,850 M1756,818 L1756,850', tone: 'mute' }).draw(8.4, 0.5);
  createPillGrid(stage, { x: 1152, y: 850, items: [['作品复盘', 'chart'], ['评论洞察', 'msg'], ['选题调研', 'search'], ['脚本起草', 'pen'], ['封面生成', 'img'], ['一键投稿', 'send']] }).enter(8.75);

  // 第 3 幕：主贝塞尔 → 2.5D 导轨（仅当前站亮框）→ 悬浮白底 macOS 证据窗
  createWire(stage, { d: sCurve(acct.right.x, acct.right.y, 2230, 550) }).draw(10.7, 0.9);
  const rail = createRail(stage, {
    x: 2380, y: 550, gap: 390,
    steps: [['01', '读数据', '拉取作品与评论'], ['02', '定选题', '按评论洞察排序'], ['03', '写脚本', '起草下一期口播'], ['04', '确认发布', '等你点头再投稿']],
  }).enter(11.4).run({ start: 12.9, step: 1.4, move: 1.0, label: '这条任务', until: 20.0 });
  const evi = createMacWindow(stage, {
    x: 2540, y: 860, w: 900, h: 280, title: 'Agent执行日志 · 实测记录',
    rows: [{ text: '读取最近发布的作品数据', tag: '只读' }, { text: '汇总评论区高频问题', tag: '只读' }, { text: '生成选题与下一期脚本草稿', tag: '草稿' }, { text: '投稿发布', tag: '等你确认', wait: true }],
  }).enter(13.5);
  [1, 2, 3].forEach(i => evi.check(i - 1, rail.arrive(i) + 0.1));
  setPersonState(stage, 11.2, 'off', 0.8, 'power2.in');

  // 第 4 幕：拉远全景 + 金沙黄结论大卡
  createWire(stage, { d: 'M3550,535 L3550,444', tone: 'sand' }).draw(19.75, 0.35);
  createTakeaway(stage, { x: 2960, y: 60, w: 740, h: 380, title: '一整条链路<br>AI自动串起来', pill: '✓ 你确认后发出' }).enter(20.0);

  // 摄像机：同一张画布连续运镜，全程不切屏
  moveCam(stage, 4.1, 1.6, { cx: 760, cy: 810, cs: 1.1 }, 'power2.out');
  moveCam(stage, 6.2, 1.3, { cx: 1080, cy: 790, cs: 0.95, rz: 0.4 });
  moveCam(stage, 8.2, 1.2, { cx: 1180, cy: 820, cs: 0.86, ry: -4.6, rx: 3.0 });
  moveCam(stage, 11.2, 1.7, { cx: 2500, cy: 810, cs: 1.04 });
  moveCam(stage, 11.2, 3.8, { ry: 5.5, rx: 4.0, rz: -0.6 }, 'sine.inOut');
  moveCam(stage, 12.9, 5.1, { cx: 3020, cy: 820, cs: 0.95 }, 'sine.inOut');
  moveCam(stage, 18.2, 1.9, { cx: 1935, cy: 640, cs: 0.49, ry: -2.0, rx: 2.5, rz: 0 });
  moveCam(stage, 20.1, 3.9, { cs: 0.505 }, 'sine.inOut');

  scheduleSubtitles(stage, [
    [0, 2.2, '今天用一条[真实工作流]', 'Today, one [real workflow]'],
    [2.2, 4.5, '看AI怎么跑通[整套自媒体操作]', 'How AI runs [the whole content pipeline]'],
    [4.5, 6.4, '先在终端里给AI下[一句指令]', 'First, [one instruction] in the terminal'],
    [6.4, 8.2, '它自己去拉取账号的[作品数据]', 'It pulls the [account data] on its own'],
    [8.2, 11.2, '[复盘、洞察、选题、脚本]都能接上', '[Review, insights, topics, scripts] all connected'],
    [11.2, 13.5, '接着顺着[一条导轨]往下走', 'Then it moves along [one track]'],
    [13.5, 16.0, '每一步都留下[可查的执行日志]', 'Every step leaves [a checkable log]'],
    [16.0, 18.2, '最后一步停下来，[等你确认]', 'The last step [waits for your OK]'],
    [18.2, 21.0, '拉远看，全程都在[同一张画布]上', 'Pull back: it is all [one canvas]'],
    [21.0, 24.0, '一整条链路，[AI自动串起来]', 'One full chain, [wired up by AI]'],
  ]);
  setMetaFooter(stage, [
    { t: [4.9, 11.2], l1: 'AI AGENT · CLI SESSION', l2: '终端指令 · 账号授权 · 6项能力' },
    { t: [11.2, 18.2], l1: 'PIPELINE · 4 STEPS', l2: '只读步骤自动跑 · 发布需人工确认' },
    { t: [18.2, 24], l1: 'ONE CANVAS · 24s CONTINUOUS', l2: '同一张画布 · 全程无切屏' },
  ]);
  return stage;
}

/* ---------------------------------------------------------------------
   2. glass-hud · 实拍角落液态玻璃主题卡
   --------------------------------------------------------------------- */
export function buildGlassHud(host, options = {}) {
  const stage = createStage(host, { duration: 6, person: 'full', ...options });
  shotZoom(stage, 0, 6, 1, 1.06);
  createGlassCard(stage, { tag: '第2章', title: '一期视频要花多久', sub: 'MANUAL VS AI PIPELINE' }).enter(0.4).exit(5.3);
  createDataChip(stage, { x: 1476, y: 300, label: '手动做一期', value: 3.5, decimals: 1, unit: '小时', tone: 'red' }).enter(1.5).exit(5.3);
  createDataChip(stage, { x: 1476, y: 482, label: 'AI跑一遍', value: 12, unit: '分钟', tone: 'sea' }).enter(2.3).exit(5.35);
  scheduleSubtitles(stage, [
    [0.2, 2.6, '以前我做一期要[三个多小时]', 'One video used to take me [over three hours]'],
    [2.6, 5.6, '现在AI跑一遍[十几分钟]', 'Now AI runs it in [about twelve minutes]'],
  ]);
  setMetaFooter(stage, [{ t: [0.8, 6], l1: 'LIVE FOOTAGE · GLASS HUD', l2: '实拍角落用液态玻璃 · 画布内一律哑光' }]);
  return stage;
}

/* ---------------------------------------------------------------------
   3. terminal-xmind · 终端 + 贝塞尔 + 账号卡 + 胶囊阵
   --------------------------------------------------------------------- */
export function buildTerminalXmind(host, options = {}) {
  const stage = createStage(host, { duration: 9, world: [2000, 1200], person: 'corner-left', cam: { cx: 620, cy: 800, cs: 1.18, rx: 3.2, ry: -5.5 }, ...options });
  const term = createTerminal(stage, { x: 160, y: 680 }).enter(0.3)
    .type(0.7, 1.4, '分析我最近发布的作品数据，并起草下一期自动化脚本')
    .respond(2.15, '<b>✓</b> 已连接账号 · 正在拉取作品数据…');
  const acct = createAccountCard(stage, { x: 1240, y: 605 }).enter(1.9).badgeIn(2.5).focus(3.2, 4.6);
  const wire = createWire(stage, { d: sCurve(term.out.x, 795, acct.left.x, acct.left.y) }).draw(2.2, 0.75);
  createPacket(stage, { label: '数据拉取' }).glide(wire, 2.35, 0.85, { to: 0.93 });
  createWire(stage, { d: 'M1510,757 L1510,818 M1264,818 L1756,818 M1264,818 L1264,850 M1510,818 L1510,850 M1756,818 L1756,850', tone: 'mute' }).draw(4.1, 0.5);
  createPillGrid(stage, { x: 1152, y: 850, items: [['作品复盘', 'chart'], ['评论洞察', 'msg'], ['选题调研', 'search'], ['脚本起草', 'pen'], ['封面生成', 'img'], ['一键投稿', 'send']] }).enter(4.5);
  moveCam(stage, 1.6, 1.3, { cx: 1000, cy: 790, cs: 0.98, rz: 0.4 });
  moveCam(stage, 3.9, 1.2, { cx: 1180, cy: 830, cs: 0.86, ry: -4.6, rx: 3.0 });
  moveCam(stage, 5.3, 3.7, { cs: 0.88, ry: -3.8 }, 'sine.inOut');
  scheduleSubtitles(stage, [
    [0.3, 2.2, '在终端里给AI[一句指令]', 'Give AI [one instruction] in the terminal'],
    [2.2, 4.2, '它顺着连线去[拉账号数据]', 'It follows the line to [pull account data]'],
    [4.2, 8.8, '[复盘、洞察、选题、脚本]一次接上', '[Review, insights, topics, scripts] in one go'],
  ]);
  setMetaFooter(stage, [{ t: [0.6, 9], l1: 'AI AGENT · CLI SESSION', l2: '终端 → 账号 → 6项能力' }]);
  return stage;
}

/* ---------------------------------------------------------------------
   4. timeline-rail · 2.5D 导轨 + 悬浮白底 macOS 证据窗
   --------------------------------------------------------------------- */
export function buildTimelineRail(host, options = {}) {
  const stage = createStage(host, { duration: 10, world: [2400, 1300], person: 'corner-right', cam: { cx: 570, cy: 830, cs: 1.04, rx: 3.0, ry: -4.6 }, ...options });
  setPersonState(stage, 0.2, 'off', 0.6, 'power2.in');   // 满屏图解：人物平滑退场
  const rail = createRail(stage, {
    x: 450, y: 550, gap: 390,
    steps: [['01', '读数据', '拉取作品与评论'], ['02', '定选题', '按评论洞察排序'], ['03', '写脚本', '起草下一期口播'], ['04', '确认发布', '等你点头再投稿']],
  }).enter(0.3).run({ start: 1.8, step: 1.4, move: 1.0, label: '这条任务', until: 9.4 });
  const evi = createMacWindow(stage, {
    x: 610, y: 860, w: 900, h: 280, title: 'Agent执行日志 · 实测记录',
    rows: [{ text: '读取最近发布的作品数据', tag: '只读' }, { text: '汇总评论区高频问题', tag: '只读' }, { text: '生成选题与下一期脚本草稿', tag: '草稿' }, { text: '投稿发布', tag: '等你确认', wait: true }],
  }).enter(2.2);
  [1, 2, 3].forEach(i => evi.check(i - 1, rail.arrive(i) + 0.1));
  moveCam(stage, 0.6, 5.4, { cx: 1090, cy: 830, cs: 0.95 }, 'sine.inOut');
  moveCam(stage, 0.2, 4.2, { ry: 5.5, rx: 4.0, rz: -0.6 }, 'sine.inOut');
  moveCam(stage, 6.8, 1.8, { cx: 1040, cy: 820, cs: 0.78, ry: 2.0, rz: 0 });
  scheduleSubtitles(stage, [
    [0.2, 2.6, '顺着[一条导轨]往下走', 'It moves along [one track]'],
    [2.6, 5.4, '每一步都留下[可查的执行日志]', 'Every step leaves [a checkable log]'],
    [5.4, 7.6, '最后一步停下来，[等你确认]', 'The last step [waits for your OK]'],
    [7.6, 9.9, '白窗是[证据层]，浮在画布前面', 'The white window is [the evidence layer]'],
  ]);
  setMetaFooter(stage, [{ t: [0.8, 10], l1: 'PIPELINE · 4 STEPS', l2: '只读步骤自动跑 · 发布需人工确认' }]);
  return stage;
}

/* ---------------------------------------------------------------------
   5. takeaway-gold · 单块金沙黄结论大卡
   --------------------------------------------------------------------- */
export function buildTakeawayGold(host, options = {}) {
  const stage = createStage(host, { duration: 6, person: 'off', cam: { cx: 700, cy: 520, cs: 1.12, rx: 2.5, ry: -4 }, ...options });
  const steps = [['STEP 01', '读数据', '作品 · 评论 · 粉丝'], ['STEP 02', '定选题', '按评论洞察排序'], ['STEP 03', '写脚本', '起草下一期口播']];
  const cards = steps.map(([k, tt, ds], i) => createFlatCard(stage, { x: 140, y: 200 + i * 200, w: 460, h: 172, kicker: k, title: tt, body: ds }).enter(0.3 + i * 0.15));
  const gold = createTakeaway(stage, { x: 1100, y: 250, w: 680, h: 380, title: '一整条链路<br>AI自动串起来', pill: '✓ 你确认后发出' });
  cards.forEach((c, i) => createWire(stage, { d: sCurve(c.right.x, c.right.y, gold.left.x, gold.left.y, 0.55), tone: i === 1 ? 'sky' : 'mute' }).draw(1.3 + i * 0.12, 0.9));
  gold.enter(2.6);
  moveCam(stage, 1.5, 1.5, { cx: 960, cy: 530, cs: 0.98, ry: -3 });
  moveCam(stage, 3.0, 3.0, { cs: 1.0, ry: -2.2 }, 'sine.inOut');
  scheduleSubtitles(stage, [
    [0.2, 2.6, '读数据、定选题、写脚本', 'Data, topics, scripts'],
    [2.6, 6.0, '一整条链路，[AI自动串起来]', 'One full chain, [wired up by AI]'],
  ]);
  setMetaFooter(stage, [{ t: [2.8, 6], l1: 'TAKEAWAY · 1 PER SCREEN', l2: '金沙黄结论卡每屏只用一块' }]);
  return stage;
}

/* ---------------------------------------------------------------------
   6. platform-doors · 6 扇平台门卡（开门连线 + 全景金卡）
   --------------------------------------------------------------------- */
export function buildPlatformDoors(host, options = {}) {
  const stage = createStage(host, { duration: 11, world: [2400, 1300], person: 'off', cam: { cx: 640, cy: 520, cs: 1.32, rx: 3.0, ry: -6 }, ...options });
  const doors = createPlatformDoors(stage, { x: 300, y: 320, head: { tag: '国内', text: '给个人 + AI Agent的官方命令行' }, ride: '12.03上线' }).enter(0.2);
  doors.dimOthers(3.0, 0.5);
  doors.open(3.6, 1.0).rideIn(4.4);
  const term = createTerminal(stage, { x: 300, y: 800, w: 560, h: 150 }).enter(5.0).type(5.4, 0.8, 'douyin-open-cli');
  const wire = createWire(stage, { d: hvCurve(term.out.x, term.out.y, doors.door.x, doors.door.y) }).draw(6.2, 0.9);
  createPacket(stage, { label: 'douyin-open-cli', code: true }).glide(wire, 6.4, 1.0, { from: 0.02, to: 0.97 });
  const gold = createTakeaway(stage, { x: 1560, y: 160, w: 640, h: 250, kicker: 'TAKEAWAY · 截至12.04', size: 52, title: '国内主流内容平台里<br><span style="font-size:1.6em">第一个</span>' });
  createWire(stage, { d: sCurve(doors.rightEdge + 2, 420, gold.left.x, gold.left.y), tone: 'sand' }).draw(8.4, 0.5);
  gold.enter(8.7);
  moveCam(stage, 0.5, 2.2, { cx: 1080, ry: -3 }, 'sine.inOut');
  moveCam(stage, 2.7, 1.1, { cx: 1330, cy: 500, cs: 1.55, ry: 2 });
  moveCam(stage, 4.9, 1.3, { cx: 1020, cy: 640, cs: 1.0, ry: -2, rx: 3.5 });
  moveCam(stage, 7.6, 1.6, { cx: 1250, cy: 560, cs: 0.74, ry: -1.5, rx: 2.5 });
  moveCam(stage, 9.2, 1.8, { cs: 0.755 }, 'sine.inOut');
  scheduleSubtitles(stage, [
    [0.2, 2.6, '但是目前在国内', 'But currently in China'],
    [2.6, 4.9, '[抖音]确实打响了第一枪', '[Douyin] has fired the first shot'],
    [4.9, 7.6, '官方给AI Agent[开了一扇门]', 'An official [door] for AI agents'],
    [7.6, 11.0, '国内主流内容平台里[第一个]', '[The first] among major platforms'],
  ]);
  setMetaFooter(stage, [{ t: [0.6, 11], l1: 'SOURCES · OFFICIAL DOCS', l2: '平台图标为通用示意 · 非官方标识' }]);
  return stage;
}

/* ---------------------------------------------------------------------
   7. exploded-stack · 5 层 3D 爆炸叠层 → 点亮 → 打包等轴盒
   --------------------------------------------------------------------- */
export function buildExplodedStack(host, options = {}) {
  const stage = createStage(host, { duration: 12, person: 'off-right', cam: { cx: 960, cy: 540, cs: 0.95, rx: 2, ry: -3 }, ...options });
  const stack = createExplodedStack(stage, { x: 820, y: 640, pillX: 1400 }).enter(0.3);
  stack.highlight(2, 2.8, 4.6).highlight(0, 4.8, 6.6).highlight(4, 6.8, 8.4);
  stack.collapse(8.7).pack(9.6);
  setPersonState(stage, 10.3, 'corner-right', 0.8);
  moveCam(stage, 0, 8.6, { ry: 2.5 }, 'sine.inOut');
  moveCam(stage, 9.2, 1.6, { cx: 840, cy: 600, cs: 1.08, ry: -2 });
  scheduleSubtitles(stage, [
    [0.3, 2.8, '定制化的[自媒体工作台]', 'A customized [creator workbench]'],
    [2.8, 4.8, '比如说[定制评论回复]', 'For example, [custom comment replies]'],
    [4.8, 6.8, '或者是定制专属的[AI分身]', 'Or a custom-made [AI doppelganger]'],
    [6.8, 8.7, '还有[数据总览]', 'And a [data overview]'],
    [8.7, 12.0, '最后打包成[你自己的工作流]', 'Packed into [your own workflow]'],
  ]);
  setMetaFooter(stage, [
    { t: [1.5, 8.7], l1: 'WORKBENCH · 5 LAYERS', l2: '每一层都是一个独立功能页' },
    { t: [8.7, 12], l1: 'PACKED · YOUR WORKFLOW', l2: '5层合拢成一个工作流' },
  ]);
  return stage;
}

/* ---------------------------------------------------------------------
   8. behind-title · 人物身后银白大字
   --------------------------------------------------------------------- */
export function buildBehindTitle(host, options = {}) {
  const stage = createStage(host, { duration: 6, person: 'full', ...options });
  setPersonState(stage, 0.9, 'behind', 0.9);
  createBehindTitle(stage, { text: '全链路自动化', sub: 'CHAPTER 03' }).show(1.5, 5.0);
  setPersonState(stage, 5.05, 'full', 0.8);
  scheduleSubtitles(stage, [
    [0.2, 2.6, '第三部分我们来讲', 'In part three'],
    [2.6, 5.4, '怎么做到[全链路自动化]', 'How to get [end-to-end automation]'],
  ]);
  return stage;
}

/* ---------------------------------------------------------------------
   9. hero-number · 主角金沙黄大数字
   --------------------------------------------------------------------- */
export function buildHeroNumber(host, options = {}) {
  const stage = createStage(host, { duration: 7, person: 'corner-left', cam: { cx: 960, cy: 540, cs: 1, rx: 2, ry: -3 }, ...options });
  createHeroNumber(stage, { x: 960, y: 470, value: 42, unit: '条命令', kicker: 'OFFICIAL CLI' }).land(0.5).dock(3.0, { x: 250, y: 190, scale: 0.32 });
  createFlatCard(stage, { x: 640, y: 330, w: 580, h: 220, kicker: 'READ · 只读', title: '<em>31</em>条查询类', body: '作品、评论、粉丝画像<br>AI可以放心自动跑' }).enter(3.5);
  createFlatCard(stage, { x: 1270, y: 330, w: 580, h: 220, kicker: 'WRITE · 写入', title: '<b>11</b>条写入类', body: '投稿、删除、回复<br>必须你点头再执行' }).enter(3.7).focus(5.0, Infinity, 'sand');
  moveCam(stage, 2.9, 1.3, { cx: 1000, cy: 520, ry: -4.5 });
  scheduleSubtitles(stage, [
    [0.3, 3.0, '官方一共开放了[42条命令]', 'The official CLI ships [42 commands]'],
    [3.0, 5.0, '[31条]是只读查询', '[31] are read-only queries'],
    [5.0, 7.0, '剩下[11条写入]要你确认', 'The [11 write commands] need your OK'],
  ]);
  setMetaFooter(stage, [{ t: [3.4, 7], l1: 'DEMO DATA · 示例数字', l2: '真实成片须按官方文档核实' }]);
  return stage;
}

/* ---------------------------------------------------------------------
   10. bar-ranking · 扁平哑光柱状排行
   --------------------------------------------------------------------- */
export function buildBarRanking(host, options = {}) {
  const stage = createStage(host, { duration: 8, person: 'off', cam: { cx: 960, cy: 450, cs: 0.98, rx: 3, ry: -4 }, ...options });
  createBarRanking(stage, {
    x: 260, y: 170, w: 1400, kicker: 'TOP 5', title: '评论区高频痛点',
    items: [['不会写提示词', 1286], ['工具太多不知道选', 932], ['怕账号被限流', 754], ['自动化门槛高', 518], ['不知道从哪开始', 341]],
  }).enter(0.3).grow(0.9);
  moveCam(stage, 0, 8, { cs: 1.02, ry: -2.5 }, 'sine.inOut');
  scheduleSubtitles(stage, [
    [0.3, 3.2, '评论区问得最多的是[不会写提示词]', 'The top question: [how to write prompts]'],
    [3.2, 7.8, '其次是工具太多、怕被限流', 'Then too many tools, and fear of throttling'],
  ]);
  setMetaFooter(stage, [{ t: [0.8, 8], l1: 'DEMO DATA · 示例数据', l2: '真实成片按评论区抽样结果替换' }]);
  return stage;
}

/* ---------------------------------------------------------------------
   11. style-spec · 色板与材质分工速查
   --------------------------------------------------------------------- */
export function buildStyleSpec(host, options = {}) {
  const stage = createStage(host, { duration: 5, person: 'off', cam: { cx: 960, cy: 520, cs: 0.97, rx: 1.5, ry: -2 }, ...options });
  createHeading(stage, { x: 110, y: 96, kicker: 'STYLE SPEC · DARK-TECH-FLAT', title: '暗黑科技扁平风 · 色板与材质分工' }).enter(0.1);
  createSwatchRow(stage, {
    x: 110, y: 250, items: [['海天蓝 · 主交互', '#65AFE3'], ['金沙黄 · 结论', '#F4BD36'], ['浅海青 · 完成', '#66BEB1'], ['功能红 · 痛点', '#FF5A67'],
      ['画布底', '#1A1A1A', '#38373F'], ['一级暗卡', '#2A292F'], ['二级暗卡', '#38373F'], ['三级 / 门板', '#464650']],
  }).enter(0.3);
  createLabel(stage, { x: 110, y: 450, text: 'CANVAS · 扁平哑光 · 零玻璃' }).enter(0.9);
  createLabel(stage, { x: 690, y: 450, text: 'FOOTAGE · 实拍角落液态玻璃' }).enter(1.0);
  createLabel(stage, { x: 1270, y: 450, text: 'EVIDENCE · 白底macOS窗' }).enter(1.1);
  createFlatCard(stage, { x: 110, y: 490, w: 520, h: 112, kicker: 'LEVEL 1 · #2A292F', body: '主承载：导轨卡、名片、对比卡' }).enter(1.0);
  createFlatCard(stage, { x: 110, y: 618, w: 520, h: 112, level: 2, kicker: 'LEVEL 2 · #38373F', body: '暗胶囊、次级底、未选中柱条' }).enter(1.1);
  createFlatCard(stage, { x: 110, y: 746, w: 520, h: 112, kicker: 'FOCUS · 2px #65AFE3', body: '只有当前唯一焦点亮实线框' }).enter(1.2).focus(1.8);
  const frame = createShotFrame(stage, { x: 690, y: 490, w: 520, h: 292 }).enter(1.1);
  createGlassCard(stage, { parent: frame.el, x: 22, y: 22, scale: 0.62, tag: '例1', title: '液态玻璃主题卡', sub: 'NO BACKDROP-FILTER' }).enter(1.6);
  createLabel(stage, { x: 690, y: 806, text: '实体渐变 · 无backdrop-filter · 零闪烁' }).enter(1.7);
  createMacWindow(stage, {
    x: 1270, y: 490, w: 534, title: '证据层 · 真实操作',
    rows: [{ text: '真实清单 / 回执 / 文档', tag: '白底' }, { text: '浮起translateZ 52px', tag: '2.5D' }, { text: '唯一抬高Z的平面', tag: '规则', wait: true }],
  }).enter(1.3).check(0, 2.0).check(1, 2.3);
  createTakeaway(stage, { x: 1270, y: 730, w: 534, h: 142, kicker: 'GOLD · 每屏 ≤ 1块', size: 38, title: '金沙黄结论大卡' }).enter(2.2);
  moveCam(stage, 0, 5, { ry: 2, cs: 0.985 }, 'sine.inOut');
  scheduleSubtitles(stage, [
    [0.6, 5.0, '字幕重点词出现后[变金沙黄]', 'Key words turn [sand gold] on cue'],
  ]);
  setMetaFooter(stage, [{ t: [0.4, 5], l1: 'BG · 30° 银金水印 金尘马 / JinchenMa', l2: 'SUBTITLE · 白字粗黑描边 · 无底条' }]);
  return stage;
}

/* ---------------------------------------------------------------------
   12. dual-compare · 左右双栏对称对比（人物底部居中）
   --------------------------------------------------------------------- */
export function buildDualCompare(host, options = {}) {
  const stage = createStage(host, { duration: 9, person: 'full', cam: { cx: 960, cy: 470, cs: 1.0, rx: 3, ry: 0 }, ...options });
  setPersonState(stage, 0.3, 'corner-center', 0.8);
  const cmp = createComparePair(stage, {
    x: 150, y: 170,
    left: { tag: '传统做法', title: '浏览器模拟', items: ['页面一改就失效', '规则灰色地带', '账号容易被风控'] },
    right: { tag: '官方接口', title: '官方CLI方案', items: ['官方接口更稳定', '权限边界更清晰', '能力持续开放'] },
    pills: ['更合规', '功能更强'],
  }).enter(1.0);
  cmp.focus(3.7).link(4.3);
  moveCam(stage, 0.8, 8.2, { cs: 1.03, rx: 2.4 }, 'sine.inOut');
  scheduleSubtitles(stage, [
    [0.2, 3.4, '以前只能靠[浏览器模拟]去操作', 'Before, we had to [simulate the browser]'],
    [3.4, 6.2, '现在有了[官方CLI方案]', 'Now there is an [official CLI]'],
    [6.2, 9.0, '[更合规]，[功能也更强]', '[More compliant], and [more capable]'],
  ]);
  setMetaFooter(stage, [{ t: [1.2, 9], l1: 'COMPARE · 2 COLUMNS', l2: '人物底部居中 · 左右对称' }]);
  return stage;
}

/* ---------------------------------------------------------------------
   13. concept-matrix · 概念词阵 / 全景矩阵循环高亮
   --------------------------------------------------------------------- */
export function buildConceptMatrix(host, options = {}) {
  const stage = createStage(host, { duration: 9, person: 'off', cam: { cx: 960, cy: 430, cs: 0.94, rx: 2.5, ry: -3 }, ...options });
  const mx = createConceptMatrix(stage, { x: 331, y: 200 }).enter(0.3);
  mx.cycle({ t0: 2.2, step: 1.2, until: 7.0 });
  moveCam(stage, 1.5, 1.0, { cs: 1.08, ry: -1.5 });
  moveCam(stage, 7.0, 1.6, { cs: 0.96, ry: 1.5 }, 'sine.inOut');
  scheduleSubtitles(stage, [
    [0.2, 2.2, '刚开始学AI会蹦出[一堆名词]', 'Learning AI throws [a pile of terms] at you'],
    [2.2, 7.0, '[文字、图像、视频、音频]各有一类工具', '[Text, image, video, audio]: each has its tools'],
    [7.0, 9.0, '用到哪块，就[按需选用]', 'Just [pick what you need]'],
  ]);
  setMetaFooter(stage, [{ t: [0.8, 9], l1: 'MATRIX · 4 × 4', l2: '循环高亮 · 未选中行降亮度' }]);
  return stage;
}

/* ---------------------------------------------------------------------
   14. focus-split · 拆解 → 单点聚焦清场
   --------------------------------------------------------------------- */
export function buildFocusSplit(host, options = {}) {
  const stage = createStage(host, { duration: 9, person: 'corner-left', cam: { cx: 960, cy: 400, cs: 1.0, rx: 2.5, ry: -3 }, ...options });
  const split = createFocusSplit(stage, {
    x: 960, y: 140, root: '短视频全流程', items: ['选题调研', '脚本结构', '口播包装', '复盘迭代'], focus: 2,
    rowY: 400, focusTo: { x: 960, y: 300 }, details: ['2.5D动效组件', '双语字幕标词', '音效克制点缀'], detailY: 520,
  }).enter(0.3);
  split.spotlight(3.4).expand(5.0);
  setPersonState(stage, 3.4, 'off', 0.7, 'power2.in');
  moveCam(stage, 3.8, 1.4, { cy: 430, cs: 1.12, ry: -1.5 });
  moveCam(stage, 5.4, 3.6, { cs: 1.15 }, 'sine.inOut');
  scheduleSubtitles(stage, [
    [0.2, 3.4, '做一条短视频，[全流程]拆开是这四步', 'A short video breaks into [four steps]'],
    [3.4, 5.6, '今天只讲第三步，[口播包装]', 'Today, only step three: [packaging]'],
    [5.6, 9.0, '它又分成[动效、字幕、音效]三块', 'It splits into [motion, subtitles, sound]'],
  ]);
  setMetaFooter(stage, [{ t: [5.2, 9], l1: 'FOCUS · 1 OF 4', l2: '其余清场 · 主角居中展开' }]);
  return stage;
}

/* ---------------------------------------------------------------------
   15. chat-spotlight · 评论消息流 → 放大高频问题 → AI 起草回复
   --------------------------------------------------------------------- */
export function buildChatSpotlight(host, options = {}) {
  const stage = createStage(host, { duration: 9, world: [1920, 1080], person: 'corner-right', cam: { cx: 960, cy: 480, cs: 1.0, rx: 2.5, ry: -3.5 }, ...options });
  const feed = createChatFeed(stage, { x: 230, y: 120, w: 860, replyIndent: 120, replyW: 760 }).enter(0.3);
  feed.spotlight(2.6).draft(3.6, 2.4);
  moveCam(stage, 2.4, 1.3, { cx: 730, cy: 600, cs: 1.22, ry: -2 });
  moveCam(stage, 3.7, 5.3, { cs: 1.25 }, 'sine.inOut');
  scheduleSubtitles(stage, [
    [0.2, 2.6, '评论区每天都有[大量提问]', 'Comments bring [lots of questions] every day'],
    [2.6, 5.0, '问得最多的就是[这个怎么配置]', 'The top one: [how do I set this up]'],
    [5.0, 9.0, 'AI先[起草回复]，[你确认]再发', 'AI [drafts the reply], you [confirm] it'],
  ]);
  setMetaFooter(stage, [{ t: [0.8, 9], l1: 'INBOX · AI DRAFT', l2: '昵称与评论为示例 · 已脱敏' }]);
  return stage;
}

/* ---------------------------------------------------------------------
   16. vertical-timeline · 垂直时间轴 / 演进清单
   --------------------------------------------------------------------- */
export function buildVerticalTimeline(host, options = {}) {
  const stage = createStage(host, { duration: 9, world: [1920, 1150], person: 'corner-left', cam: { cx: 880, cy: 400, cs: 1.12, rx: 3, ry: -4 }, ...options });
  const vt = createVerticalTimeline(stage, { x: 760, y: 150, head: '演进 · AI能力开放节点', gap: 190 }).enter(0.3);
  vt.run(1.6, { step: 1.5, move: 0.8 });
  moveCam(stage, 2.0, 4.0, { cy: 700, ry: -2.5 }, 'sine.inOut');
  moveCam(stage, 6.4, 1.4, { cx: 800, cy: 560, cs: 0.9, ry: -1.5 });
  scheduleSubtitles(stage, [
    [0.2, 2.4, '回头看这几年[AI能力的开放]', 'Looking back at [how AI opened up]'],
    [2.4, 5.4, '从API到[智能体]再到[MCP]', 'From APIs to [agents] to [MCP]'],
    [5.4, 9.0, '现在轮到[内容平台官方CLI]', 'Now it is [official platform CLIs]'],
  ]);
  setMetaFooter(stage, [{ t: [1.0, 9], l1: 'TIMELINE · 4 NODES', l2: '示例节点 · 成片按来源核实' }]);
  return stage;
}

/* ---------------------------------------------------------------------
   17. trend-chart · 趋势折线图 + 拐点标注
   --------------------------------------------------------------------- */
export function buildTrendChart(host, options = {}) {
  const stage = createStage(host, { duration: 9, person: 'corner-right', cam: { cx: 780, cy: 470, cs: 1.0, rx: 2.5, ry: -3.5 }, ...options });
  const chart = createTrendChart(stage, {
    x: 120, y: 140, w: 1200, h: 640, title: 'AI工作流 vs 人工流程',
    base: [10, 11, 11, 12, 12, 13, 13, 14], main: [10, 12, 15, 19, 26, 38, 46, 53], knee: { i: 5, label: '×3.8 效率拐点' },
  }).enter(0.3);
  chart.draw(1.0, 3.4);
  moveCam(stage, 3.9, 1.3, { cx: 860, cy: 520, cs: 1.15, ry: -2 });
  moveCam(stage, 6.9, 1.6, { cx: 780, cy: 470, cs: 1.0, ry: -3 }, 'sine.inOut');
  scheduleSubtitles(stage, [
    [0.2, 2.6, '人工流程的产出[几乎是平的]', 'The manual flow [stays flat]'],
    [2.6, 5.2, '接上AI工作流之后[一路往上走]', 'With the AI workflow, it [keeps climbing]'],
    [5.2, 9.0, '第6周出现[效率拐点]，是原来的[3.8倍]', 'Week 6 hits [the knee]: [3.8×] the output'],
  ]);
  setMetaFooter(stage, [{ t: [0.8, 9], l1: 'DEMO DATA · 示例曲线', l2: '成片按真实后台数据替换' }]);
  return stage;
}

/* ---------------------------------------------------------------------
   18. screenshot-focus · 截图聚焦推近 + 亮框框选 + 圆形小窗 PiP
   --------------------------------------------------------------------- */
export function buildScreenshotFocus(host, options = {}) {
  const stage = createStage(host, { duration: 9, person: 'full', cam: { cx: 960, cy: 500, cs: 0.88, rx: 2, ry: -2.5 }, ...options });
  const ui = createFocusFrame(stage, { x: 210, y: 120, w: 1500, h: 760, focusKpi: 3, label: '完播率高于同类均值' }).enter(0.6);
  setPersonState(stage, 1.2, 'pip-right', 0.9);     // 全屏实拍 → 右下圆形小窗（圆形裁切连续收缩）
  ui.focus(3.4);
  const f = ui.focusPoint;
  moveCam(stage, 2.4, 1.4, { cx: f.x + 230, cy: f.y + 60, cs: 1.5, ry: -1 });
  moveCam(stage, 6.5, 1.3, { cx: 960, cy: 500, cs: 0.88, ry: -2.5 });
  setPersonState(stage, 8.0, 'full', 0.85);          // 圆形小窗 → 全屏实拍（圆形连续放大）
  scheduleSubtitles(stage, [
    [0.2, 2.4, '打开后台看一下[真实数据]', 'Open the dashboard: [real numbers]'],
    [2.4, 5.6, '重点看这个[平均完播率]', 'Focus on the [average completion rate]'],
    [5.6, 8.0, '比同类均值[高出不少]', 'Well [above the category average]'],
    [8.0, 9.0, '所以这套方法[有效]', 'So this method [works]'],
  ]);
  setMetaFooter(stage, [{ t: [0.3, 9], l1: 'SCREEN · PIP RIGHT', l2: '界面为代码绘制 · 示例数据' }]);
  return stage;
}

/* ---------------------------------------------------------------------
   19. ratio-rings · 环形占比 + 点阵比例图
   --------------------------------------------------------------------- */
export function buildRatioRings(host, options = {}) {
  const stage = createStage(host, { duration: 8, person: 'off', cam: { cx: 960, cy: 490, cs: 1.0, rx: 2.5, ry: -3 }, ...options });
  const panel = createRatioPanel(stage, { x: 310, y: 220, value: 78, cols: 10, rows: 5, on: 39 }).enter(0.3);
  panel.fill(0.9, 1.8).light(1.4, 2.6);
  moveCam(stage, 0.3, 7.7, { cs: 1.04, ry: -1 }, 'sine.inOut');
  scheduleSubtitles(stage, [
    [0.2, 3.0, '用AI辅助创作的人[接近八成]', 'Nearly [eight in ten] create with AI'],
    [3.0, 8.0, '50个人里有[39个]在用AI工作流', '[39 of 50] already use an AI workflow'],
  ]);
  setMetaFooter(stage, [{ t: [0.8, 8], l1: 'DEMO DATA · 示例比例', l2: '成片按调研来源核实' }]);
  return stage;
}

/* ---------------------------------------------------------------------
   注册表：展厅按这里的顺序、分组展示
   --------------------------------------------------------------------- */
export const DEMOS = [
  { id: 'full-flow', group: 'flagship', title: '24秒一镜到底全链路', dur: 24, build: buildFullFlow,
    scene: '当你说到「我用一条真实工作流，演示AI怎么从头串到尾」时使用：实拍开场 → 终端 → 账号 → 导轨 → 证据窗 → 全景结论，一张画布不切屏。',
    params: ['4幕：实拍玻璃卡 / XMind终端流 / 2.5D导轨 + 白窗 / 拉远金卡', '人物：全屏 → 左下0.38× → 满屏图解时退场', '字幕：白字黑描边，[ ] 内重点词出现时直接显示金沙黄'],
    marks: [[0, '实拍+玻璃卡'], [4.5, 'XMind终端流'], [11.2, '2.5D导轨+白窗'], [18.2, '全景+金卡']] },
  { id: 'glass-hud', group: 'core', title: '实拍角落液态玻璃主题卡', dur: 6, build: buildGlassHud,
    scene: '当你在实拍里说到「这一章讲…」「以前X小时，现在Y分钟」时使用：左上玻璃段落卡点题，右侧两张玻璃数据小卡做对比。',
    params: ['createGlassCard({ tag, title, sub })：x/y默认64/60', 'createDataChip({ label, value, unit, tone:red|sea|sky })', '玻璃只叠在实拍上；画布内卡片一律哑光'] },
  { id: 'terminal-xmind', group: 'core', title: 'AI终端 + XMind连线 + 胶囊阵', dur: 9, build: buildTerminalXmind,
    scene: '当你说到「我只给AI下了一句指令，它就自己去…」时使用：终端打字 → 贝塞尔连线生长 → 数据包滑行 → 账号点亮 → 能力胶囊展开。',
    params: ['createTerminal().type(t, dur, text).respond(t, html)', 'createWire({ d: sCurve(...) }).draw(t, dur)', 'createPacket({ label }).glide(wire, t, dur)', '人物停左下0.38×'] },
  { id: 'timeline-rail', group: 'core', title: '2.5D导轨 + 悬浮白底证据窗', dur: 10, build: buildTimelineRail,
    scene: '当你说到「第一步…第二步…最后等你确认」或讲流程顺序时使用：数据包沿轨到站，仅当前站亮框；白窗打勾作为证据。',
    params: ['createRail({ x, y, gap, steps }).enter(t).run({ start, step, label, until })', 'rail.arrive(i) 返回到站时刻，可同步打勾', 'createMacWindow({ z: 52 })：唯一抬高Z的平面', '满屏图解：人物退场'] },
  { id: 'takeaway-gold', group: 'core', title: '单块金沙黄结论大卡', dur: 6, build: buildTakeawayGold,
    scene: '当你说出一段的结论句「所以，一整条链路AI都能串起来」时使用：多条连线收束到主位，盖上唯一一块金沙黄大卡。',
    params: ['createTakeaway({ title, pill, size })', '每屏最多1块；块内深炭字 #1A1A1A', '连线：主线sky，其余mute灰'] },
  { id: 'platform-doors', group: 'signature', title: '6扇平台门卡 · 开门连线', dur: 11, build: buildPlatformDoors,
    scene: '当你说到「国内这么多平台，只有X先开了门 / 第一个支持…」时使用：镜头扫过紧闭的门 → 推到焦点门打开 → 终端连线穿门而入 → 拉远盖金卡。',
    params: ['createPlatformDoors({ x, y, head, ride, active })', '.open(t) 门板向内旋转 → 深海蓝暗舱 + 2px亮框', '.dimOthers(t) 其余门压暗；.door为连线入口坐标', '平台图标为通用矢量示意，不复刻商标'] },
  { id: 'exploded-stack', group: 'signature', title: '5层3D爆炸叠层 → 打包工作流盒', dur: 12, build: buildExplodedStack,
    scene: '当你说到「这个工作台有好几层：AI分身、选题、评论、数据…最后打包成你自己的工作流」时使用。',
    params: ['createExplodedStack({ x, y, layers, pillX })', '.highlight(i, t0, t1)：层亮蓝框 + 右侧胶囊翻面 + 左侧说明条', '.collapse(t) 合拢 → .pack(t) 升起等轴盒', '叠层展示期间人物退场，打包后回右下'] },
  { id: 'behind-title', group: 'classic', title: '人物身后银白大字', dur: 6, build: buildBehindTitle,
    scene: '当你说出章节名、开场标题或一句金句时使用：人物居中占约4/7画高，银白大字上移在头顶身后浮出，停 ≥1.5秒后回实拍。',
    params: ['createBehindTitle({ text, sub, maxW: 1460, baseline: 480 }).show(t0, t1)', '按字数自适应字号；头顶仅轻压个别字下沿', "setPersonState(stage, t, 'behind')"] },
  { id: 'hero-number', group: 'classic', title: '主角金沙黄大数字', dur: 7, build: buildHeroNumber,
    scene: '当你说出一个关键数字「一共42条命令」「播放106万」时使用：数字落定滚动 → 缩成左上角标 → 右侧展开两张关联哑光卡。',
    params: ['createHeroNumber({ value, unit, kicker }).land(t).dock(t, { x, y, scale })', 'tabular-nums + 定宽容器，滚动不抖', '数字必须核实；演示数据在角标注明'] },
  { id: 'bar-ranking', group: 'classic', title: '扁平哑光柱状排行', dur: 8, build: buildBarRanking,
    scene: '当你说到「评论区问得最多的是…」「排名前五的是…」时使用：第一名海天蓝实心，其余哑光灰条错开回弹生长。',
    params: ["createBarRanking({ title, items, accent: 'sky' | 'sand' }).enter(t).grow(t)", '数值千分位等宽滚动', '最多5–6项'] },
  { id: 'dual-compare', group: 'core', title: '左右双栏对称对比', dur: 9, build: buildDualCompare,
    scene: '当你说到「以前只能靠X，现在有了Y」「传统做法 vs 官方方案」时使用：左右两张大卡对称，右卡亮框，中轴汇聚弹出优势胶囊；人物站在底部中轴。',
    params: ['createComparePair({ left, right, pills }).enter(t).focus(t).link(t)', "人物 setPersonState(stage, t, 'corner-center')：约34%画高、水平居中、底边齐平", '左卡功能红徽标 + ✕痛点；右卡海天蓝实线框 + 浅海青✓'],
    marks: [[1.0, '双卡入场'], [3.7, '右卡激活'], [4.3, '汇聚胶囊']] },
  { id: 'focus-split', group: 'core', title: '拆解 → 单点聚焦清场', dur: 9, build: buildFocusSplit,
    scene: '当你先拆出几个环节、再说「今天只讲其中这一步」时使用：母题卡XMind分出4卡 → 主角亮框、其余淡出清场 → 主角移到中心 → 下方展开细项。',
    params: ['createFocusSplit({ root, items, focus, details }).enter(t).spotlight(t).expand(t)', '清场用淡出收走，不把其余卡压暗留在原地', '主角移动后再展开细项（spotlight 后 ≥1s）'],
    marks: [[0.3, '拆解'], [3.4, '聚焦清场'], [5.0, '细项展开']] },
  { id: 'vertical-timeline', group: 'core', title: '垂直时间轴 · 演进清单', dur: 9, build: buildVerticalTimeline,
    scene: '当你按年份 / 阶段讲演进「2023年…2024年…到现在」时使用：顶部暗胶囊抬头，左侧导轨逐段点亮，右侧时间卡依次挂出，镜头跟着下移，末站亮框 + 金沙黄标签。',
    params: ['createVerticalTimeline({ x, y, head, items:[[年份, 标题, 说明, 标签?]] }).enter(t).run(t0, { step, move })', 'vt.reach[i] 为到站时刻', '镜头 moveCam 跟随下移，最后拉远看全貌'],
    marks: [[1.6, '开始点亮'], [5.4, '末站亮框'], [6.4, '拉远全貌']] },
  { id: 'chat-spotlight', group: 'signature', title: '评论消息流 · 放大单条与AI起草', dur: 9, build: buildChatSpotlight,
    scene: '当你说到「评论区问得最多的是…」「我让AI先帮我起草回复」时使用：评论依次滑入 → 推近高频问题、其余压暗 → 连线展开AI起草卡逐字打字 → 待你确认。',
    params: ['createChatFeed({ items:[{ name, text, hot, tag, count }], reply }).enter(t).spotlight(t).draft(t, dur)', '昵称、评论一律脱敏示例', '人物停右下，内容在左侧空白区居中'],
    marks: [[0.3, '评论滑入'], [2.6, '放大高频问题'], [3.6, 'AI起草']] },
  { id: 'screenshot-focus', group: 'signature', title: '截图聚焦 + 圆形小窗PiP', dur: 9, build: buildScreenshotFocus,
    scene: '当你边看真实后台 / 网页截图 / 录屏边讲「重点看这个数」时使用：全屏实拍收进右下圆形小窗伴随讲解 → 镜头推近指标区套亮框 + 解读胶囊 → 拉远 → 圆窗放大回实拍。',
    params: ["setPersonState(stage, t, 'pip-right' | 'pip-left')：直径220px，避开字幕；pip-right 时右下角标自动让位", 'createFocusFrame({ focusKpi, label }).focus(t) → ui.focusPoint 给镜头定位；解读胶囊落在框右侧界面外', '亮框与目标共享中心（按 DOM 实测）；成片换成真实录屏 / 截图'],
    marks: [[1.2, '收进圆窗'], [3.4, '亮框框选'], [8.0, '回实拍']] },
  { id: 'concept-matrix', group: 'classic', title: '概念词阵 · 全景循环高亮', dur: 9, build: buildConceptMatrix,
    scene: '当你说「会蹦出一堆名词」「文字、图像、视频、音频各有工具，按需选用」时使用：4行哑光词阵铺满 → 推近后逐行轮流点亮 → 拉远回全景。',
    params: ['createConceptMatrix({ x, y, rows:[[类名, [词…]]] }).enter(t).cycle({ t0, step, until })', '未选中行降亮度（不降透明度，防水印透出）', '只讲其中一类时改用 focus-split，不要定格高亮单行'],
    marks: [[0.3, '词阵铺开'], [2.2, '循环高亮'], [7.0, '拉远全景']] },
  { id: 'trend-chart', group: 'classic', title: '趋势折线图 + 拐点标注', dur: 9, build: buildTrendChart,
    scene: '当你说到「接上AI之后一路往上走」「第X周出现拐点，是原来的Y倍」时使用：灰色基线对比，海天蓝主线生长 + 柔渐变，越过拐点弹出金沙黄圆点、虚引线与结论胶囊。',
    params: ['createTrendChart({ base, main, labels, knee:{ i, label } }).enter(t).draw(t, dur)', '尾部数字跟随曲线端点等宽滚动', '数据必须有来源；演示为示例曲线'],
    marks: [[1.0, '曲线生长'], [4.3, '拐点标注']] },
  { id: 'ratio-rings', group: 'classic', title: '环形占比 + 点阵比例', dur: 8, build: buildRatioRings,
    scene: '当你说出一个占比 / 渗透率「接近八成」「50个人里有39个」时使用：左卡环形进度 + 金沙黄大数字，右卡50枚圆点逐枚点亮。',
    params: ['createRatioPanel({ value, cols, rows, on }).enter(t).fill(t, dur).light(t, dur)', '环形与数字同一缓动同步', '占比数字须有来源；演示为示例'],
    marks: [[0.9, '环形增长'], [1.4, '点阵点亮']] },
  { id: 'style-spec', group: 'spec', title: '色板与材质分工速查', dur: 5, build: buildStyleSpec,
    scene: '不是口播组件：给人和AI随时核对暗黑科技扁平风（dark-tech-flat）的颜色、材质分工、字幕与水印规范。',
    params: ['海岛三色 + 功能红；哑光三级明度', '画布哑光 / 实拍玻璃 / 证据白窗 三种材质', '背景即真实30° 银金水印'] },
];
