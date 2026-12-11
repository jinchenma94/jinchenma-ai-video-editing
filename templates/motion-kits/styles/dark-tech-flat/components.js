/* =====================================================================
   dark-tech-flat · components.js
   真实可复用组件工厂。每个工厂：创建 DOM → 挂到 stage 对应层 →
   返回带时间方法的句柄（enter / focus / open …），全部写进主时间轴。
   坐标：layer 'world' 时为大画布坐标；'hud' / 'backdrop' 时为 1920×1080 屏幕坐标。
   ===================================================================== */
import { at, DEFAULT_ASSETS } from '../../core/engine.js';
import { h, svg, fadeIn, fadeOut, toggleClass, drawPath, glideAlongPath, typeText, countNumber, flipAmount, sCurve, vCurve, EASE } from '../../core/primitives.js';

const px = v => `${v}px`;
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const layerOf = (stage, layer) => layer === 'hud' ? stage.hud : layer === 'backdrop' ? stage.backdrop : stage.world;
const place = (el, x, y, w, hh) => { el.style.left = px(x); el.style.top = px(y); if (w != null) el.style.width = px(w); if (hh != null) el.style.height = px(hh); return el; };

/** 线性图标（24 网格，stroke 绘制） */
export const ICONS = {
  chart: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
  msg: '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/>',
  search: '<circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4.2-4.2"/>',
  pen: '<path d="M4 20l4-1 11-11-3-3L5 16l-1 4z"/><path d="M14 6l3 3"/>',
  img: '<rect x="3" y="4" width="18" height="16" rx="2.5"/><circle cx="9" cy="10" r="1.8"/><path d="M21 16l-5-5-9 9"/>',
  send: '<path d="M12 19V5M5 12l7-7 7 7"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/>',
  inbox: '<path d="M3 13l3-8h12l3 8v6H3z"/><path d="M3 13h5l1.5 2.5h5L16 13h5"/>',
  eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  layers: '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/><path d="M3 17.5l9 5 9-5"/>',
  cube: '<path d="M12 2.5l8.5 4.8v9.4L12 21.5l-8.5-4.8V7.3z"/><path d="M3.5 7.3L12 12l8.5-4.7M12 12v9.5"/>',
  // 平台：极简通用矢量，不复刻商标
  book: '<path d="M5 4h10a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z"/><path d="M5 17a3 3 0 0 1 3-3h10"/>',
  cam: '<rect x="3" y="6" width="13" height="12" rx="3"/><path d="M16 10l5-3v10l-5-3z"/>',
  play: '<circle cx="12" cy="12" r="8.5"/><path d="M10 8.8v6.4l5.2-3.2z"/>',
  tv: '<rect x="3" y="7" width="18" height="13" rx="3"/><path d="M8 3l3 4M16 3l-3 4M9.5 12.5v2M14.5 12.5v2"/>',
  wave: '<path d="M3 12a9 6.5 0 1 0 18 0a9 6.5 0 1 0-18 0"/><circle cx="12" cy="12" r="2.4"/>',
  note: '<path d="M14 4v10.5a3.5 3.5 0 1 1-3.5-3.5"/><path d="M14 4c.6 2.6 2.4 4.3 5 4.5"/>',
};
export const icon = (name, color = 'currentColor', sw = 2) =>
  `<svg viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round">${ICONS[name] || ''}</svg>`;

/* =====================================================================
   1. 实拍角落：液态玻璃主题卡 / 数据小卡（HUD，屏幕坐标）
   ===================================================================== */
export function createGlassCard(stage, { x = 64, y = 60, tag = '', title, sub = '', parent = null, scale = 1 } = {}) {
  const el = h('div', { class: 'dt-glass dt-glass-card' },
    `<div class="t"><i></i><span>${tag ? `<em>${tag}</em> · ` : ''}${title}</span></div>${sub ? `<div class="s">${sub}</div>` : ''}`);
  place(el, x, y);
  if (scale !== 1) { el.style.transformOrigin = '0 0'; el.style.scale = scale; }
  (parent || stage.hud).appendChild(el);
  return {
    el,
    enter(t) { fadeIn(stage, el, t, { x: -36, y: 0, dur: 0.8 }); return this; },
    exit(t) { fadeOut(stage, el, t, { x: -20, dur: 0.5 }); return this; },
  };
}

export function createDataChip(stage, { x, y, label, value, unit = '', tone = 'sky', decimals = 0, w = 380 } = {}) {
  const el = h('div', { class: `dt-glass dt-chip ${tone}` },
    `<div class="l"><i></i>${label}</div><div class="v"><span class="num">0</span><small>${unit}</small></div>`);
  place(el, x, y, w);
  stage.hud.appendChild(el);
  const num = el.querySelector('.num');
  num.textContent = (0).toFixed(decimals);
  return {
    el,
    enter(t, { count = 1.0 } = {}) {
      fadeIn(stage, el, t, { x: 30, y: 0, dur: 0.6 });
      countNumber(stage, num, { from: 0, to: value, t: t + 0.15, dur: count, decimals });
      return this;
    },
    exit(t) { fadeOut(stage, el, t, { x: 20 }); return this; },
  };
}

/* =====================================================================
   2. XMind 系：终端 / 账号名片 / 连线 / 数据包 / 胶囊阵
   ===================================================================== */
export function createTerminal(stage, { x, y, w = 760, h: hh = 204, title = 'AI Agent · 终端', layer = 'world' } = {}) {
  const el = h('div', { class: 'W dt-term', style: { opacity: 0 } },
    `<div class="bar"><i></i><i></i><i></i><span>${title}</span></div>
     <div class="body"><span class="pr">&gt;</span><span class="typed"></span><span class="cur"></span><div class="resp"></div></div>`);
  place(el, x, y, w, hh);
  layerOf(stage, layer).appendChild(el);
  const typed = el.querySelector('.typed'), cur = el.querySelector('.cur'), resp = el.querySelector('.resp');
  return {
    el, out: { x: x + w, y: y + hh / 2 }, top: { x: x + w / 2, y }, right: (dy = 0) => ({ x: x + w, y: y + hh / 2 + dy }),
    enter(t) { fadeIn(stage, el, t, { y: 24, dur: 0.6 }); return this; },
    type(t, dur, text) { typeText(stage, typed, text, t, dur, { caret: cur }); return this; },
    respond(t, html) { resp.innerHTML = html; at(stage, resp, { opacity: 0 }, { opacity: 1 }, t, 0.3, 'power1.out'); return this; },
  };
}

export function createAccountCard(stage, { x, y, w = 540, h: hh = 150, name = '金尘马', en = 'JinchenMa', sub = '自媒体主账号 · 内容创作者', badge = '已授权' } = {}) {
  const el = h('div', { class: 'W dt-flat dt-acct', style: { opacity: 0 } },
    `<div class="av">${icon('user', '#65AFE3', 1.8).replace('<svg ', '<svg width="44" height="44" ')}</div>
     <div><div class="nm">${name} ${en ? `<em>· ${en}</em>` : ''}</div><div class="sub">${sub}</div></div>`);
  place(el, x, y, w, hh);
  stage.world.appendChild(el);
  const b = badge ? h('div', { class: 'W dt-pill sky badge', style: { opacity: 0 } }, badge) : null;
  if (b) { place(b, x + w - 132, y - 19); stage.world.appendChild(b); }
  return {
    el, badge: b,
    left: { x, y: y + hh * 0.5 }, right: { x: x + w, y: y + hh * 0.5 }, bottom: { x: x + w / 2, y: y + hh },
    enter(t) { fadeIn(stage, el, t, { y: 18 }); return this; },
    badgeIn(t) { if (b) at(stage, b, { opacity: 0, scale: 0.6 }, { opacity: 1, scale: 1 }, t, 0.4, 'back.out(2)'); return this; },
    focus(t0, t1) { toggleClass(stage, el, 'focus', t0, t1); return this; },
  };
}

/** 画布连线：tone 'sky' 主连线 / 'mute' 灰分支 / 'track' 未走导轨 / 'sand' 结论引线；dashed 废弃路径 */
export function createWire(stage, { d, tone = 'sky', width, dashed = false } = {}) {
  const color = { sky: '#65AFE3', mute: '#5A5963', track: '#4A4952', sand: '#F4BD36' }[tone] || tone;
  const p = svg('path', { d, stroke: color, 'stroke-width': width || (tone === 'sky' || tone === 'sand' ? 3.5 : 2.5) });
  if (dashed) p.setAttribute('stroke-dasharray', '8 10');
  stage.wires.appendChild(p);
  return { path: p, draw(t, dur = 0.8, opts) { drawPath(stage, p, t, dur, opts); return this; } };
}

/** 线上数据包胶囊：沿任意连线滑行 */
export function createPacket(stage, { label, code = false, tone = 'sky' } = {}) {
  const el = h('div', { class: `W dt-pill ${tone} pkt${code ? ' code' : ''}` }, label);
  stage.world.appendChild(el);
  return { el, glide(path, t, dur, opts) { glideAlongPath(stage, el, path.path || path, t, dur, opts); return this; } };
}

