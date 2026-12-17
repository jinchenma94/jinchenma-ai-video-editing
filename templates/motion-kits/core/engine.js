/* =====================================================================
   motion-kits · core/engine.js
   风格无关的舞台引擎。生产工程与 showcase 展厅 import 的是同一份代码。

   依赖：页面先以普通 <script> 引入 vendor/gsap.min.js（window.gsap）。
   时间模型：一切画面都是时间 t 的纯函数 —— GSAP 主时间轴（paused）
   + 每帧 renderer。stage.seek(t) 可任意跳转、倒放、逐帧导出。
   ===================================================================== */

const ASSET = p => new URL(`../assets/${p}`, import.meta.url).href;
export const DEFAULT_ASSETS = {
  shot: ASSET('model-room.mp4'),
  person: ASSET('model-person.webm'),
  shotPoster: ASSET('model-room-poster.webp'),
  personPoster: ASSET('model-person-poster.webp'),
};
const isVideoAsset = src => /\.(mp4|webm|mov)(\?|$)/i.test(src || '');

function mountMedia(container, src, poster, hfOpts = null) {
  if (hfOpts && hfOpts.reuseEl) {
    const existing = typeof hfOpts.reuseEl === 'string'
      ? document.getElementById(hfOpts.reuseEl)
      : hfOpts.reuseEl;
    if (existing) {
      existing.classList.add('mk-media');
      existing.style.display = '';
      container.appendChild(existing);
      return existing;
    }
  }
  if (!src) return null;
  if (!isVideoAsset(src)) {
    container.style.backgroundImage = `url("${src}")`;
    return null;
  }
  const v = document.createElement('video');
  v.className = hfOpts ? 'mk-media clip' : 'mk-media';
  v.src = src;
  if (poster) v.poster = poster;
  v.muted = true;
  v.defaultMuted = true;
  v.playsInline = true;
  v.preload = 'auto';
  v.setAttribute('muted', '');
  v.setAttribute('playsinline', '');
  if (hfOpts) {
    v.loop = false;
    v.setAttribute('data-start', String(hfOpts.start ?? 0));
    v.setAttribute('data-duration', String(hfOpts.duration));
    v.setAttribute('data-track-index', String(hfOpts.trackIndex));
  } else {
    v.loop = true;
    v.setAttribute('loop', '');
  }
  container.appendChild(v);
  return v;
}

const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, k) => a + (b - a) * k;

const STAGE_HTML = `
<div class="mk-stage">
  <div class="namebg"><div class="par"><div class="rows"></div></div><div class="vig"></div></div>
  <div id="viewport-3d"><div id="camera-rig"><div id="world-plane">
    <svg class="mk-wires"><g fill="none" stroke-linecap="round" stroke-linejoin="round"></g></svg>
  </div></div></div>
  <div id="shot"></div>
  <div id="pip-ring"></div>
  <div id="backdrop"></div>
  <div id="person"></div>
  <div id="hud"><svg class="mk-hudlines"></svg></div>
  <div class="meta-footer"><div class="m1"></div><div class="m2"></div></div>
  <div class="mk-subs"><span class="zh"></span><span class="en"></span></div>
</div>`;

/**
 * 创建一个 1920×1080 舞台。
 * @param {HTMLElement} host  挂载点（showcase 会对它做等比缩放）
 * @param {object} o
 *   duration  时长（秒）       world  [w,h] 大画布尺寸
 *   cam       初始镜头 {cx,cy,cs,rx,ry,rz}（世界坐标焦点 + 缩放 + 倾角）
 *   person    初始人物状态 'full' | 'corner-left' | 'corner-right' | 'corner-center' | 'pip-left' | 'pip-right' |
 *             'behind' | 'off-left' | 'off-right'
 *   assets    {shot, person} 覆盖默认素材（生产工程换成本期实拍帧/抠像）
 *   pip       圆形小窗取景 {face:[x,y], r}：实拍 1920×1080 坐标里的脸部中心与取景半径
 *             （默认模特 face=[905,470]、r=250，约等于 object-position 45% 22% 的头肩近景）
 */
