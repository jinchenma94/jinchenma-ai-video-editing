#!/usr/bin/env python3
"""跨风格成片定量 QA 质检脚本（净室原创，Python + NumPy + FFmpeg/ffprobe）。

通用支持横屏 1920x1080、3840x2160 与竖屏 1080x1920，输出结构化 JSON + 简洁人类可读汇总
（stderr）+ 显式「脚本无法验证项」清单。

检测项：
  1. 流参数与解码 0 error 检查（分辨率、fps、BT.709、包数=解码帧数）
  2. 色彩范围自适应黑帧检测（tv 范围 16 + thr * 219 / 255，pc 范围直用 thr）
  3. 双路连续静止段软告警（2fps 灰度帧差，默认软阈值 8s；第二路排除底部 22% 字幕区；仅告警不判死）
  4. 响度（Integrated LUFS）与真峰值（True Peak ≤ -1.0 dBTP，> 0 dBTP 判 fail）
  5. 可选 --ref-audio：FFT 音画互相关偏移（ms）与分窗漂移检测
  6. 可选 --matte：抠像对齐与遮罩面积跳变检查（应对照未压黑透/无字幕的干净底片）

用法：
  python3 qa_check.py --video final.mp4 [--ref-audio base.mp4] [--matte fg.webm]
                      [--matte-offset 0.0] [--static-soft 8.0] [--out result.json]

退出码：0 无 fail（warn/soft_warn 不影响退出码）；1 有 fail；2 参数/环境错误。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time

import numpy as np

AR = 16000  # 音画互相关采样率

UNVERIFIABLE = [
    "审美：动效设计感、版式、配色、字幕样式是否好看（脚本只量化不评判）",
    "刀口听感：剪辑接口是否有吞字、气口突兀、语气断裂（需人耳逐个听）",
    "字幕正确性：同音字/错别字/未登记专有名词与大小写需对照词表人工核对",
    "内容事实：口播与动效中的数据、引用、界面示意是否真实且不误导",
    "音效取舍：音效是否对应动效、是否克制（只能测峰值，不能测是否合适）",
    "人物抠像边缘质量：发丝、半透明边缘、溢色（只测 alpha>200 内部像素一致性）",
    "画面构图：主体是否被动效/字幕遮挡、留白与视觉重心是否合理",
]


# ---------------------------------------------------------------- 基础工具
def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, **kw)


def ffprobe_json(path):
    p = run([
        "ffprobe", "-v", "error", "-count_packets",
        "-show_streams", "-show_format", "-of", "json", path,
    ])
    if p.returncode != 0:
        raise SystemExit(f"ffprobe 失败: {path}\n{p.stderr.decode(errors='replace')}")
    return json.loads(p.stdout)


def frac(s):
    try:
        a, b = s.split("/")
        return float(a) / float(b) if float(b) else 0.0
    except Exception:
        return 0.0


def decoder_args(stream):
    """带 alpha 的 VP8/VP9 需要强制 libvpx 解码器才能保留透明通道。"""
    c = stream.get("codec_name")
    if c == "vp9":
        return ["-c:v", "libvpx-vp9"]
    if c == "vp8":
        return ["-c:v", "libvpx"]
    return []


def segments_from_mask(times, mask, step):
    """把逐帧布尔序列合并为 [start, end) 区段。"""
    segs, start = [], None
    for t, m in zip(times, mask):
        if m and start is None:
            start = t
        elif not m and start is not None:
            segs.append([start, t])
            start = None
    if start is not None:
        segs.append([start, times[-1] + step])
    return segs


def summarize_verdict(issues):
    """根据问题列表判定总状态：仅 fail 返回 'fail'，soft_warn/warn 返回 'warn'，空返回 'pass'。"""
    if any(lv == "fail" for lv, _, _ in issues):
        return "fail"
    if issues:
        return "warn"
    return "pass"


# ---------------------------------------------------------------- 1. 基础流
def check_stream(path):
    info = ffprobe_json(path)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    if v is None:
        raise SystemExit("没有视频流")
    fps = frac(v.get("avg_frame_rate") or v.get("r_frame_rate", "0/1"))
    w, h = int(v["width"]), int(v["height"])
    cs = {k: v.get(k, "unknown") for k in ("color_space", "color_primaries", "color_transfer", "color_range")}
    bt709 = all(cs[k] == "bt709" for k in ("color_space", "color_primaries", "color_transfer"))
    orient = "landscape" if w > h else ("portrait" if h > w else "square")
    std = (w, h) in ((1920, 1080), (1080, 1920))
    res = {
        "width": w,
        "height": h,
        "orientation": orient,
        "standard_1080p": std,
        "video_bit_rate": int(v.get("bit_rate") or 0),
        "fps": round(fps, 4),
        "codec": v.get("codec_name"),
        "pix_fmt": v.get("pix_fmt"),
        "frames_packets": int(v.get("nb_read_packets") or v.get("nb_frames") or 0),
        "duration_s": round(float(info["format"].get("duration", 0)), 4),
        "video_duration_s": round(float(v.get("duration", 0) or 0), 4),
        "color": cs,
        "bt709": bt709,
        "audio": None if a is None else {
            "codec": a.get("codec_name"),
            "sample_rate": int(a.get("sample_rate", 0)),
            "channels": a.get("channels"),
            "duration_s": round(float(a.get("duration", 0) or 0), 4),
            "start_time": float(a.get("start_time", 0) or 0),
        },
        "video_start_time": float(v.get("start_time", 0) or 0),
    }
    issues = []
    if not bt709:
        issues.append(("warn", f"色彩标记非 BT.709: {cs}"))
    if not std and (w, h) != (3840, 2160):
        issues.append(("warn", f"分辨率 {w}x{h} 非 1920x1080/1080x1920/3840x2160"))
    if a is None:
        issues.append(("fail", "没有音轨"))
    elif a.get("codec_name") != "aac":
        issues.append(("warn", f"音频编码为 {a.get('codec_name')}，非 AAC"))
    if (a is not None and res["video_duration_s"]
            and abs(res["audio"]["duration_s"] - res["video_duration_s"]) > 0.1):
        issues.append(("warn", f"音视频时长差 {res['audio']['duration_s'] - res['video_duration_s']:+.3f}s"))
    return res, issues, v


# ------------------------------------------- 2+3+4. 单遍解码：完整性 / 黑帧 / 静止
def decode_pass(path, w, h, tmpdir):
    """全分辨率解码一遍：stderr 收集解码错误；分支1 逐帧 YAVG；分支2 2fps 灰度小图。"""
    sw, sh = max(2, (w // 8) // 2 * 2), max(2, (h // 8) // 2 * 2)
    yfile = os.path.join(tmpdir, "yavg.txt")
    fc = (
        f"[0:v]split[a][b];"
        f"[a]scale=320:-2,signalstats,metadata=mode=print:key=lavfi.signalstats.YAVG:file={yfile}[ao];"
        f"[b]fps=2:round=down,scale={sw}:{sh}:flags=area,format=gray[bo]"
    )
    cmd = [
        "ffmpeg", "-nostdin", "-v", "error", "-i", path, "-filter_complex", fc,
        "-map", "[ao]", "-f", "null", "-",
        "-map", "[bo]", "-f", "rawvideo", "-",
    ]
    p = run(cmd)
    errors = [line for line in p.stderr.decode(errors="replace").splitlines() if line.strip()]
    gray = np.frombuffer(p.stdout, np.uint8)
    n = gray.size // (sw * sh)
    gray = gray[: n * sw * sh].reshape(n, sh, sw)
    times, yavg = [], []
    cur = None
    with open(yfile, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.search(r"pts_time:([\d.eE+-]+)", line)
            if m:
                cur = float(m.group(1))
            m = re.search(r"YAVG=([\d.]+)", line)
            if m and cur is not None:
                times.append(cur)
                yavg.append(float(m.group(1)))
    return {
        "errors": errors,
        "returncode": p.returncode,
        "times": np.array(times),
        "yavg": np.array(yavg),
        "gray": gray,
        "gray_size": [sw, sh],
    }


def normalize_color_range(color_range):
    """将 ffprobe 的 color_range 归一化为 'pc' 或 'tv'（未知时按 BT.709 常见 tv 处理）。"""
    return "pc" if str(color_range).lower() in ("pc", "jpeg") else "tv"

def check_luma_flashes(times, yavg, fps, *, delta=12.0, return_delta=4.0):
    """记录持续 1–2 帧且迅速恢复的全帧平均亮度异常，供逐帧复核。"""
    if fps <= 0 or len(times) < 3:
        return []
    jumps = np.diff(yavg)
    events = []
    for i in np.flatnonzero(np.abs(jumps) >= delta):
        for delay in (1, 2):
            j = i + delay
            if (j < len(jumps) and np.sign(jumps[i]) != np.sign(jumps[j])
                    and abs(jumps[j]) >= delta and abs(yavg[j + 1] - yavg[i]) <= return_delta
                    and times[j + 1] - times[i] <= (delay + 1.5) / fps):
                events.append({
                    "start": round(float(times[i + 1]), 4),
                    "end": round(float(times[j + 1]), 4),
                    "frames": delay,
                    "luma_jump": round(float(jumps[i]), 2),
                })
                break
    return events


def effective_black_threshold(thr, color_range="tv"):
    """按色彩范围换算 signalstats.YAVG 原始码值阈值。

    - pc（全范围 0..255）：直用 thr
    - tv（有限范围 16..235，BT.709 常见）：16 + thr * 219 / 255
      纯黑帧在 tv 范围的 YAVG=16，若直接比较 YAVG<8 会 100% 漏检。
    """
    cr = normalize_color_range(color_range)
    return float(thr) if cr == "pc" else 16.0 + float(thr) * 219.0 / 255.0


def check_black(times, yavg, fps, thr=8.0, color_range="tv"):
    times_arr = np.asarray(times, dtype=np.float64)
    yavg_arr = np.asarray(yavg, dtype=np.float64)
    cr = normalize_color_range(color_range)
    raw_thr = effective_black_threshold(thr, cr)
    mask = yavg_arr < raw_thr
    step = 1.0 / fps if fps else 0.0
    segs = segments_from_mask(list(times_arr), list(mask), step)
    return {
        "threshold_yavg_fullrange": float(thr),
        "threshold_yavg_raw": round(raw_thr, 2),
        "color_range": cr,
        "black_frames": int(mask.sum()),
        "segments": [
            {
                "start": round(s, 3),
                "end": round(e, 3),
                "dur": round(e - s, 3),
                "frames": int(round((e - s) * fps)) if fps else 0,
            }
            for s, e in segs
        ],
        "first_frames_preview": [round(float(t), 3) for t in times_arr[mask][:20]],
        "yavg_min": round(float(yavg_arr.min()), 2) if yavg_arr.size else None,
    }


def frame_change(a, b, pix_thr):
    d = np.abs(a.astype(np.int16) - b.astype(np.int16))
    return float(d.mean()), float((d > pix_thr).mean())


def refine_boundary(path, t, w, h, is_start, pix_thr, ratio_thr, ignore_bottom):
    """在 t±0.6s 以原生帧率细化静止段边界。"""
    sw, sh = max(2, (w // 8) // 2 * 2), max(2, (h // 8) // 2 * 2)
    t0 = max(0.0, t - 0.6)
    p = run([
        "ffmpeg", "-nostdin", "-v", "error", "-ss", f"{t0:.3f}", "-i", path, "-t", "1.2",
        "-vf", f"scale={sw}:{sh}:flags=area,format=gray,showinfo", "-f", "rawvideo", "-",
    ])
    fr = np.frombuffer(p.stdout, np.uint8)
    n = fr.size // (sw * sh)
    if n < 2:
        return t
    fr = fr[: n * sw * sh].reshape(n, sh, sw)
    pts = [float(x) for x in re.findall(r"pts_time:([\d.]+)", p.stderr.decode(errors="replace"))][:n]
    if len(pts) != n:
        pts = [i / 30.0 for i in range(n)]
    pts = [t0 + x - pts[0] for x in pts]
    cut = max(1, int(sh * (1.0 - ignore_bottom)))
    still = []
    for i in range(1, n):
        _, r = frame_change(fr[i - 1, :cut], fr[i, :cut], pix_thr)
        still.append(r < ratio_thr)
    if is_start:
        for i in range(len(still) - 1, -1, -1):
            if not still[i]:
                return round(pts[i + 1], 3) if i + 1 < n else t
        return round(pts[0], 3)
    for i in range(len(still)):
        if not still[i] and pts[i + 1] > t - 0.6 + 1e-6:
            return round(pts[i + 1], 3)
    return t


def check_static(path, gray, w, h, soft=8.0, pix_thr=10, ratio_thr=0.002,
                 ignore_bottom=0.0, refine=True, info_min=2.0):
    n = gray.shape[0]
    if n < 2:
        return {
            "method": "帧数不足",
            "soft_threshold_s": soft,
            "soft_warnings": [],
            "segments_ge_info": [],
            "longest_s": 0.0,
            "still_ratio": 0.0,
            "mean_frame_diff": 0.0,
        }
    cut = max(1, int(gray.shape[1] * (1.0 - ignore_bottom)))
    still = np.zeros(n - 1, dtype=bool)
    means = np.zeros(n - 1, dtype=np.float64)
    for i in range(1, n):
        m, r = frame_change(gray[i - 1, :cut], gray[i, :cut], pix_thr)
        means[i - 1] = m
        still[i - 1] = r < ratio_thr
    segs, start = [], None
    for i, s in enumerate(still):
        if s and start is None:
            start = i
        elif not s and start is not None:
            segs.append((start * 0.5, i * 0.5))
            start = None
    if start is not None:
        segs.append((start * 0.5, (n - 1) * 0.5))
    out = []
    for s, e in segs:
        if e - s < info_min:
            continue
        item = {"start_2fps": s, "end_2fps": e, "dur_2fps": round(e - s, 2)}
        if refine and path:
            rs = refine_boundary(path, s, w, h, True, pix_thr, ratio_thr, ignore_bottom)
            re_ = refine_boundary(path, e, w, h, False, pix_thr, ratio_thr, ignore_bottom)
            item.update(start=rs, end=re_, dur=round(re_ - rs, 3))
        else:
            item.update(start=s, end=e, dur=round(e - s, 3))
        item["level"] = "soft_warn" if item["dur"] >= soft else "info"
        out.append(item)
    return {
        "method": (
            f"2fps 灰度 {gray.shape[2]}x{gray.shape[1]}，像素差>{pix_thr} 的比例<{ratio_thr:.3%} 视为无变化"
            + (f"，忽略底部 {ignore_bottom:.0%}" if ignore_bottom else "")
        ),
        "soft_threshold_s": soft,
        "soft_warnings": [x for x in out if x["level"] == "soft_warn"],
        "segments_ge_info": out,
        "longest_s": max((x["dur"] for x in out), default=0.0),
        "still_ratio": round(float(still.mean()), 4),
        "mean_frame_diff": round(float(means.mean()), 3),
    }


# ---------------------------------------------------------------- 5. 音画偏移
def load_audio(path, start=0.0, dur=None):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", path]
    # 从流开头正常解码，让 FFmpeg 按容器时间戳处理 AAC priming。
    if start > 0:
        cmd += ["-ss", f"{start:.3f}"]
    if dur:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-map", "0:a:0", "-ac", "1", "-ar", str(AR), "-f", "f32le", "-"]
    p = run(cmd)
    return np.frombuffer(p.stdout, np.float32).astype(np.float64)


def xcorr_lag(x, r, max_lag):
    """返回 x 相对 r 的延迟（样本，正=x 更晚，负=x 提前）和归一化相关峰。"""
    n = len(x) + len(r)
    nfft = 1 << (n - 1).bit_length()
    X = np.fft.rfft(x, nfft)
    R = np.fft.rfft(r, nfft)
    c = np.fft.irfft(X * np.conj(R), nfft)
    max_lag = min(int(max_lag), nfft // 2 - 1)
    lags = np.concatenate([np.arange(0, max_lag + 1), np.arange(-max_lag, 0)])
    vals = np.concatenate([c[: max_lag + 1], c[nfft - max_lag:]])
    k = int(np.argmax(vals))
    lag = int(lags[k])
    if 0 < k < len(vals) - 1 and lags[k - 1] == lag - 1 and lags[k + 1] == lag + 1:
        y0, y1, y2 = vals[k - 1], vals[k], vals[k + 1]
        den = y0 - 2 * y1 + y2
        frac_ = 0.5 * (y0 - y2) / den if den else 0.0
    else:
        frac_ = 0.0
    norm = np.sqrt(np.sum(x ** 2) * np.sum(r ** 2)) or 1.0
    return float(lag + frac_), float(vals[k] / norm)


def check_offset(video, ref, max_lag_ms=1000, win_s=6.0, n_win=6, tol_ms=10.0, max_s=120.0):
    v = load_audio(video, 0, max_s)
    r = load_audio(ref, 0, max_s)
    if v.size == 0 or r.size == 0:
        return {"error": "音频解码为空"}
    L = int(max_lag_ms * AR / 1000)
    m = min(len(v), len(r))
    lag, peak = xcorr_lag(v[:m], r[:m], L)
    glob_ms = lag / AR * 1000
    wins = []
    W = int(win_s * AR)
    if m > W + 2 * L:
        for c in np.linspace(L, m - W - L, n_win).astype(int):
            rs = r[c: c + W]
            if np.sqrt(np.mean(rs ** 2)) < 1e-3:
                continue
            vs = v[c - L: c + W + L]
            lg, pk = xcorr_lag(vs, rs, 2 * L)
            wins.append({
                "t": round(c / AR, 2),
                "offset_ms": round((lg - L) / AR * 1000, 2),
                "peak": round(pk, 3),
            })
    k = int(round(lag))
    va, ra = (v[k:], r) if k >= 0 else (v, r[-k:])
    mm = min(len(va), len(ra))
    rms = lambda a: np.sqrt(np.mean(a ** 2)) + 1e-12
    gain_db = 20 * np.log10(rms(va[:mm]) / rms(ra[:mm]))
    resid = va[:mm] - ra[:mm] * (rms(va[:mm]) / rms(ra[:mm]))
    offs = [w_["offset_ms"] for w_ in wins if w_["peak"] > 0.3]
    drift = (max(offs) - min(offs)) if len(offs) >= 2 else None
    return {
        "offset_ms": round(glob_ms, 2),
        "sign": "正数=成片音轨比参考音更晚（延迟），负数=提前",
        "corr_peak": round(peak, 4),
        "windows": wins,
        "window_spread_ms": None if drift is None else round(drift, 2),
        "rms_gain_db_vs_ref": round(float(gain_db), 2),
        "residual_db_vs_ref": round(float(20 * np.log10(rms(resid) / rms(ra[:mm]))), 2),
        "tolerance_ms": tol_ms,
        "analyzed_s": round(m / AR, 2),
    }


# ---------------------------------------------------------------- 6. 响度 / 真峰值
def check_loudness(path):
    p = run([
        "ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", path, "-map", "0:a:0",
        "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-",
    ])
    txt = p.stderr.decode(errors="replace")
    summ = txt[txt.rfind("Summary:"):] if "Summary:" in txt else txt

    def _grab(pat):
        m = re.search(pat, summ, re.S)
        return float(m.group(1)) if m else None

    return {
        "integrated_lufs": _grab(r"I:\s+(-?[\d.]+|-inf) LUFS"),
        "lra_lu": _grab(r"LRA:\s+(-?[\d.]+) LU"),
        "true_peak_dbtp": _grab(r"True peak:\s+Peak:\s+(-?[\d.]+|-inf) dBFS"),
    }


# ---------------------------------------------------------------- 7. 抠像对齐
def grab_frames(path, stream, times, w, h, fmt, ch, fps=None, n_extra=0):
    """从各时间点抓 1+2*n_extra 帧（按原生帧率前后相邻）。"""
    out = {}
    step = 1.0 / fps if fps else 1 / 30
    for t in times:
        t0 = max(0.0, t - n_extra * step)
        cnt = 2 * n_extra + 1
        p = run([
            "ffmpeg", "-nostdin", "-v", "error", *decoder_args(stream),
            "-ss", f"{t0:.4f}", "-i", path, "-frames:v", str(cnt),
            "-vf", f"scale={w}:{h}:flags=area,format={fmt}", "-f", "rawvideo", "-",
        ])
        a = np.frombuffer(p.stdout, np.uint8)
        k = a.size // (w * h * ch)
        out[t] = a[: k * w * h * ch].reshape(k, h, w, ch)
    return out


def check_matte(video, matte, vfps, vdur, matte_offset=0.0, n=5, search=2):
    """抠像帧对齐与遮罩面积跳变检查。

    注意：--video 应为未压黑透、无烧录字幕的干净底片；若直接对照带黑透/字幕的最终成片，
    叠加层会抬高前景像素均值差（mean_abs_rgb_diff）。
    """
    info = ffprobe_json(matte)
    ms = next(s for s in info["streams"] if s["codec_type"] == "video")
    mw, mh = int(ms["width"]), int(ms["height"])
    sc = min(1.0, 480 / max(mw, mh))
    cw, ch_ = max(2, int(mw * sc) // 2 * 2), max(2, int(mh * sc) // 2 * 2)
    mdur = float(info["format"].get("duration", 0) or 0)
    span = min(vdur - matte_offset, mdur) if mdur else vdur
    gf = vfps or 30.0
    ts = [round(round(span * (i + 0.5) / n * gf) / gf, 4) for i in range(n)]
    mf = grab_frames(matte, ms, ts, cw, ch_, "rgba", 4)
    vf = grab_frames(video, {}, [t + matte_offset for t in ts], cw, ch_, "rgb24", 3, vfps, search)
    samples = []
    for t in ts:
        if mf[t].shape[0] == 0 or vf[t + matte_offset].shape[0] == 0:
            samples.append({"t": t, "note": "抽帧为空，跳过"})
            continue
        m = mf[t][0]
        alpha = m[..., 3]
        sel = alpha > 200
        if sel.sum() < 50:
            samples.append({"t": t, "note": "alpha>200 像素太少，跳过"})
            continue
        vv = vf[t + matte_offset]
        diffs = []
        for j in range(vv.shape[0]):
            d = np.abs(vv[j].astype(np.int16) - m[..., :3].astype(np.int16))[sel].mean()
            diffs.append(round(float(d), 2))
        center = min(search, len(diffs) - 1)
        best = int(np.argmin(diffs))
        samples.append({
            "t": t,
            "fg_ratio": round(float(sel.mean()), 4),
            "mean_abs_rgb_diff": diffs[center],
            "diff_by_frame_offset": {str(j - center): diffs[j] for j in range(len(diffs))},
            "best_frame_offset": best - center,
        })
    aw, ah = max(2, int(mw / 8) // 2 * 2), max(2, int(mh / 8) // 2 * 2)
    p = run([
        "ffmpeg", "-nostdin", "-v", "error", *decoder_args(ms), "-i", matte,
        "-vf", f"scale={aw}:{ah}:flags=area,format=rgba", "-f", "rawvideo", "-",
    ])
    a = np.frombuffer(p.stdout, np.uint8)
    k = a.size // (aw * ah * 4)
    area = (a[: k * aw * ah * 4].reshape(k, ah, aw, 4)[..., 3] > 128).mean(axis=(1, 2))
    jumps = np.abs(np.diff(area)) if k > 1 else np.array([0.0])
    mfps = frac(ms.get("avg_frame_rate", "30/1")) or 30
    ji = int(np.argmax(jumps))
    valid = [s for s in samples if "mean_abs_rgb_diff" in s]
    return {
        "note": "应对照未压黑透、无烧录字幕的干净底片比对，避免叠加层误抬 RGB 均值差",
        "matte_size": [mw, mh],
        "has_alpha_codec": ms.get("pix_fmt"),
        "offset_s": matte_offset,
        "samples": samples,
        "max_mean_abs_rgb_diff": max((s["mean_abs_rgb_diff"] for s in valid), default=None),
        "misaligned_samples": [
            s["t"] for s in valid
            if s["best_frame_offset"] != 0
            and s["diff_by_frame_offset"]["0"] - min(s["diff_by_frame_offset"].values()) > 1.0
        ],
        "area_mean": round(float(area.mean()), 4) if k else None,
        "area_max_jump": round(float(jumps.max()), 4),
        "area_max_jump_at_s": round((ji + 1) / mfps, 3),
        "matte_frames": int(k),
    }


# ---------------------------------------------------------------- CLI 与主流程
def build_arg_parser():
    ap = argparse.ArgumentParser(description="跨风格成片定量 QA 质检")
    ap.add_argument("--video", required=True, help="待检视频路径（MP4/MOV 等）")
    ap.add_argument("--ref-audio", help="参考音轨来源（底片/干净原声），用于 FFT 音画偏移检查")
    ap.add_argument("--matte", help="透明人物前景（带 alpha 的 WebM/MOV）；请对照未压黑透/无字幕的干净底片")
    ap.add_argument("--matte-offset", type=float, default=0.0, help="matte 第 0 秒对应 --video 的时间（秒）")
    ap.add_argument("--static-soft", type=float, default=8.0, help="连续静止段软告警阈值（秒，默认 8.0）")
    ap.add_argument("--static-ignore-bottom", type=float, default=0.0,
                    help="主路静止检测忽略底部比例（默认 0.0）")
    ap.add_argument("--static-body-cut", type=float, default=0.22,
                    help="第二路静止检测排除的底部字幕区比例（默认 0.22，设为 0 关闭）")
    ap.add_argument("--black-yavg", type=float, default=8.0,
                    help="全范围基准黑帧 YAVG 阈值（tv 范围自动按 16 + thr*219/255 换算，默认 8.0）")
    ap.add_argument("--offset-tol-ms", type=float, default=10.0, help="音画同步容差（ms，默认 10.0）")
    ap.add_argument("--target-lufs", type=float, default=-16.0, help="目标综合响度（LUFS，默认 -16.0）")
    ap.add_argument("--lufs-tol", type=float, default=1.5, help="响度允许偏差（LU，默认 1.5）")
    ap.add_argument("--tp-max", type=float, default=-1.0, help="真峰值上限（dBTP，默认 -1.0；>0 判 fail）")
    ap.add_argument("--no-refine", action="store_true", help="静止段边界不做原生帧率细化")
    ap.add_argument("--flash-scan", action="store_true", help="提示 1–2 帧后恢复的全画面亮度突变")
    ap.add_argument("--out", help="写出结构化 JSON 路径（默认仅输出到 stdout）")
    return ap


def run_qa(args):
    T = {}
    t0 = time.time()
    issues = []
    res = {"video": os.path.abspath(args.video), "ref_audio": args.ref_audio, "matte": args.matte}

    s = time.time()
    stream, iss, _ = check_stream(args.video)
    issues += [(lv, "stream", m) for lv, m in iss]
    res["stream"] = stream
    T["probe"] = time.time() - s

    with tempfile.TemporaryDirectory() as td:
        s = time.time()
        dp = decode_pass(args.video, stream["width"], stream["height"], td)
        T["decode_pass"] = time.time() - s

    frames_decoded = int(dp["yavg"].size)
    frames_match = (frames_decoded == stream["frames_packets"]) if stream["frames_packets"] else True
    res["decode"] = {
        "error_lines": len(dp["errors"]),
        "errors_head": dp["errors"][:10],
        "returncode": dp["returncode"],
        "frames_decoded": frames_decoded,
        "frames_match_packets": frames_match,
    }
    if dp["errors"] or dp["returncode"]:
        issues.append(("fail", "decode", f"解码错误 {len(dp['errors'])} 行"))
    elif not frames_match:
        issues.append(("warn", "decode", f"解码帧数 {frames_decoded} 与包数 {stream['frames_packets']} 不一致"))

    res["black"] = check_black(
        dp["times"], dp["yavg"], stream["fps"], args.black_yavg,
        stream["color"]["color_range"],
    )
    if res["black"]["black_frames"]:
        issues.append((
            "warn", "black",
            f"黑帧 {res['black']['black_frames']} 帧: "
            + ", ".join(f"{x['start']}-{x['end']}s" for x in res["black"]["segments"][:5]),
        ))
    if args.flash_scan:
        res["luma_flashes"] = check_luma_flashes(dp["times"], dp["yavg"], stream["fps"])
        if res["luma_flashes"]:
            issues.append(("warn", "luma_flashes",
                           f"可能有闪帧 {len(res['luma_flashes'])} 处，首处 {res['luma_flashes'][0]['start']}s"))

    s = time.time()
    res["static"] = check_static(
        args.video, dp["gray"], stream["width"], stream["height"],
        args.static_soft, ignore_bottom=args.static_ignore_bottom,
        refine=not args.no_refine,
    )
    for x in res["static"]["soft_warnings"]:
        issues.append((
            "soft_warn", "static",
            f"全画面静止 {x['start']}-{x['end']}s（{x['dur']}s ≥ {args.static_soft}s）",
        ))
    if args.static_body_cut > 0 and args.static_ignore_bottom == 0:
        res["static_body"] = check_static(
            args.video, dp["gray"], stream["width"], stream["height"],
            args.static_soft, ignore_bottom=args.static_body_cut,
            refine=not args.no_refine,
        )
        full = [(x["start"], x["end"]) for x in res["static"]["soft_warnings"]]
        for x in res["static_body"]["soft_warnings"]:
            if not any(abs(x["start"] - a) < 0.5 and abs(x["end"] - b) < 0.5 for a, b in full):
                issues.append((
                    "soft_warn", "static_body",
                    f"画面主体静止（字幕仍在变）{x['start']}-{x['end']}s（{x['dur']}s）",
                ))
    T["static"] = time.time() - s

    if stream["audio"]:
        s = time.time()
        res["loudness"] = check_loudness(args.video)
        T["loudness"] = time.time() - s
        L = res["loudness"]
        if L["integrated_lufs"] is not None and abs(L["integrated_lufs"] - args.target_lufs) > args.lufs_tol:
            issues.append((
                "warn", "loudness",
                f"响度 {L['integrated_lufs']} LUFS 偏离目标 {args.target_lufs}±{args.lufs_tol}",
            ))
        if L["true_peak_dbtp"] is not None:
            if L["true_peak_dbtp"] > 0:
                issues.append(("fail", "loudness", f"真峰值 {L['true_peak_dbtp']} dBTP > 0，会削波"))
            elif L["true_peak_dbtp"] > args.tp_max:
                issues.append(("warn", "loudness", f"真峰值 {L['true_peak_dbtp']} dBTP > {args.tp_max}"))

    if args.ref_audio and stream["audio"]:
        s = time.time()
        res["offset"] = check_offset(args.video, args.ref_audio, tol_ms=args.offset_tol_ms)
        res["ref_loudness"] = check_loudness(args.ref_audio)
        T["offset"] = time.time() - s
        o = res["offset"]
        if "offset_ms" in o:
            if o["corr_peak"] < 0.3:
                issues.append(("warn", "offset", f"互相关峰值仅 {o['corr_peak']}，参考音可能不是同一条音轨"))
            if abs(o["offset_ms"]) > args.offset_tol_ms:
                issues.append(("fail", "offset", f"音画偏移 {o['offset_ms']:+.1f}ms 超过 ±{args.offset_tol_ms}ms"))
            if o["window_spread_ms"] and o["window_spread_ms"] > args.offset_tol_ms:
                issues.append(("warn", "offset", f"分窗偏移离散 {o['window_spread_ms']}ms，可能有漂移或局部错位"))

    if args.matte:
        s = time.time()
        res["matte_check"] = check_matte(
            args.video, args.matte, stream["fps"], stream["duration_s"], args.matte_offset,
        )
        T["matte"] = time.time() - s
        mc = res["matte_check"]
        if mc["misaligned_samples"]:
            issues.append(("fail", "matte", f"抠像错帧：{mc['misaligned_samples']}s 相邻帧更吻合"))
        if mc["max_mean_abs_rgb_diff"] is not None and mc["max_mean_abs_rgb_diff"] > 12:
            issues.append(("warn", "matte", f"前景像素均值差最大 {mc['max_mean_abs_rgb_diff']}"))
        if mc["area_max_jump"] > 0.05:
            issues.append((
                "warn", "matte",
                f"遮罩面积单帧跳变 {mc['area_max_jump']:.1%} @ {mc['area_max_jump_at_s']}s",
            ))

    T["total"] = time.time() - t0
    res["timing_s"] = {k: round(v, 2) for k, v in T.items()}
    res["issues"] = [{"level": a, "check": b, "msg": c} for a, b, c in issues]
    res["verdict"] = summarize_verdict(issues)
    res["unverifiable_by_script"] = list(UNVERIFIABLE)
    return res


def main(argv=None):
    ap = build_arg_parser()
    args = ap.parse_args(argv)
    res = run_qa(args)
    txt = json.dumps(res, ensure_ascii=False, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(txt)
    print(txt)
    print(
        f"\n== {os.path.basename(args.video)}: {res['verdict'].upper()}  用时 {res['timing_s']['total']:.1f}s",
        file=sys.stderr,
    )
    for item in res["issues"]:
        print(f"  [{item['level']}] {item['check']}: {item['msg']}", file=sys.stderr)
    print(
        "  脚本无法验证：" + "；".join(x.split("：")[0] for x in res["unverifiable_by_script"]),
        file=sys.stderr,
    )
    sys.exit(1 if res["verdict"] == "fail" else 0)


if __name__ == "__main__":
    main()
