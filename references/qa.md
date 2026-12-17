# 成片定量 QA 与交付复核规范（跨风格通用）

> 本文件是本仓库的**跨风格公共 QA 规范**（纯字幕、黑金风格、暗黑科技扁平风及后续所有新风格共用）。各风格的版式与视觉专项检查（如圆窗过渡、卡片零重叠、交互选中态）仍以对应 `DESIGN.md` / `SPEC.md` 为准，不再重复定义本文件的通用技术指标。

所有定量检查**一律对最终 MP4 执行**，不能只看预览页或工程截图；交付时须同时说明「脚本已定量验证项」与「需人工看/听复核项」。

---

## 一、一键定量质检：`scripts/qa_check.py`

`scripts/qa_check.py` 通用支持横屏 `1920×1080`、`3840×2160` 与竖屏 `1080×1920`（纯 Python + NumPy + FFmpeg/ffprobe，单片约 0.7–2.6s），输出结构化 JSON（stdout / `--out`）与人读摘要（stderr）。

### 常用命令

```bash
# 1. 基础成片体检（流参数、解码完整性、TV/PC 黑帧、双路静止软告警、响度与真峰值）
python3 scripts/qa_check.py --video final.mp4 --out qa.json

# 2. 包装/混音成片体检（额外核对相对干净原声的 FFT 音画同步偏移）
python3 scripts/qa_check.py --video final.mp4 --ref-audio base_cut.mp4 --out qa.json

# 3. 抠像对齐专项体检（注意：--video 必须传未压黑透、无烧录字幕的干净底片）
python3 scripts/qa_check.py --video clean_base.mp4 --matte matte.webm --matte-offset 4.5
```

### 退出码与判定级别

| 级别 | `verdict` | 退出码 | 含义 |
|---|---|---|---|
| `pass` | `pass` | `0` | 全部定量项通过 |
| `warn` / `soft_warn` | `warn` | `0` | 软告警或非阻断提醒（如静止段 ≥ 8s），需人工确认但不判死 |
| `fail` | `fail` | `1` | 阻断级缺陷（解码错误、无音轨、真峰值 `> 0 dBTP`、音画偏移超容差、抠像错帧） |
| 参数/环境错误 | — | `2` | 命令行参数错误或 `ffprobe` 不可用 |

---

## 二、定量检测项与阈值

### 1. 流参数与解码 0 error

- **分辨率**：标准为 `1920×1080`或 `3840×2160`（横屏）或 `1080×1920`（竖屏），非标准尺寸触发 `warn`。
- **帧率与色彩**：默认 30fps，色彩标记应为 `BT.709`（`color_space`、`color_primaries`、`color_transfer` 均为 `bt709`）。
- **解码完整性**：全分辨率单遍解码 `stderr` 必须为 0 行错误、返回码为 0，且解码总帧数等于流包数（`frames_decoded == frames_packets`）。

### 2. 色彩范围自适应黑帧检测（修正 TV 范围漏检）

`signalstats` 输出的 `YAVG` 是**原始 Y 通道码值**，不是归一化亮度：

- **`color_range=tv`（有限范围 16–235，BT.709 成片默认）**：纯黑帧的 `YAVG` 为 **16** 而非 0。如果按旧文档写死 `YAVG < 8`，在 `tv` 范围成片上会 **100% 漏检**任何黑帧。
- **`color_range=pc` / `jpeg`（全范围 0–255）**：纯黑帧 `YAVG` 为 0。

统一换算公式（`qa_check.py` 已内建，默认全范围基准 `thr = 8.0`）：

$$
\text{raw\_thr} = \begin{cases}
16 + \text{thr} \times \dfrac{219}{255} & (\text{color\_range} = \text{tv},\ \text{默认 } \text{thr}=8 \Rightarrow 22.87) \\
\text{thr} & (\text{color\_range} \in \{\text{pc}, \text{jpeg}\})
\end{cases}
$$

检出任何 `YAVG < raw_thr` 的帧都会报精确起止秒与帧数。

### 3. 双路连续静止段软告警

- **算法**：2fps 降采样灰度图逐帧差分，像素差 `> 10` 的占比 `< 0.2%` 判定为无变化，并对达标区段在边界 `±0.6s` 做原生帧率细化（可用 `--no-refine` 关闭）。
- **双路设计**：
  1. **主路（全画面）**：检测整帧静止 ≥ `8.0s`（`--static-soft` 可调）。
  2. **第二路（`static_body`，默认排除底部 22% 字幕区 `--static-body-cut 0.22`）**：防止烧录字幕持续翻页掩盖人物/背景已冻结的假象。
- **仅软告警不判死**：静止段统一标为 `soft_warn`（不触发退出码 1），只报精确起止秒，由人工判断是刻意定格/图文停留还是渲染冻帧。

### 4. 响度、真峰值与 FFT 音画同步（防 AAC Priming 偏移）

