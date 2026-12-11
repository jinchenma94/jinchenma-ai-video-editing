/* 本期分镜使用的定时入口。展厅保留自行排时间轴的方式。 */
import { moveCam, PIP_SLOTS, setPersonState } from '../../core/engine.js';
import { fadeIn, fadeOut } from '../../core/primitives.js';
import { createGlassCard } from './components.js';

const TAIL = 2 / 30;

function checkInterval(stage, { start, end }, min) {
  if (!Number.isFinite(start) || !Number.isFinite(end) ||
      start < 0 || end - start < min || end > stage.duration - TAIL + 1e-8) {
    throw new Error(`动效 ${start}–${end}s 需至少 ${min}s，并在段尾前两帧结束`);
  }
}

// start 为口播关键词起音，end 为所有退场动作完成的时刻。
export function cueHud(stage, { start, end, side = 'left', label = 'HUD', ...card }) {
  checkInterval(stage, { start, end }, 1.3);
  if (!['left', 'right'].includes(side)) throw new Error('HUD 的 side 需为 left 或 right');
  const hud = createGlassCard(stage, { ...card, x: 132, y: 80, parent: null });
  if (side === 'right') Object.assign(hud.el.style, { left: 'auto', right: '180px' });
  hud.el.dataset.motionCheck = label;
  hud.enter(start).exit(end - 0.5);
  stage.marks.push({ label, start, end });
  return hud;
}

// target = [左, 上, 宽, 高]，以整张图的比例表示。图与框始终使用同一坐标。
// 同一段内圆窗统一位置。底片已从 full 开始，且每次截图结束返回 full。
export function cueScreenshot(stage, { start, end, src, target, slot = 'pip-left', label = '截图' }) {
  checkInterval(stage, { start, end }, 1.8);
  if (!Object.hasOwn(PIP_SLOTS, slot) || slot === 'pip-right') throw new Error('圆窗请选择左下、左上或右上');
  if (!src?.startsWith('./assets/')) throw new Error('截图须使用随工程打包的 ./assets/ 文件');
  const [fx, fy] = stage.pipCfg.face;
  const { d, r } = stage.pipCfg;
  if (![fx, fy, d, r].every(Number.isFinite) || fx <= 0 || fx >= 1920 ||
      fy <= 0 || fy >= 1080 || d <= 0 || d > 220 || r <= 0) {
    throw new Error('圆窗取景需使用画面内的脸部中心、正半径和 220px 以内直径');
  }
  if (stage.screenshotSlot && stage.screenshotSlot !== slot) throw new Error('同一段内请统一圆窗位置');
  if (stage._pLast.shot !== 1 || stage._pLast.pip !== 0 || start < (stage.screenshotEnd ?? 0)) {
    throw new Error('截图需从全屏实拍进入，且两次截图的时间不能重叠');
  }
  if (target) {
    const [x, y, w, h] = target;
    if (target.length !== 4 || !target.every(Number.isFinite) || x < 0 || y < 0 ||
        w <= 0 || h <= 0 || x + w > 1 || y + h > 1) throw new Error('框选区域须完整落在图片内');
  }
  stage.screenshotSlot = slot;
  stage.screenshotEnd = end;
  const el = document.createElement('div');
  el.className = 'dt-production-screenshot';
  // 截图在实拍层下面，随实拍收进圆窗而连续露出。
  el.style.left = slot === 'pip-upper-right' ? '96px' : '300px';
  el.style.right = slot === 'pip-upper-right' ? '430px' : '180px';
  const figure = document.createElement('figure');
  figure.dataset.motionCheck = label;
  const img = document.createElement('img');
  img.src = src;
  img.alt = label;
  figure.append(img);
  if (target) {
    const [x, y, w, h] = target.map(v => `${v * 100}%`);
    const box = document.createElement('span');
    box.className = 'dt-production-target';
    Object.assign(box.style, { left: x, top: y, width: w, height: h });
    figure.append(box);
    fadeIn(stage, box, start + 0.65, { y: 0, dur: 0.25 });
    fadeOut(stage, box, end - 0.85, { dur: 0.25 });
  }
  el.append(figure);
  stage.world.append(el);
  setPersonState(stage, start, slot, 0.65);
  fadeIn(stage, el, start + 0.1, { dur: 0.35, y: 0 });
  setPersonState(stage, end - 0.65, 'full', 0.65);
  fadeOut(stage, el, end - 0.35, { dur: 0.35 });
  stage.marks.push({ label, start, end });
  return el;
}

// 将指定世界坐标投到 (960, 540)，同时让人物退出。
// cs 由主元素实测宽度决定，以画面宽度的 50–70% 为目标。
export function centerOnDeparture(stage, t, { cx, cy, cs = 1, duration = 0.8 }) {
  setPersonState(stage, t, 'off', duration);
  moveCam(stage, t, duration, { cx, cy, cs, rx: 0, ry: 0, rz: 0 });
}
