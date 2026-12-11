"""从已审定的带字幕底片和分镜配置生成独立的 HyperFrames 工程。"""
import argparse
import html
import json
import math
import shutil
import subprocess
from pathlib import Path


def probe(video):
    data = subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'stream=width,height,duration', '-of', 'json', video])
    stream = json.loads(data)['streams'][0]
    return stream['width'], stream['height'], float(stream['duration'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('plan', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--sample', type=int, help='只生成指定场景的样片，序号从 1 开始')
    parser.add_argument('--captions', type=Path, help='新组件使用无字幕底片和成片时间字幕 JSON')
    args = parser.parse_args()
    width, height, duration = probe(args.video)
    scenes = json.loads(args.plan.read_text())
    previous_end = 0
    if not isinstance(scenes, list) or not scenes:
        parser.error('分镜配置需要至少一个场景')
    for scene in scenes:
        start, end = scene['start'], scene['end']
        if not previous_end <= start < end <= duration + 0.001 or not scene['text'].strip():
            parser.error('场景须按时间排序，位于底片时长内，互不重叠且有文字')
        previous_end = end
        if 'media' in scene:
            src = args.plan.parent / scene['media']
            if not src.is_file() or src.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp', '.mp4'}:
                parser.error(f'需要可读的图片或 MP4：{src}')
    binary = shutil.which('hyperframes')
    if not binary:
        parser.error('请用 styles/dark-tech/legacy-workflow.md 指定的 npm exec 命令加载 HyperFrames')
    vendor = Path(binary).resolve()
    gsap = next((p for parent in vendor.parents if parent.name == 'hyperframes'
                 for p in sorted(parent.glob('dist/vendor/npm/gsap@*/dist/gsap.min.js'))), None)
    if gsap is None:
        parser.error('没有找到 HyperFrames 自带的 GSAP，请使用指定版本')
    if any('id' in s for s in scenes):
        from motion.project import compile_project
        try:
            compile_project(args, width, height, duration, gsap, scenes)
        except (KeyError, ValueError, TypeError) as exc:
            parser.error(f'分镜配置无效：{exc}')
        return
    if args.captions:
        parser.error('--captions 需要为分镜指定组件 id')
    offset = 0
    if args.sample is not None:
        if not 1 <= args.sample <= len(scenes):
            parser.error('样片序号超出场景数量')
        scenes = [scenes[args.sample - 1]]
        offset = scenes[0]['start']
        duration = scenes[0]['end'] - offset

    args.output.mkdir(parents=True, exist_ok=False)
    assets = args.output / 'assets'
    assets.mkdir()
    shutil.copyfile(gsap, assets / 'gsap.min.js')
    base = assets / 'base.mp4'
    if args.sample is None:
        shutil.copyfile(args.video, base)
    else:
        subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(offset), '-i', args.video,
                        '-t', str(duration), '-c:v', 'libx264', '-c:a', 'aac', base], check=True)
    elements = []
    tweens = []
    for i, scene in enumerate(scenes):
        start = scene['start'] - offset
        length = scene['end'] - scene['start']
        media = ''
        if 'media' in scene:
            src = args.plan.parent / scene['media']
            name = f'scene-{i}{src.suffix.lower()}'
            shutil.copyfile(src, assets / name)
            if src.suffix.lower() == '.mp4':
                media = (f'<video id="insert-{i}" class="clip insert" data-start="{start}" '
                         f'data-duration="{length}" data-track-index="1" muted src="assets/{name}"></video>')
            else:
                media = f'<img class="still" src="assets/{name}" alt="">'
        text = html.escape(scene['text'])
        still = media if media.startswith('<img') else ''
        insert = media if media.startswith('<video') else ''
        elements.append(f'<section id="scene-{i}" class="clip" data-start="{start}" '
                        f'data-duration="{length}" data-track-index="2">'
                        f'<div class="panel" id="card-{i}">{text}</div>{still}</section>{insert}')
        fade = min(0.26, length / 3)
        tweens.append(f'tl.fromTo("#card-{i}", {{opacity:0,y:14}}, '
                      f'{{opacity:1,y:0,duration:{fade},immediateRender:false}}, {start});')
        tweens.append(f'tl.to("#card-{i}", {{opacity:0,duration:{fade}}}, {start + length - fade});')
    page = (Path(__file__).parent.parent / 'assets' / 'dark-tech.html').read_text()
    for key, value in dict(WIDTH=width, HEIGHT=height, DURATION=duration,
                           FONT=max(18, math.ceil(width * .045)), ELEMENTS=''.join(elements),
                           TWEENS='\n'.join(tweens)).items():
        page = page.replace('{{' + key + '}}', str(value))
    (args.output / 'index.html').write_text(page)


if __name__ == '__main__':
    main()
