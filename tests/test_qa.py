import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qa_check as qa  # noqa: E402


class BlackFrameThresholdTests(unittest.TestCase):
    def test_tv_and_pc_threshold_conversion(self):
        self.assertAlmostEqual(qa.effective_black_threshold(8.0, "tv"), 16.0 + 8.0 * 219.0 / 255.0, places=4)
        self.assertAlmostEqual(qa.effective_black_threshold(8.0, "unknown"), 16.0 + 8.0 * 219.0 / 255.0, places=4)
        self.assertAlmostEqual(qa.effective_black_threshold(8.0, "pc"), 8.0, places=4)
        self.assertAlmostEqual(qa.effective_black_threshold(8.0, "jpeg"), 8.0, places=4)

    def test_tv_range_catches_pure_black_y16_and_near_black(self):
        fps = 30.0
        times = np.arange(10) / fps
        # Frames 2, 3, 4 are TV pure black (Y=16) / near-black (Y=22); frame 5 is Y=23 (above 22.87)
        yavg = np.array([120.0, 118.0, 16.0, 16.0, 22.0, 23.0, 110.0, 112.0, 115.0, 114.0])
        res_tv = qa.check_black(times, yavg, fps, thr=8.0, color_range="tv")
        self.assertEqual(res_tv["color_range"], "tv")
        self.assertEqual(res_tv["threshold_yavg_raw"], 22.87)
        self.assertEqual(res_tv["black_frames"], 3)
        self.assertEqual(len(res_tv["segments"]), 1)
        self.assertEqual(res_tv["segments"][0]["frames"], 3)
        self.assertEqual(res_tv["yavg_min"], 16.0)

        # In PC range, Y=16 is NOT black (threshold is 8.0)
        res_pc = qa.check_black(times, yavg, fps, thr=8.0, color_range="pc")
        self.assertEqual(res_pc["color_range"], "pc")
        self.assertEqual(res_pc["threshold_yavg_raw"], 8.0)
        self.assertEqual(res_pc["black_frames"], 0)

    def test_pc_range_catches_y_below_thr(self):
        fps = 30.0
        times = np.arange(5) / fps
        yavg = np.array([50.0, 0.0, 7.5, 8.0, 60.0])
        res_pc = qa.check_black(times, yavg, fps, thr=8.0, color_range="pc")
        self.assertEqual(res_pc["black_frames"], 2)


class FlashScanTests(unittest.TestCase):
    def test_reports_short_returning_luma_spikes_and_ignores_sustained_cut(self):
        yavg = np.array([88, 112, 89, 89, 60, 60, 89, 89, 72, 72, 72])
        events = qa.check_luma_flashes(np.arange(len(yavg)) / 30, yavg, 30)
        self.assertEqual([(e['frames'], e['luma_jump']) for e in events], [(1, 24), (2, -29)])
        self.assertAlmostEqual(events[1]['start'], 4 / 30, places=4)