export function createStage(host, o = {}) {
  const gsap = window.gsap;
  if (!gsap) throw new Error('motion-kits: 请先用 <script> 引入 vendor/gsap.min.js');
  host.innerHTML = STAGE_HTML;
  const el = host.querySelector('.mk-stage');
  const q = s => el.querySelector(s);
  const [ww, wh] = o.world || [1920, 1080];
  const assets = Object.assign({}, DEFAULT_ASSETS, o.assets);

  const world = q('#world-plane');
  world.style.width = ww + 'px'; world.style.height = wh + 'px';
  const wiresSvg = q('.mk-wires');
  wiresSvg.setAttribute('width', ww); wiresSvg.setAttribute('height', wh);
  wiresSvg.setAttribute('viewBox', `0 0 ${ww} ${wh}`);
  const dur = o.duration || 10;
  const hf = !!o.hyperframes;
  const shotVid = mountMedia(q('#shot'), assets.shot, assets.shotPoster, hf ? { duration: dur, trackIndex: 0, reuseEl: 'mk-aroll' } : null);
  const personVid = mountMedia(q('#person'), assets.person, assets.personPoster, hf ? { duration: dur, trackIndex: 1, reuseEl: 'mk-person' } : null);
  const videos = [shotVid, personVid].filter(Boolean);
  const personGeometry = { ...PERSON_GEOM, ...o.personGeometry };
  const pose = personTarget(o.person || 'off', personGeometry);
  if (o.production && pose.o && !pose.shot && !assets.person) {
    throw new Error('底角抠像或身后大字需要 --matte 本段透明人物');
  }

  const cam0 = Object.assign({ cx: 960, cy: 540, cs: 1, rx: 0, ry: 0, rz: 0 }, o.cam);
  const stage = {
    el, gsap, world, wires: wiresSvg.firstElementChild, hud: q('#hud'), hudLines: q('.mk-hudlines'),
    backdrop: q('#backdrop'), shotEl: q('#shot'), personEl: q('#person'), pipRing: q('#pip-ring'),
    pipCfg: Object.assign({ face: [905, 470], r: 250, d: 220 }, o.pip),
    _videos: videos, _shotVid: shotVid, _personVid: personVid, _mediaLive: false,
    production: !!o.production, timeOffset: o.timeOffset || 0, hasMatte: !!assets.person, marks: [], shotCenter: o.shotCenter || [960, 540],
    personGeometry,
    duration: o.duration || 10, tilt: true, t: 0,
    tl: gsap.timeline({ paused: true }),
    cam: { ...cam0 }, _cam0: { ...cam0 }, _camLast: { ...cam0 },
    P: { pcx: PIP_SLOTS['pip-right'][0], pcy: PIP_SLOTS['pip-right'][1], ...pose }, _pLast: null, shotZ: { z: 1 },
    _renderers: [], _subs: null, _metas: null,
    onRender(fn) { this._renderers.push(fn); return fn; },
    registerVideo(v) { if (v) this._videos.push(v); return v; },
    /** 控制动态人物循环播放（实拍 & 透明抠像静音无缝循环） */
    setMediaLoop(live, speed = 1) {
      this._mediaLive = !!live;
      for (const v of this._videos) {
        v.muted = true;
        v.loop = true;
        v.playbackRate = speed || 1;
        if (live) { v.play().catch(() => {}); }
        else { v.pause(); }
      }
      if (!live) syncVideosToTime(this, this.t);
    },
    /** 任意跳转到 t（秒）并完整渲染这一帧 */
    seek(t) {
      this.t = clamp(t, 0, this.duration);
      this.tl.time(this.t, false);
      renderFrame(this, this.t);
      if (!this._mediaLive) syncVideosToTime(this, this.t);
      return this;
    },
    setTilt(on) { this.tilt = !!on; renderFrame(this, this.t); },
    /** 舞台坐标换算：getBoundingClientRect → 1920×1080 舞台坐标（展厅缩放后也准确） */
    toStage(node) {
      const r = node.getBoundingClientRect(), s = el.getBoundingClientRect(), k = s.width / 1920 || 1;
      return { x: (r.left + r.width / 2 - s.left) / k, y: (r.top + r.height / 2 - s.top) / k };
    },
    destroy() {
      for (const v of this._videos) { try { v.pause(); v.removeAttribute('src'); v.load(); } catch (_) {} }
      this.tl.kill();
      host.innerHTML = '';
    },
  };
  stage._pLast = { ...stage.P };

  if (o.watermark !== false) mountWatermark(stage, o.watermark);
  // 时长锁定：时间轴总长 = duration，保证 seek 到片尾与逐帧导出一致
  stage.tl.to({}, { duration: 0.001 }, stage.duration - 0.001);
  // 任何外部驱动（HyperFrames / 自写渲染器）直接 seek GSAP 时间轴也会触发完整渲染
  stage.tl.eventCallback('onUpdate', () => renderFrame(stage, stage.tl.time()));
  if (hf) {
    window.__timelines = window.__timelines || {};
    window.__timelines[o.compositionId || 'main'] = stage.tl;
    host.motionStage = stage;
    renderFrame(stage, 0);
  }
  return stage;
}

