# -*- coding: utf-8 -*-
"""Motion Kits → HyperFrames 生产渲染管线（默认暗黑科技扁平风 dark-tech-flat）。

把 templates/motion-kits/（展厅与生产共用的同一份 core/ + styles/<style>/）
直接打包为可逐帧渲染的 HyperFrames 工程，并串联：
1. matte_segment(): 调用 scripts/person_matte.swift (--mode alpha) + FFmpeg alphamerge
   直接贴回原始 BT.709 YUV，输出零 6.5 灰阶进出闪亮的 VP9 Alpha WebM；
2. build_segment(): 生成含 data-composition-id="main" 的 index.html + hyperframes.json
   + 本地 motion-kits/ + assets/；
"""
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import tempfile

SKILL_ROOT = pathlib.Path(__file__).resolve().parents[2]
MOTION_KITS_DIR = SKILL_ROOT / 'templates' / 'motion-kits'
PERSON_MATTE_SWIFT = SKILL_ROOT / 'scripts' / 'person_matte.swift'
DEFAULT_STYLE = 'dark-tech-flat'

ENC_SDR = [
    '-c:v', 'libx264', '-crf', '17', '-preset', 'fast',
    '-g', '30', '-pix_fmt', 'yuv420p',
    '-colorspace', 'bt709', '-color_primaries', 'bt709',
    '-color_trc', 'bt709', '-color_range', 'tv',
]


def available_styles(kits_dir: pathlib.Path = MOTION_KITS_DIR) -> list[str]:
    styles_dir = pathlib.Path(kits_dir) / 'styles'
    if not styles_dir.exists():
        return []
    return sorted(
        p.name for p in styles_dir.iterdir()
        if p.is_dir() and (p / 'theme.css').exists() and (p / 'components.js').exists()
    )


def _probe_video(video: pathlib.Path) -> tuple[float, float]:
    """返回 (fps, duration_s)。"""
    r = subprocess.run(
        ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
         '-show_entries', 'stream=r_frame_rate,duration:format=duration', '-of', 'json', str(video)],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(r.stdout)
    stream = (info.get('streams') or [{}])[0]
    rate = stream.get('r_frame_rate', '30/1')
    num, _, den = rate.partition('/')
    fps = float(num) / float(den or 1) if float(den or 1) else 30.0
    dur = float(stream.get('duration') or (info.get('format') or {}).get('duration') or 0.0)
    return fps, dur


def detect_pip_face(
    video: str | pathlib.Path,
    *,
    samples: int = 6,
    radius_scale: float = 1.05,
    head_lift: float = 0.08,
    diameter: int = 220,
) -> dict:
    """用 macOS Apple Vision 抽帧测人脸中心与推荐圆窗取景半径，避免圆窗裁切半张脸。

    返回可直接传给 createStage(host, { pip }) 的 dict：
      {'face': [fx, fy], 'r': r, 'd': diameter}
    自动约束 r <= 四边最小距离，确保圆窗任意帧不露实拍边缘黑边。
    """
    inp = pathlib.Path(video).resolve()
    _, dur = _probe_video(inp)
    if dur <= 0:
        return {'face': [960, 480], 'r': 280, 'd': diameter}
    ts = [round(dur * (i + 0.5) / max(1, samples), 3) for i in range(max(1, samples))]
    swift_code = f'''
import Foundation
import AVFoundation
import Vision
let url = URL(fileURLWithPath: {json.dumps(str(inp))})
let asset = AVURLAsset(url: url)
let gen = AVAssetImageGenerator(asset: asset)
gen.appliesPreferredTrackTransform = true
gen.requestedTimeToleranceBefore = .zero
gen.requestedTimeToleranceAfter = .zero
var xs: [Double] = [], ys: [Double] = [], rs: [Double] = []
let fw0: Double = 1920, fh0: Double = 1080
for s in {json.dumps(ts)} {{
  if let cg = try? gen.copyCGImage(at: CMTime(seconds: s, preferredTimescale: 600), actualTime: nil) {{
    // Vision returns normalized coordinates. Keep them on the 1920x1080 stage.
    let req = VNDetectFaceRectanglesRequest()
    try? VNImageRequestHandler(cgImage: cg).perform([req])
    if let f = req.results?.max(by: {{ $0.boundingBox.width * $0.boundingBox.height < $1.boundingBox.width * $1.boundingBox.height }}) {{
      let b = f.boundingBox
      let cx = (b.origin.x + b.width / 2.0) * fw0
      let fh = b.height * fh0
      let fw = b.width * fw0
      let cy = (1.0 - (b.origin.y + b.height / 2.0)) * fh0 - fh * {head_lift:.4f}
      let r = max(fw, fh) * {radius_scale:.4f}
      xs.append(cx); ys.append(cy); rs.append(r)
    }}
  }}
}}
if xs.isEmpty {{
  print("{{\\"face\\":[960,480],\\"r\\":280,\\"d\\":{diameter}}}")
}} else {{
  xs.sort(); ys.sort(); rs.sort()
  let m = xs.count / 2
  let cx = xs[m], cy = ys[m]
  let maxR = max(120.0, min(min(cx, fw0 - cx), min(cy, fh0 - cy)) - 4.0)
  let r = min(rs[m], maxR)
  print(String(format: "{{\\"face\\":[%.0f,%.0f],\\"r\\":%.0f,\\"d\\":%d}}", cx, cy, r, {diameter}))
}}
'''
    res = subprocess.run(['swift', '-e', swift_code], capture_output=True, text=True, check=True)
    for line in reversed(res.stdout.strip().splitlines()):
        line = line.strip()
        if line.startswith('{') and line.endswith('}'):
            return json.loads(line)
    return {'face': [960, 480], 'r': 280, 'd': diameter}