class DualPathStaticTests(unittest.TestCase):
    def test_full_frame_static_soft_warn_and_info_threshold(self):
        # 2fps -> 21 frames = 10.0s span
        gray = np.full((21, 100, 160), 120, dtype=np.uint8)
        res = qa.check_static(None, gray, 1280, 720, soft=8.0, refine=False)
        self.assertEqual(len(res["soft_warnings"]), 1)
        self.assertEqual(res["soft_warnings"][0]["level"], "soft_warn")
        self.assertAlmostEqual(res["soft_warnings"][0]["dur"], 10.0, places=2)

        # 9 frames at 2fps = 4.0s (< 8.0s soft threshold, >= 2.0s info_min)
        short_gray = np.full((9, 100, 160), 120, dtype=np.uint8)
        res_short = qa.check_static(None, short_gray, 1280, 720, soft=8.0, refine=False)
        self.assertEqual(res_short["soft_warnings"], [])
        self.assertEqual(len(res_short["segments_ge_info"]), 1)
        self.assertEqual(res_short["segments_ge_info"][0]["level"], "info")

    def test_dual_path_catches_frozen_body_when_subtitles_change(self):
        # 21 frames @ 2fps = 10.0s; upper 78% completely frozen, bottom 22% toggles every frame
        gray = np.full((21, 100, 160), 90, dtype=np.uint8)
        for i in range(21):
            gray[i, 82:96, 20:140] = 240 if i % 2 == 0 else 20

        full = qa.check_static(None, gray, 1920, 1080, soft=8.0, ignore_bottom=0.0, refine=False)
        body = qa.check_static(None, gray, 1920, 1080, soft=8.0, ignore_bottom=0.22, refine=False)

        self.assertEqual(full["soft_warnings"], [])
        self.assertEqual(len(body["soft_warnings"]), 1)
        self.assertEqual(body["soft_warnings"][0]["level"], "soft_warn")
        self.assertAlmostEqual(body["soft_warnings"][0]["dur"], 10.0, places=2)