/** 海天蓝实心能力胶囊网格 */
export function createPillGrid(stage, { x, y, cols = 3, items, w = 224, h: hh = 66, gx = 22, gy = 22 } = {}) {
  const els = items.map(([label, ic], i) => {
    const el = h('div', { class: 'W dt-pill sky dt-cap', style: { opacity: 0 } }, `${icon(ic, '#101720', 2.2)}${label}`);
    place(el, x + (i % cols) * (w + gx), y + Math.floor(i / cols) * (hh + gy), w, hh);
    stage.world.appendChild(el);
    return el;
  });
  return { els, enter(t, stagger = 0.09) { els.forEach((el, i) => fadeIn(stage, el, t + i * stagger, { y: 14, dur: 0.45 })); return this; } };
}

/* =====================================================================
   3. 2.5D 水平时间轴导轨 + 白底 macOS 证据窗
   ===================================================================== */
/**
 * steps: [['01','读数据','拉取作品与评论'], ...]；节点 x = x + i*gap，导轨 y；卡片挂在下方。
 * run({start, step, move, label, until}) 让数据包沿轨依次到站：仅当前站卡片亮 2px 蓝框。
 */
export function createRail(stage, { x, y, gap = 390, steps, lead = 150, cardW = 330, cardDy = 70 } = {}) {
  const n = steps.length, x0 = x - lead, x1 = x + (n - 1) * gap, total = x1 - x0;
  const base = createWire(stage, { d: `M${x0},${y} L${x1},${y}`, tone: 'track', width: 3 });
  const on = createWire(stage, { d: `M${x0},${y} L${x1},${y}`, tone: 'sky', width: 4 });
  on.path.style.strokeDasharray = `${total} ${total}`; on.path.style.strokeDashoffset = total;
  const stems = createWire(stage, { d: steps.map((_, i) => `M${x + i * gap},${y + 15} L${x + i * gap},${y + cardDy}`).join(' '), tone: 'track' });
  const nodes = [], cards = [];
  steps.forEach(([no, tt, ds], i) => {
    const nd = h('div', { class: 'W dt-node', style: { opacity: 0 } }, '<span>✓</span>');
    place(nd, x + i * gap - 15, y - 15); stage.world.appendChild(nd); nodes.push(nd);
    const cd = h('div', { class: 'W dt-flat dt-step', style: { opacity: 0 } }, `<div class="no">${no}</div><div class="tt">${tt}</div><div class="ds">${ds}</div><div class="ok">✓</div>`);
    place(cd, x + i * gap - cardW / 2, y + cardDy, cardW); stage.world.appendChild(cd); cards.push(cd);
  });
  const st = { r: 0, a: 0 };
  let runCfg = null, pkt = null;
  stage.onRender(t => {
    const frac = runCfg ? st.a * (lead + st.r * gap) / total : 0;
    on.path.style.strokeDashoffset = total * (1 - frac);
    const live = runCfg && t >= runCfg.start - 0.6;
    const cur = live ? Math.floor(st.r + 0.5) : -1;
    cards.forEach((el, i) => { el.classList.toggle('focus', i === cur && t < runCfg.until); el.classList.toggle('done', cur >= 0 && i < cur); });
    nodes.forEach((el, i) => el.classList.toggle('on', cur >= 0 && i <= cur));
    if (pkt) {
      pkt.style.transform = `translate(${x + st.r * gap}px,${y - 46}px) translate(-50%,-50%)`;
      pkt.style.opacity = live ? Math.min(clamp((t - runCfg.start + 0.6) / 0.3), clamp((runCfg.until + 0.4 - t) / 0.4)) : 0;
    }
  });
  return {
    nodes, cards, start: { x: x0, y }, end: { x: x1, y },
    enter(t) {
      base.draw(t, 0.9); stems.draw(t + 0.5, 0.5);
      nodes.forEach((el, i) => at(stage, el, { opacity: 0, scale: 0.4 }, { opacity: 1, scale: 1 }, t + 0.3 + i * 0.12, 0.35, 'back.out(2)'));
      cards.forEach((el, i) => fadeIn(stage, el, t + 0.5 + i * 0.12, { y: 16, dur: 0.5 }));
      return this;
    },
    /** 到站时刻 arrive(i)：用于同步证据窗打勾、字幕等 */
    run({ start, step = 1.4, move = 1.0, label = '', until = Infinity }) {
      runCfg = { start, until };
      at(stage, st, { a: 0 }, { a: 1 }, start - 0.6, 0.6, EASE.line);
      for (let i = 1; i < n; i++) at(stage, st, { r: i - 1 }, { r: i }, start + (i - 1) * step, move, EASE.line);
      if (label) { pkt = h('div', { class: 'W dt-pill sky pkt' }, label); stage.world.appendChild(pkt); }
      this.arrive = i => (i === 0 ? start : start + (i - 1) * step + move);
      return this;
    },
  };
}

/** 白底 macOS 证据窗：唯一使用 translateZ 抬高的平面（默认 52px），镜头横移时产生 2.5D 视差 */
export function createMacWindow(stage, { x, y, w = 900, h: hh, title = '', rows = [], z = 52 } = {}) {
  const el = h('div', { class: 'W dt-win', style: { opacity: 0 } },
    `<div class="bar"><i style="background:#FF5F57"></i><i style="background:#FEBC2E"></i><i style="background:#28C840"></i><span>${title}</span></div>
     <ul>${rows.map(r => `<li><span class="bx">✓</span>${r.text}${r.tag ? `<span class="tag${r.wait ? ' wait' : ''}">${r.tag}</span>` : ''}</li>`).join('')}</ul>`);
  place(el, x, y, w, hh || 40 + 14 + rows.length * 52 + 18);
  stage.world.appendChild(el);
  const lis = [...el.querySelectorAll('li')];
  return {
    el,
    enter(t) { at(stage, el, { opacity: 0, y: 40, z: 0 }, { opacity: 1, y: 0, z }, t, 0.9, EASE.in); return this; },
    check(i, t) { toggleClass(stage, lis[i], 'chk', t); return this; },
  };
}

/* =====================================================================
   4. 金沙黄高权结论大卡（每屏只用 1 块）
   ===================================================================== */
export function createTakeaway(stage, { x, y, w = 740, h: hh = 380, kicker = 'TAKEAWAY', title, pill = '', size = 76 } = {}) {
  const el = h('div', { class: 'W dt-gold', style: { opacity: 0 } },
    `<div class="k">${kicker}</div><div class="h" style="font-size:${size}px">${title}</div>${pill ? `<div class="dt-pill">${pill}</div>` : ''}`);
  place(el, x, y, w, hh);
  stage.world.appendChild(el);
  return {
    el, left: { x, y: y + hh / 2 }, bottom: { x: x + w / 2, y: y + hh },
    enter(t) { at(stage, el, { opacity: 0, scale: 1.14 }, { opacity: 1, scale: 1 }, t, 0.55, 'back.out(1.6)'); return this; },
  };
}

/** 通用扁平哑光卡：level 1/2/3 明度阶梯 */
export function createFlatCard(stage, { x, y, w = 420, h: hh, kicker = '', title = '', body = '', level = 1, layer = 'world' } = {}) {
  const el = h('div', { class: `W dt-flat dt-card${level > 1 ? ' lv' + level : ''}`, style: { opacity: 0 } },
    `${kicker ? `<div class="k">${kicker}</div>` : ''}${title ? `<div class="tt">${title}</div>` : ''}${body ? `<div class="ds">${body}</div>` : ''}`);
  place(el, x, y, w, hh);
  layerOf(stage, layer).appendChild(el);
  return {
    el, left: { x, y: y + (hh || 0) / 2 }, right: { x: x + w, y: y + (hh || 0) / 2 },
    enter(t, o) { fadeIn(stage, el, t, Object.assign({ y: 18 }, o)); return this; },
    exit(t, o) { fadeOut(stage, el, t, o); return this; },
    focus(t0, t1 = Infinity, tone = 'sky') { toggleClass(stage, el, tone === 'sand' ? 'focus-sand' : 'focus', t0, t1); return this; },
  };
}

/* =====================================================================
   5. 平台门卡（6 扇门 · 开门 · 骑跨胶囊）
   ===================================================================== */
export const PLATFORMS = [['小红书', 'book'], ['快手', 'cam'], ['视频号', 'play'], ['B站', 'tv'], ['微博', 'wave'], ['抖音', 'note']];

