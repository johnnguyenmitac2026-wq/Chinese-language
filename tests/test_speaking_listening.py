import unittest
from types import SimpleNamespace
from practice_engine import collect_items, speech_match, listening_question, answer_ok
from grammar import load, review_answer
from pathlib import Path

class PracticeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = collect_items(load(Path(__file__).resolve().parents[1] / 'assets/grammar.json'), [SimpleNamespace(hanzi='朋友',pinyin='péngyou',meaning='bạn bè')])
    def test_uses_real_data(self):
        self.assertTrue(any(x['level'] for x in self.items))
        self.assertTrue(any(x['han'] == '朋友' for x in self.items))
    def test_speech_match(self):
        self.assertEqual(speech_match('我是学生。','我是学生'), 100)
        self.assertLess(speech_match('我是学生','你是老师'), 80)
        self.assertEqual(speech_match('我是学生',''), 0)
    def test_listening_tasks(self):
        item = next(x for x in self.items if len(x['han']) >= 4)
        for kind in ['choose', 'fill', 'reorder', 'comprehension']:
            with self.subTest(kind=kind):
                q = listening_question(item, self.items, kind, 42)
                self.assertTrue(answer_ok(q, q['answer']))
                self.assertTrue(q['audio_text'])
                self.assertTrue(q['id'].startswith('LIST-'))
                if kind == 'reorder':
                    self.assertEqual(sorted(q['tokens']), sorted(''.join(c for c in q['answer'])))
    def test_review_store(self):
        state={};q={'id':'SPEAK-translate-G001','question':'Tôi là học sinh','answer':'我是学生','type':'speaking'}
        review_answer(state,q,'你是学生',False)
        self.assertIn(q['id'],state['review'])
        self.assertEqual(state['review'][q['id']]['wrong'],1)

if __name__=='__main__':unittest.main()