- **响度与真峰值**（`ebur128=peak=true`）：
  - 综合响度目标 **`-16.0 ± 1.5 LUFS`**（`--target-lufs` / `--lufs-tol`）。
  - 真峰值（True Peak）上限 **`≤ -1.0 dBTP`**（`--tp-max`）：`> -1.0 dBTP` 报 `warn`，`> 0.0 dBTP` 直接判 `fail`（削波风险）。
- **FFT 音画互相关偏移（`--ref-audio`）**：
  - 将成片音轨与参考底片原声按 16kHz 单声道做 FFT 互相关 + 抛物线亚样本插值，输出全局偏移（ms，正数=成片更晚，负数=成片提前）与多窗漂移离散度。
  - 默认容差 **`±10.0 ms`**（`--offset-tol-ms`），超限判 `fail`。
- **AAC Priming 避坑**：
  - AAC 编码包含起始填充。不同封装与解码方式可能影响测量；检查时从音轨开头正常解码，比较整段和多个短窗。
  - **标准做法**：最终封装时优先用 `-c:a copy` 流复制已审定的干净音轨；若因混入音效必须重编码 AAC，须检查/补偿 priming 偏移，并用 `qa_check.py --ref-audio` 门禁实测落在 `±10 ms` 内。

### 5. 人物抠像色彩一致性与对齐（`person_matte.swift` + `alphamerge`）

- **避坑（sRGB 6.5 灰阶进出闪亮）**：
  - `AVAssetImageGenerator` 导出的 RGBA PNG 经过 sRGB 色彩管理，其 RGB 比原始 BT.709 YUV 亮约 **6.5 个灰阶**；在局部时段叠加透明人物层时，进场/出场帧会出现肉眼可见的亮度跳闪。
  - **标准管线**：用 `scripts/person_matte.swift` 默认 `--mode alpha` 只导出单通道 8-bit 灰度 Alpha 遮罩（同时自动测出头顶 `p5` 坐标与可配置遮挡比 `16%–30%` 的字号建议，写入 `head_metrics.json`），再用 FFmpeg `alphamerge` 直接把 Alpha 贴回原始 BT.709 YUV 并编码为 VP9 Alpha WebM：
    ```bash
    # 示例：start=4.5s, duration=5.0s, fps=30 -> 帧区间 135..285
    ffmpeg -y -i clean_base.mp4 -framerate 30 -i matte_alpha/%06d.png \
      -filter_complex "[0:v]trim=start_frame=135:end_frame=285,setpts=PTS-STARTPTS,format=yuv420p[rgb];[1:v]format=gray[a];[rgb][a]alphamerge,format=yuva420p[out]" \
      -map "[out]" -c:v libvpx-vp9 -pix_fmt yuva420p -crf 18 -b:v 0 -auto-alt-ref 0 \
      -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv \
      matte.webm
    ```
  - 该管线实测将抠像进出亮度跳变从 6.5 灰阶降至 **~0.33 灰阶**（完全无感）。
- **`--matte` 对齐检查注意事项**：
  - `qa_check.py --matte` 会在窗口内抽 5 帧比对 `[-2..+2]` 帧偏移下的前景（`alpha > 200`）RGB 均值差，并扫全帧率遮罩面积单帧最大跳变（`> 5%` 报 `warn`）。
  - **必须对照未压黑透、无烧录字幕的干净底片**运行 `--matte`；若直接对照带黑透渐变或烧录字幕的成片，叠加层会误抬 `mean_abs_rgb_diff`。

---

## 三、脚本无法验证项（必须人工复核）

`qa_check.py` 每次运行都会在 JSON 的 `unverifiable_by_script` 字段与 stderr 摘要中显式提醒以下 7 项，交付前须人工把关：

- [ ] **审美与版式**：动效设计感、留白、配色、字幕样式是否协调（脚本只量化不评判）。
- [ ] **刀口听感**：剪辑接口是否有吞字、气口突兀、语气断裂（需人耳逐个听）。
- [ ] **字幕正确性**：同音字、错别字、未登记专有名词与英文大小写（对照词表人工核对）。
- [ ] **内容事实**：口播与动效中的数据、引用、脱敏与示例界面是否真实且不误导。
- [ ] **音效取舍**：音效是否贴合动效动作、是否克制不抢人声（脚本只能测真峰值，不能判断是否合适）。
- [ ] **抠像边缘观感**：发丝、半透明边缘过渡与溢色（脚本只测 `alpha > 200` 内部像素一致性）。
- [ ] **画面构图**：人物主体是否被动效/字幕遮挡、视觉重心与安全区是否合理。

精品口播另按[七项检查](visual-storytelling.md)复核。整体渲染的 UHD 版核对 HEVC、30 fps、BT.709 和 stream.video_bit_rate（实际平均视频码率，单位 bit/s，目标 15000000）。黑金风格检查最长标题、淡入淡出、章节顺序和遮挡。