export function createPlatformDoors(stage, { x, y, platforms = PLATFORMS, active = platforms.length - 1, gap = 30, w = 160, h: hh = 340, head = null, ride = '' } = {}) {
  let headEl = null;
  if (head) {
    headEl = h('div', { class: 'W dt-doors-head' }, `<span class="dt-pill dark">${head.tag}</span>${head.text}`);
    place(headEl, x, y - 78); stage.world.appendChild(headEl);
  }
  const cards = platforms.map(([name, ic], i) => {
    const on = i === active;
    const el = h('div', { class: `W dt-door${on ? ' active' : ''}` },
      `<div class="ic"${on ? ' style="background:#112A3A"' : ''}>${icon(ic, on ? '#65AFE3' : '#B1B0B7', 2)}</div><div class="nm">${name}</div>
       <div class="hole">${on ? `<div class="cabin"><div class="av">${icon('user', '#65AFE3', 2).replace('<svg ', '<svg width="30" height="30" ')}</div><div class="lb">账号</div><div class="stem"></div></div>` : ''}<div class="panel"></div></div>
       ${on && ride ? `<div class="dt-pill sky ride">${ride}</div>` : ''}`);
    place(el, x + i * (w + gap), y, w, hh);
    stage.world.appendChild(el);
    return el;
  });
  const act = cards[active], panel = act.querySelector('.panel'), cabin = act.querySelector('.cabin'), rideEl = act.querySelector('.ride');
  const st = { a: 0 };
  stage.onRender(() => {
    panel.style.transform = `perspective(520px) rotateY(${st.a}deg)`;
    panel.style.filter = `brightness(${1 - st.a / 80 * 0.4})`;
  });
  const ax = x + active * (w + gap) + w / 2;
  return {
    cards, head: headEl,
    door: { x: ax, y: y + hh }, center: { x: ax, y: y + hh / 2 }, rightEdge: x + platforms.length * (w + gap) - gap,
    enter(t, stagger = 0.08) {
      if (headEl) fadeIn(stage, headEl, t, { y: 10 });
      cards.forEach((el, i) => fadeIn(stage, el, t + 0.1 + i * stagger, { y: 24, dur: 0.55 }));
      return this;
    },
    /** 门板向内旋转打开 → 露出深海蓝暗舱 + 账号 + 2px 海天蓝亮框 */
    open(t, dur = 1.0) {
      at(stage, st, { a: 0 }, { a: 76 }, t, dur, 'power2.inOut');
      at(stage, cabin, { opacity: 0, y: 10 }, { opacity: 1, y: 0 }, t + 0.35, 0.5, EASE.in);
      toggleClass(stage, act, 'focus', t + 0.2);
      return this;
    },
    rideIn(t) { if (rideEl) at(stage, rideEl, { opacity: 0, y: 12 }, { opacity: 1, y: 0 }, t, 0.45, 'back.out(2)'); return this; },
    /** 其余门压暗（降亮度，不做透明，避免水印透出），把视线让给焦点门 */
    dimOthers(t, to = 0.5, dur = 0.5) {
      cards.forEach((el, i) => { if (i !== active) at(stage, el, { filter: 'brightness(1)' }, { filter: `brightness(${to})` }, t, dur, 'power1.inOut'); });
      return this;
    },
  };
}

/* =====================================================================
   6. 5 层 3D 爆炸叠层 → 逐层点亮 → 压缩打包等轴工作流盒
   ===================================================================== */
const LAYER_UI = {
  avatar: () => `<div style="display:flex;gap:18px"><div style="width:120px;height:120px;border-radius:50%;background:#3d4f5d;flex:none"></div><div style="flex:1;padding-top:10px"><div class="ui-row s" style="width:46%"></div><div class="ui-row" style="width:80%"></div><div class="ui-row" style="width:64%"></div></div></div><div style="margin-top:26px" class="ui-grid"><b></b><b></b><b></b><b></b><b></b></div>`,
  topics: () => `<div class="ui-grid"><b></b><b></b><b></b><b></b><b></b><b></b><b></b><b></b><b></b><b></b></div><div class="ui-row" style="width:60%;margin-top:22px"></div><div class="ui-row s" style="width:30%"></div>`,
  inbox: () => Array.from({ length: 7 }, (_, i) => `<div style="display:flex;gap:12px;align-items:center;margin-bottom:14px"><div style="width:30px;height:30px;border-radius:50%;background:#3a3940;flex:none"></div><div class="ui-row${i === 1 ? ' s' : ''}" style="margin:0;flex:1;max-width:${78 - (i * 7) % 30}%"></div><div style="width:64px;height:20px;border-radius:10px;background:${i % 3 === 0 ? '#4a4433' : '#2f2e35'};margin-left:auto"></div></div>`).join(''),
  focus: () => `<div style="display:flex;flex-wrap:wrap;gap:12px">${[120, 90, 150, 80, 110, 140, 70, 100, 130, 90, 160, 80].map((w, i) => `<span style="display:block;width:${w}px;height:38px;border-radius:19px;background:${i === 2 ? '#65AFE3' : i % 4 === 0 ? '#3d4f5d' : '#34333A'}"></span>`).join('')}</div><div class="ui-row" style="width:70%;margin-top:26px"></div><div class="ui-row" style="width:52%"></div>`,
  dashboard: () => `<div class="ui-kpi"><b></b><b></b><b></b><b></b></div><svg viewBox="0 0 660 170" width="100%" height="170" fill="none"><path d="M0 150 L90 120 L180 132 L270 84 L360 98 L450 52 L540 66 L660 20" stroke="#65AFE3" stroke-width="4"/><path d="M0 160 L90 150 L180 146 L270 128 L360 134 L450 110 L540 118 L660 96" stroke="#4A4952" stroke-width="3"/></svg>`,
};
export const STACK_LAYERS = [
  { name: 'AI 分身', icon: 'user', kind: 'avatar', note: ['定制专属 AI 分身', '人设 · 音色 · 场景'] },
  { name: '选题研究', icon: 'search', kind: 'topics', note: ['选题研究', '爆款拆解 → 选题池'] },
  { name: '评论收件箱', icon: 'inbox', kind: 'inbox', note: ['定制评论回复', '起草 → 你确认 → 发出'] },
  { name: '观众关注点', icon: 'eye', kind: 'focus', note: ['观众关注点', '高频问题自动聚类'] },
  { name: '数据总览', icon: 'chart', kind: 'dashboard', note: ['数据总览', '跨平台作品对照'] },
];

/**
 * x,y：叠层中心（世界坐标）；layers 自上而下；右侧胶囊列在 HUD 屏幕空间（pillX）。
 * enter(t) 展开 → highlight(i,t0,t1) 点亮 → collapse(t) 合拢 → pack(t) 升起等轴盒。
 */
