"""导出画板工程，保留已确认的口播音轨。"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from stage.motion_kits import ENC_SDR


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--preview-output', type=Path, help='同时另存本段带字幕和声音的 720p 审片 MP4')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('输出已存在，请使用新文件名')
    if args.preview_output and (args.preview_output.exists() or args.preview_output.resolve() == args.output.resolve()):
        parser.error('审片预览需使用未占用的独立文件名')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    project = args.project.resolve()
    cfg = json.loads((project / 'hyperframes.json').read_text())
    with tempfile.TemporaryDirectory(dir=args.output.parent) as work:
        video = Path(work) / 'render.mp4'
        subprocess.run(['npx', '-y', 'hyperframes@0.10.14', 'render', str(project),
                        '--sdr', '-q', 'delivery', '-w', '4', '--no-best-effort',
                        '-o', str(video.resolve())], check=True,
                       env={**os.environ, 'HYPERFRAMES_NO_TELEMETRY': '1'})
        audio = cfg.get('finalAudio')
        if audio:
            result = Path(work) / 'final.mp4'
            # 分段底片由 th/FFmpeg 输出，音轨已对齐。直接封装，避免再编码导致偏移。
            subprocess.run(['ffmpeg', '-v', 'error', '-i', str(video), '-i', str(project / audio),
                            '-map', '0:v:0', '-map', '1:a:0', '-c', 'copy',
                            '-t', str(cfg['duration']), '-movflags', '+faststart', str(result)],
                           check=True)
        else:
            result = video
        # 安装完整文件；并发调用也不会覆盖另一次导出。
        os.link(result, args.output)
    if args.preview_output:
        args.preview_output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.preview_output.parent) as work:
            preview = Path(work) / 'preview.mp4'
            subprocess.run(['ffmpeg', '-v', 'error', '-i', str(args.output), '-vf', 'scale=1280:-2',
                            *ENC_SDR, '-c:a', 'copy', '-movflags', '+faststart', str(preview)], check=True)
            os.link(preview, args.preview_output)
    print(args.output.resolve())


if __name__ == '__main__':
    main()
