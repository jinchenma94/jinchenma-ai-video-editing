/* =====================================================================
   motion-kits · showcase/app.js — 统一展厅控制器
   URL 直达：?style=dark-tech-flat&demo=full-flow&t=15.5（带 t 时停在该帧不自动播放）
   风格列表来自 styles/registry.js；演示来自各风格的 demos.js。
   ===================================================================== */
import { STYLES } from '../styles/registry.js';
import * as Engine from '../core/engine.js';
import * as Prims from '../core/primitives.js';

const $ = s => document.querySelector(s);
const REG = new URL('../styles/registry.js', import.meta.url);
const host = $('#host'), frame = $('#frame'), scrub = $('#scrub'), tc = $('#tc'), playBtn = $('#play');
const q = new URLSearchParams(location.search);

const state = { style: null, mod: null, comps: null, demo: null, stage: null, T: 0, playing: false, speed: 1, last: 0 };
window.__mk = { ready: false, state, errors: [] };

const showErr = msg => { const e = $('#err'); e.textContent = msg; e.style.display = 'block'; window.__mk.errors.push(msg); };
window.addEventListener('error', e => showErr('脚本错误：' + (e.message || e)));
window.addEventListener('unhandledrejection', e => showErr('加载失败：' + (e.reason && e.reason.message || e.reason)));

/* ---------- 舞台等比缩放 ---------- */
function fit() { host.style.transform = `scale(${frame.clientWidth / 1920})`; }
new ResizeObserver(fit).observe(frame); fit();

/* ---------- 风格 ---------- */
function renderStyles() {
  $('#styles').innerHTML = STYLES.map(s => `<button type="button" data-id="${s.id}" title="${s.desc}"><b>${s.id}</b> · ${s.label}</button>`).join('');
  $('#styles').querySelectorAll('button').forEach(b => b.onclick = () => loadStyle(b.dataset.id));
}
async function loadStyle(id, demoId, t) {
  const s = STYLES.find(x => x.id === id) || STYLES[0];
  state.style = s;
  $('#styles').querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.id === s.id));
  const themeHref = new URL(s.theme, REG).href;
  const link = $('#theme-css');
  if (link.href !== themeHref) await new Promise(res => { link.onload = res; link.onerror = res; link.href = themeHref; });
  const demosUrl = new URL(s.demos, REG);
  state.mod = await import(demosUrl.href);
  state.comps = await import(new URL('components.js', demosUrl).href);
  renderSide();
  const first = state.mod.DEMOS.find(d => d.id === demoId) || state.mod.DEMOS[0];
  selectDemo(first.id, t);
}

/* ---------- 左侧导航 ---------- */
function renderSide() {
  const { GROUPS, DEMOS } = state.mod;
  let n = 0, html = '';
  for (const g of GROUPS) {
    const list = DEMOS.filter(d => d.group === g.id);
    if (!list.length) continue;
    html += `<div class="g">${g.en}<b>${g.label}</b></div>`;
    for (const d of list) {
      n++;
      html += `<a href="?style=${state.style.id}&demo=${d.id}" data-id="${d.id}"><i>${String(n).padStart(2, '0')}</i><span>${d.title}<small>${d.id}</small></span><em>${d.dur}s</em></a>`;
    }
  }
  $('#side').innerHTML = html;
  $('#side').querySelectorAll('a').forEach(a => a.onclick = e => { e.preventDefault(); selectDemo(a.dataset.id); setPlay(true); });
}

/* ---------- 代码面板：build 函数原文 + 自动推导的 import ---------- */
function snippet(d) {
  const src = d.build.toString();
  const used = mod => Object.keys(mod).filter(k => typeof mod[k] === 'function' && new RegExp(`\\b${k}\\(`).test(src));
  const kit = './motion-kits';
  const lines = [
    `// 保存为本期分镜 .js，交给 scripts/build_motion.py --scene 打包。`,
    `import { ${used(Engine).join(', ')} } from '${kit}/core/engine.js';`,
  ];
  const p = used(Prims); if (p.length) lines.push(`import { ${p.join(', ')} } from '${kit}/core/primitives.js';`);
  const c = used(state.comps); if (c.length) lines.push(`import { ${c.join(', ')} } from '${kit}/styles/${state.style.id}/components.js';`);
  lines.push('', 'export ' + src, '', `const stage = ${d.build.name}(host, options);`);
  return lines.join('\n');
}
function highlight(code) {
  const esc = code.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  return esc.replace(/(\/\/[^\n]*)|('(?:[^'\\\n]|\\.)*'|`(?:[^`\\]|\\.)*`)|\b(const|let|return|function|import|from|export|new)\b|\b(create\w+|moveCam|scheduleSubtitles|setPersonState|setMetaFooter|shotZoom|sCurve|vCurve|hvCurve)\b|\b(\d+(?:\.\d+)?)\b/g,
    (m, cm, st, kw, fn, nu) => cm ? `<span class="cm">${cm}</span>` : st ? `<span class="st">${st}</span>` : kw ? `<span class="kw">${kw}</span>` : fn ? `<span class="fn">${fn}</span>` : `<span class="nu">${nu}</span>`);
}