export function createExplodedStack(stage, { x = 960, y = 560, w = 720, h: hh = 420, layers = STACK_LAYERS, gap = 118, rotX = 50, rotZ = -8, pillX = 1430, boxH = 130, title = '你的工作流', chips = ['数据看板', '评论回复', 'AI 分身', '选题研究'] } = {}) {
  const n = layers.length;
  const root = h('div', { class: 'W dt-stack' });
  place(root, x - w / 2, y - hh / 2, w, hh);
  root.style.transform = `rotateX(${rotX}deg) rotateZ(${rotZ}deg)`;
  stage.world.appendChild(root);
  const lays = layers.map(L => {
    const el = h('div', { class: 'lay' }, `<div class="lb"><i></i><i></i><i></i><span>${L.name}</span></div><div class="bd">${(LAYER_UI[L.kind] || (() => ''))()}</div><div class="anc" style="left:${w - 1}px;top:${hh / 2}px"></div><div class="anc" style="left:-1px;top:${hh / 2}px"></div>`);
    place(el, 0, 0, w, hh); el.style.opacity = 0; root.appendChild(el); return el;
  });
  // 等轴工作流盒（顶面 + 三面墙，高度由 bh 驱动）
  const box = h('div', { class: 'box', style: { opacity: 0 } },
    `<div class="top" style="width:${w}px;height:${hh}px">${icon('layers', '#65AFE3', 1.6).replace('<svg ', '<svg width="150" height="150" ')}</div>
     <div class="wall front" style="width:${w}px"><div class="ttl">${icon('cube', '#F4BD36', 2)}${title}</div><div class="chips">${chips.map((c, i) => `<span${i === 0 ? ' class="s"' : ''}>${c}</span>`).join('')}</div></div>
     <div class="wall left" style="height:${hh}px"></div><div class="wall right" style="height:${hh}px"></div>`);
  place(box, 0, 0, w, hh); root.appendChild(box);
  const [bTop, bFront, bLeft, bRight] = box.children;
  // HUD：右侧胶囊 + 引线 + 左侧说明条
  const pills = layers.map(L => { const el = h('div', { class: 'dt-pill dark dt-stack-pill' }, `${icon(L.icon, 'currentColor', 2.2)}${L.name}`); stage.hud.appendChild(el); return el; });
  const leads = layers.map(() => { const l = svg('line', { stroke: '#5A5963', 'stroke-width': 1.5 }); stage.hudLines.appendChild(l); return l; });
  const notes = layers.map(L => { const el = h('div', { class: 'dt-stack-note' }, `<div class="a">${L.note[0]}</div><div class="b">${L.note[1]}</div>`); stage.hud.appendChild(el); return el; });
  const noteLeads = layers.map(() => { const l = svg('line', { stroke: '#65AFE3', 'stroke-width': 1.5 }); stage.hudLines.appendChild(l); return l; });

  const st = { spread: 0, lo: 0, po: 0, bh: 0, bo: 0 };
  const hi = []; // [{i,t0,t1}]
  stage.onRender(t => {
    lays.forEach((el, i) => {
      el.style.transform = `translateZ(${(n - 1 - i) * gap * st.spread}px)`;
      el.style.opacity = st.lo;
    });
    const H = boxH * st.bh;
    box.style.opacity = st.bo;
    bTop.style.transform = `translateZ(${H}px)`;
    Object.assign(bFront.style, { top: px(hh - H), height: px(H), transformOrigin: '50% 100%', transform: 'rotateX(-90deg)', opacity: H > 2 ? 1 : 0 });
    Object.assign(bLeft.style, { left: px(-H), width: px(H), transformOrigin: '100% 50%', transform: 'rotateY(90deg)', opacity: H > 2 ? 1 : 0 });
    Object.assign(bRight.style, { left: px(w), width: px(H), transformOrigin: '0 50%', transform: 'rotateY(-90deg)', opacity: H > 2 ? 1 : 0 });
    const vis = st.po > 0.001 && st.lo > 0.001;
    lays.forEach((el, i) => {
      const cur = hi.find(o => t >= o.t0 && t < o.t1 && o.i === i);
      el.classList.toggle('on', !!cur);
      const pill = pills[i], lead = leads[i];
      if (!vis) { pill.style.opacity = 0; lead.style.opacity = 0; notes[i].style.opacity = 0; noteLeads[i].style.opacity = 0; return; }
      const a = stage.toStage(el.children[2]), b = stage.toStage(el.children[3]);
      const py = a.y;
      pill.style.left = px(pillX); pill.style.top = px(py - 22);
      // 胶囊翻面：点亮 / 熄灭各翻一次
      const ff = Math.max(...hi.filter(o => o.i === i).map(o => Math.max(flipAmount(t, o.t0), flipAmount(t, o.t1))), 0);
      const on = !!hi.find(o => o.i === i && t >= o.t0 + 0.16 && t < o.t1 + 0.16);
      pill.classList.toggle('on', on);
      pill.style.transform = `perspective(400px) rotateX(${ff * 90}deg)`;
      pill.style.opacity = st.po;
      lead.setAttribute('x1', a.x + 8); lead.setAttribute('y1', py); lead.setAttribute('x2', pillX - 10); lead.setAttribute('y2', py);
      lead.setAttribute('stroke', on ? '#65AFE3' : '#5A5963');
      lead.style.opacity = st.po;
      // 左侧说明条
      const o = hi.find(o => o.i === i && o.note !== false);
      const k = o ? Math.min(clamp((t - o.t0 - 0.2) / 0.35), clamp((o.t1 - t) / 0.3)) : 0;
      const nx = Math.max(72, b.x - 330 - 70);
      notes[i].style.left = px(nx - (1 - k) * 20); notes[i].style.top = px(b.y - 42);
      notes[i].style.opacity = k * st.po;
      noteLeads[i].setAttribute('x1', nx + 330); noteLeads[i].setAttribute('y1', b.y); noteLeads[i].setAttribute('x2', b.x - 6); noteLeads[i].setAttribute('y2', b.y);
      noteLeads[i].style.opacity = k * st.po;
    });
  });
  return {
    root, pills,
    enter(t, dur = 1.5) {
      at(stage, st, { lo: 0 }, { lo: 1 }, t, 0.5, 'power1.out');
      at(stage, st, { spread: 0 }, { spread: 1 }, t + 0.25, dur, 'power3.inOut');
      at(stage, st, { po: 0 }, { po: 1 }, t + dur - 0.1, 0.5, 'power1.out');
      return this;
    },
    highlight(i, t0, t1, { note = true } = {}) { hi.push({ i, t0, t1, note }); return this; },
    collapse(t, dur = 0.9) {
      at(stage, st, { po: 1 }, { po: 0 }, t, 0.35, 'power1.in');
      at(stage, st, { spread: 1 }, { spread: 0 }, t + 0.1, dur, 'power3.inOut');
      return this;
    },
    pack(t, dur = 0.9) {
      at(stage, st, { bo: 0 }, { bo: 1 }, t, 0.25, 'none');
      at(stage, st, { lo: 1 }, { lo: 0 }, t + 0.2, 0.3, 'none');
      at(stage, st, { bh: 0 }, { bh: 1 }, t, dur, 'back.out(1.3)');
      return this;
    },
  };
}

/* =====================================================================
   7. 人物身后银白大字（backdrop 层，人物之下）
   ===================================================================== */
export function createBehindTitle(stage, { text, sub = '', maxW = 1460, size = 250, baseline = 480 } = {}) {
  const el = h('div', { class: 'dt-behind' }, `${sub ? `<div class="sub">${sub}</div>` : ''}<span class="bigt">${text}</span>`);
  stage.backdrop.appendChild(el);
  const big = el.querySelector('.bigt');
  big.style.fontSize = px(size); big.style.letterSpacing = px(-size * 0.032);
  const wNow = big.getBoundingClientRect().width / ((stage.el.getBoundingClientRect().width / 1920) || 1);
  const fs = wNow > maxW ? Math.floor(size * maxW / wNow) : size;  // 按字数自适应，左右留白充足
  big.style.fontSize = px(fs); big.style.letterSpacing = px(-fs * 0.032);
  el.style.top = px(baseline - fs * 1.05 - (sub ? 44 : 0));
  return {
    el, fontSize: fs,
    show(t0, t1) {
      at(stage, el, { opacity: 0, y: 40, filter: 'blur(10px)' }, { opacity: 1, y: 0, filter: 'blur(0px)' }, t0, 0.75, EASE.in);
      if (t1 != null) at(stage, el, { opacity: 1, y: 0 }, { opacity: 0, y: -20 }, t1, 0.45, EASE.out);
      return this;
    },
  };
}

/* =====================================================================
   8. 主角金沙黄大数字（落定 → 滚动 → 飞停角标）
   ===================================================================== */
export function createHeroNumber(stage, { x = 960, y = 500, value, unit = '', decimals = 0, kicker = '', size = 300 } = {}) {
  const el = h('div', { class: 'W dt-hero' }, `<span class="n">0</span><span class="u">${unit}</span>`);
  place(el, x, y); el.querySelector('.n').style.fontSize = px(size);
  stage.world.appendChild(el);
  const k = kicker ? h('div', { class: 'W dt-hero-k' }, kicker) : null;
  if (k) stage.world.appendChild(k);
  const num = el.querySelector('.n');
  num.textContent = (0).toFixed(decimals);
  stage.gsap.set(el, { xPercent: -50, yPercent: -50, transformOrigin: '50% 50%' });
  return {
    el,
    land(t, { count = 1.2 } = {}) {
      at(stage, el, { opacity: 0, scale: 1.35, filter: 'blur(14px)' }, { opacity: 1, scale: 1, filter: 'blur(0px)' }, t, 0.65, 'back.out(1.4)');
      countNumber(stage, num, { from: 0, to: value, t: t + 0.05, dur: count, decimals });
      return this;
    },
    /** 平滑缩小飞停到 (tx,ty)（数字中心的世界坐标），kicker 同步出现在其上方 */
    dock(t, { x: tx, y: ty, scale = 0.3, dur = 0.8 } = {}) {
      at(stage, el, { x: 0, y: 0, scale: 1 }, { x: tx - x, y: ty - y, scale }, t, dur, EASE.move);
      if (k) { place(k, tx - 150, ty - 92); fadeIn(stage, k, t + dur - 0.2, { y: 8, dur: 0.4 }); }
      return this;
    },
  };
}

/* =====================================================================
   9. 扁平哑光柱状排行（第一名海天蓝 / 金沙黄实心）
   ===================================================================== */
export function createBarRanking(stage, { x, y, w = 1400, kicker = 'RANKING', title, items, accent = 'sky', max } = {}) {
  const mx = max || Math.max(...items.map(i => i[1]));
  const el = h('div', { class: `W dt-flat dt-rank ${accent}`, style: { opacity: 0 } },
    `<div class="hd"><span class="k">${kicker}</span><span class="tt">${title}</span></div>
     <div class="rows">${items.map(([lb], i) => `<div class="r${i === 0 ? ' top' : ''}"><span class="no">${String(i + 1).padStart(2, '0')}</span><span class="lb">${lb}</span><span class="tr"><span class="bar"></span><span class="val">0</span></span></div>`).join('')}</div>`);
  place(el, x, y, w);
  stage.world.appendChild(el);
  const trackW = w - 100 - 58 - 330 - 36 - 150; // 右侧给数值留位
  const rows = [...el.querySelectorAll('.r')].map((r, i) => {
    const bar = r.querySelector('.bar'), val = r.querySelector('.val');
    const bw = Math.max(40, trackW * items[i][1] / mx);
    bar.style.width = px(bw);
    return { bar, val, bw, st: { s: 0 } };
  });
  stage.onRender(() => rows.forEach(r => { r.bar.style.transform = `scaleX(${Math.max(0, r.st.s)})`; r.val.style.left = px(r.bw * Math.max(0, r.st.s) + 18); }));
  return {
    el,
    enter(t) { fadeIn(stage, el, t, { y: 20, dur: 0.6 }); return this; },
    /** 柱子错开回弹生长 + 尾部等宽数字同步滚动 */
    grow(t, stagger = 0.14) {
      rows.forEach((r, i) => {
        at(stage, r.st, { s: 0 }, { s: 1 }, t + i * stagger, 0.9, 'back.out(1.25)');
        countNumber(stage, r.val, { from: 0, to: items[i][1], t: t + i * stagger, dur: 0.9, format: v => Math.round(v).toLocaleString('en-US') });
      });
      return this;
    },
  };
}

/* =====================================================================
   10. 规范速查小件：色块 / 标题 / 标注 / 实拍缩略框
   ===================================================================== */