def matte_segment(
    input_mp4: str | pathlib.Path,
    out_webm: str | pathlib.Path,
    *,
    start: float | None = None,
    duration: float | None = None,
    head_metrics_out: str | pathlib.Path | None = None,
    max_cover: float = 0.16,
    swift_src: pathlib.Path = PERSON_MATTE_SWIFT,
    bin_path: pathlib.Path | None = None,
) -> pathlib.Path:
    """对输入视频生成无 6.5 灰阶闪亮的 VP9 Alpha 抠像（单通道 Alpha + alphamerge 贴回原始 BT.709 YUV）。"""
    inp = pathlib.Path(input_mp4).resolve()
    out = pathlib.Path(out_webm).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix='mk-matte-') as td:
        td_path = pathlib.Path(td)
        matte_bin = pathlib.Path(bin_path) if bin_path else td_path / 'person-matte'
        if bin_path is None:
            subprocess.run(['swiftc', '-O', str(swift_src), '-o', str(matte_bin)], check=True)
        seg_src = inp
        if start is not None or duration is not None:
            seg_src = td_path / 'seg.mp4'
            cmd = ['ffmpeg', '-v', 'error', '-y']
            if start is not None:
                cmd += ['-ss', f'{start:.4f}']
            if duration is not None:
                cmd += ['-t', f'{duration:.4f}']
            cmd += ['-i', str(inp), *ENC_SDR, '-an', str(seg_src)]
            subprocess.run(cmd, check=True)

        fps, seg_dur = _probe_video(seg_src)
        alpha_dir = td_path / 'alpha'
        alpha_dir.mkdir()
        matte_cmd = [
            str(matte_bin), str(seg_src), str(alpha_dir), '0', f'{seg_dur:.4f}',
            '--fps', f'{fps:.6f}', '--mode', 'alpha', '--max-cover', f'{max_cover:.3f}',
        ]
        if head_metrics_out is not None:
            matte_cmd += ['--head-metrics', str(pathlib.Path(head_metrics_out).resolve())]
        subprocess.run(matte_cmd, check=True)

        subprocess.run(
            [
                'ffmpeg', '-v', 'error', '-y',
                '-i', str(seg_src),
                '-start_number', '0', '-framerate', f'{fps:.6f}', '-i', str(alpha_dir / '%06d.png'),
                '-filter_complex',
                '[0:v]format=yuv420p[rgb];[1:v]format=gray[a];[rgb][a]alphamerge,format=yuva420p[out]',
                '-map', '[out]', '-an',
                '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p',
                '-b:v', '4M', '-auto-alt-ref', '0', '-row-mt', '1', '-g', '30',
                '-colorspace', 'bt709', '-color_primaries', 'bt709',
                '-color_trc', 'bt709', '-color_range', 'tv',
                str(out),
            ],
            check=True,
        )
    return out


