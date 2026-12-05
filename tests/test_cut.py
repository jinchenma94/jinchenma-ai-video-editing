import argparse
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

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
        th.cmd_cut(argparse.Namespace(project=project))
        return json.loads((project / 'work' / 'cuts.json').read_text())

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
