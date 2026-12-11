// 本段的 host、options 由 build_motion.py 提供。数值和台词按审定稿替换。
import { createStage } from './motion-kits/core/engine.js';
import { createGlassCard } from './motion-kits/styles/dark-tech-flat/components.js';

const stage = createStage(host, { ...options, person: 'full' });
createGlassCard(stage, { tag: '粗剪', title: '先听两句话之间的停顿', sub: '口播剪辑' })
  .enter(0.3).exit(options.duration - 0.6);