export function createSwatchRow(stage, { x, y, items, gap = 18, w = 196 } = {}) {
  const els = items.map(([name, hex, border], i) => {
    const el = h('div', { class: 'W dt-sw' }, `<div class="c" style="background:${hex};${border ? `border:2px solid ${border}` : ''}"></div><div class="n">${name}</div><div class="x">${hex}</div>`);
    place(el, x + i * (w + gap), y, w); stage.world.appendChild(el); return el;
  });
  return { els, enter(t, stagger = 0.06) { els.forEach((el, i) => fadeIn(stage, el, t + i * stagger, { y: 14, dur: 0.45 })); return this; } };
}
export function createHeading(stage, { x, y, kicker, title } = {}) {
  const el = h('div', { class: 'W dt-head' }, `<div class="k">${kicker}</div><div class="tt">${title}</div>`);
  place(el, x, y); stage.world.appendChild(el);
  return { el, enter(t) { fadeIn(stage, el, t, { y: 12 }); return this; } };
}
export function createLabel(stage, { x, y, text } = {}) {
  const el = h('div', { class: 'W dt-label' }, text);
  place(el, x, y); stage.world.appendChild(el);
  return { el, enter(t) { fadeIn(stage, el, t, { y: 8, dur: 0.4 }); return this; } };
}
export function createShotFrame(stage, { x, y, w = 520, h: hh = 292, src = DEFAULT_ASSETS.shot, poster = DEFAULT_ASSETS.shotPoster } = {}) {
  const el = h('div', { class: 'W dt-shotframe' });
  if (/\.(mp4|webm|mov)(\?|$)/i.test(src || '')) {
    const v = document.createElement('video');
    v.className = 'mk-media';
    v.src = src;
    if (poster) v.poster = poster;
    v.muted = true; v.defaultMuted = true; v.loop = true; v.playsInline = true; v.preload = 'auto';
    v.setAttribute('muted', ''); v.setAttribute('loop', ''); v.setAttribute('playsinline', '');
    el.appendChild(v);
    stage.registerVideo(v);
  } else {
    el.style.backgroundImage = `url("${src}")`;
  }
  place(el, x, y, w, hh); stage.world.appendChild(el);
  return { el, enter(t) { fadeIn(stage, el, t, { y: 14 }); return this; } };
}

/* =====================================================================
   11. 左右双栏对称对比卡（传统做法 vs 官方方案 → 中轴汇聚优势胶囊）
   人物建议 'corner-center'：两卡分居两侧，人物在底部中轴，卡片底边与人物头顶错开。
   ===================================================================== */
export function createComparePair(stage, {
  x = 150, y = 170, w = 620, h: hh = 430, gap = 380,
  left = { tag: '传统做法', title: '浏览器模拟', items: ['页面一改就失效', '规则灰色地带', '账号容易被风控'] },
  right = { tag: '官方接口', title: '官方CLI方案', items: ['官方接口更稳定', '权限边界更清晰', '能力持续开放'] },
  pills = ['更合规', '功能更强'], linkY = 150,
} = {}) {
  const card = (side, d, cx) => {
    const el = h('div', { class: `W dt-flat dt-cmp ${side}`, style: { opacity: 0 } },
      `<div class="hd"><span class="dt-pill ${side === 'l' ? 'red' : 'sky'}">${d.tag}</span><span class="tt">${d.title}</span></div>
       <ul>${d.items.map(it => `<li><i>${side === 'l' ? '✕' : '✓'}</i><span>${it}</span></li>`).join('')}</ul>`);
    place(el, cx, y, w, hh); stage.world.appendChild(el); return el;
  };
  const L = card('l', left, x), R = card('r', right, x + w + gap);
  const hub = { x: x + w + gap / 2, y: y + linkY + 70 };
  const wl = createWire(stage, { d: sCurve(x + w, y + linkY, hub.x - 9, hub.y), tone: 'mute' });
  const wr = createWire(stage, { d: sCurve(x + w + gap, y + linkY, hub.x + 9, hub.y) });
  const dot = h('div', { class: 'W dt-cmp-hub', style: { opacity: 0 } }); place(dot, hub.x - 9, hub.y - 9); stage.world.appendChild(dot);
  const col = h('div', { class: 'W dt-cmp-pills' }); place(col, hub.x - 140, hub.y + 40, 280); stage.world.appendChild(col);
  const pEls = pills.map(p => { const el = h('div', { class: 'dt-pill sky', style: { opacity: 0 } }, p); col.appendChild(el); return el; });
  const lis = el => [...el.querySelectorAll('li')];
  return {
    left: L, right: R, hub,
    /** 左卡先入，右卡随后；条目逐条浮现 */
    enter(t, { gapT = 0.7, stagger = 0.16 } = {}) {
      [[L, t], [R, t + gapT]].forEach(([el, tt], k) => {
        fadeIn(stage, el, tt, { x: k ? 40 : -40, y: 0, dur: 0.6 });
        lis(el).forEach((li, i) => fadeIn(stage, li, tt + 0.35 + i * stagger, { x: k ? 16 : -16, y: 0, dur: 0.4 }));
      });
      return this;
    },
    /** 右卡激活：2px 海天蓝实线框（唯一焦点） */
    focus(t0, t1 = Infinity) { toggleClass(stage, R, 'focus', t0, t1); return this; },
    /** 两条短连线汇聚中轴 → 优势胶囊依次弹出 */
    link(t, stagger = 0.22) {
      wl.draw(t, 0.5); wr.draw(t, 0.5);
      at(stage, dot, { opacity: 0, scale: 0.3 }, { opacity: 1, scale: 1 }, t + 0.45, 0.3, 'back.out(2)');
      pEls.forEach((el, i) => at(stage, el, { opacity: 0, scale: 0.6, y: -10 }, { opacity: 1, scale: 1, y: 0 }, t + 0.65 + i * stagger, 0.42, 'back.out(1.9)'));
      return this;
    },
  };
}

/* =====================================================================
   12. 概念词阵 / 全景矩阵循环高亮（每行：暗胶囊类名 + 等宽词卡）
   ===================================================================== */
export const MATRIX_ROWS = [
  ['文字', ['对话问答', '长文写作', '翻译润色', '提示词']],
  ['图像', ['文生图', '图生图', '抠图修复', '风格迁移']],
  ['视频', ['文生视频', '数字人', '自动剪辑', '字幕生成']],
  ['音频', ['语音克隆', 'AI配音', '音乐生成', '语音转写']],
];
export function createConceptMatrix(stage, { x, y, rows = MATRIX_ROWS, cardW = 250, cardH = 92, gap = 22, labelW = 170 } = {}) {
  const R = rows.map(([cat, words], r) => {
    const yy = y + r * (cardH + gap);
    const lab = h('div', { class: 'W dt-mx-cat', style: { opacity: 0 } }, cat);
    place(lab, x, yy, labelW, cardH); stage.world.appendChild(lab);
    const cards = words.map((wd, c) => {
      const el = h('div', { class: 'W dt-flat dt-mx-card', style: { opacity: 0 } }, wd);
      place(el, x + labelW + gap + c * (cardW + gap), yy, cardW, cardH); stage.world.appendChild(el); return el;
    });
    return { lab, cards, all: [lab, ...cards] };
  });
  const W = labelW + gap + rows[0][1].length * (cardW + gap) - gap, H = rows.length * (cardH + gap) - gap;
  let cyc = null;
  const win = (t, s, e, f = 0.22) => clamp((t - s) / f) * clamp((e + f - t) / f);
  stage.onRender(t => {
    if (!cyc) return;
    const inC = clamp((t - cyc.t0 + 0.3) / 0.3) * clamp((cyc.until + 0.3 - t) / 0.3);
    R.forEach((row, r) => {
      let lit = 0;
      cyc.segs.forEach(sg => { if (sg.r === r) lit = Math.max(lit, win(t, sg.s, sg.e)); });
      // 降亮度而不是降透明度：防止背景水印透出
      const b = 1 - inC * (1 - lit) * 0.52;
      row.all.forEach(el => { el.style.filter = b > 0.999 ? '' : `brightness(${b.toFixed(3)})`; });
      const on = inC > 0.5 && lit > 0.5;
      row.cards.forEach(el => el.classList.toggle('focus', on));
      row.lab.classList.toggle('on', on);
    });
  });
  return {
    rows: R, center: { x: x + W / 2, y: y + H / 2 }, width: W, height: H,
    /** 逐行入场：类名先出，词卡错开 */
    enter(t, stagger = 0.12) {
      R.forEach((row, r) => {
        fadeIn(stage, row.lab, t + r * stagger, { x: -20, y: 0, dur: 0.45 });
        row.cards.forEach((el, c) => fadeIn(stage, el, t + r * stagger + 0.08 + c * 0.06, { y: 14, dur: 0.45 }));
      });
      return this;
    },
    /** 循环轮流点亮：每 step 秒换一行，until 后全部恢复 */
    cycle({ t0, step = 1.2, until, order = R.map((_, i) => i) }) {
      const segs = [];
      for (let k = 0; t0 + k * step < until - 1e-6; k++) segs.push({ r: order[k % order.length], s: t0 + k * step, e: Math.min(until, t0 + (k + 1) * step) });
      cyc = { t0, until, segs };
      return this;
    },
  };
}

/* =====================================================================
   13. 拆解 → 单点聚焦清场（母题卡 → XMind 分支 4 卡 → 主角居中 → 细项展开）
   ===================================================================== */