/* ---------- 演示切换 ---------- */
function selectDemo(id, t) {
  const d = state.mod.DEMOS.find(x => x.id === id) || state.mod.DEMOS[0];
  if (state.stage) state.stage.destroy();
  state.demo = d;
  fit();
  state.stage = d.build(host);
  state.stage.setTilt($('#tilt').classList.contains('on'));
  $('#side').querySelectorAll('a').forEach(a => a.classList.toggle('on', a.dataset.id === d.id));
  $('#dTitle').textContent = d.title;
  $('#dId').textContent = `${state.style.id} / ${d.id} · ${d.dur}s`;
  $('#scene').textContent = d.scene;
  $('#params').innerHTML = (d.params || []).map(p => `<li>${p.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/([A-Za-z_.]+\([^)]*\))/g, '<code>$1</code>')}</li>`).join('');
  state.code = snippet(d);
  $('#code').innerHTML = highlight(state.code);
  scrub.max = d.dur;
  $('#marks').innerHTML = (d.marks || []).map(([mt, lb]) => `<span data-t="${mt}" style="left:${mt / d.dur * 100}%">${lb}</span>`).join('');
  $('#marks').querySelectorAll('span').forEach(s => s.onclick = () => seek(+s.dataset.t));
  const u = new URL(location.href); u.searchParams.set('style', state.style.id); u.searchParams.set('demo', d.id); u.searchParams.delete('t');
  history.replaceState(null, '', u);
  setPlay(false);
  seek(t != null && !isNaN(t) ? t : 0);
  window.__mk.ready = true;
}

/* ---------- 播放器 ---------- */
function seek(t) {
  const D = state.demo.dur;
  state.T = Math.max(0, Math.min(D, t));
  state.stage.seek(state.T);
  scrub.value = state.T;
  tc.textContent = `${state.T.toFixed(1).padStart(4, '0')}s / ${D.toFixed(1)}s`;
}
function setPlay(p, { keepLoop = false } = {}) {
  state.playing = p;
  playBtn.textContent = p ? '❚❚ 暂停' : '▶ 播放';
  state.last = performance.now();
  if (state.stage) state.stage.setMediaLoop(p || keepLoop, state.speed);
}
function loop(now) {
  if (state.playing && state.demo) {
    let T = state.T + (now - state.last) / 1000 * state.speed;
    if (T >= state.demo.dur) { T = state.demo.dur; setPlay(false, { keepLoop: true }); }
    seek(T);
  }
  state.last = now;
  requestAnimationFrame(loop);
}
playBtn.onclick = () => { if (state.T >= state.demo.dur) seek(0); setPlay(!state.playing); };
$('#replay').onclick = () => { seek(0); setPlay(true); };
scrub.oninput = () => { setPlay(false); seek(+scrub.value); };
$('#spd').querySelectorAll('button').forEach(b => b.onclick = () => {
  state.speed = +b.dataset.s;
  $('#spd').querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b));
  if (state.stage && state.stage._mediaLive) state.stage.setMediaLoop(true, state.speed);
});
$('#tilt').onclick = function () {
  const on = !this.classList.contains('on');
  this.classList.toggle('on', on); this.textContent = '3D 透视 ' + (on ? '开' : '关');
  state.stage.setTilt(on);
};
$('#copy').onclick = async function () {
  try { await navigator.clipboard.writeText(state.code); } catch (e) {
    const r = document.createRange(); r.selectNodeContents($('#code')); const s = getSelection(); s.removeAllRanges(); s.addRange(r); document.execCommand('copy'); s.removeAllRanges();
  }
  this.textContent = '已复制'; this.classList.add('ok');
  setTimeout(() => { this.textContent = '复制'; this.classList.remove('ok'); }, 1400);
};
$('#addStyle').onclick = function (e) { if (!e.target.closest('#addTip')) this.classList.toggle('open'); };
document.addEventListener('keydown', e => {
  const a = document.activeElement; if (e.code === 'Space' && !(a && (a.tagName === 'TEXTAREA' || (a.tagName === 'INPUT' && a.type !== 'range')))) { e.preventDefault(); playBtn.click(); }
});

/* ---------- 启动 ---------- */
window.__mk.seek = t => seek(t);
window.__mk.select = (id, t) => selectDemo(id, t);
renderStyles();
const t0 = q.has('t') ? parseFloat(q.get('t')) : null;
await loadStyle(q.get('style') || STYLES[0].id, q.get('demo'), t0);
if (t0 == null) setPlay(true);
requestAnimationFrame(loop);
