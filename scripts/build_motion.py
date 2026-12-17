"""把展厅演示或本期的分镜脚本打包为 1920×1080 HyperFrames 工程。"""
import argparse
import json
import math
from pathlib import Path
import subprocess
import tempfile

from stage.motion_kits import MOTION_KITS_DIR, build_segment, detect_pip_face


def probe_media(path):
    return json.loads(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)]))


def demo_info(demo):
    module = MOTION_KITS_DIR / 'styles/dark-tech-flat/demos.js'
    js = """const {DEMOS} = await import(process.argv[1]);
const demo = DEMOS.find(d => d.id === process.argv[2]);
if (!demo) throw Error('未知演示，可选：' + DEMOS.map(d => d.id).join(', '));
console.log(JSON.stringify({duration: demo.dur, build: demo.build.name}));"""
    return json.loads(subprocess.check_output(
        ['node', '--input-type=module', '-e', js, module.as_uri(), demo], text=True))


def loop_media(src, dst, duration):
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-stream_loop', '-1', '-i',
                    str(src), '-t', str(duration), '-map', '0:v:0', '-c', 'copy', str(dst)],
                   check=True)


def make_project(args, temp):
    original_audio = False
    if args.demo:
        if any((args.video, args.matte, args.duration is not None, args.mix, args.asset, args.captions, args.start, args.auto_face)):
            raise ValueError('本期素材请使用 --scene')
        info = demo_info(args.demo)
        duration = info['duration']
        assets = MOTION_KITS_DIR / 'assets'
        shot, person = temp / 'shot.mp4', temp / 'person.webm'
        loop_media(assets / 'model-room.mp4', shot, duration)
        loop_media(assets / 'model-person.webm', person, duration)
        body = ("import { " + info['build'] + " } from './motion-kits/styles/dark-tech-flat/demos.js';\n"
                + info['build'] + "(host, {hyperframes: true});")
    else:
        duration = args.duration
        if not args.video or duration is None or not math.isfinite(duration) or duration <= 0:
            raise ValueError('--scene 需要 --video 本段底片.mp4 和正数 --duration')
        shot, person = args.video, args.matte
        info = probe_media(shot)
        video = next((t for t in info['streams'] if t['codec_type'] == 'video'), {})
        original_audio = any(t['codec_type'] == 'audio' and t['codec_name'] == 'aac' for t in info['streams'])
        if args.mix:
            mix = probe_media(args.mix)
            audio = next((s for s in mix['streams'] if s['codec_type'] == 'audio'), {})
            if (audio.get('codec_name') != 'aac'
                    or abs(float(audio.get('duration', mix['format']['duration'])) - duration) > 0.1):
                raise ValueError('--mix 需要与本段等长的 AAC 音轨')

        size = (video.get('width'), video.get('height'))
        if size not in ((1920, 1080), (3840, 2160)):
            raise ValueError('本模板需要 1920×1080 或 3840×2160 横屏底片')
        if not args.mix and not original_audio:
            raise ValueError('请提供带 AAC 原声的底片，或传入 --mix')
        if abs(float(video.get('duration', info['format']['duration'])) - duration) > 0.1:
            raise ValueError('--video 应先裁成与 --duration 相同的本段底片')
        if person:
            matte = probe_media(person)
            foreground = next((s for s in matte['streams'] if s['codec_type'] == 'video'), {})
            if (person.suffix.lower() != '.webm' or foreground.get('codec_name') not in ('vp8', 'vp9')
                    or foreground.get('tags', {}).get('alpha_mode') != '1'
                    or (foreground.get('width'), foreground.get('height')) != size
                    or abs(float(matte['format']['duration']) - duration) > 0.1):
                raise ValueError('--matte 须为与本段底片同尺寸、等长且带 Alpha 的 VP8/VP9 WebM')
        pip = detect_pip_face(shot) if args.auto_face else {}
        options = {'hyperframes': True, 'production': True, 'duration': duration, 'timeOffset': args.start,
                   'watermark': False, 'pip': pip, 'shotCenter': pip.get('face', [960, 540]),
                   'assets': {'shot': './assets/aroll.mp4', 'person': './assets/person.webm' if person else None,
                              'personPoster': None, 'shotPoster': None}}
        body = 'const options = ' + json.dumps(options) + ';\n' + args.scene.read_text()
        if args.captions:
            cues = []
            for row in json.loads(args.captions.read_text()):
                start = max(0, row['start'] - args.start)
                end = min(duration, row['end'] - args.start)
                if end > start:
                    cues.append([start, end, row['text'], row.get('en', '')])
            # 分镜脚本提供 stage，定稿字幕覆盖演示文字。
            body += ("\nimport { scheduleSubtitles as setFinalCues } from './motion-kits/core/engine.js';"
                     + "\nsetFinalCues(stage, " + json.dumps(cues).replace('<', r'\u003c') + ");")

    extras = {file.name: file for file in args.asset}
    reserved = {'aroll.mp4', 'person.webm', 'mix.m4a', 'cover.jpg'}
    if len(extras) != len(args.asset) or reserved.intersection(extras):
        raise ValueError('附加素材文件名重复或与工程素材重名')
    return build_segment(temp / 'project', duration=duration, script_body=body,
                         aroll=shot, person_matte=person, voice=bool(args.scene),
                         audio_mix=args.mix, extra_assets=extras, start=args.start,
                         original_audio=original_audio)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--demo', help='展厅中的演示 ID，如 full-flow')
    group.add_argument('--scene', type=Path, help='本期分镜的 JS 模块正文')
    p.add_argument('--video', type=Path, help='已按本段裁好的干净底片（MP4）')
    p.add_argument('--matte', type=Path, help='与底片对齐的透明 WebM')
    p.add_argument('--mix', type=Path, help='与本段等长、已混好音效的 AAC/M4A 音轨')
    p.add_argument('--asset', type=Path, action='append', default=[], help='本段截图等文件，可重复')
    p.add_argument('--auto-face', action='store_true', help='用本机 Vision 查找圆窗人脸位置')
    p.add_argument('--captions', type=Path, help='审定版 subs.json，可添加 en 字段')
    p.add_argument('--start', type=float, default=0, help='本段在审定稿时间线的起点（字幕换算用）')
    p.add_argument('--duration', type=float, help='本段秒数')
    p.add_argument('output', type=Path, help='新工程目录')
    args = p.parse_args()
    if not math.isfinite(args.start) or args.start < 0:
        p.error('--start 需要非负秒数')
    if args.output.exists():
        p.error('工程目录已存在，请另选目录')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
            project = make_project(args, Path(tmp))
            project.rename(args.output)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        p.error(str(exc))
    print(args.output.resolve())


if __name__ == '__main__':
    main()