/** 30° 银金斜排水印：金尘马（实心渐变）与 JinchenMa（斜体描边）交替 */
export function mountWatermark(stage, { rows = 40, cols = 26, zh = "金尘马", en = "JinchenMa" } = {}) {
  const escape = text => String(text).replace(/[&<>]/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;'}[c]));
  let h = '';
  for (let r = 0; r < rows; r++) {
    let s = '';
    for (let k = 0; k < cols; k++) s += ((k + r) % 2 === 0) ? `<b>${escape(zh)}</b>` : `<i>${escape(en)}</i>`;
    h += `<div class="row">${s}</div>`;
  }
  stage.el.querySelector('.namebg .rows').innerHTML = h;
}

/** 通用 fromTo（immediateRender:false，保证 seek 可逆） */
export function at(stage, target, from, to, t, dur, ease = 'power2.inOut') {
  return stage.tl.fromTo(target, from, Object.assign({ duration: dur, ease, immediateRender: false }, to), t);
}

/**
 * 2.5D 运镜：把世界坐标 (cx,cy) 推到画面中心，cs 缩放，rx/ry/rz 轻倾（度）。
 * 同一镜头属性的调用须按时间先后书写（from 值自动取上一段的终点）。
 */
export function moveCam(stage, t, dur, to, ease = 'power3.inOut') {
  const from = {};
  for (const k in to) from[k] = stage._camLast[k];
  Object.assign(stage._camLast, to);
  return at(stage, stage.cam, from, to, t, dur, ease);
}

/* ---------- 人物 ---------- */
// 基于默认动态模特（1920×1080 坐标系中人像中心 x=863、头顶 y=260、齐底 y=1020、净高 760px）计算：
// - corner-left / corner-right: s=0.54 → 画面净高 410px（约 38% 画高），底边齐平无斜切
// - corner-center: s=0.48 → 净高 365px（约 34% 画高），水平居中、底边齐平（左右双栏对称对比）
// - behind（身后大字）: s=0.82 → 画面净高 623px（约 4/7 = 57.7% 画高），水平居中、头顶 y=457px
// - pip-left / pip-right: 直径 220px 圆形小窗（实拍视频本身被圆形裁切 + 缩放取景），
//   停靠左下 left:56 bottom:155 / 右下 right:56 bottom:155，避开字幕与 meta 角标
export const PIP_SLOTS = {
  'pip-left': [166, 815], 'pip-right': [1754, 815],
  'pip-upper-left': [206, 190], 'pip-upper-right': [1630, 190],
};
const PIP_OFF = { pip: 0, pz: 1 };
/** 人物自定义站位：personAt({ cx, foot, s }) → 以人像中心 x=cx、脚底 y=foot、缩放 s 摆放的抠像
 *  （人像几何按默认模特：s=1 时中心 x=863、齐底 y=1020；本期素材不同时可改 PERSON_GEOM）。
 *  返回值直接传给 setPersonState(stage, t, personAt(...))；o 可选（默认 1）。 */
export const PERSON_GEOM = { cx: 863, foot: 1020 };
export function personAt({ cx = 960, foot = 1080, s = 0.54, o = 1 } = {}, geometry = PERSON_GEOM) {
  return { custom: true, s, x: cx - geometry.cx * s, y: foot - geometry.foot * s, o };
}
function personTarget(state, geometry = PERSON_GEOM) {
  if (state && typeof state === 'object') {
    const c = state.custom ? state : personAt(state, geometry);
    return { lock: 0, s: c.s, x: c.x, y: c.y, o: c.o ?? 1, shot: 0, ...PIP_OFF };
  }
  const cut = (s, x, y, o = 1) => ({
    lock: 0, s, x: x + (PERSON_GEOM.cx - geometry.cx) * s,
    y: y + (PERSON_GEOM.foot - geometry.foot) * s, o, shot: 0, ...PIP_OFF,
  });
  switch (state) {
    case 'full': return { lock: 1, s: 1, x: 0, y: 0, o: 1, shot: 1, ...PIP_OFF };
    case 'corner-left': return cut(0.54, -210, 530);
    case 'corner-right': return cut(0.54, 1198, 530);
    case 'corner-center': return cut(0.48, 546, 590);
    case 'behind': return cut(0.82, 252, 244);
    case 'pip-left': case 'pip-right': case 'pip-upper-left': case 'pip-upper-right': {
      const [pcx, pcy] = PIP_SLOTS[state];
      // 抠像停在与实拍对齐的位置并隐藏（o=0），画面只由圆形裁切后的实拍承担
      return { lock: 1, s: 1, x: 0, y: 0, o: 0, shot: 1, pip: 1, pz: 1, pcx, pcy };
    }
    case 'off-right': return cut(0.54, 1198, 590, 0);
    case 'off': case 'off-left': default: return cut(0.54, -210, 590, 0);
  }
}
const isPip = st => Object.hasOwn(PIP_SLOTS, st);
const MOVE_KEYS = ['lock', 's', 'x', 'y', 'o'];
/**
 * 人物状态切换：
 *  'full' 全屏实拍 | 'corner-left' / 'corner-right' 底角 ~38% 抠像 | 'corner-center' 底部居中 ~34% 抠像 |
 *  'pip-left' / 'pip-right' 圆形小窗（录屏 / 截图 / B-roll 伴随讲解）|
 *  'behind' 约 4/7 画高居中（配身后大字）| 'off' 原位平滑退场（满屏图解 / 门卡全景 / 3D 叠层）|
 *  personAt({cx, foot, s}) 自定义位置与缩放（人物进入画布场景当「你 / 老板」等角色）|
 *  'off-left' / 'off-right' 角落下方隐藏位（初始化用，之后从该角落升入）
 * 实拍底片与抠像同位对齐，房间淡出时抠像留着 → 无重影过渡。
 * 圆窗过渡：全屏 ↔ 圆窗由实拍本身的圆形裁切连续收放（任何时刻都是圆，不露方形房间边角）；
 * 圆窗 ↔ 抠像 / 退场先让圆窗整体淡出缩小，再放开抠像，绝不在过渡中露出矩形房间。
 */
export function setPersonState(stage, t, state, dur = 0.8, ease = 'power3.inOut') {
  const to = personTarget(state, stage.personGeometry);
  if (stage.production && to.o && !to.shot && !stage.hasMatte) {
    throw new Error('底角抠像或身后大字需要 --matte 本段透明人物');
  }
  const last = stage._pLast;
  const lastPip = last.pip > 0.5;
  if (state === 'off') {
    if (lastPip) Object.assign(to, { x: -210, y: 590, s: 0.54 });
    else Object.assign(to, { x: last.x, s: last.s, y: last.y + 60, lock: last.lock });
  }
  const pick = (src, keys) => { const r = {}; for (const k of keys) r[k] = src[k]; return r; };
  const tw = (keys, from, toV, tt, d, e) => at(stage, stage.P, pick(from, keys), pick(toV, keys), tt, d, e);
  const set = (keys, from, toV, tt) => tw(keys, from, toV, tt, 0.001, 'none');
  stage._pLast = { ...last, ...to };

  // ---- 进入圆窗 ----
  if (isPip(state)) {
    if (lastPip) {                         // 圆窗换边：整窗平移
      return tw(['pcx', 'pcy'], last, to, t, dur, ease);
    }
    if (last.lock > 0.5 && last.shot > 0.5) { // 全屏实拍 → 圆窗：实拍圆形裁切连续收缩到角落
      set(['pcx', 'pcy', 'pz'], last, to, t);
      set(['o'], last, to, t);
      return tw(['pip'], last, to, t, dur, ease);
    }
    // 抠像 / 退场 → 圆窗：抠像先淡出，圆窗在角落淡入 + 轻缩放弹出（全程是圆，零方形边角）
    tw(['o'], last, { o: 0 }, t, 0.3, 'power1.inOut');
    set(['lock', 's', 'x', 'y'], last, to, t + 0.32);
    set(['pip', 'pcx', 'pcy'], last, to, t);
    tw(['shot'], last, to, t + 0.1, Math.max(0.3, dur * 0.6), 'power1.out');
    return tw(['pz'], { pz: 0.72 }, { pz: 1 }, t + 0.1, dur, 'back.out(1.6)');
  }

  // ---- 离开圆窗 ----
  if (lastPip) {
    if (state === 'full') {                // 圆窗 → 全屏：圆形裁切连续放大回全屏
      tw(['pip'], last, to, t, dur, ease);
      return set(['o'], last, to, t + dur);
    }
    // 圆窗 → 抠像 / 身后大字 / 退场：圆窗先整体淡出缩小（0.3s），收尾后再放开抠像
    tw(['shot'], last, { shot: 0 }, t, 0.3, 'power1.in');
    tw(['pz'], last, { pz: 0.8 }, t, 0.3, 'power1.in');
    const t2 = t + 0.32;
    set(['pip', 'pz'], { pip: 1, pz: 0.8 }, { pip: 0, pz: 1 }, t2);
    const rise = { ...to, y: to.y + 60 };
    set(['lock', 's', 'x', 'y', 'o'], last, { ...rise, o: 0 }, t2);
    return tw(['y', 'o'], { y: rise.y, o: 0 }, { y: to.y, o: to.o }, t2 + 0.01, dur, ease);
  }

  // ---- 原有：实拍 / 抠像 / 退场之间 ----
  const [fm, tm] = [pick(last, MOVE_KEYS), pick(to, MOVE_KEYS)];
  if (last.lock > 0.5 && to.lock < 0.5) {
    // 离开实拍：先 0.3s 淡掉房间（抠像同位接管），再移动 → 零重影
    tw(['shot'], last, to, t, 0.3, 'power1.inOut');
    return at(stage, stage.P, fm, tm, t + 0.25, dur, ease);
  }
  if (last.lock < 0.5 && to.lock > 0.5) {
    // 回到实拍：先移动到同位，最后 0.3s 房间淡入
    at(stage, stage.P, fm, tm, t, dur, ease);
    return tw(['shot'], last, to, t + dur - 0.05, 0.3, 'power1.inOut');
  }
  tw(['shot'], last, to, t, dur, ease);
  return at(stage, stage.P, fm, tm, t, dur, ease);
}
/** 初始化人物（t=0 状态），在任何 setPersonState 之前调用 */
export function initPerson(stage, state) { stage.P = { pcx: stage.P.pcx, pcy: stage.P.pcy, ...personTarget(state, stage.personGeometry) }; stage._pLast = { ...stage.P }; }
const PIP_CORNER = [1920, 1080];
/** 实拍轻推（以画面中心缩放），人物在 'full' 状态下自动跟随 */
export function shotZoom(stage, t, dur, from, to, ease = 'none') {
  return at(stage, stage.shotZ, { z: from }, { z: to }, t, dur, ease);
}

/* ---------- 字幕 ---------- */
/**
 * 正式双语字幕（白字 + 粗黑描边，无底条）。
 * cues: [{ t:[开始,结束], zh:'今天用一条[真实工作流]', en:'Today, one [real workflow]' }]
 *   也可简写为 [开始, 结束, zh, en]
 * 方括号 [ ] 内为重点词：字幕出现 0.15s 后由白色丝滑变为金沙黄 #F4BD36（中英同步）。
 * 每条结束后彻底隐藏，不留残影。
 */
export function scheduleSubtitles(stage, cues, { delay = 0, fade = 0 } = {}) {
  const esc = s => s.replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
  const mark = s => esc(s).replace(/\[([^\]]+)\]/g, '<span class="hl">$1</span>');
  stage._subs = { cues: cues.map(c => Array.isArray(c) ? { t: [c[0], c[1]], zh: c[2], en: c[3] } : c).map(c => ({ ...c, zhH: mark(c.zh || ''), enH: mark(c.en || '') })), delay, fade, last: null };
}
/** 右下角 meta 角标：[{ t:[开始,结束], l1:'AI AGENT · CLI', l2:'终端指令 · 账号授权' }] */
export function setMetaFooter(stage, items, { fadeIn = 0.6 } = {}) {
  stage._metas = { items, fadeIn, last: -1 };
}

