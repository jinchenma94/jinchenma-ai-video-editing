"""口播剪辑工具。用 scripts/th 运行（会建好 uvx 临时环境）：

  th init <项目> --clip 素材/片段一.MOV --clip 素材/片段二.MOV [--gamma 片段一=1.32]
  th proxy <项目>                 调色代理 + 16k 音频
  th transcribe <项目>            逐字时间转写
  th draft <项目>                 生成待审逐字稿（之后人工标删除线、改错字）
  th cut <项目>                   按审定逐字稿生成剪辑点 work/cuts.json
  th report <项目>                列出接口空白、句首修复和波峰刀口
  th check <项目>                 逐接口单独转写、扫头尾短声，列出需要听的地方
  th map <项目> 1:44 3:01 ...     审核版时间 → 原素材位置和附近的字
  th render <项目> <输出.mp4> [--subs] [--no-timecode]
  th verify <视频>                重新转写成片，检查吞字、带字

项目配置在 <项目>/工程文件/work/edit.json。
"""
import argparse, difflib, json, math, os, re, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

FPS = 30
SR = 16000
SENTENCE_END = set("。！？!?")
SKIP = set(' ,.。,，?？!！、：:；;“”"')
MODEL = 'mlx-community/whisper-large-v3-turbo'

# 剪辑节奏参数
HEAD = 0.25                     # 找不到安静处时，入点最多往前留 0.25 秒
HOOK_SECONDS = 5.0
CUT_MODES = {
    'relaxed': dict(lead=0.10, hook_limit=0.30, join_limit=0.45, join_head=0.12, target=0.28),
    'strict': dict(lead=0.06, hook_limit=0.22, join_limit=0.40, join_head=0.08, target=0.16),
}
TAIL_SETTLE_MAX = 0.6             # 找尾音收束点时，最多往后搜索 0.6 秒
HEAD_REVIEW_WINDOW = 2.6
HEAD_SHORT_MAX, HEAD_SHORT_GAP, HEAD_RETAKE_GAP = 0.45, 0.18, 0.60
END_HOLD = 0.5                   # 全片最后一句收住后再留这么久，不戛然而止
LAST_CHAR_KEEP = 0.30            # 句尾轻声字保护：出点至少在最后一个字开始后 0.3 秒
VOICE_RMS, VOICE_FLAT = 0.05, 0.22  # 估计浊音区域，不能区分吸气、呼气和清辅音
SPEECH_P95 = 0.17                # 分析前把音量统一到这个水平
SILENCE_RMS, SILENCE_MIN = 0.012, 0.06  # 能量低于它、持续超过这个秒数算字间静音
SNAP_IN, SNAP_OUT = 0.35, 0.35   # 切点到真实声音边界的最大吸附距离
SHORT_BLIP = 0.18                # 短于这个秒数、又隔着静音的声音，算带出来的字或杂音
LONG_GAP_BLIP = 0.35, 0.30       # 稍长的短声（说了半截的词），隔着更长的静音时也算

# 字幕规则
MAX_EM = 13                      # 一行最多字宽，汉字 1、英文数字 0.55
FILLERS = {'啊', '呃', '哎', '嗯', '哦'}
NO_LINE_START = '的了呢吧嘛呀'
NO_LINE_END = '先也再把将向从对给'
SUB_TOP = 1250                   # 字幕在 1080x1920 画面里的上沿位置（短视频安全区内）
DEFAULT_SIZE = [1080, 1920]      # 画幅和字幕位置可在 edit.json 里用 size、sub_top 覆盖


# ---------- 项目与配置 ----------

def work(project):
    return Path(project) / 'work'

def media_inputs(project):
    """调色代理和分析音轨。它们是剪辑输入，放在工程内，不放可整目录删除的 临时/。"""
    project = Path(project)
    return work(project) / '制作素材' if project.name == '工程文件' else work(project)

def check_input_paths(project, cfg):
    project = Path(project).resolve()
    root = project.parent if project.name == '工程文件' else project
    temporary = root / '临时'
    inputs = [project / cfg['transcript']]
    for clip in cfg['clips']:
        inputs.extend((project / clip.get('file', ''),
                       media_inputs(project) / f"graded_{clip['id']}.mp4",
                       media_inputs(project) / f"a_{clip['id']}.wav"))
    for path in inputs:
        if temporary in path.resolve().parents or temporary in Path(os.path.abspath(path)).parents:
            sys.exit(f'工程输入指向临时目录：{path}。请将依赖移入素材或工程目录，并更新 edit.json 的引用。')

def load_cfg(project):
    p = work(project) / 'edit.json'
    if not p.exists():
        sys.exit(f'没有 {p}，先运行 th init')
    cfg = json.loads(p.read_text())
    check_input_paths(project, cfg)
    return cfg

def save_cfg(project, cfg):
    (work(project) / 'edit.json').write_text(json.dumps(cfg, ensure_ascii=False, indent=1))

def cut_parameters(cfg):
    mode = (cfg or {}).get('cut_mode', 'relaxed')
    if not isinstance(mode, str) or mode not in CUT_MODES:
        sys.exit(f'不支持的 cut_mode：{mode}（可选：relaxed / strict）')
    return CUT_MODES[mode]

def run(args, **kw):
    subprocess.run([str(a) for a in args], check=True, **kw)

def fmt(t):
    return f'{int(t // 60)}:{t % 60:04.1f}'

def parse_time(s):
    if ':' in s:
        m, sec = s.split(':')
        return int(m) * 60 + float(sec)
    return float(s)


# ---------- init / proxy / transcribe / draft ----------

def cmd_init(a):
    w = work(a.project); w.mkdir(parents=True, exist_ok=True)
    if (w / 'edit.json').exists():
        sys.exit('项目已有 edit.json，请沿用项目或另选空目录')
    if len(set(Path(f).stem for f in a.clip)) != len(a.clip):
        sys.exit('素材文件主名重复，请用唯一名称的副本建项目')
    gam = dict(g.split('=') for g in a.gamma)
    default_gamma = float(os.environ.get('TH_DEFAULT_GAMMA', 1.0))  # 本机灯光偏暗时由调用方统一设置
    clips = []
    for f in a.clip:
        cid = Path(f).stem
        clips.append({'id': cid, 'file': f, 'gamma': float(gam.get(cid, default_gamma)),
                      'contrast': 1.0, 'saturation': 1.0})
    draft = '口播逐字稿-待审.md'
    if Path(a.project).name == '工程文件':
        for name in ('素材', '临时', '成品'):
            (Path(a.project).parent / name).mkdir(exist_ok=True)
        draft = 'work/' + draft
    cfg = {'clips': clips, 'transcript': draft, 'exclude': []}
    check_input_paths(a.project, cfg)
    save_cfg(a.project, cfg)
    print(json.dumps(cfg, ensure_ascii=False, indent=1))

