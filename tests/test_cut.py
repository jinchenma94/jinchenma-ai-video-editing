import argparse
from contextlib import redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import numpy as np
import soundfile as sf


SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'talking_head.py'
SPEC = importlib.util.spec_from_file_location('talking_head', SCRIPT)
th = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(th)


class CutTests(unittest.TestCase):
    def make_project(self, draft, recordings, **settings):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        project = Path(directory.name)
        work = project / 'work'
        work.mkdir()
        (project / 'draft.md').write_text(f'---\n## 口播（原片）\n{draft}\n')
        cfg = {'clips': [{'id': '原片'}], 'transcript': 'draft.md', **settings}
        (work / 'edit.json').write_text(json.dumps(cfg, ensure_ascii=False))

        words = []
        for text, start in recordings:
            for i, character in enumerate(text):
                t = start + i * .1
                words.append({'word': character, 'start': t, 'end': t + .08})
        (work / 'asr_原片.json').write_text(json.dumps({'segments': [{'words': words}]}))
        audio = np.zeros(round((words[-1]['end'] + 2) * th.SR))
        for word in words:
            lo, hi = [round(word[k] * th.SR) for k in ('start', 'end')]
            audio[lo:hi] = .1 * np.sin(2 * np.pi * 200 * np.arange(hi - lo) / th.SR)
        sf.write(work / 'a_原片.wav', audio, th.SR)
        return project

    def cut(self, project):
        with patch.object(th, 'confirmed_head', return_value=[]):
            th.cmd_cut(argparse.Namespace(project=project))
        return json.loads((project / 'work' / 'cuts.json').read_text())

    def test_continuous_audio_has_no_fade_at_internal_boundary(self):
        cuts = [{'clip': 'a', 'in': 0, 'out': 1},
                {'clip': 'a', 'in': 1, 'out': 2},
                {'clip': 'b', 'in': 2, 'out': 3}]
        filters = th.build_render_filter_complex(cuts, ['a', 'b'])
        self.assertNotIn('afade=t=out', filters[0])
        self.assertNotIn('afade=t=in', filters[1])
        self.assertIn('afade=t=out', filters[1])
        self.assertIn('afade=t=in', filters[2])

    def test_last_complete_take_wins_even_with_an_asr_typo(self):
        project = self.make_project('这是一句完整的话。', [
            ('这是一句完整的话', 1),
            ('这是一句完正的话', 4),
            ('这是一句完', 7),
        ])
        cuts = self.cut(project)
        self.assertEqual(len(cuts), 1)
        self.assertGreater(cuts[0]['in'], 3.5)
        self.assertLess(cuts[0]['out'], 6)
        self.assertEqual(''.join(c[0] for c in cuts[0]['chars']), '这是一句完整的话')

    def test_explicitly_deleted_complete_take_is_not_selected(self):
        project = self.make_project('这是一句完整的话。\n~~这是一句完整的话。~~', [
            ('这是一句完整的话', 1),
            ('这是一句完整的话', 4),
        ])
        cuts = self.cut(project)
        self.assertEqual(len(cuts), 1)
        self.assertLess(cuts[0]['out'], 4)

    def test_keeps_inner_pause_but_tightens_the_gap_between_sentences(self):
        project = self.make_project('大差不差，已经非常接近了。\n接着说下一句。', [
            ('大差不差', 1),
            ('已经非常接近了', 3),
            ('接着说下一句', 8),
        ])
        cuts = self.cut(project)
        self.assertEqual(len(cuts), 2)
        self.assertLessEqual(cuts[0]['in'], 1)
        self.assertGreaterEqual(cuts[0]['out'], 3.68)
        self.assertLess(cuts[0]['out'], 5)
        self.assertGreater(cuts[1]['in'], 7.5)

    def test_tighten_false_keeps_contiguous_sentences_together(self):
        project = self.make_project('大差不差，已经非常接近了。\n接着说下一句。', [
            ('大差不差已经非常接近了', 1),
            ('接着说下一句', 5),
        ], tighten=False)
        self.assertEqual(len(self.cut(project)), 1)

    def test_subtitle_spelling_corrections_preserve_source_span(self):
        source = '倒入素材调对字幕最后倒出'
        project = self.make_project(source, [(source, 1)])
        original, = self.cut(project)
        (project / 'draft.md').write_text('---\n## 口播（原片）\n导入素材校对字幕最后导出\n')
        corrected, = self.cut(project)
        self.assertEqual((original['in'], original['out']), (corrected['in'], corrected['out']))
        self.assertEqual(''.join(c[0] for c in corrected['chars']), '导入素材校对字幕最后导出')

    def test_checked_take_keeps_its_exact_range(self):
        sentence = '现在我们可以依次核对画面字幕以及声音的细节'
        project = self.make_project(sentence, [('现在我们可以依次', 1), (sentence, 4)],
                                    takes=[{'clip': '原片', 'text': sentence, 'in': 3.91, 'out': 6.39}])
        cut, = self.cut(project)
        self.assertEqual((cut['in'], cut['out']), (3.91, 6.39))
        self.assertEqual(''.join(c[0] for c in cut['chars']), sentence)

    def test_suspicious_word_timing_requires_review_before_writing_cuts(self):
        sentence = '这是错误时长的一句话'
        project = self.make_project(sentence, [(sentence, 1)])
        asr = project / 'work' / 'asr_原片.json'
        data = json.loads(asr.read_text())
        data['segments'][0]['words'][3]['end'] += 2
        asr.write_text(json.dumps(data))
        with self.assertRaisesRegex(SystemExit, 'takes'):
            self.cut(project)
        self.assertFalse((project / 'work' / 'cuts.json').exists())

    def test_relaxed_and_strict_use_different_hook_and_body_thresholds(self):
        draft = '第一句话。\n第二句话。'
        recordings = [('第一句话', 1.0), ('第二句话', 1.64)]
        self.assertEqual(len(self.cut(self.make_project(draft, recordings))), 1)
        self.assertEqual(len(self.cut(self.make_project(draft, recordings, cut_mode='strict'))), 2)
        with self.assertRaisesRegex(SystemExit, 'cut_mode'):
            self.cut(self.make_project(draft, recordings, cut_mode='unknown'))

        first = '请完整播放这段话直到观众能听清开场和对应的背景信息'
        project = self.make_project(f'{first}。\n{draft}', [
            (first[:10], 1), (first[10:], 6), ('第一句话', 8), ('第二句话', 8.64),
        ], cut_mode='strict')
        self.assertEqual(len(self.cut(project)), 2)

    def test_hidden_words_keep_source_audio_and_forward_sentence_break(self):
        recording = [('前面一句那个我们开始就是今天主题', 1)]
        plain, = self.cut(self.make_project('前面一句。\n那个我们开始就是今天主题。', recording))
        hidden, = self.cut(self.make_project('前面一句。\n{那个}我们开始{就是}今天主题。', recording))
        self.assertEqual((hidden['in'], hidden['out']), (plain['in'], plain['out']))
        self.assertEqual([r[:3] for r in hidden['chars']], plain['chars'])
        self.assertEqual([s['text'] for s in th.build_subs([hidden])], ['前面一句', '我们开始今天主题'])

    def test_subtitles_preserve_english_names_and_decimal_units(self):
        text = '今天我们直接选择MiniMax M4先运行2.5小时把整段素材处理好'
        cut, = self.cut(self.make_project(text, [(text, 1)]))
        lines = [s['text'] for s in th.build_subs([cut])]
        self.assertTrue(any('MiniMax M4' in line for line in lines), lines)
        self.assertTrue(any('2.5小时' in line for line in lines), lines)
        self.assertTrue(all(th.width(line) <= th.MAX_EM for line in lines), lines)

    def test_head_cleanup_requires_independent_confirmation(self):
        project = self.make_project('然后开始下一段。', [('啊', 1), ('然后开始下一段', 1.48)])
        audio = th.Audio(project / 'work/a_原片.wav')
        cut = {'clip': '原片', 'in': .96, 'out': 2.4, 'speech_in': 1, 'locked': False,
               'chars': [[c, 1 + i * .10, i == 0] for i, c in enumerate('然后开始下一段')]}
        with patch.object(th, 'confirmed_head', return_value=[]) as confirm:
            th.repair_heads([cut], {'原片': audio})
            confirm.assert_called_once()
        self.assertEqual(cut['in'], .96)
        with patch.object(th, 'confirmed_head', return_value=[(0, 1.48)]):
            th.repair_heads([cut], {'原片': audio})
        self.assertAlmostEqual(cut['in'], 1.38, places=2)
        self.assertEqual(cut['chars'][0][1], 1.48)
        self.assertIn('清理句首短声', cut['head_repair'])

    def test_retake_verification_requires_sentence_end_in_same_audio(self):
        project = self.make_project('然后开始下一段。', [('然后开始下一段', 1)])
        audio = th.Audio(project / 'work/a_原片.wav')
        cut = {'chars': [[c, None, i == 0] for i, c in enumerate('然后开始下一段')]}

        def recognize(text, pause=0):
            words = [{'word': ch, 'start': .08 + i * .10 + (pause if i >= 4 else 0),
                      'end': .16 + i * .10 + (pause if i >= 4 else 0)} for i, ch in enumerate(text)]
            return {'segments': [{'words': words}]}

        with patch.dict('sys.modules', mlx_whisper=Mock()) as modules:
            transcribe = modules['mlx_whisper'].transcribe
            transcribe.side_effect = [recognize('然后开始'), recognize('然后开始下一段', .7),
                                      recognize('然后开始下一段')]
            self.assertEqual(th.confirmed_head(audio, cut, .95, 2.7, check_sentence=True), [])
            self.assertEqual(th.confirmed_head(audio, cut, .95, 2.7, check_sentence=True), [])
            self.assertEqual(len(th.confirmed_head(audio, cut, .95, 2.7, check_sentence=True)), 7)

    def test_join_shortens_confirmed_head_before_trimming_only_quiet_tail(self):
        seconds = np.arange(4 * th.SR) / th.SR
        audio = np.zeros(len(seconds))
        for start, end, level in ((.3, .99, .15), (.99, 1.31, .012), (1.92, 2.18, .015),
                                  (2.33, 3.2, .15)):
            band = (seconds >= start) & (seconds < end)
            audio[band] = level * np.sin(2 * np.pi * 220 * seconds[band])
        project = self.make_project('前句。后句。', [('前句后句', 1)])
        wav = project / 'work/a_原片.wav'
        sf.write(wav, audio, th.SR)
        track = {'原片': th.Audio(wav)}
        previous = {'clip': '原片', 'in': .25, 'out': 1.45, 'speech_in': .3, 'speech_out': .99,
                    'locked': False, 'chars': [['尾', .85, False]]}
        following = {'clip': '原片', 'in': 1.85, 'out': 3.3, 'speech_in': 1.95, 'speech_out': 3.2,
                     'locked': False, 'chars': [['起', 1.95, True]]}
        cuts = [previous, following]
        th.settle_tails(project, cuts, track)
        self.assertGreaterEqual(previous['tail_safe'], 1.31)
        with patch.object(th, 'confirmed_head', return_value=[]) as confirm:
            th.tighten_joins(project, cuts, {}, track)
            confirm.assert_called_once()
        self.assertEqual(following['in'], 1.85)
        self.assertGreaterEqual(previous['out'], 1.31)
        previous['out'] = 1.45
        with patch.object(th, 'confirmed_head', return_value=[(0, 2.33)]):
            th.tighten_joins(project, cuts, {}, track)
        self.assertGreater(following['in'], 2.18)
        self.assertEqual(following['chars'][0][1], 2.33)
        self.assertGreaterEqual(previous['out'], 1.31)

    def test_report_warns_on_peak_cut_without_rewriting_cuts(self):
        project = self.make_project('第一句。第二句。', [('第一句', 1), ('第二句', 2)])
        wav = project / 'work/a_原片.wav'
        audio, sample_rate = sf.read(wav)
        audio += .0005 * np.sin(2 * np.pi * 60 * np.arange(len(audio)) / sample_rate)
        sf.write(wav, audio, sample_rate)
        cuts = [
            {'clip': '原片', 'in': .9, 'out': 1.25, 'chars': [['前', 1, True]]},
            {'clip': '原片', 'in': 2.05, 'out': 2.5, 'chars': [['后', 2.1, True]]},
        ]
        path = project / 'work/cuts.json'
        before = json.dumps(cuts)
        path.write_text(before)
        with redirect_stdout(io.StringIO()) as report:
            th.cmd_report(argparse.Namespace(project=project))
        self.assertIn('波峰硬切', report.getvalue())
        self.assertEqual(path.read_text(), before)


class LayoutTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.project = self.root / '工程文件'

    def init(self, **env):
        old = {k: th.os.environ.get(k) for k in env}
        th.os.environ.update(env)
        try:
            th.cmd_init(argparse.Namespace(project=self.project, clip=['../素材/片段一.MOV'], gamma=[]))
        finally:
            for k, v in old.items():
                if v is None:
                    th.os.environ.pop(k, None)
                else:
                    th.os.environ[k] = v
        return json.loads((self.project / 'work' / 'edit.json').read_text())

    def test_project_inputs_stay_out_of_disposable_folder(self):
        cfg = self.init()
        self.assertEqual(cfg['transcript'], 'work/口播逐字稿-待审.md')
        self.assertEqual(cfg['clips'][0]['gamma'], 1.0)
        self.assertEqual(th.media_inputs(self.project), self.project / 'work' / '制作素材')
        for name in ('素材', '临时', '成品'):
            self.assertTrue((self.root / name).is_dir())

    def test_default_gamma_can_be_set_by_caller(self):
        self.assertEqual(self.init(TH_DEFAULT_GAMMA='1.18')['clips'][0]['gamma'], 1.18)

    def test_inputs_in_disposable_folder_are_rejected(self):
        self.init()
        path = self.project / 'work' / 'edit.json'
        cfg = json.loads(path.read_text())
        cfg['transcript'] = '../临时/口播逐字稿-待审.md'
        path.write_text(json.dumps(cfg, ensure_ascii=False))
        with self.assertRaises(SystemExit):
            th.load_cfg(self.project)


if __name__ == '__main__':
    unittest.main()