export function createFocusSplit(stage, {
  x = 960, y = 150, root = '短视频全流程', items = ['选题调研', '脚本结构', '口播包装', '复盘迭代'], focus = 2,
  details = ['2.5D动效组件', '双语字幕标词', '音效克制点缀'], cardW = 300, cardH = 120, gap = 44, rowY = 420,
  focusTo = { x: 960, y: 300 }, detailY = 560, detailW = 330, tone = 'sand',
} = {}) {
  const rootEl = h('div', { class: 'W dt-flat lv2 dt-split-root', style: { opacity: 0 } }, `<span class="k">ROOT</span>${root}`);
  const rw = 420, rh = 104;
  place(rootEl, x - rw / 2, y, rw, rh); stage.world.appendChild(rootEl);
  const n = items.length, total = n * cardW + (n - 1) * gap, x0 = x - total / 2;
  const kids = items.map((it, i) => {
    const el = h('div', { class: 'W dt-flat dt-split-card', style: { opacity: 0 } }, `<span class="no">${String(i + 1).padStart(2, '0')}</span>${it}`);
    place(el, x0 + i * (cardW + gap), rowY, cardW, cardH); stage.world.appendChild(el); return el;
  });
  const branches = items.map((_, i) => createWire(stage, { d: vCurve(x, y + rh, x0 + i * (cardW + gap) + cardW / 2, rowY), tone: i === focus ? 'sky' : 'mute' }));
  const fx = x0 + focus * (cardW + gap) + cardW / 2, fy = rowY + cardH / 2;
  const fScale = 1.12, fBottom = focusTo.y + cardH * fScale / 2;
  const dn = details.length, dTotal = dn * detailW + (dn - 1) * 36, dx0 = focusTo.x - dTotal / 2;
  const subs = details.map((d, i) => {
    const el = h('div', { class: 'W dt-flat lv2 dt-split-sub', style: { opacity: 0 } }, `<i></i>${d}`);
    place(el, dx0 + i * (detailW + 36), detailY, detailW, 84); stage.world.appendChild(el); return el;
  });
  const subWires = details.map((_, i) => createWire(stage, { d: vCurve(focusTo.x, fBottom, dx0 + i * (detailW + 36) + detailW / 2, detailY), tone: 'mute' }));
  return {
    root: rootEl, cards: kids, subs,
    enter(t) {
      fadeIn(stage, rootEl, t, { y: -16 });
      branches.forEach((b, i) => b.draw(t + 0.4 + i * 0.08, 0.55));
      kids.forEach((el, i) => fadeIn(stage, el, t + 0.75 + i * 0.1, { y: 16, dur: 0.5 }));
      return this;
    },
    /** 主角亮框 → 其余卡、母题与分支淡出 → 主角平滑移到视觉中心 */
    spotlight(t, { dur = 0.9 } = {}) {
      toggleClass(stage, kids[focus], tone === 'sand' ? 'focus-sand' : 'focus', t);
      const out = t + 0.35;
      kids.forEach((el, i) => { if (i !== focus) fadeOut(stage, el, out, { y: 10, dur: 0.4 }); });
      fadeOut(stage, rootEl, out, { y: -10, dur: 0.4 });
      branches.forEach(b => at(stage, b.path, { opacity: 1 }, { opacity: 0 }, out, 0.35, 'power1.in'));
      at(stage, kids[focus], { x: 0, y: 0, scale: 1 }, { x: focusTo.x - fx, y: focusTo.y - fy, scale: fScale }, out + 0.2, dur, EASE.move);
      this.settled = out + 0.2 + dur;
      return this;
    },
    /** 主角下方展开细项子卡（XMind 细分支） */
    expand(t, stagger = 0.14) {
      subWires.forEach((w, i) => w.draw(t + i * stagger, 0.5));
      subs.forEach((el, i) => fadeIn(stage, el, t + 0.3 + i * stagger, { y: 14, dur: 0.45 }));
      return this;
    },
  };
}

/* =====================================================================
   14. 评论 / 私信消息流 → 放大高频问题 → AI 自动起草回复
   ===================================================================== */
export const CHAT_ITEMS = [
  { name: '小鹿同学', time: '2小时前', text: '讲得很清楚，已经跟着做完第一步了' },
  { name: '阿明', time: '1小时前', text: '求一个完整的工作流模板' },
  { name: '学AI的猫', time: '45分钟前', text: '这个能用在小红书吗？' },
  { name: '路过的设计师', time: '12分钟前', text: '这个怎么配置？', hot: true, tag: '高频问题', count: '70条同类评论' },
];
export function createChatFeed(stage, {
  x, y, w = 860, items = CHAT_ITEMS, itemH = 104, gap = 20, replyIndent = 120, replyW = 760, replyH = 190, replyGap = 52,
  reply = { title: 'AI自动起草回复', text: '可以的！先在设置里打开开发者模式，再按置顶评论里的三步教程配置，大约5分钟就能跑起来～', tag: '✓ 待你确认' },
} = {}) {
  const els = items.map((it, i) => {
    const el = h('div', { class: `W dt-flat dt-msg${it.hot ? ' hot' : ''}`, style: { opacity: 0 } },
      `<div class="av" style="background:${['#3d4f5d', '#4a4433', '#35454a', '#4b3a40'][i % 4]}">${Array.from(it.name)[0]}</div>
       <div class="mb"><div class="nm">${it.name}<small>${it.time || ''}</small>${it.tag ? `<span class="dt-pill red">${it.tag}</span>` : ''}</div><div class="tx">${it.text}</div></div>
       ${it.count ? `<span class="dt-pill red-soft cnt">${it.count}</span>` : ''}`);
    place(el, x, y + i * (itemH + gap), w, itemH); stage.world.appendChild(el); return el;
  });
  const hi = Math.max(0, items.findIndex(it => it.hot)), hot = els[hi];
  const hb = y + hi * (itemH + gap) + itemH;
  const ry = Math.max(hb, y + items.length * (itemH + gap) - gap) + replyGap, rx = x + replyIndent;
  const lx = x + 52;
  const wire = createWire(stage, { d: `M${lx},${hb} L${lx},${ry + replyH / 2 - 26} Q${lx},${ry + replyH / 2} ${lx + 26},${ry + replyH / 2} L${rx},${ry + replyH / 2}` });
  const rep = h('div', { class: 'W dt-flat dt-reply', style: { opacity: 0 } },
    `<div class="hd"><i></i>${reply.title}<span class="dr">草稿</span></div><div class="tx"><span class="typed"></span><span class="cur"></span></div>
     <span class="dt-pill sea ok" style="opacity:0">${reply.tag}</span>`);
  place(rep, rx, ry, replyW, replyH); stage.world.appendChild(rep);
  const typed = rep.querySelector('.typed'), cur = rep.querySelector('.cur'), okTag = rep.querySelector('.ok');
  return {
    items: els, hot, reply: rep,
    hotCenter: { x: x + w / 2, y: hb - itemH / 2 }, replyCenter: { x: rx + replyW / 2, y: ry + replyH / 2 },
    enter(t, stagger = 0.35) { els.forEach((el, i) => fadeIn(stage, el, t + i * stagger, { x: -46, y: 0, dur: 0.55 })); return this; },
    /** 高亮核心评论（亮框 + 轻放大），其余压暗（降亮度，不降透明度） */
    spotlight(t, t1 = Infinity) {
      toggleClass(stage, hot, 'focus', t, t1);
      at(stage, hot, { scale: 1 }, { scale: 1.04 }, t, 0.5, EASE.move);
      els.forEach((el, i) => { if (i !== hi) at(stage, el, { filter: 'brightness(1)' }, { filter: 'brightness(0.45)' }, t, 0.5, 'power1.inOut'); });
      return this;
    },
    /** 海天蓝短连线 → 起草卡 → 逐字打字 → 浅海青「待你确认」 */
    draft(t, dur = 2.4) {
      wire.draw(t, 0.55);
      fadeIn(stage, rep, t + 0.4, { y: 16, dur: 0.5 });
      typeText(stage, typed, reply.text, t + 0.8, dur, { caret: cur });
      at(stage, okTag, { opacity: 0, scale: 0.6 }, { opacity: 1, scale: 1 }, t + 0.9 + dur, 0.4, 'back.out(2)');
      return this;
    },
  };
}

/* =====================================================================
   15. 垂直时间轴 / 演进清单（导轨逐段点亮 + 右侧时间卡）
   ===================================================================== */
