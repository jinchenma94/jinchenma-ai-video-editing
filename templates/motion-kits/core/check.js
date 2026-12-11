const visible = el => {
  for (let node = el; node; node = node.parentElement) {
    const style = getComputedStyle(node);
    if (style.display === 'none' || style.visibility === 'hidden' || Number(style.opacity) < 0.1) return false;
  }
  return true;
};
const overlaps = (a, b) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 &&
  Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2;

export async function checkStage(stage) {
  await document.fonts.ready;
  const broken = [...document.images];
  await Promise.all(broken.map(img => img.decode().catch(() => {})));
  const issues = broken.filter(img => !img.complete || !img.naturalWidth)
    .map(img => ({ rule: 'image', element: img.getAttribute('src') }));
  const regions = [...stage.el.querySelectorAll('[data-motion-check]')];
  const subtitles = [...stage.el.querySelectorAll('.mk-subs span.zh,.mk-subs span.en')];
  const rendered = new Map();
  const times = new Set([0, Math.max(0, stage.duration - 1 / 30)]);
  for (let t = 0.25; t < stage.duration; t += 0.25) times.add(t);
  for (const { start, end } of stage.marks) {
    for (const t of [start - 1 / 30, start, start + 1 / 30, (start + end) / 2, end - 1 / 30, end]) {
      if (t >= 0 && t < stage.duration) times.add(t);
    }
  }
  for (const cue of stage._subs?.cues || []) times.add(cue.t[0]);
  const ordered = [...times].sort((a, b) => a - b);
  const origin = stage.el.getBoundingClientRect();
  function note(rule, element, t) {
    const key = JSON.stringify([rule, element]);
    if (!rendered.has(key)) rendered.set(key, { rule, element, first: Number(t.toFixed(3)), samples: 0 });
    rendered.get(key).samples++;
  }
  for (const t of ordered) {
    stage.seek(t);
    const subBoxes = subtitles.filter(el => el.textContent.trim() && visible(el)).map(el => {
      const range = document.createRange();
      range.selectNodeContents(el);
      return range.getBoundingClientRect();
    });
    if (subBoxes.some(box => box.left < origin.left + 20 || box.right > origin.right - 20)) {
      note('subtitle-width', '字幕', t);
    }
    const pip = stage.P.pip > 0.99 && visible(stage.pipRing) ? stage.pipRing.getBoundingClientRect() : null;
    if (stage.production && pip && (pip.right > origin.left + 1742 || pip.left < origin.left - 2)) {
      note('pip-safe', '圆窗', t);
    }
    if (pip && subBoxes.some(sub => overlaps(sub, pip))) note('subtitle-overlap', '圆窗', t);
    const boxes = [];
    for (const node of regions.filter(visible)) {
      const box = node.getBoundingClientRect();
      const label = node.dataset.motionCheck;
      const right = stage.hud.contains(node) ? 1740 : 1824;
      if (box.left < origin.left + 94 || box.right > origin.left + right + 2 ||
          box.top < origin.top + 78 || box.bottom > origin.top + 882) note('safe-area', label, t);
      if (subBoxes.some(sub => overlaps(sub, box))) note('subtitle-overlap', label, t);
      if (pip && overlaps(pip, box)) note('pip-overlap', label, t);
      for (const other of boxes) {
        if (!node.contains(other.node) && !other.node.contains(node) && overlaps(other.box, box)) {
          note('content-overlap', `${other.label} / ${label}`, t);
        }
      }
      boxes.push({ node, box, label });
    }
  }
  stage.seek(0);
  return { samples: ordered.length, checkedRegions: regions.length, marks: stage.marks,
    issues: [...issues, ...rendered.values()] };
}