class AudioOffsetTests(unittest.TestCase):
    def test_decode_reference_audio_without_input_seek_at_zero(self):
        # AAC MP4 的 edit list 需要从开头解码；输入侧 -ss 0 曾导致相同音轨误差一帧。
        with mock.patch.object(qa, 'run', return_value=mock.Mock(stdout=b'')) as run:
            qa.load_audio('source.mp4', dur=2)
        self.assertNotIn('-ss', run.call_args.args[0])

    def test_xcorr_lag_positive_and_negative_offsets(self):
        rng = np.random.default_rng(42)
        n = qa.AR * 3  # 3 seconds
        ref = rng.standard_normal(n)

        # Positive shift: video audio delayed by +20ms (320 samples @ 16kHz)
        shift_pos = int(round(0.020 * qa.AR))
        vid_delayed = np.zeros(n)
        vid_delayed[shift_pos:] = ref[:-shift_pos]
        lag_pos, peak_pos = qa.xcorr_lag(vid_delayed, ref, max_lag=qa.AR // 2)
        self.assertAlmostEqual(lag_pos / qa.AR * 1000.0, 20.0, delta=0.5)
        self.assertGreater(peak_pos, 0.9)

        # Negative shift: AAC priming advance by -21.33ms (-341 samples @ 16kHz)
        shift_neg = int(round(0.02133 * qa.AR))
        vid_early = np.zeros(n)
        vid_early[:-shift_neg] = ref[shift_neg:]
        lag_neg, peak_neg = qa.xcorr_lag(vid_early, ref, max_lag=qa.AR // 2)
        self.assertAlmostEqual(lag_neg / qa.AR * 1000.0, -21.33, delta=0.5)
        self.assertGreater(peak_neg, 0.9)


class CliAndSchemaTests(unittest.TestCase):
    def test_arg_parser_defaults_and_overrides(self):
        ap = qa.build_arg_parser()
        args = ap.parse_args(["--video", "demo.mp4"])
        self.assertEqual(args.video, "demo.mp4")
        self.assertIsNone(args.ref_audio)
        self.assertIsNone(args.matte)
        self.assertEqual(args.matte_offset, 0.0)
        self.assertEqual(args.static_soft, 8.0)
        self.assertEqual(args.static_body_cut, 0.22)
        self.assertEqual(args.black_yavg, 8.0)
        self.assertEqual(args.offset_tol_ms, 10.0)
        self.assertEqual(args.target_lufs, -16.0)
        self.assertEqual(args.tp_max, -1.0)
        self.assertFalse(args.no_refine)

        custom = ap.parse_args([
            "--video", "v.mp4", "--ref-audio", "r.mp4", "--matte", "m.webm",
            "--matte-offset", "4.5", "--static-soft", "10.0", "--static-body-cut", "0",
            "--black-yavg", "6.0", "--tp-max", "-0.8", "--no-refine", "--out", "out.json",
        ])
        self.assertEqual(custom.ref_audio, "r.mp4")
        self.assertEqual(custom.matte, "m.webm")
        self.assertEqual(custom.matte_offset, 4.5)
        self.assertEqual(custom.static_soft, 10.0)
        self.assertEqual(custom.static_body_cut, 0.0)
        self.assertEqual(custom.black_yavg, 6.0)
        self.assertEqual(custom.tp_max, -0.8)
        self.assertTrue(custom.no_refine)
        self.assertEqual(custom.out, "out.json")

    def test_verdict_soft_warn_never_fails(self):
        self.assertEqual(qa.summarize_verdict([]), "pass")
        self.assertEqual(qa.summarize_verdict([("soft_warn", "static", "frozen 9s")]), "warn")
        self.assertEqual(qa.summarize_verdict([("warn", "loudness", "low")]), "warn")
        self.assertEqual(
            qa.summarize_verdict([("soft_warn", "static", "frozen"), ("fail", "offset", "-21.3ms")]),
            "fail",
        )

    def test_run_qa_json_structure_and_soft_warn_exit_semantics(self):
        fake_stream = {
            "width": 1920,
            "height": 1080,
            "orientation": "landscape",
            "standard_1080p": True,
            "fps": 30.0,
            "codec": "h264",
            "pix_fmt": "yuv420p",
            "frames_packets": 300,
            "duration_s": 10.0,
            "video_duration_s": 10.0,
            "color": {
                "color_space": "bt709",
                "color_primaries": "bt709",
                "color_transfer": "bt709",
                "color_range": "tv",
            },
            "bt709": True,
            "audio": {
                "codec": "aac",
                "sample_rate": 48000,
                "channels": 2,
                "duration_s": 10.0,
                "start_time": 0.0,
            },
            "video_start_time": 0.0,
        }
        # Frozen upper body, toggling bottom subtitle region -> soft_warn in static_body only
        gray = np.full((21, 100, 160), 100, dtype=np.uint8)
        for i in range(21):
            gray[i, 82:96, 10:150] = 250 if i % 2 == 0 else 10
        fake_dp = {
            "errors": [],
            "returncode": 0,
            "times": np.arange(300) / 30.0,
            "yavg": np.full(300, 110.0),
            "gray": gray,
            "gray_size": [160, 100],
        }
        fake_loudness = {"integrated_lufs": -16.1, "lra_lu": 5.2, "true_peak_dbtp": -1.4}

        with tempfile.TemporaryDirectory() as td:
            out_path = Path(td) / "qa.json"
            args = qa.build_arg_parser().parse_args([
                "--video", "dummy.mp4", "--no-refine", "--out", str(out_path),
            ])
            with mock.patch.object(qa, "check_stream", return_value=(fake_stream, [], {})), \
                 mock.patch.object(qa, "decode_pass", return_value=fake_dp), \
                 mock.patch.object(qa, "check_loudness", return_value=fake_loudness):
                res = qa.run_qa(args)

            for key in (
                "video", "stream", "decode", "black", "static", "static_body",
                "loudness", "timing_s", "issues", "verdict", "unverifiable_by_script",
            ):
                self.assertIn(key, res)
            self.assertEqual(res["verdict"], "warn")
            self.assertEqual(res["decode"]["frames_match_packets"], True)
            self.assertEqual(res["black"]["black_frames"], 0)
            self.assertEqual(len(res["issues"]), 1)
            self.assertEqual(res["issues"][0]["level"], "soft_warn")
            self.assertEqual(res["issues"][0]["check"], "static_body")
            self.assertGreaterEqual(len(res["unverifiable_by_script"]), 5)
            # Ensure JSON serializable
            encoded = json.dumps(res, ensure_ascii=False)
            self.assertIn("unverifiable_by_script", encoded)


if __name__ == "__main__":
    unittest.main()