export const TIMELINE_ITEMS = [
  ['2023', '大模型开放API', '开发者先用上'],
  ['2024', '智能体平台兴起', '插件与工作流编排'],
  ['2025', 'MCP协议普及', '工具调用有了统一接口'],
  ['2026', '内容平台官方CLI', '个人创作者也能直接接入', '最新'],
];
export function createVerticalTimeline(stage, { x, y, head = '演进 · AI能力开放节点', items = TIMELINE_ITEMS, gap = 190, top = 130, cardW = 620, cardH = 132, cardDx = 64 } = {}) {
  const headEl = h('div', { class: 'W dt-pill dark dt-vt-head', style: { opacity: 0 } }, `<i></i>${head}`);
  place(headEl, x - 26, y); stage.world.appendChild(headEl);
  const y0 = y + 76, ys = items.map((_, i) => y + top + i * gap), yEnd = ys[ys.length - 1];
  const base = createWire(stage, { d: `M${x},${y0} L${x},${yEnd}`, tone: 'track', width: 3 });
  const on = createWire(stage, { d: `M${x},${y0} L${x},${yEnd}`, tone: 'sky', width: 4 });
  const L = yEnd - y0; on.path.style.strokeDasharray = `${L} ${L}`; on.path.style.strokeDashoffset = L;
  const nodes = ys.map(yy => { const el = h('div', { class: 'W dt-node dt-vt-node', style: { opacity: 0 } }, '<span>✓</span>'); place(el, x - 15, yy - 15); stage.world.appendChild(el); return el; });
  const stubs = createWire(stage, { d: ys.map(yy => `M${x + 18},${yy} L${x + cardDx},${yy}`).join(' '), tone: 'track', width: 2.5 });
  const cards = items.map(([yr, tt, ds, tag], i) => {
    const el = h('div', { class: 'W dt-flat dt-vt-card', style: { opacity: 0 } },
      `<div class="yr">${yr}</div><div class="bd"><div class="tt">${tt}</div><div class="ds">${ds}</div></div>${tag ? `<span class="dt-pill sand tg" style="opacity:0">${tag}</span>` : ''}`);
    place(el, x + cardDx, ys[i] - cardH / 2, cardW, cardH); stage.world.appendChild(el); return el;
  });
  const st = { p: 0 };
  let reach = [];
  stage.onRender(t => {
    on.path.style.strokeDashoffset = L * (1 - st.p);
    nodes.forEach((el, i) => el.classList.toggle('on', reach.length > 0 && t >= reach[i]));
    cards.forEach((el, i) => el.classList.toggle('done', reach.length > 0 && t >= reach[i]));
  });
  return {
    head: headEl, nodes, cards, nodeY: ys,
    enter(t) {
      fadeIn(stage, headEl, t, { y: -12 });
      base.draw(t + 0.2, 0.8); stubs.draw(t + 0.7, 0.4);
      nodes.forEach((el, i) => at(stage, el, { opacity: 0, scale: 0.4 }, { opacity: 1, scale: 1 }, t + 0.4 + i * 0.12, 0.35, 'back.out(2)'));
      return this;
    },
    /** 进度线逐段下行：到站点亮节点、挂出时间卡；末站亮 2px 海天蓝框 + 金沙黄标签 */
    run(t0, { step = 1.4, move = 0.8 } = {}) {
      const frac = i => (ys[i] - y0) / L;
      at(stage, st, { p: 0 }, { p: frac(0) }, t0 - 0.4, 0.4, EASE.line);
      reach = ys.map((_, i) => i === 0 ? t0 : t0 + (i - 1) * step + move);
      for (let i = 1; i < ys.length; i++) at(stage, st, { p: frac(i - 1) }, { p: frac(i) }, t0 + (i - 1) * step, move, EASE.line);
      cards.forEach((el, i) => fadeIn(stage, el, reach[i] - 0.15, { x: 28, y: 0, dur: 0.5 }));
      const last = cards.length - 1, tag = cards[last].querySelector('.tg');
      toggleClass(stage, cards[last], 'focus', reach[last] + 0.25);
      if (tag) at(stage, tag, { opacity: 0, scale: 0.6 }, { opacity: 1, scale: 1 }, reach[last] + 0.35, 0.4, 'back.out(2)');
      this.reach = reach;
      return this;
    },
  };
}

/* =====================================================================
   16. 趋势折线图 + 拐点标注（扁平面板 + 共面 SVG）
   ===================================================================== */
