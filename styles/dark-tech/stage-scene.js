// 复制到本期工程后，把秒数、人脸位置、文案和截图换成实际分镜。
// 约 6 秒的段落示例，截图使用 --asset 截图.png 打包。
import { createStage } from './motion-kits/core/engine.js';
import { cueHud, cueScreenshot } from './motion-kits/styles/dark-tech-flat/production.js';

const stage = createStage(host, { ...options, person: 'full' });
cueHud(stage, { start: 0.2, end: 1.6, title: '先看完成进度', tag: '操作', side: 'left' });
cueScreenshot(stage, {
  start: 1.7, end: 5.8, label: '完成进度', src: './assets/截图.png',
  target: [0.55, 0.17, 0.31, 0.26], slot: 'pip-left',
});
