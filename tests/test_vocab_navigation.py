import json
import random
import unittest
from pathlib import Path
from collections import Counter
from vocab_navigation import group_lessons, level_key, select_word_questions, EXERCISE_TYPES


class VocabNavigationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lessons = json.loads((Path(__file__).resolve().parents[1] / 'assets/vocab_lessons.json').read_text(encoding='utf-8'))

    def test_group_counts_and_order(self):
        groups = group_lessons(self.lessons)
        self.assertEqual(list(groups), ['HSK1', 'HSK2', 'HSK3', 'HSK4', 'HSK5'])
        self.assertEqual([len(v) for v in groups.values()], [20, 19, 34, 67, 105])
        self.assertEqual([sum(len(l['words']) for l in v) for v in groups.values()], [300, 277, 507, 993, 1575])
        self.assertEqual([l for v in groups.values() for l in v], self.lessons)
        self.assertTrue(all(10 <= len(l['words']) <= 15 for l in self.lessons))
        self.assertEqual(len({l['id'] for l in self.lessons}), len(self.lessons))

    def test_future_and_legacy_groups(self):
        items = [{'id': i} for i in ['HSK7-9-L01', 'HSK6-L01', 'excel:test', 'L01', 'HSK2-L01']]
        self.assertEqual(list(group_lessons(items)), ['HSK2','HSK6','HSK7–9','other'])
        self.assertEqual(level_key({'id':'HSK7–9-L01'}), 'HSK7–9')

    def test_all_word_questions(self):
        ids = set()
        rng = random.Random(42)
        for lesson in self.lessons:
            for word in lesson['words']:
                self.assertEqual(Counter(q['type'] for q in word['exercises']), dict.fromkeys(EXERCISE_TYPES, 3))
                selected = select_word_questions(word, rng)
                self.assertEqual([q['type'] for q in selected], list(EXERCISE_TYPES))
                self.assertTrue(all(q in word['exercises'] for q in selected))
                for q in word['exercises']:
                    self.assertNotIn(q['id'], ids)
                    ids.add(q['id'])
        self.assertEqual(len(ids), 54780)

    def test_independent_example_choice(self):
        word = self.lessons[0]['words'][0]
        rng = random.Random(14)
        samples = [select_word_questions(word, rng) for _ in range(100)]
        for i in range(5):
            self.assertEqual(len({s[i]['id'] for s in samples}), 3)
        self.assertTrue(any(len({q['audioText'] for q in s}) > 1 for s in samples))
        legacy = dict(exercises=word['exercises'][:5])
        self.assertEqual(select_word_questions(legacy, rng), legacy['exercises'])