/* ---------- 每帧渲染 ---------- */
function syncVideosToTime(stage, t) {
  for (const v of stage._videos) {
    const dur = Number.isFinite(v.duration) && v.duration > 0.1 ? v.duration : 8;
    const target = stage.production ? Math.min(t, Math.max(0, dur - 1 / 60)) : ((t % dur) + dur) % dur;
    if (v.readyState >= 1) {
      if (Math.abs(v.currentTime - target) > 0.03) {
        try { v.currentTime = target; } catch (_) {}
      }
    } else if (!v._mkPendingSeek) {
      v._mkPendingSeek = true;
      v.addEventListener('loadedmetadata', () => {
        v._mkPendingSeek = false;
        if (!stage._mediaLive) {
          const d = Number.isFinite(v.duration) && v.duration > 0.1 ? v.duration : 8;
          const target = stage.production ? Math.min(stage.t, Math.max(0, d - 1 / 60)) : ((stage.t % d) + d) % d;
          try { v.currentTime = target; } catch (_) {}
        }
      }, { once: true });
    }
  }
}

const HL = [0xF4, 0xBD, 0x36];
/** 水印一组「金尘马 + JinchenMa」在行方向上的周期（px，取 10 组平均到亚像素；字体加载后才准，所以延迟测量） */
function wmPeriod(stage) {
  if (stage._wmP && stage._wmFontsOk) return stage._wmP;
  const row = stage.el.querySelector('.namebg .row');
  const ch = row && row.children;
  if (!ch || ch.length < 22 || !ch[0].offsetWidth) return 1100;
  const p = (ch[20].offsetLeft - ch[0].offsetLeft) / 10;
  stage._wmP = p > 100 ? p : 1100;
  stage._wmFontsOk = !document.fonts || document.fonts.status === 'loaded';
  return stage._wmP;
}
/** 水印位置是 t 的纯函数：v=13.9px/s（与旧版 12,-7 合速度一致）沿 −30° 行方向，对周期取模，永不露底 */
export function renderWatermark(stage, t) {
  const { cam, el } = stage;
  const c0 = stage._cam0, ws = 1 + (cam.cs - 1) * 0.3;
  const P = wmPeriod(stage), d = ((t * 13.9) % P + P) % P;
  el.querySelector('.namebg .rows').style.transform = `translate(-50%,-50%) rotate(-30deg) translateX(${(d - P / 2).toFixed(2)}px)`;
  el.querySelector('.namebg .par').style.transform =
    `translate(${-(cam.cx - c0.cx) * 0.3}px,${-(cam.cy - c0.cy) * 0.3}px) scale(${ws})`;
}
function renderFrame(stage, t) {
  const { cam, el } = stage;
  const k = stage.tilt ? 1 : 0;
  // 摄像机：以世界焦点为中心旋转缩放
  el.querySelector('#camera-rig').style.transform =
    `translate3d(960px,540px,0) rotateX(${cam.rx * k}deg) rotateY(${cam.ry * k}deg) rotateZ(${cam.rz * k}deg) scale(${cam.cs}) translate3d(${-cam.cx}px,${-cam.cy}px,0)`;
  // 水印：沿行方向匀速缓移（按一组「金尘马 + JinchenMa」周期取模 → 无缝无限循环）+ 0.3× 镜头视差
  renderWatermark(stage, t + stage.timeOffset);
  // 实拍与人物
  const P = stage.P, z = stage.shotZ.z;
  stage.shotEl.style.opacity = P.shot;
  renderPip(stage, P, z);
  const [zx, zy] = stage.shotCenter;
  const ax = zx * (1 - z), ay = zy * (1 - z);
  const s = lerp(P.s, z, P.lock), x = lerp(P.x, ax, P.lock), y = lerp(P.y, ay, P.lock);
  stage.personEl.style.transform = `translate(${x}px,${y}px) scale(${s})`;
  // 完全贴合实拍时隐藏抠像（底片本身就有人），实拍开始淡出时抠像接管
  stage.personEl.style.opacity = (P.lock > 0.999 && P.shot > 0.999) ? 0 : P.o;
  // 实拍 ↔ 抠像过渡帧时对齐双轨视频时间，防口型/姿态漂移
  if (stage._mediaLive && stage._shotVid && stage._personVid && P.shot > 0.01 && P.shot < 0.99) {
    if (Math.abs(stage._personVid.currentTime - stage._shotVid.currentTime) > 0.08) {
      try { stage._personVid.currentTime = stage._shotVid.currentTime; } catch (_) {}
    }
  }
  // 组件 renderer
  for (const fn of stage._renderers) fn(t);
  renderSubs(stage, t);
  renderMeta(stage, t);
}