def build_segment(
    out_dir: str | pathlib.Path,
    *,
    duration: float,
    script_body: str,
    style: str = DEFAULT_STYLE,
    name: str = 'seg',
    aroll: str | pathlib.Path | None = None,
    person_matte: str | pathlib.Path | None = None,
    cover: str | pathlib.Path | None = None,
    voice: bool = False,
    audio_mix: pathlib.Path | None = None,
    extra_assets: dict[str, str | pathlib.Path] | None = None,
    width: int = 1920,
    height: int = 1080,
    kits_dir: pathlib.Path = MOTION_KITS_DIR,
    start: float = 0,
    original_audio: bool = True,
) -> pathlib.Path:
    """将 motion-kits 样式与场景脚本打包成标准 HyperFrames 工程目录。

    script_body 运行在 `<script type="module">` 内，页面已自动提供：
    - `host`（1920×1080 舞台挂载点）
    - `./motion-kits/core/engine.js`、`primitives.js` 与 `./motion-kits/styles/<style>/components.js`
    - 若传入 aroll/person_matte，已自动复制到 `./assets/aroll.mp4`、`./assets/person.webm`
    注意：script_body 里调用 `createStage(host, { duration, hyperframes: true, ... })`
    即可自动挂好 `window.__timelines["main"]` 和 HyperFrames 视频轨属性。
    """
    kits = pathlib.Path(kits_dir).resolve()
    style_src = kits / 'styles' / style
    if style not in available_styles(kits):
        raise ValueError(f'未知风格 "{style}"，可用风格：{available_styles(kits)}')

    out = pathlib.Path(out_dir).resolve()
    assets_dir = out / 'assets'
    mk_out = out / 'motion-kits'
    out.mkdir(parents=True, exist_ok=False)
    assets_dir.mkdir()

    # 复制 motion-kits 最小运行时（vendor + core + 当前 style）
    for rel in ('vendor', 'core', f'styles/{style}'):
        dst = mk_out / rel
        shutil.copytree(kits / rel, dst)

    if aroll is not None:
        shutil.copy2(pathlib.Path(aroll), assets_dir / 'aroll.mp4')
    if person_matte is not None:
        shutil.copy2(pathlib.Path(person_matte), assets_dir / 'person.webm')
    if cover is not None:
        shutil.copy2(pathlib.Path(cover), assets_dir / 'cover.jpg')
    if extra_assets:
        for fname, src in extra_assets.items():
            dst = assets_dir / fname
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(pathlib.Path(src), dst)

    static_videos = []
    if aroll is not None:
        static_videos.append(
            f'<video id="mk-aroll" class="mk-media clip" src="./assets/aroll.mp4" muted playsinline '
            f'data-start="0" data-duration="{duration:.4f}" data-track-index="0" style="display:none"></video>'
        )
    if person_matte is not None:
        static_videos.append(
            f'<video id="mk-person" class="mk-media clip" src="./assets/person.webm" muted playsinline '
            f'data-start="0" data-duration="{duration:.4f}" data-track-index="1" style="display:none"></video>'
        )
    voice_src = './assets/aroll.mp4'
    if audio_mix:
        shutil.copy2(audio_mix, assets_dir / 'mix.m4a')
        voice_src = './assets/mix.m4a'
    if voice:
        static_videos.append(
            f'<audio id="voice" class="clip" src="{voice_src}" preload="auto" data-start="0" '
            f'data-duration="{duration:.4f}" data-track-index="2"></audio>'
        )
    static_media_html = '\n    '.join(static_videos)

    cover_html = ''
    cover_js = ''
    if cover is not None:
        cover_html = (
            '<img id="mk-cover" src="./assets/cover.jpg" '
            'style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:999;pointer-events:none" />'
        )
        cover_js = (
            '\nconst _cov = document.getElementById("mk-cover");\n'
            'if (_cov && window.__timelines && window.__timelines.main) {\n'
            '  window.__timelines.main.set(_cov, { autoAlpha: 0 }, 1 / 30);\n'
            '}\n'
        )

    page = f'''<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width={width}, height={height}" />
  <title>{name}</title>
  <link rel="stylesheet" href="./motion-kits/core/stage.css" />
  <link rel="stylesheet" href="./motion-kits/styles/{style}/theme.css" />
  <style>
    @font-face {{ font-family: "PingFang SC"; src: local("PingFang SC"); }}
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    html, body {{ width: {width}px; height: {height}px; overflow: hidden; background: #141416; }}
    #root {{ position: relative; width: {width}px; height: {height}px; overflow: hidden; }}
    #host {{ position: relative; width: {width}px; height: {height}px; }}
  </style>
  <script src="./motion-kits/vendor/gsap.min.js"></script>
</head>
<body>
  <div id="root" data-composition-id="main" data-start="0" data-duration="{duration:.4f}" data-width="{width}" data-height="{height}">
    {static_media_html}
    <div id="host"></div>
    {cover_html}
  </div>
  <script type="module">
window.__timelines = window.__timelines || {{}};
const host = document.getElementById("host");
{script_body}
{cover_js}
if (new URLSearchParams(location.search).has('preview')) {{
  const {{ mountPreview }} = await import('./motion-kits/core/preview.js');
  mountPreview(host.motionStage, {{ start: {start}, mixed: {json.dumps(audio_mix is not None)},
    original: {json.dumps(voice and original_audio)}, voice: {json.dumps(voice)} }});
}}
  </script>
</body>
</html>
'''
    (out / 'index.html').write_text(page, encoding='utf-8')
    config = {'name': name, 'style': style, 'duration': round(duration, 4), 'start': start}
    if voice:
        config['finalAudio'] = voice_src
    (out / 'hyperframes.json').write_text(
        json.dumps(config, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )
    return out