def cmd_proxy(a):
    cfg = load_cfg(a.project); w = work(a.project)
    media_inputs(a.project).mkdir(parents=True, exist_ok=True)
    for c in cfg['clips']:
        src = Path(a.project) / c['file'] if not Path(c['file']).is_absolute() else Path(c['file'])
        out = media_inputs(a.project) / f"graded_{c['id']}.mp4"
        if not out.exists():
            # 默认竖屏 9:16，其他画幅在 edit.json 里写 size；夜景偏暗时调大 gamma
            W, H = cfg.get('size', DEFAULT_SIZE)
            run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf',
                 f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1,hqdn3d=1.5:1.5:4:4,eq=gamma={c['gamma']}:contrast={c.get('contrast', 1.0)}:saturation={c.get('saturation', 1.0)}",
                 '-af', 'loudnorm=I=-16:TP=-1.5', '-ar', '48000', '-c:v', 'libx264', '-crf', '20', '-preset', 'fast',
                 '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', out])
        wav = media_inputs(a.project) / f"a_{c['id']}.wav"
        if not wav.exists():
            run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vn', '-ac', '1', '-ar', SR, wav])
        print('ok', c['id'])

def transcribe_file(wav, prompt=None):
    import mlx_whisper
    return mlx_whisper.transcribe(str(wav), path_or_hf_repo=MODEL, language='zh', word_timestamps=True,
                                  initial_prompt=prompt, condition_on_previous_text=False)

def cmd_transcribe(a):
    cfg = load_cfg(a.project); w = work(a.project)
    for c in cfg['clips']:
        out = w / f"asr_{c['id']}.json"
        if out.exists() and not a.force:
            print('已有', out.name); continue
        r = transcribe_file(media_inputs(a.project) / f"a_{c['id']}.wav", cfg.get('prompt'))
        out.write_text(json.dumps(r, ensure_ascii=False))
        print('ok', c['id'], len(r['segments']), '段')

DRAFT_HEAD = """# {title} · 口播逐字稿（待审）

## 怎么改

- **普通文字**：保留的内容。
- **~~删除线~~**：打算剪掉的内容。
- **{{词}}**：保留原声，只从字幕隐藏括号内的词。
- **想剪掉**：直接删掉那段文字。**想恢复**：去掉两边的 `~~`。
- **字幕写错了**：直接改字，只影响字幕，不影响剪辑。
- **调顺序**：把段落挪到想要的位置。
- **[?…]**：没听清或按意思改过的地方。同意就把整个 `[?…]` 删掉；不同意就直接改前面的字；有话要说写在方括号里面。方括号外面别加"确认"之类的字，外面的字都会进字幕。

每段上方引用行里的编号和时间供定位用，反馈时可直接报编号。

句子中间删几个字（口误）会有小跳剪；想保留原声、只在字幕里去掉，用单层花括号包住该词。

---
"""

def cmd_draft(a):
    cfg = load_cfg(a.project)
    out = Path(a.project) / cfg['transcript']
    if out.exists() and not a.force:
        sys.exit(f'{out} 已存在，不覆盖（用 --force）')
    project = Path(a.project)
    title = project.parent.name if project.name == '工程文件' else project.name
    parts = [DRAFT_HEAD.format(title=title)]
    for k, c in enumerate(cfg['clips'], 1):
        parts.append(f"\n## 片段{k}（{c['id']}）\n")
        r = json.loads((work(a.project) / f"asr_{c['id']}.json").read_text())
        for idx, s in enumerate(r['segments'], 1):
            text = re.sub(r'[，。,!?！？、]+|(?<!\d)\.|\.(?!\d)', ' ', s['text']).strip()
            if text:
                parts.append(f"\n> {k}.{idx} · {fmt(s['start'])}\n\n{text}\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(''.join(parts))
    print('写入', out)


# ---------- 音频分析 ----------

class Audio:
    def __init__(self, path):
        x, _ = sf.read(str(path))
        # 只影响切点分析，不改成片声音；小音量素材否则会被整段判成静音
        n = 320; e = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(axis=1))
        p95 = float(np.percentile(e, 95)) if len(e) else 0
        self.x = x * (SPEECH_P95 / p95) if p95 > 1e-5 else x
        en = e * (SPEECH_P95 / p95) if p95 > 1e-5 else e
        self.floor = float(np.percentile(en, 5)) if len(en) else 0   # 底噪：房间安静时的能量

    def frame(self, t, dur=0.02):
        return self.x[max(int(t * SR), 0):int((t + dur) * SR)]

    def gaps(self, lo, hi, hop=0.02, threshold=SILENCE_RMS):
        """[lo, hi] 里的静音段 [(起, 止)]"""
        res, start = [], None
        for t in np.arange(max(lo, 0), hi, hop):
            s = self.frame(t, hop)
            quiet = len(s) > 0 and float(np.sqrt((s ** 2).mean())) < threshold
            if quiet and start is None:
                start = t
            elif not quiet and start is not None:
                if t - start >= SILENCE_MIN - 1e-8:
                    res.append((float(start), float(t)))
                start = None
        if start is not None and hi - start >= SILENCE_MIN - 1e-8:
            res.append((float(start), float(hi)))
        return res

    def snap_in(self, cur, char_start):
        """入点吸附到真实开口处：第一个字的时间落在静音里，就走到这段静音末尾（转写常标早）；
        落在声音里，只往前找最近的静音。绝不往后越过声音，否则会吞字"""
        g = self.gaps(char_start - SNAP_IN, char_start + SNAP_IN)
        inside = [x for x in g if x[0] <= char_start < x[1]]
        if inside:
            return inside[0][1] - 0.03
        before = [x[1] for x in g if x[1] <= char_start]
        return before[-1] - 0.03 if before else cur

    def snap_out(self, cur, char_end, last_char_start):
        """出点吸附到离最后一个字最近的静音段开头，但不早于句尾轻声字保护线"""
        g = self.gaps(char_end - SNAP_OUT, char_end + SNAP_OUT)
        cand = [x[0] + 0.05 for x in g if x[0] + 0.05 >= last_char_start + 0.1]
        if not cand:
            return cur
        return min(cand, key=lambda v: abs(v - char_end))

    def voiced(self, a, b, hop=0.02):
        ts = np.arange(a, b, hop); on = []
        for t in ts:
            s = self.frame(t, hop)
            if len(s) < 8:
                on.append(False); continue
            sp = np.abs(np.fft.rfft(s * np.hanning(len(s)))) + 1e-9
            flat = np.exp(np.log(sp).mean()) / sp.mean()
            on.append(np.sqrt((s ** 2).mean()) > VOICE_RMS and flat < VOICE_FLAT)
        on = np.array(on, dtype=bool)
        adjacent = on[:-1] & on[1:]
        on[:] = False
        on[:-1] |= adjacent
        on[1:] |= adjacent   # 连续两帧才算，首尾两帧不能互相确认
        return ts, on


def timed_chars(segments, offset=0):
    chars = []
    for s in segments:
        for w in s.get('words', []):
            cs = [c for c in w['word'] if c not in SKIP]
            d = (w['end'] - w['start']) / max(len(cs), 1)
            start = offset + w['start']
            chars += [(c, start + k * d, start + (k + 1) * d) for k, c in enumerate(cs)]
    return chars