/**
 * 实拍层几何：k = P.pip（0 全屏 → 1 圆窗）。
 * 全屏：以画面中心缩放 z（shotZoom）；圆窗：把脸部中心 F 放到圆心 C，缩放 r→直径/2。
 * 裁切始终是 circle()：k=0 时半径覆盖整帧（等价不裁），中间帧按几何插值连续收缩 → 永远不出现方形边角。
 */
function renderPip(stage, P, z) {
  const el = stage.shotEl, ring = stage.pipRing, k = clamp(P.pip || 0);
  const [zx, zy] = stage.shotCenter;
  if (k <= 0.0005) {
    el.style.transform = `translate(${zx * (1 - z)}px,${zy * (1 - z)}px) scale(${z})`;
    el.style.clipPath = 'none';
    ring.style.opacity = 0;
    return;
  }
  const { face: [fx, fy], r, d } = stage.pipCfg;
  const rIn = Math.min(fx, 1920 - fx, fy, 1080 - fy);
  const rPip = stage.production ? clamp(r, 1, rIn) : r;
  const R = d / 2, zp = R / rPip, pz = P.pz == null ? 1 : P.pz, cx = P.pcx, cy = P.pcy;
  // 全屏态半径：脸部中心到最远角的距离，保证 k=0 时完全覆盖
  const rFull = Math.hypot(Math.max(fx, PIP_CORNER[0] - fx), Math.max(fy, PIP_CORNER[1] - fy)) + 4;
  // 两段式：A 段（k<0.45）实拍几何不动、只把圆从覆盖整帧收到「完全落在实拍矩形内」的内切半径；
  // B 段再缩放平移到角落。圆始终在实拍矩形内 → 任何中间帧都看不到方形房间边角。
  const A = 0.45;
  const u = k < A ? 0 : (k - A) / (1 - A), e = u * u * (3 - 2 * u);
  const zs = lerp(z, zp, e);
  let tx = lerp(960 * (1 - z), cx - fx * zp, e), ty = lerp(540 * (1 - z), cy - fy * zp, e);
  const rLoc = k < A ? rFull * Math.pow(rIn / rFull, k / A) : rIn * Math.pow(rPip / rIn, u);
  // 圆心 = 脸部中心 F（局部坐标）；屏幕上圆心 = tx + fx*zs
  // 弹出缩放 pz：以屏幕圆心为原点
  const scx = tx + fx * zs, scy = ty + fy * zs;
  tx = scx + (tx - scx) * pz; ty = scy + (ty - scy) * pz;
  el.style.transform = `translate(${tx}px,${ty}px) scale(${zs * pz})`;
  el.style.clipPath = `circle(${rLoc}px at ${fx}px ${fy}px)`;
  const rs = rLoc * zs * pz; // 屏幕半径
  Object.assign(ring.style, { left: `${scx - rs}px`, top: `${scy - rs}px`, width: `${rs * 2}px`, height: `${rs * 2}px` });
  ring.style.opacity = clamp((k - 0.55) / 0.4) * P.shot;
}

