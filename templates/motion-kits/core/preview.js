// 在同一个生产页面审看，不再维护一版平行的动效时间轴。
export function mountPreview(stage, { start, mixed, original, voice }) {
  if (!stage) throw new Error('分镜没有初始化生产舞台');
  const root = document.querySelector('#root');
  const audio = document.querySelector('#voice');
  let track = audio;
  const raw = document.createElement('audio');
  if (mixed && original) {
    raw.src = './assets/aroll.mp4';
    raw.preload = 'auto';
    document.body.append(raw);
  }
  const ui = document.createElement('section');
  ui.innerHTML = `<button type="button">播放</button>
    <button type="button">后退5秒</button><button type="button">前进5秒</button>
    <input aria-label="预览进度" type="range" min="0" step="0.001">
    <output></output><select aria-label="音轨" hidden></select>
    <select aria-label="分镜跳转"><option value="">跳到分镜…</option></select>
    <span role="status"></span>`;
  document.body.append(ui);
  Object.assign(document.body.style, { width: '100vw', height: '100dvh' });
  Object.assign(root.style, { transformOrigin: 'top left' });
  Object.assign(ui.style, {
    position: 'fixed', left: '16px', right: '16px', bottom: '16px', color: 'white',
    display: 'flex', flexWrap: 'wrap', gap: '8px', alignItems: 'center', font: '14px system-ui',
  });
  const [button, back, forward, slider, time, tracks, chapters, status] = ui.children;
  slider.style.flex = '1';
  slider.max = stage.duration;
  for (const mark of [...stage.marks].sort((a, b) => a.start - b.start)) {
    chapters.add(new Option(`${(mark.start + start).toFixed(2)}s ${mark.label}`, mark.start));
  }
  if (mixed && original) {
    tracks.add(new Option('含配乐音效', 'mix'));
    tracks.add(new Option('仅人声', 'raw'));
    tracks.hidden = false;
  }

  let playing = false, wallStart = 0, position = 0, raf, playRequest = 0;
  const resize = () => {
    const s = Math.max(0.05, Math.min(innerWidth / 1920, (innerHeight - ui.offsetHeight - 32) / 1080));
    root.style.transform = `scale(${s})`;
  };
  const show = t => {
    position = Math.min(t, stage.duration);
    stage.seek(position);
    slider.value = position;
    time.value = `成片 ${(start + position).toFixed(2)}s / 段内 ${position.toFixed(2)}s`;
  };
  function pause() {
    playing = false;
    playRequest++;
    cancelAnimationFrame(raf);
    track?.pause();
    stage._mediaLive = false;
    stage._videos.forEach(v => v.pause());
    button.textContent = '播放';
  }
  function tick(now) {
    if (!playing) return;
    const t = voice ? track.currentTime : (now - wallStart) / 1000;
    show(t);
    for (const v of stage._videos) {
      if (!v.seeking && Math.abs(v.currentTime - t) > 0.12 && t < v.duration) v.currentTime = t;
    }
    if (t >= stage.duration || track?.ended) pause();
    else raf = requestAnimationFrame(tick);
  }
  async function play() {
    const request = ++playRequest;
    if (position >= stage.duration) show(0);
    if (track) track.currentTime = position;
    wallStart = performance.now() - position * 1000;
    playing = true;
    button.textContent = '暂停';
    stage._mediaLive = true;
    for (const v of stage._videos) v.play().catch(() => {});
    try {
      await track?.play();
      if (request === playRequest) raf = requestAnimationFrame(tick);
    } catch (error) {
      if (request !== playRequest) return;
      status.textContent = error.message;
      pause();
    }
  }
  function seek(t) {
    t = Math.max(0, Math.min(t, stage.duration));
    if (t === stage.duration) pause();
    if (track) track.currentTime = t;
    wallStart = performance.now() - t * 1000;
    const live = stage._mediaLive;
    stage._mediaLive = false;
    show(t);
    stage._mediaLive = live;
  }
  button.onclick = () => { if (playing) pause(); else play(); };
  back.onclick = () => seek(position - 5);
  forward.onclick = () => seek(position + 5);
  slider.oninput = () => seek(Number(slider.value));
  chapters.onchange = () => { if (chapters.value !== '') seek(Number(chapters.value)); };
  tracks.onchange = () => {
    const resume = playing;
    pause();
    track = tracks.value === 'raw' ? raw : audio;
    seek(position);
    if (resume) play();
  };
  addEventListener('resize', resize);
  resize();
  show(0);
}