def asr_chars(project, cid):
    result = json.loads((work(project) / f'asr_{cid}.json').read_text())
    return timed_chars(result['segments'])


# ---------- cut ----------

def parse_transcript(project, cfg):
    """逐字稿 → 每个素材的 [(字, 保留?, 断句?, 顺序, 句首?, 藏字幕?, 字内分隔符)]"""
    ids = sorted((c['id'] for c in cfg['clips']), key=len, reverse=True)
    doc = {i: [] for i in ids}; src = None; order = 0
    body = (Path(project) / cfg['transcript']).read_text().split('---', 1)[-1]
    for line in body.splitlines():
        if re.match(r'#+\s*(动效)?剪辑脚本', line):
            break
        if line.lstrip().startswith('>'):
            continue
        if line.startswith('##'):
            hit = [i for i in ids if i in line]
            src = hit[0] if hit else src
            continue
        line = re.sub(r'^\s*\[\d{2,}:[0-5]\d\]\s*', '', line)
        line = re.sub(r'\[(?:\?|已改)[^\]]*\]', '', line).strip()
        line = line.replace('保留原声', '')
        if not line or src is None:
            continue
        brk = sentence_start = True
        for k, part in enumerate(re.split(r'~~', line)):
            hidden = set()
            plain = []
            cursor = 0
            for mark in re.finditer(r'\{([^{}]+)\}', part):
                plain.extend(part[cursor:mark.start()])
                hidden.update(range(len(plain), len(plain) + len(mark[1])))
                plain.extend(mark[1])
                cursor = mark.end()
            plain.extend(part[cursor:])
            separator = ''
            for j, c in enumerate(plain):
                if c in SKIP:
                    before = plain[j - 1] if j else ''
                    after = plain[j + 1] if j + 1 < len(plain) else ''
                    decimal = c == '.' and before.isdigit() and after.isdigit()
                    word_space = c == ' ' and all(ch.isascii() and ch.isalnum() for ch in (before, after))
                    if decimal or word_space:
                        separator = c
                    else:
                        brk = True
                        sentence_start |= c in SENTENCE_END or c == '.'
                    continue
                doc[src].append((c, k % 2 == 0, brk, order, sentence_start, j in hidden, separator))
                brk = sentence_start = False
                separator = ''
                order += 1
    return doc

def alignment(draft, source, offset=0, *, retain_corrections=False):
    matched = {}
    matcher = difflib.SequenceMatcher(None, draft, source, autojunk=False)
    for tag, a, b, lo, hi in matcher.get_opcodes():
        # A spelling correction keeps its original audio. Actual insertions and
        # deletions remain unmapped so they cannot restore a removed take.
        replaced = retain_corrections and tag == 'replace' and b-a == hi-lo
        if tag == 'equal' or replaced:
            matched.update((i, offset+lo+i-a) for i in range(a,b))
    return matched


def sentence_runs(draft):
    """一句一行的审定稿，另外识别句末标点及明确的句中删字。"""
    runs = []
    for i, row in enumerate(draft):
        if not row[1]:
            continue
        if not runs or row[4] or runs[-1][-1] != i - 1:
            runs.append([])
        runs[-1].append(i)
    return runs


def last_complete_match(sentence, source, lo, hi, blocked):
    """从后往前找首尾都齐的候选，容许长句中少量 ASR 错字。"""
    anchor = sentence[:2] if len(sentence) >= 8 else sentence
    tolerance = len(sentence) // 8 if len(sentence) >= 8 else 0
    starts = [m.start() for m in re.finditer(f'(?={re.escape(anchor)})', source[lo:hi])]
    for relative in reversed(starts):
        first = lo + relative
        best = None
        for stop in range(first + len(sentence) - tolerance,
                          min(hi, first + len(sentence) + tolerance) + 1):
            if not source[first:stop].endswith(sentence[-len(anchor):]):
                continue
            if any(i in blocked for i in range(first, stop)):
                continue
            match = alignment(sentence, source[first:stop], first)
            errors = max(len(sentence), stop - first) - len(match)
            if errors <= tolerance and (best is None or errors < best[0]):
                best = (errors, first, stop, match)
        if best is not None:
            return best[1:]
    return None


