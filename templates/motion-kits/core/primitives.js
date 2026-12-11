/* =====================================================================
   motion-kits · core/primitives.js
   风格无关的动画原语。全部绑定 stage 主时间轴，支持任意 seek。
   ===================================================================== */
import { at } from './engine.js';

const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));

/** 规范缓动：入场利落减速 / 退场加速 / 镜头与位移平滑 / 轻回弹 */
export const EASE = { in: 'power3.out', out: 'power2.in', move: 'power3.inOut', pop: 'back.out(1.8)', line: 'power2.inOut' };

/** 小工具：创建 HTML / SVG 元素 */
export function h(tag, attrs = {}, html = '') {
  const n = document.createElement(tag);
  for (const k in attrs) {
    if (k === 'style' && typeof attrs[k] === 'object') Object.assign(n.style, attrs[k]);
    else n.setAttribute(k, attrs[k]);
  }
  if (html) n.innerHTML = html;
  return n;
}
export function svg(tag, attrs = {}) {
  const n = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const k in attrs) n.setAttribute(k, attrs[k]);
  return n;
}

/** 规范入场：透明 + 轻位移 → 落定（power3.out） */
export function fadeIn(stage, el, t, { dur = 0.55, x = 0, y = 18, scale = 1, ease = EASE.in } = {}) {
  return at(stage, el, { opacity: 0, x, y, scale }, { opacity: 1, x: 0, y: 0, scale: 1 }, t, dur, ease);
}
/** 规范退场：加速淡出（power2.in） */
export function fadeOut(stage, el, t, { dur = 0.4, x = 0, y = 0, ease = EASE.out } = {}) {
  return at(stage, el, { opacity: 1, x: 0, y: 0 }, { opacity: 0, x, y }, t, dur, ease);
}

/** 区间类名开关（焦点框、已完成态等），纯时间函数 */
export function toggleClass(stage, el, cls, t0, t1 = Infinity) {
  stage.onRender(t => el.classList.toggle(cls, t >= t0 && t < t1));
}

/** SVG 路径描线生长（stroke-dash），可 seek */
export function drawPath(stage, path, t, dur, { from = 0, to = 1, ease = EASE.line } = {}) {
  let L; try { L = path.getTotalLength(); } catch (e) { L = 2000; }
  if (!path.__mk) {
    path.__mk = { p: 0 };
    path.style.strokeDasharray = `${L} ${L}`;
    path.style.strokeDashoffset = L;
    stage.onRender(() => { path.style.strokeDashoffset = L * (1 - path.__mk.p); });
  }
  return at(stage, path.__mk, { p: from }, { p: to }, t, dur, ease);
}

/**
 * 元素沿 SVG 路径滑行：path.getPointAtLength 精确取点，绑定主时间轴。
 * 元素与路径需处于同一坐标系（世界画布内 .W 元素 + 画布 SVG）。
 * hold：到达后停留秒数（之后隐藏）；Infinity 表示一直停在终点。
 */
export function glideAlongPath(stage, el, path, t, dur, { from = 0, to = 1, ease = EASE.line, hold = 0, fade = 0.15 } = {}) {
  const st = { p: from };
  let L; try { L = path.getTotalLength(); } catch (e) { L = 1; }
  at(stage, st, { p: from }, { p: to }, t, dur, ease);
  stage.onRender(tt => {
    const pt = path.getPointAtLength(clamp(st.p) * L);
    el.style.transform = `translate(${pt.x}px,${pt.y}px) translate(-50%,-50%)`;
    const a = clamp((tt - t) / fade), b = hold === Infinity ? 1 : clamp((t + dur + hold + fade - tt) / fade);
    el.style.opacity = Math.min(a, b);
  });
  return st;
}

/** 逐字打字（含中文），dur 内匀速打完 */
export function typeText(stage, el, text, t, dur, { caret = null, blink = 2.2 } = {}) {
  const st = { k: 0 };
  at(stage, st, { k: 0 }, { k: 1 }, t, dur, 'none');
  const chars = Array.from(text);
  stage.onRender(tt => {
    el.textContent = chars.slice(0, Math.round(st.k * chars.length)).join('');
    if (caret) caret.style.opacity = (st.k > 0 && st.k < 1) ? 1 : ((Math.floor(tt * blink) % 2) ? 0 : 1);
  });
  return st;
}

/**
 * 数字滚动：tabular-nums + 固定宽度容器防左右抖动。
 * format(v) 可自定义（如千分位）；decimals 小数位。
 */
export function countNumber(stage, el, { from = 0, to, t, dur = 1.2, decimals = 0, ease = 'power2.out', format } = {}) {
  const st = { v: from };
  el.style.fontVariantNumeric = 'tabular-nums';
  const fmt = format || (v => v.toFixed(decimals));
  if (!el.style.minWidth) {
    // 定宽 = 终值的实测宽度（layout px，不受展厅缩放影响）；测不到时按字符数估算
    el.style.display = 'inline-block';
    el.textContent = fmt(Math.abs(to) >= Math.abs(from) ? to : from);
    const w = el.offsetWidth;
    el.style.minWidth = w ? `${w}px` : `${Math.max(fmt(from).length, fmt(to).length) * 0.62}em`;
    el.textContent = fmt(from);
  }
  at(stage, st, { v: from }, { v: to }, t, dur, ease);
  stage.onRender(() => { el.textContent = fmt(st.v); });
  return st;
}

/** 0→1→0 的翻转进度（翻牌 / 胶囊翻面），纯时间函数，返回 0..1 的"翻到一半"程度 */
export function flipAmount(t, t0, dur = 0.32) {
  const u = (t - t0) / dur;
  return u <= 0 || u >= 1 ? 0 : 1 - Math.abs(2 * u - 1);
}

/** 水平切出/切入的三次贝塞尔 S 曲线（XMind 连线），返回 path d */
export function sCurve(x1, y1, x2, y2, k = 0.5) {
  const mx = x1 + (x2 - x1) * k;
  return `M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}`;
}
/** 竖直切出/切入的三次贝塞尔 S 曲线（XMind 自上而下分支） */
export function vCurve(x1, y1, x2, y2, k = 0.5) {
  const my = y1 + (y2 - y1) * k;
  return `M${x1},${y1} C${x1},${my} ${x2},${my} ${x2},${y2}`;
}
/** 先水平切出、最后竖直切入（从下方穿入门卡等） */
export function hvCurve(x1, y1, x2, y2) {
  return `M${x1},${y1} C${x1 + (x2 - x1) * 0.85},${y1} ${x2},${y1 + (y2 - y1) * 0.15} ${x2},${y2}`;
}