function renderSubs(stage, t) {
  const S = stage._subs; if (!S) return;
  const box = stage.el.querySelector('.mk-subs');
  const i = S.cues.findIndex(c => t >= c.t[0] && t < c.t[1]);
  if (i !== S.last) {
    S.last = i;
    if (i < 0) { box.style.visibility = 'hidden'; box.querySelector('.zh').innerHTML = ''; box.querySelector('.en').innerHTML = ''; }
    else { box.style.visibility = 'visible'; box.querySelector('.zh').innerHTML = S.cues[i].zhH; box.querySelector('.en').innerHTML = S.cues[i].enH; }
  }
  if (i < 0) return;
  const elapsed = t - S.cues[i].t[0] - S.delay;
  const p = S.fade > 0 ? clamp(elapsed / S.fade) : Number(elapsed >= 0);
  const e = p * p * (3 - 2 * p);
  const col = `rgb(${HL.map(v => Math.round(255 + (v - 255) * e)).join(',')})`;
  box.querySelectorAll('.hl').forEach(n => { n.style.color = col; });
}

function renderMeta(stage, t) {
  const M = stage._metas; if (!M) return;
  const box = stage.el.querySelector('.meta-footer');
  const i = M.items.findIndex(m => t >= m.t[0] && t < m.t[1]);
  if (i !== M.last) {
    M.last = i;
    box.querySelector('.m1').textContent = i < 0 ? '' : M.items[i].l1;
    box.querySelector('.m2').textContent = i < 0 ? '' : M.items[i].l2;
  }
  const chained = i > 0 && Math.abs(M.items[i - 1].t[1] - M.items[i].t[0]) < 1e-6; // 首尾相接的角标直接换字，不闪
  // 人物停在右下角时角标自动让位，不压人
  const P = stage.P;
  const rightCut = P.lock < 0.5 && P.x > 960 ? P.o : 0;
  const rightPip = (P.pip || 0) > 0.01 && P.pcx > 960 ? clamp(P.pip) * P.shot : 0;
  const rightPerson = Math.max(rightCut, rightPip);
  box.style.opacity = (i < 0 ? 0 : chained ? 1 : clamp((t - M.items[i].t[0]) / M.fadeIn)) * (1 - rightPerson);
}