def build_cuts(project, cfg, audio_by_clip=None):
    params = cut_parameters(cfg)
    doc = parse_transcript(project, cfg)
    locked = {
        (take['clip'], ''.join(ch for ch in take['text'] if ch not in SKIP)): take
        for take in cfg.get('takes', [])
    }
    if len(locked) != len(cfg.get('takes', [])):
        sys.exit('takes 里的素材和句子需要唯一')
    selected, pending = [], []
    sources = {}
    audio_by_clip = {} if audio_by_clip is None else audio_by_clip
    for cid, draft in doc.items():
        if not draft:
            continue
        words = asr_chars(project, cid)
        if cid not in audio_by_clip:
            audio_by_clip[cid] = Audio(media_inputs(project) / f'a_{cid}.wav')
        audio = audio_by_clip[cid]
        sources[cid] = words
        duration = len(audio.x) / SR
        source = ''.join(word[0] for word in words)
        body = ''.join(row[0] for row in draft)
        mapped = alignment(body, source, retain_corrections=True)
        blocked = {j for i, j in mapped.items() if not draft[i][1]}
        runs = sentence_runs(draft)
        anchors = [[mapped[i] for i in run if i in mapped] for run in runs]
        last_end = 0
        next_start = len(words)
        previous_limits = []
        for idx in anchors:
            previous_limits.append(last_end)
            if idx:
                last_end = idx[-1] + 1
        next_limits = []
        for idx in reversed(anchors):
            next_limits.append(next_start)
            if idx:
                next_start = idx[0]

        for run, idx, lo, hi in zip(runs, anchors, previous_limits, reversed(next_limits)):
            sentence = body[run[0]:run[-1] + 1]
            take = locked.pop((cid, sentence), None)
            if take:
                start, end = take['in'], take['out']
                if not 0 <= start < end <= duration:
                    sys.exit(f'takes 时间范围无效：{cid}「{sentence}」')
                local = [i for i, word in enumerate(words) if start <= word[1] < end]
                first = local[0] if local else lo
                stop = local[-1] + 1 if local else lo
                match = alignment(sentence, source[first:stop], first)
            else:
                complete = last_complete_match(sentence, source, lo, hi, blocked)
                if complete is not None:
                    first, stop, match = complete
                elif idx:
                    first, stop = idx[0], idx[-1] + 1
                    match = {i: mapped[j] for i, j in enumerate(run) if j in mapped}
                else:
                    pending.append(f'{cid}「{sentence}」找不到原声')
                    continue

                # Whisper 有时把两次重录识别成一句，把中间漏掉的声音算到一个字上。
                stretched = any(w[2] - w[1] > 1.6 for w in words[first:stop])
                exact = sum(sentence[i] == source[j] for i, j in match.items())
                mismatch = max(stop - first, len(sentence)) - exact
                gap = any(words[b][1] - words[a][2] > 1.6 for a, b in zip(idx, idx[1:]))
                if stretched or (complete is None and (mismatch > max(4, len(sentence) // 5) or gap)):
                    pending.append(f'{cid} {fmt(words[first][1])}「{sentence}」整句范围不确定')
                start, end = words[first][1], words[stop - 1][2]

            times = {i: words[j][1] for i, j in match.items()}
            if take:
                # 原始 ASR 漏了部分词时，字幕仍能在已核实的原片范围内排开。
                timing = {-1: start, **times, len(run): end}
                positions = sorted(timing)
                fitted = np.interp(range(len(run)), positions, [timing[i] for i in positions])
                times = dict(enumerate(fitted.tolist()))
            chars = []
            for i, j in enumerate(run):
                ch, _, brk, _, _, hidden, separator = draft[j]
                row = [ch, times.get(i), brk or i == 0]
                if hidden or separator:
                    row.append(hidden)
                if separator:
                    row.append(separator)
                chars.append(row)
            selected.append(dict(order=draft[run[0]][3], draft_start=run[0], draft_end=run[-1],
                                 first=first, stop=stop, speech_in=start, speech_out=end,
                                 locked=bool(take), chars=chars, clip=cid, head_chars=len(chars)))
    if pending:
        sys.exit('请复听以下句子，在 edit.json 的 takes 填写已核实的完整录音范围：\n' + '\n'.join(pending))
    if locked:
        cid, sentence = next(iter(locked))
        sys.exit(f'takes 找不到对应的保留句：{cid}「{sentence}」')
    groups, elapsed = [], 0.0
    for cur in sorted(selected, key=lambda x: x['order']):
        prev = groups[-1] if groups else None
        join_time = elapsed + (prev['speech_out'] - prev['speech_in'] if prev else 0)
        limit = params['hook_limit'] if join_time < HOOK_SECONDS else params['join_limit']
        if (prev and prev['clip'] == cur['clip'] and not prev['locked'] and not cur['locked']
                and prev['draft_end'] + 1 == cur['draft_start'] and prev['stop'] == cur['first']
                and (not cfg.get('tighten', True) or cur['speech_in'] - prev['speech_out'] < limit)):
            prev.update(stop=cur['stop'], draft_end=cur['draft_end'], speech_out=cur['speech_out'])
            prev['chars'].extend(cur['chars'])
        else:
            elapsed = join_time
            groups.append(cur)

    cuts = []
    for group in groups:
        cid = group['clip']
        audio, words = audio_by_clip[cid], sources[cid]
        start, end = group['speech_in'], group['speech_out']
        tail_limit = len(audio.x) / SR
        if not group['locked']:
            first, stop = group['first'], group['stop']
            prev_end = min(start, words[first - 1][2]) if first else 0
            if stop < len(words):
                tail_limit = max(end, words[stop][1])
            start = max(prev_end, min(start, audio.snap_in(max(prev_end, start - HEAD), start)))
            end = min(tail_limit, max(end, audio.snap_out(end, end, words[stop - 1][1])))
        cuts.append({**group, 'in': start, 'out': end, 'tail_limit': tail_limit})
    for p, q in zip(cuts, cuts[1:]):
        if p['clip'] != q['clip'] or p['out'] <= q['in'] or p['in'] > q['in']:
            continue
        if not p['locked'] and p['speech_out'] <= q['in']:
            p['out'] = q['in']
        elif not q['locked'] and p['out'] <= q['speech_in']:
            q['in'] = p['out']
        else:
            sys.exit(f"两句的原片范围重叠，请核对 takes：{p['clip']} {fmt(q['in'])}")
    return cuts


def split_cut(cut, pieces):
    """按时间段拆片段，逐字时间跟着分过去。
    识别时间有误差，落在被剪掉区间里的字归给后一段（声音其实在后一段开头）"""
    groups = [[] for _ in pieces]; last_t = cut['in']
    for ch in cut['chars']:
        t = ch[1] if ch[1] is not None else last_t
        last_t = t
        k = min(sum(pe <= t for _, pe in pieces), len(pieces) - 1)
        groups[k].append(list(ch))
    out = []
    for (ps, pe), mine in zip(pieces, groups):
        if pe - ps <= 0.05:
            continue
        if mine:
            mine[0][2] = True
        piece = {**cut, 'in': round(ps, 2), 'out': round(pe, 2), 'chars': mine}
        if ps != cut['in']:
            piece.pop('head_repair', None)
        out.append(piece)
    return out

def voiced_span(au, a, b):
    ts, on = au.voiced(a, b)
    i = np.where(on)[0]
    if not len(i):
        return a, b
    return float(ts[i[0]]), min(b, float(ts[i[-1]] + 0.02))

def confirmed_head(audio, cut, start, end, *, check_sentence=False, prompt=None):
    """用候选入点之后的原声独立验证正文开头，需要时也核对第一个整句。"""
    try:
        import mlx_whisper

        sample = audio.frame(start, end - start).astype(np.float32)
        result = mlx_whisper.transcribe(sample, path_or_hf_repo=MODEL, language='zh',
                                       temperature=0, word_timestamps=True,
                                       condition_on_previous_text=False, initial_prompt=prompt)
    except (ImportError, OSError, RuntimeError) as error:
        print(f'句首短窗转写不可用，保留原入点：{error}', file=sys.stderr)
        return []

    count = cut.get('head_chars', len(cut['chars']))
    want = ''.join(ch[0] for ch in cut['chars'][:count if check_sentence else min(count, 12)]).lower()
    heard = timed_chars(result['segments'], start)
    if not want or not heard or heard[0][1] > start + 0.45:
        return []
    got = ''.join(ch.lower() for ch, _, _ in heard)
    if got[:min(4, len(want))] != want[:4]:
        return []
    matched = alignment(want, got[:len(want) + 2])
    if len(matched) < len(want) - (max(1, len(want) // 8) if len(want) >= 8 else 0):
        return []
    if check_sentence:
        # 跨录次时要求整句连续出现，避免接受前后拼接出的同一句。
        if not got.startswith(want):
            return []
        first_sentence = heard[:len(want)]
        if any(b[1] - a[2] >= HEAD_RETAKE_GAP for a, b in zip(first_sentence, first_sentence[1:])):
            return []
        return [(i, heard[i][1]) for i in range(len(want))]
    return [(i, heard[j][1]) for i, j in matched.items()]


def update_head_times(cut, matched, before):
    for index, time in matched:
        old = cut['chars'][index][1]
        if old is None or old < before:
            cut['chars'][index][1] = time


def repair_heads(cuts, audio_by_clip, prompt=None):
    """仅在独立转写确认后，跨过孤立短声或疑似重录断层。"""
    for i, cut in enumerate(cuts):
        if cut['locked'] or (i and is_contiguous(cuts[i - 1], cut)):
            continue
        start = cut['in']
        audio = audio_by_clip[cut['clip']]
        horizon = min(cut['out'], start + HEAD_REVIEW_WINDOW)
        gaps = audio.gaps(start, horizon, hop=0.01)
        early = [ch[1] for ch in cut['chars'][:5] if ch[1] is not None]
        if not early:
            continue
        for j in range(len(gaps) - 1, -1, -1):
            left, right = gaps[j]
            burst = left - (gaps[j - 1][1] if j else start)
            gap = right - left
            if right >= horizon - 0.02 or burst < 0.04 or left > early[-1] + 0.12:
                continue
            retake = gap >= HEAD_RETAKE_GAP and cut['speech_in'] < left
            short = gap >= HEAD_SHORT_GAP and burst <= HEAD_SHORT_MAX
            if not (retake or short):
                continue
            candidate = round(right - 0.10, 2)
            if candidate <= start:
                continue
            end = min(cut['out'], right + (12.0 if retake else 3.5))
            matched = confirmed_head(audio, cut, candidate, end, check_sentence=retake, prompt=prompt)
            if not matched:
                continue
            update_head_times(cut, matched, end if retake else right)
            cut['in'] = cut['speech_in'] = candidate
            label = '重定界断层' if retake else '清理句首短声'
            cut['head_repair'] = f'{label} {start:.2f} → {candidate:.2f}s（静音 {gap:.2f}s，独立转写确认）'
            break
    return cuts


def tighten_joins(project, cuts, cfg=None, audio_by_clip=None):
    if not cuts or not (cfg or {}).get('tighten', True):
        return cuts
    params = cut_parameters(cfg)
    audio_by_clip = audio_by_clip if audio_by_clip is not None else {
        cid: Audio(media_inputs(project) / f'a_{cid}.wav') for cid in {c['clip'] for c in cuts}}
    spans = [voiced_span(audio_by_clip[c['clip']], c['in'], c['out']) for c in cuts]
    elapsed = 0.0
    for i, following in enumerate(cuts):
        previous = cuts[i - 1] if i else None
        if previous:
            elapsed += previous['out'] - previous['in']
            if is_contiguous(previous, following):
                continue
        if previous is None:
            limit = head = params['lead']
        elif elapsed < HOOK_SECONDS:
            limit, head = params['hook_limit'], 0.08
        else:
            limit, head = params['join_limit'], params['join_head']
        onset = spans[i][0]
        tail = max(0, previous['out'] - spans[i - 1][1]) if previous else 0
        if tail + onset - following['in'] < limit:
            continue
        if not following['locked'] and not following.get('head_repair'):
            audio = audio_by_clip[following['clip']]
            target = onset - head
            gaps = audio.gaps(max(following['in'], onset - 0.42), onset, hop=0.01)
            for left, right in reversed(gaps):
                candidate = round(min(target, right - 0.04), 2)
                if candidate < max(left + 0.02, following['in'] + 0.02):
                    continue
                # 低能量只说明这里适合做候选。跨过 ASR 起音前须再听到原句。
                if candidate > following['speech_in']:
                    end = min(following['out'], onset + 3.5)
                    matched = confirmed_head(audio, following, candidate, end,
                                             prompt=(cfg or {}).get('prompt'))
                    if not matched:
                        break
                    update_head_times(following, matched, candidate)
                following['in'] = candidate
                break
        if previous and 'tail_safe' in previous and tail + onset - following['in'] > params['target']:
            safe = previous['tail_safe']
            elapsed -= previous['out'] - safe
            previous['out'] = safe
    return cuts


def settle_tails(project, cuts, audio_by_clip=None):
    """保留尾音和相连的气声，只允许接口收掉已确认的静音。"""
    audio_by_clip = audio_by_clip if audio_by_clip is not None else {
        cid: Audio(media_inputs(project) / f'a_{cid}.wav') for cid in {c['clip'] for c in cuts}}
    for i, cut in enumerate(cuts):
        following = cuts[i + 1] if i + 1 < len(cuts) else None
        if cut['locked'] or (following and is_contiguous(cut, following)):
            continue
        audio = audio_by_clip[cut['clip']]
        limit = min(cut['out'] + TAIL_SETTLE_MAX, cut.get('tail_limit', len(audio.x) / SR))
        if following and following['clip'] == cut['clip'] and cut['out'] <= following['in']:
            limit = min(limit, following['in'])
        threshold = min(SILENCE_RMS, max(0.001, audio.floor * 3))
        # 第一处连续 60ms 的低能量区之后可能有新声，不能跨过去另找安静点。
        gap = next(iter(audio.gaps(cut['speech_out'], limit, hop=0.01, threshold=threshold)), None)
        if gap is None:
            continue
        left, right = gap
        last = max((ch[1] for ch in cut['chars'] if ch[1] is not None), default=cut['speech_out'])
        safe = math.ceil(max(left + 0.02, last + LAST_CHAR_KEEP) * 100 - 1e-7) / 100
        if safe > right - 0.02:
            continue
        if cut['out'] <= right:
            cut['tail_safe'] = safe
        cut['out'] = max(cut['out'], safe)
        if following is None:
            cut['out'] = max(cut['out'], min(safe + END_HOLD, right))
    return cuts


def apply_excludes(cfg, cuts):
    """edit.json 里 exclude: [[素材, 起, 止], ...] —— 审核时点名要剪掉的咳嗽、咂嘴、多余的字"""
    res, carry = [], []
    for c in cuts:
        if carry:  # 上一段被整段剪掉时，它的字归给这一段（识别时间有误差，声音其实在这里）
            nxt = [list(x) for x in c['chars']]
            if nxt:
                nxt[0][2] = False   # 和上一段的字接成一句，不在这里断字幕
            c = {**c, 'chars': carry + nxt}; carry = []
        pieces = [(c['in'], c['out'])]
        for cid, x0, x1 in cfg.get('exclude', []):
            if cid != c['clip']:
                continue
            nxt = []
            for ps, pe in pieces:
                if x1 <= ps or x0 >= pe:
                    nxt.append((ps, pe)); continue
                if x0 > ps:
                    nxt.append((ps, x0))
                if x1 < pe:
                    nxt.append((x1, pe))
            pieces = nxt
        if not pieces:
            carry = c['chars']; continue
        res += split_cut(c, pieces) if pieces != [(c['in'], c['out'])] else [c]
    return res

def apply_adjusts(cfg, cuts):
    """edit.json 里 adjust: [[素材, 该段内的时间, 新入点或 null, 新出点或 null], ...] —— 切点需要往外放时用"""
    for cid, t, new_in, new_out in cfg.get('adjust', []):
        hit = [c for c in cuts if c['clip'] == cid and c['in'] <= t < c['out']]
        if not hit:
            sys.exit(f'adjust 找不到包含 {t} 的片段')
        if new_in is not None:
            hit[0]['in'] = new_in
        if new_out is not None:
            hit[0]['out'] = new_out
    return cuts

def cmd_cut(a):
    cfg = load_cfg(a.project)
    audio = {}
    cuts = build_cuts(a.project, cfg, audio)
    if cfg.get('tighten', True):
        repair_heads(cuts, audio, cfg.get('prompt'))
    cuts = settle_tails(a.project, cuts, audio)
    cuts = tighten_joins(a.project, cuts, cfg, audio)
    cuts = apply_excludes(cfg, cuts)
    cuts = apply_adjusts(cfg, cuts)
    for c in cuts:
        c['in'], c['out'] = round(c['in'], 2), round(c['out'], 2)
        for key in ('order', 'first', 'stop', 'draft_start', 'draft_end', 'speech_in', 'speech_out',
                    'locked', 'head_chars', 'tail_limit', 'tail_safe'):
            c.pop(key, None)
    (work(a.project) / 'cuts.json').write_text(json.dumps(cuts, ensure_ascii=False))
    t = 0
    for c in cuts:
        print(f"{fmt(t):>7}  {c['clip']} {c['in']:7.2f}-{c['out']:7.2f}  {''.join(x[0] for x in c['chars'])[:24]}")
        if c.get('head_repair'):
            print(f"         ↳ {c['head_repair']}")
        t += c['out'] - c['in']
    print(f'共 {len(cuts)} 段，{fmt(t)}')


# ---------- report / map ----------

def timeline(cuts):
    t, rows = 0.0, []
    for c in cuts:
        rows.append((t, c)); t += c['out'] - c['in']
    return rows, t

PEAK_CUT_DB = 20.0

def _clip_rms_db(au, win=160):
    """整片 10ms 窗 RMS dB 包络与整片底噪 p10（dB）。"""
    n = len(au.x) // win
    if n == 0:
        return np.array([-80.0]), -80.0
    rms = np.sqrt(np.mean(au.x[:n * win].reshape(n, win) ** 2, axis=1))
    db = 20.0 * np.log10(np.maximum(rms, 1e-6))
    audible = db[db > -90.0]
    floor = float(np.percentile(audible, 10)) if len(audible) else -65.0
    return db, floor

def check_peak_cut(db_p, fl_p, out_t, db_c, fl_c, in_t, threshold=PEAK_CUT_DB):
    """检查非无缝刀口出/入点 ±10ms 局部峰值相对整片底噪 p10 是否超阈值（只报告，不自动改切点）。"""
    ip = int(np.clip(round(out_t * 100), 0, len(db_p) - 1))
    ic = int(np.clip(round(in_t * 100), 0, len(db_c) - 1))
    ep = float(np.max(db_p[max(0, ip - 1):ip + 2])) - fl_p
    ec = float(np.max(db_c[max(0, ic - 1):ic + 2])) - fl_c
    return ep, ec, (ep >= threshold or ec >= threshold)

def cmd_report(a):
    cuts = json.loads((work(a.project) / 'cuts.json').read_text())
    config = work(a.project) / 'edit.json'
    params = cut_parameters(json.loads(config.read_text()) if config.is_file() else None)
    aus = {cid: Audio(media_inputs(a.project) / f'a_{cid}.wav') for cid in {c['clip'] for c in cuts}}
    env_cache = {cid: _clip_rms_db(au) for cid, au in aus.items()}
    rows, _ = timeline(cuts)
    spans = [voiced_span(aus[c['clip']], c['in'], c['out']) for _, c in rows]
    text = lambda c: ''.join(x[0] for x in c['chars'])
    for t, c in rows:
        if c.get('head_repair'):
            print(f"{fmt(t):>7}  {c['clip']} {c['head_repair']}")
    print(f'== 接口空白与波峰刀口（p10 + {PEAK_CUT_DB:.0f}dB）')
    for i in range(1, len(rows)):
        t, c = rows[i]; p = rows[i - 1][1]
        contiguous = is_contiguous(p, c)
        g = (p['out'] - spans[i - 1][1]) + (spans[i][0] - c['in'])
        flags = []
        if contiguous:
            flags.append('无缝连续（渲染已跳过 afade）')
        else:
            limit = params['hook_limit'] if t < HOOK_SECONDS else params['join_limit']
            if g >= limit:
                flags.append('偏长')
            elif g < 0.1:
                flags.append('偏紧待听（核对尾音和换气，不自动加停顿）')
            db_p, fl_p = env_cache[p['clip']]
            db_c, fl_c = env_cache[c['clip']]
            ep, ec, warned = check_peak_cut(db_p, fl_p, p['out'], db_c, fl_c, c['in'])
            if warned:
                flags.append(f'⚠ 波峰硬切(出+{ep:.1f}dB / 入+{ec:.1f}dB，请复听完整句子并检查切点或改用{{词}})')
        flag = ('  ← ' + '；'.join(flags)) if flags else ''
        print(f'{fmt(t):>7}  {g:.2f}s  「…{text(p)[-6:]}」→「{text(c)[:6]}…」{flag}')

def scan_cut(au, c, thr=0.03, hop=0.02):
    """找这一段头尾的问题：隔着静音的短促声音（带出来的字或杂音）、头尾空白过长、整段几乎没声音"""
    ts = np.arange(c['in'], c['out'], hop)
    on = [float(np.sqrt((au.frame(t, hop) ** 2).mean())) > thr if len(au.frame(t, hop)) else False for t in ts]
    runs, k = [], 0
    while k < len(on):
        if on[k]:
            j = k
            while j < len(on) and on[j]:
                j += 1
            runs.append((float(ts[k]), float(ts[k]) + (j - k) * hop)); k = j
        else:
            k += 1
    merged = []
    for r in runs:                 # 一个字中间的能量小起伏不算断开
        if merged and r[0] - merged[-1][1] < 0.1:
            merged[-1] = (merged[-1][0], r[1])
        else:
            merged.append(r)
    runs, res = merged, []
    if not runs:
        return ['整段没有声音']
    if sum(b - a for a, b in runs) < 0.35:
        res.append(f"整段只有 {sum(b - a for a, b in runs):.2f}s 声音，可能是杂音 {c['in']:.2f}-{c['out']:.2f}")
    if len(runs) >= 2:
        a0, b0 = runs[0]; a1 = runs[1][0]
        if (b0 - a0 < SHORT_BLIP and a1 - b0 >= 0.12) or (b0 - a0 < LONG_GAP_BLIP[0] and a1 - b0 >= LONG_GAP_BLIP[1]):
            res.append(f'开头有短声 {a0:.2f}-{b0:.2f}，隔 {a1 - b0:.2f}s 才接正文')
        a9, b9 = runs[-1]; b8 = runs[-2][1]
        if (b9 - a9 < SHORT_BLIP and a9 - b8 >= 0.12) or (b9 - a9 < LONG_GAP_BLIP[0] and a9 - b8 >= LONG_GAP_BLIP[1]):
            res.append(f'结尾有短声 {a9:.2f}-{b9:.2f}，前面隔 {a9 - b8:.2f}s')
    if runs[0][0] - c['in'] > 0.25:
        res.append(f"开头空白 {runs[0][0] - c['in']:.2f}s")
    if c['out'] - runs[-1][1] > 0.25:
        res.append(f"结尾空白 {c['out'] - runs[-1][1]:.2f}s")
    return res

def join_text_diff(want, got):
    """逐字稿和接口转写对比，只看对齐范围内部：片段两头被截断的字不算。返回 (多出来的字, 缺的字)"""
    trans = str.maketrans('他她五两', '它它52')
    clean = lambda s: re.sub(r'[\s,.。，?？!！、：:；;“”"啊呃嗯哦呢]', '', s).lower().translate(trans)
    w, g = clean(want), clean(got)
    blocks = [b for b in difflib.SequenceMatcher(None, w, g, autojunk=False).get_matching_blocks() if b.size >= 2]
    extra, miss = [], []
    for x, y in zip(blocks, blocks[1:]):
        wi, gi = w[x.a + x.size:y.a], g[x.b + x.size:y.b]
        if len(gi) > len(wi):      # 同音错字长度相同，不算；多出来的才算带字或重复
            extra.append(gi)
        elif len(re.sub(r'[a-z0-9]', '', wi)) >= len(re.sub(r'[a-z0-9]', '', gi)) + 3:
            miss.append(wi)         # 英文词常被听错拼写，只看中文缺字
    return extra, miss

def cmd_check(a):
    """交审核版前跑：逐段扫头尾，逐接口切出前后各约 1.5 秒单独转写，和稿子对比。结果是风险清单，不代替人听"""
    import mlx_whisper
    cfg = load_cfg(a.project)
    cuts = json.loads((work(a.project) / 'cuts.json').read_text())
    aus = {}
    au = lambda cid: aus.setdefault(cid, Audio(media_inputs(a.project) / f'a_{cid}.wav'))
    rows, total = timeline(cuts)
    n_scan = n_join = 0
    print('== 头尾扫描')
    for t, c in rows:
        for m in scan_cut(au(c['clip']), c):
            n_scan += 1
            print(f"{fmt(t):>7}  「{''.join(x[0] for x in c['chars'])[:8]}…」 {m}")
    print('== 接口单独转写')
    for i in range(1, len(rows)):
        t, q = rows[i]; p = rows[i - 1][1]
        pc, qc = p['chars'], q['chars']
        want = ''.join(x[0] for x in pc[-a.chars:]) + ''.join(x[0] for x in qc[:a.chars])
        y = np.concatenate([au(p['clip']).x[int(max(p['in'], p['out'] - a.window) * SR):int(p['out'] * SR)],
                            au(q['clip']).x[int(q['in'] * SR):int(min(q['out'], q['in'] + a.window) * SR)]])
        r = mlx_whisper.transcribe(y.astype(np.float32), path_or_hf_repo=MODEL, language='zh',
                                   condition_on_previous_text=False, temperature=0, initial_prompt=cfg.get('prompt'))
        got = r['text'].strip()
        extra, miss = join_text_diff(want, got)
        if extra or miss:
            n_join += 1
            print(f"{fmt(t):>7}  稿子「{want}」 听到「{got}」 多{extra} 缺{miss}")
    print(f'共 {len(rows) - 1} 个接口：头尾 {n_scan} 条，接口 {n_join} 条需要听')

def cmd_map(a):
    cuts = json.loads((work(a.project) / 'cuts.json').read_text())
    rows, total = timeline(cuts)
    for q in a.times:
        tq = parse_time(q)
        for i, (t, c) in enumerate(rows):
            if t <= tq < t + c['out'] - c['in'] or i == len(rows) - 1:
                src = c['in'] + tq - t
                near = [f'{x[0]}@{x[1]:.2f}' for x in asr_chars(a.project, c['clip']) if abs(x[1] - src) < 3]
                print(f"{q} → 第{i + 1}段 {c['clip']} {src:.2f}s（段 {c['in']}-{c['out']}，审核版 {fmt(t)} 起）")
                print('    ', ' '.join(near))
                break


# ---------- 字幕 ----------

def width(s):
    return sum(0.55 if ch.isascii() else 1 for ch in s)

def smart_tokens(text):
    """分词时优先保留连续英文词组与常见的数字量词。"""
    import jieba
    jieba.setLogLevel(60)
    pattern = (
        r'[A-Za-z][A-Za-z0-9._-]*(?: +[A-Za-z0-9._-]+)*'
        r'|\d+(?:\.\d+)?(?:小时|分钟|秒|点|个|倍|档|版|次|万|千|元|天|月|年|号|%|％)?'
    )
    pos = 0
    for match in re.finditer(pattern, text):
        yield from jieba.lcut(text[pos:match.start()])
        token = match[0]
        if width(token) <= MAX_EM:
            yield token
        else:
            for part in re.findall(r' +|[^ ]+', token):
                limit = int(MAX_EM / 0.55)
                for i in range(0, len(part), limit):
                    yield part[i:i + limit]
        pos = match.end()
    yield from jieba.lcut(text[pos:])


def subtitle_lines(chars, default_t):
    """逐字 → [(文字, 原素材起始时间)]，兼容旧的三列逐字记录。"""
    phrases, cur = [], []
    pending_brk = False
    for row in chars:
        c, t, brk = row[:3]
        if len(row) > 3 and row[3]:
            pending_brk |= brk
            continue
        if pending_brk and cur:
            phrases.append(cur)
            cur = []
        pending_brk = False
        if brk and cur:
            if t is None and c.isascii():
                cur.append((' ', None))
            else:
                phrases.append(cur); cur = []
        elif len(row) > 4 and cur and cur[-1][0].isascii():
            cur.append((row[4], None))
        cur.append((c, t))
    if cur:
        phrases.append(cur)
    clean = []
    for p in phrases:
        while p and p[0][0] == '呃':
            p = p[1:]
        while p and p[-1][0] == '啊':
            p = p[:-1]
        if p and ''.join(c for c, _ in p) not in FILLERS:
            clean.append(p)

    def split_long(p):
        text = ''.join(c for c, _ in p)
        n = math.ceil(width(text) / MAX_EM); target = width(text) / n
        pieces, cur, pos = [], [], 0
        for word in smart_tokens(text):
            seg = p[pos:pos + len(word)]; pos += len(word)
            w_cur, w_new = width(''.join(c for c, _ in cur)), width(''.join(c for c, _ in cur + seg))
            if cur and (w_new > MAX_EM or (len(pieces) < n - 1 and w_new - target > target - w_cur)):
                pieces.append(cur)
                cur = []
            cur += seg
        if cur:
            pieces.append(cur)
        for k in range(1, len(pieces)):
            while pieces[k] and pieces[k][0][0] in NO_LINE_START and width(''.join(c for c, _ in pieces[k - 1])) + 1 <= MAX_EM:
                pieces[k - 1].append(pieces[k].pop(0))
        for k in range(len(pieces) - 1):
            while (len(pieces[k]) > 1 and pieces[k][-1][0] in NO_LINE_END
                   and width(''.join(c for c, _ in pieces[k + 1])) + 1 <= MAX_EM):
                pieces[k + 1].insert(0, pieces[k].pop())
        return [x for x in pieces if x]

    lines = []
    last_start = default_t
    for phrase in clean:
        text = ''.join(char for char, _ in phrase)
        pieces = split_long(phrase) if width(text) > MAX_EM else [phrase]
        for piece in pieces:
            line = ''.join(char for char, _ in piece).strip()
            if not line:
                continue
            last_start = next((time for _, time in piece if time is not None), last_start)
            lines.append((line, last_start))
    return lines


def build_subs(cuts):
    subs, t = [], 0.0
    for c in cuts:
        lines = subtitle_lines(c['chars'], c['in'])
        for k, (text, t0) in enumerate(lines):
            start = t + max(t0 - 0.08, c['in']) - c['in']
            end = t + ((lines[k + 1][1] - 0.08 - c['in']) if k + 1 < len(lines) else c['out'] - c['in'])
            subs.append({'start': round(start, 3), 'end': round(end, 3), 'text': text})
        t += c['out'] - c['in']
    for k in range(len(subs) - 1):
        if 0 < subs[k + 1]['start'] - subs[k]['end'] < 0.33:
            subs[k]['end'] = subs[k + 1]['start']
        subs[k]['end'] = min(subs[k]['end'], subs[k + 1]['start'])
    return subs

def write_ass(subs, path, size=DEFAULT_SIZE, sub_top=SUB_TOP, font_size=58):
    ts = lambda s: f'{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}'
    head = (f'[Script Info]\nScriptType: v4.00+\nPlayResX: {size[0]}\nPlayResY: {size[1]}\n\n[V4+ Styles]\n'
            'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, '
            'Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, '
            'MarginR, MarginV, Encoding\n'
            f'Style: Sub,PingFang SC,{font_size},&H00FFFFFF,&H00FFFFFF,&H26000000,&H00000000,1,0,0,0,100,100,0,0,1,4,0,8,40,40,{sub_top},1\n\n'
            '[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n')
    body = ''.join(f"Dialogue: 0,{ts(s['start'])},{ts(s['end'])},Sub,,0,0,0,,{s['text']}\n" for s in subs)
    Path(path).write_text(head + body)


# ---------- render / verify ----------

def is_contiguous(prev, cur):
    return prev['clip'] == cur['clip'] and abs(cur['in'] - prev['out']) < 0.005


def build_render_filter_complex(cuts, ids):
    """构建 render 的音视频拼接滤镜图：同源无缝连续段跳过对应侧 20ms afade，避免 40ms 音量凹陷。"""
    fc = []
    for i, c in enumerate(cuts):
        s = ids.index(c['clip']); d = c['out'] - c['in']
        prev_cont = i > 0 and is_contiguous(cuts[i - 1], c)
        next_cont = i + 1 < len(cuts) and is_contiguous(c, cuts[i + 1])
        af = [f"atrim={c['in']}:{c['out']}", "asetpts=PTS-STARTPTS"]
        if not prev_cont:
            af.append("afade=t=in:d=0.02")
        if not next_cont:
            af.append(f"afade=t=out:st={max(0.0, d - 0.02):.3f}:d=0.02")
        fc.append(f"[{s}:v]trim={c['in']}:{c['out']},setpts=PTS-STARTPTS[v{i}];"
                  f"[{s}:a]{','.join(af)}[a{i}];")
    fc.append(''.join(f'[v{i}][a{i}]' for i in range(len(cuts))) + f'concat=n={len(cuts)}:v=1:a=1[vc][a];')
    return fc

def cmd_render(a):
    w = work(a.project); cfg = load_cfg(a.project)
    cuts = json.loads((w / 'cuts.json').read_text())
    if not cuts:
        sys.exit('审定稿没有保留片段，请检查稿件与切点')
    ids = list(dict.fromkeys(c['clip'] for c in cuts))
    inputs = []
    for cid in ids:
        inputs += ['-i', (media_inputs(a.project) / f'graded_{cid}.mp4').resolve()]
    fc = build_render_filter_complex(cuts, ids)
    chain = '[vc]'
    if a.subs:
        subs = build_subs(cuts)
        (w / 'subs.json').write_text(json.dumps(subs, ensure_ascii=False, indent=1))
        write_ass(subs, w / 'subs.ass', cfg.get('size', DEFAULT_SIZE), cfg.get('sub_top', SUB_TOP), cfg.get('sub_font_size', 58))
        fc.append(f'{chain}subtitles=subs.ass[vs];'); chain = '[vs]'
    if not a.no_timecode:
        fc.append(f"{chain}drawtext=fontfile=/System/Library/Fonts/Menlo.ttc:text='%{{pts\\:hms}}':x=50:y=60:fontsize=44:"
                  "fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=12[vt];"); chain = '[vt]'
    graph = ''.join(fc).rstrip(';')
    out = Path(a.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', graph, '-map', chain, '-map', '[a]',
         '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
         '-movflags', '+faststart', out], cwd=w)
    print('写入', out)

def cmd_verify(a):
    src = Path(a.video).resolve()
    with tempfile.TemporaryDirectory() as temp:
        wav = Path(a.wav) if a.wav else Path(temp) / 'verify.wav'
        run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vn', '-ac', '1', '-ar', SR, wav])
        r = transcribe_file(wav)
    for s in r['segments']:
        if s['text'].strip():
            print(f"{fmt(s['start']):>7}  {s['text'].strip()}")


def main():
    ap = argparse.ArgumentParser(description='口播剪辑工具')
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('init'); p.add_argument('project'); p.add_argument('--clip', action='append', required=True)
    p.add_argument('--gamma', action='append', default=[]); p.set_defaults(f=cmd_init)
    p = sp.add_parser('proxy'); p.add_argument('project'); p.set_defaults(f=cmd_proxy)
    p = sp.add_parser('transcribe'); p.add_argument('project'); p.add_argument('--force', action='store_true'); p.set_defaults(f=cmd_transcribe)
    p = sp.add_parser('draft'); p.add_argument('project'); p.add_argument('--force', action='store_true'); p.set_defaults(f=cmd_draft)
    p = sp.add_parser('cut'); p.add_argument('project'); p.set_defaults(f=cmd_cut)
    p = sp.add_parser('report'); p.add_argument('project'); p.set_defaults(f=cmd_report)
    p = sp.add_parser('check'); p.add_argument('project'); p.add_argument('--window', type=float, default=1.5)
    p.add_argument('--chars', type=int, default=14); p.set_defaults(f=cmd_check)
    p = sp.add_parser('map'); p.add_argument('project'); p.add_argument('times', nargs='+'); p.set_defaults(f=cmd_map)
    p = sp.add_parser('render'); p.add_argument('project'); p.add_argument('out')
    p.add_argument('--subs', action='store_true'); p.add_argument('--no-timecode', action='store_true'); p.set_defaults(f=cmd_render)
    p = sp.add_parser('verify'); p.add_argument('video'); p.add_argument('--wav'); p.set_defaults(f=cmd_verify)
    a = ap.parse_args()
    if hasattr(a, 'project'):
        root = Path(a.project)
        if root.name != '工程文件' and ((root / '工程文件/work/edit.json').is_file()
                or not (root / 'work').is_dir()):
            a.project = root / '工程文件'
            if a.cmd == 'init':
                a.clip = [str(Path('..') / clip) for clip in a.clip]
    a.f(a)


if __name__ == '__main__':
    main()