export function createTrendChart(stage, {
  x, y, w = 1240, h: hh = 640, kicker = 'TREND · 周产出', title = 'AI工作流 vs 人工流程',
  labels = ['W1', 'W2', 'W3', 'W4', 'W5', 'W6', 'W7', 'W8'],
  base = [10, 11, 11, 12, 12, 13, 13, 14], main = [10, 12, 15, 19, 26, 38, 46, 53],
  baseName = '人工流程', mainName = 'AI工作流', unit = '条/周', max = 60,
  knee = { i: 5, label: '×3.8 效率拐点' },
} = {}) {
  const pad = { l: 96, r: 190, t: 150, b: 80 };
  const pw = w - pad.l - pad.r, ph = hh - pad.t - pad.b;
  const X = i => pad.l + pw * i / (labels.length - 1), Y = v => pad.t + ph * (1 - v / max);
  const line = arr => arr.map((v, i) => `${i ? 'L' : 'M'}${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join(' ');
  const gid = 'dtg' + Math.random().toString(36).slice(2, 7);
  const grid = [0, 1, 2, 3, 4].map(k => `<line x1="${pad.l}" x2="${pad.l + pw}" y1="${pad.t + ph * k / 4}" y2="${pad.t + ph * k / 4}" stroke="#3A3940" stroke-width="1.5" stroke-dasharray="6 8"/><text x="${pad.l - 18}" y="${pad.t + ph * k / 4 + 7}" text-anchor="end">${Math.round(max * (1 - k / 4))}</text>`).join('');
  const xl = labels.map((lb, i) => `<text x="${X(i)}" y="${pad.t + ph + 44}" text-anchor="middle">${lb}</text>`).join('');
  const el = h('div', { class: 'W dt-flat dt-trend', style: { opacity: 0 } },
    `<div class="hd"><span class="k">${kicker}</span><span class="tt">${title}</span>
       <span class="lg"><i class="m"></i>${mainName}<i class="b"></i>${baseName}</span></div>
     <svg width="${w}" height="${hh}" viewBox="0 0 ${w} ${hh}">
       <defs><linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#65AFE3" stop-opacity=".24"/><stop offset="1" stop-color="#65AFE3" stop-opacity="0"/></linearGradient>
         <clipPath id="${gid}c"><rect x="0" y="0" width="0" height="${hh}"/></clipPath></defs>
       <g class="ax">${grid}${xl}</g>
       <path class="area" d="${line(main)} L${X(main.length - 1)},${pad.t + ph} L${X(0)},${pad.t + ph} Z" fill="url(#${gid})" clip-path="url(#${gid}c)"/>
       <path class="bl" d="${line(base)}" fill="none" stroke="#6E6D75" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>
       <path class="ml" d="${line(main)}" fill="none" stroke="#65AFE3" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
       <line class="kl" x1="${X(knee.i)}" x2="${X(knee.i)}" y1="${Y(main[knee.i])}" y2="${pad.t + ph}" stroke="#F4BD36" stroke-width="2.5" stroke-dasharray="7 7"/>
       <circle class="kd" cx="${X(knee.i)}" cy="${Y(main[knee.i])}" r="11" fill="#F4BD36" stroke="#2A292F" stroke-width="4"/>
     </svg>
     <span class="dt-pill sand knee">${knee.label}</span>
     <span class="tip"><b class="n">0</b><small>${unit}</small></span>
     <span class="bt">${baseName}</span>`);
  place(el, x, y, w, hh); stage.world.appendChild(el);
  const q = s => el.querySelector(s);
  const ml = q('.ml'), bl = q('.bl'), clipR = q('clipPath rect'), tip = q('.tip'), num = q('.tip .n'), kneePill = q('.knee'), bt = q('.bt');
  const kl = q('.kl'), kd = q('.kd');
  const pill = { x: X(knee.i), y: Y(main[knee.i]) };
  Object.assign(kneePill.style, { left: px(pill.x), top: px(pill.y - 74) });
  Object.assign(bt.style, { left: px(X(base.length - 1) + 22), top: px(Y(base[base.length - 1]) - 16) });
  num.style.display = 'inline-block'; num.textContent = String(Math.max(...main)); num.style.minWidth = px(num.offsetWidth || 60); num.textContent = '0';
  let Lm = 1; try { Lm = ml.getTotalLength(); } catch (e) {}
  ml.style.strokeDasharray = `${Lm} ${Lm}`;
  const st = { p: 0 }, kn = { k: 0 };
  const valAt = px_ => { const f = clamp((px_ - pad.l) / pw) * (main.length - 1), i = Math.min(main.length - 2, Math.floor(f)); return main[i] + (main[i + 1] - main[i]) * (f - i); };
  stage.onRender(() => {
    ml.style.strokeDashoffset = Lm * (1 - st.p);
    const pt = ml.getPointAtLength(st.p * Lm);
    clipR.setAttribute('width', Math.max(0, pt.x));
    tip.style.left = px(pt.x + 20); tip.style.top = px(pt.y - 22);
    tip.style.opacity = st.p > 0.02 ? 1 : 0;
    num.textContent = Math.round(valAt(pt.x));
    kl.style.opacity = kn.k; kd.style.opacity = kn.k; kd.setAttribute('r', 11 * (0.4 + 0.6 * kn.k));
  });
  return {
    el, knee: { x: x + pill.x, y: y + pill.y }, center: { x: x + w / 2, y: y + hh / 2 },
    enter(t) { fadeIn(stage, el, t, { y: 20, dur: 0.6 }); return this; },
    /** 基线先出 → 主曲线 drawPath 生长（下方柔渐变同步展开，尾部等宽数字跟随）→ 越过拐点弹出金沙黄标注 */
    draw(t, dur = 3.2) {
      drawPath(stage, bl, t, 0.8);
      at(stage, bt, { opacity: 0 }, { opacity: 1 }, t + 0.7, 0.3, 'power1.out');
      at(stage, st, { p: 0 }, { p: 1 }, t + 0.6, dur, 'power1.inOut');
      // 拐点到达时刻：按 x 比例估算（曲线近似单调右行）
      const tk = t + 0.6 + dur * (knee.i / (main.length - 1)) * 1.02;
      at(stage, kn, { k: 0 }, { k: 1 }, tk, 0.35, 'back.out(2)');
      at(stage, kneePill, { opacity: 0, scale: 0.6, y: 10 }, { opacity: 1, scale: 1, y: 0 }, tk + 0.2, 0.45, 'back.out(1.9)');
      this.kneeAt = tk;
      return this;
    },
  };
}

/* =====================================================================
   17. 截图聚焦推近 + 亮框框选（纯代码绘制的暗色数据工作台，示例数据）
   ===================================================================== */
const DASH_KPIS = [['近30天播放', '126.4', '万', '▲ 18.2%'], ['互动率', '7.8', '%', '▲ 1.2%'], ['净涨粉', '3,218', '', '▲ 24.5%'], ['平均完播率', '62.4', '%', '▲ 9.6%']];
const DASH_ROWS = [['AI工作流实测 · 第12期', '28.6万', '1.9万', '1,286', '68%'], ['普通人怎么学AI', '41.2万', '3.4万', '2,051', '64%'], ['一句指令跑通全流程', '19.8万', '1.2万', '932', '61%'], ['评论区自动回复', '12.4万', '8,640', '754', '57%'], ['官方CLI上手教程', '9.7万', '6,120', '518', '55%']];
export function createFocusFrame(stage, { x, y, w = 1500, h: hh = 760, focusKpi = 3, target = `.kpi:nth-child(${focusKpi + 1})`, label = '完播率高于同类均值', kpis = DASH_KPIS, rows = DASH_ROWS } = {}) {
  const spark = i => `<svg viewBox="0 0 120 36" width="120" height="36"><path d="${['M0 30 L20 26 L40 28 L60 18 L80 20 L100 10 L120 6', 'M0 28 L20 24 L40 25 L60 16 L80 12 L100 9 L120 4', 'M0 22 L20 24 L40 20 L60 21 L80 16 L100 17 L120 13', 'M0 32 L20 28 L40 22 L60 24 L80 14 L100 12 L120 5'][i % 4]}" fill="none" stroke="${i === focusKpi ? '#65AFE3' : '#5A5963'}" stroke-width="3" stroke-linecap="round"/></svg>`;
  const el = h('div', { class: 'W dt-dash', style: { opacity: 0 } },
    `<div class="nav"><i class="logo"></i><b>创作者数据中心</b><span class="tab on">数据总览</span><span class="tab">作品分析</span><span class="tab">粉丝画像</span><span class="tab">评论管理</span>
       <div class="search">${icon('search', '#7E7D86', 2.2).replace('<svg ', '<svg width="20" height="20" ')}搜索作品 / 话题</div><i class="me"></i></div>
     <div class="sub"><span>数据概览</span><em>近30天 · 示例数据</em></div>
     <div class="kpis">${kpis.map(([l, v, u, d], i) => `<div class="kpi"><div class="l">${l}</div><div class="v">${v}<small>${u}</small></div><div class="d">${d}</div>${spark(i)}</div>`).join('')}</div>
     <div class="tbl"><div class="th"><span>作品</span><span>播放</span><span>点赞</span><span>评论</span><span>完播率</span></div>
       ${rows.map(r => `<div class="tr"><span><i></i>${r[0]}</span><span>${r[1]}</span><span>${r[2]}</span><span>${r[3]}</span><span>${r[4]}</span></div>`).join('')}</div>`);
  place(el, x, y, w, hh); stage.world.appendChild(el);
  const frame = h('div', { class: 'W dt-focusbox', style: { opacity: 0 } });
  const call = h('div', { class: 'W dt-pill sky dt-callout', style: { opacity: 0 } }, label);
  const lead = svg('path', { stroke: '#65AFE3', 'stroke-width': 3, fill: 'none' });
  stage.world.appendChild(frame); stage.world.appendChild(call); stage.wires.appendChild(lead);
  const rectOf = node => { let l = 0, tp = 0, n = node; while (n && n !== el) { l += n.offsetLeft; tp += n.offsetTop; n = n.offsetParent; } return { x: x + l, y: y + tp, w: node.offsetWidth, h: node.offsetHeight }; };
  return {
    el, frame, callout: call, center: { x: x + w / 2, y: y + hh / 2 },
    enter(t) { fadeIn(stage, el, t, { y: 24, dur: 0.6 }); return this; },
    /** 亮框严格与目标共享中心；右侧短引线 + 数据解读胶囊。框选区域中心写入 this.focusPoint */
    focus(t, { pad = 12, sel = target } = {}) {
      const r = rectOf(el.querySelector(sel));
      const fr = { x: r.x - pad, y: r.y - pad, w: r.w + pad * 2, h: r.h + pad * 2 };
      place(frame, fr.x, fr.y, fr.w, fr.h);
      // 解读胶囊放在框右侧；目标建议选最右列，使胶囊落在界面外的空白处、不压住相邻卡片
      const cy = fr.y + fr.h / 2, lx = fr.x + fr.w;
      lead.setAttribute('d', `M${lx + 4},${cy} L${lx + 64},${cy}`);
      place(call, lx + 64, cy - 27);
      at(stage, frame, { opacity: 0, scale: 1.08 }, { opacity: 1, scale: 1 }, t, 0.45, EASE.in);
      drawPath(stage, lead, t + 0.35, 0.3);
      at(stage, call, { opacity: 0, x: -12 }, { opacity: 1, x: 0 }, t + 0.55, 0.4, EASE.in);
      this.focusRect = fr; this.focusPoint = { x: fr.x + fr.w / 2, y: cy };
      return this;
    },
  };
}

/* =====================================================================
   18. 环形占比 + 点阵比例图（同屏双卡）
   ===================================================================== */
export function createRatioPanel(stage, {
  x, y, value = 78, ringTitle = 'AI辅助创作占比', cols = 10, rows = 5, on = 39,
  dotTitle = '每50位创作者里', dotCaption = '位已在用AI工作流', ringW = 540, dotW = 720, hh = 540, gap = 40,
} = {}) {
  const R = 150, C = 2 * Math.PI * R;
  const ring = h('div', { class: 'W dt-flat dt-ring', style: { opacity: 0 } },
    `<div class="k">${ringTitle}</div>
     <svg width="360" height="360" viewBox="0 0 360 360"><circle cx="180" cy="180" r="${R}" fill="none" stroke="#38373F" stroke-width="28"/>
       <circle class="pg" cx="180" cy="180" r="${R}" fill="none" stroke="#65AFE3" stroke-width="28" stroke-linecap="round" transform="rotate(-90 180 180)" stroke-dasharray="${C} ${C}" stroke-dashoffset="${C}"/></svg>
     <div class="c"><div class="nw"><span class="n">0</span><small>%</small></div></div>`);
  place(ring, x, y, ringW, hh); stage.world.appendChild(ring);
  const dots = h('div', { class: 'W dt-flat dt-dots', style: { opacity: 0 } },
    `<div class="k">${dotTitle}</div><div class="g" style="grid-template-columns:repeat(${cols},36px)">${'<i></i>'.repeat(cols * rows)}</div>
     <div class="cap"><span class="n">0</span>${dotCaption}<em>/ ${cols * rows}</em></div>`);
  place(dots, x + ringW + gap, y, dotW, hh); stage.world.appendChild(dots);
  const pg = ring.querySelector('.pg'), rn = ring.querySelector('.n'), dn = dots.querySelector('.n'), ds = [...dots.querySelectorAll('.g i')];
  const st = { p: 0 };
  let dotT = null;
  stage.onRender(t => {
    pg.style.strokeDashoffset = C * (1 - st.p * value / 100);
    if (!dotT) return;
    ds.forEach((d, i) => {
      const ti = dotT.t + i * dotT.dur / on;
      const lit = i < on && t >= ti;
      d.classList.toggle('on', lit);
      const u = lit ? clamp((t - ti) / 0.25) : 1;
      d.style.transform = lit && u < 1 ? `scale(${1 + 0.35 * Math.sin(u * Math.PI)})` : '';
    });
  });
  return {
    ring, dots,
    enter(t) { fadeIn(stage, ring, t, { y: 20 }); fadeIn(stage, dots, t + 0.15, { y: 20 }); return this; },
    /** 环形 stroke-dashoffset 增长 + 中心金沙黄等宽数字同步滚动 */
    fill(t, dur = 1.8) {
      at(stage, st, { p: 0 }, { p: 1 }, t, dur, 'power2.out');
      countNumber(stage, rn, { from: 0, to: value, t, dur, ease: 'power2.out' });
      return this;
    },
    /** 点阵按节奏逐枚点亮 on 枚 */
    light(t, dur = 2.4) {
      dotT = { t, dur };
      countNumber(stage, dn, { from: 0, to: on, t, dur: dur + dur / on, ease: 'none' });
      return this;
    },
  };
}
