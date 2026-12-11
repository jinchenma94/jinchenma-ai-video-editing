/* =====================================================================
   motion-kits · styles/registry.js
   风格注册表。展厅动态读取，不写死风格列表。
   新增风格：新建 styles/<id>/（theme.css + components.js + demos.js + SPEC.md），
   再在下面加一行即可。路径相对本文件。
   ===================================================================== */
export const STYLES = [
  {
    id: 'dark-tech-flat',
    label: '暗黑科技扁平风',
    desc: '扁平哑光画布 + 实拍角落实体玻璃 + 海岛三色 + 2.5D 一镜到底',
    theme: './dark-tech-flat/theme.css',
    demos: './dark-tech-flat/demos.js',
    spec: './dark-tech-flat/SPEC.md',
  },
];
