import copy, json, tempfile, unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone
from vocab_study import (WordIndex, examples, word_id, rate, attempt, due_words, daily_stats, next_lesson,
    toggle_favorite, init_state, migrate_reviews, save_backup, read_backup, restore_backup, validate_progress)

class WordStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lessons=json.loads((Path(__file__).resolve().parents[1]/'assets/vocab_lessons.json').read_text(encoding='utf-8'))
        cls.index=WordIndex(cls.lessons)
        cls.k=next(iter(cls.index.words));cls.now=datetime(2026,12,14,8,tzinfo=timezone.utc)
    def setUp(self):self.s=init_state({'best':{},'review':{},'vocab':{}})
    def test_index_count_and_stability(self):
        self.assertEqual(len(self.index.words),3652);self.assertEqual(len(self.index.questions),54780)
        l,w=self.index.words[self.k];self.assertEqual(word_id(dict(l,id='HSK1-L99'),w),self.k)
    def test_all_examples_preserved(self):
        for l,w in self.index.words.values():
            es=examples(w)
            self.assertEqual(set(es),{(q['question'],q['answer']) for q in w['exercises'] if q['type']=='zh_to_vi'})
            self.assertTrue(es)
    def test_search(self):
        for q in ('爱','愛','ài','ai','Ái','Yêu'):
            self.assertIn(self.k,self.index.search(q))
        self.assertEqual(self.index.search('愛')[0],self.k)
        self.assertEqual(len(self.index.search('',level='HSK1')),300)
        self.assertFalse(self.index.search('zzzzzzzzzzzz'))
    def test_favorites(self):
        self.assertTrue(toggle_favorite(self.s,self.k));self.assertEqual(self.index.search('',favorites=self.s['favorites']),[self.k]);self.assertFalse(toggle_favorite(self.s,self.k))
    def test_rating_schedule(self):
        for rating,delay in [(0,timedelta(minutes=10)),(1,timedelta(days=1)),(2,timedelta(days=1)),(3,timedelta(days=3))]:
            s=init_state({'best':{}});rate(s,self.k,rating,self.now)
            self.assertEqual(due_words(s,self.index,self.now+delay-timedelta(seconds=1)),[])
            self.assertEqual(due_words(s,self.index,self.now+delay),[self.k])
            self.assertEqual(s['word_progress'][self.k]['rating'],rating)
    def test_complete_correct_group(self):
        for _ in range(4):attempt(self.s,self.k,True,now=self.now)
        self.assertEqual(self.s['word_progress'][self.k]['rating'],0)
        attempt(self.s,self.k,True,True,True,self.now)
        r=self.s['word_progress'][self.k];self.assertEqual((r['correct'],r['attempts'],r['rating'],r['streak']),(5,5,2,1))
    def test_wrong_then_correct_does_not_clear(self):
        attempt(self.s,self.k,False,now=self.now);attempt(self.s,self.k,True,True,False,self.now)
        r=self.s['word_progress'][self.k];self.assertEqual((r['wrong'],r['rating']),(1,0))
        self.assertEqual(due_words(self.s,self.index,self.now+timedelta(minutes=10)),[self.k])
    def test_due_priority(self):
        other=list(self.index.words)[1];attempt(self.s,self.k,False,now=self.now)
        for _ in range(2):attempt(self.s,other,False,now=self.now)
        self.assertEqual(due_words(self.s,self.index,self.now+timedelta(minutes=10)),[other,self.k])
    def test_daily_distinct_and_streak(self):
        rate(self.s,self.k,2,self.now-timedelta(days=1));rate(self.s,self.k,2,self.now);rate(self.s,self.k,2,self.now)
        st=daily_stats(self.s,self.index,self.now);self.assertEqual((st['today'],st['streak'],st['remembered']),(1,2,1))
    def test_next_lesson(self):
        self.assertEqual(next_lesson(self.s,self.index,self.lessons),self.lessons[0])
        for k in self.index.by_lesson[self.lessons[0]['id']]:rate(self.s,k,2,self.now)
        self.assertEqual(next_lesson(self.s,self.index,self.lessons),self.lessons[1])
    def test_migration_idempotent(self):
        q=self.index.words[self.k][1]['exercises'][0]
        self.s['review'][q['id']]={'question':q,'wrong':3,'streak':0,'due':self.now.isoformat()}
        migrate_reviews(self.s,self.index);migrate_reviews(self.s,self.index)
        self.assertEqual(self.s['word_progress'][self.k]['wrong'],3);self.assertIn(q['id'],self.s['review'])
        validate_progress(self.s)
    def test_backup_restore_and_safety(self):
        rate(self.s,self.k,3,self.now);toggle_favorite(self.s,self.k);self.s['listening_best']={'choose':150}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'backup.json';live=Path(d)/'progress.json';safe=Path(d)/'safety.json';save_backup(p,self.s)
            original=copy.deepcopy(self.s);original['daily_goal']=30
            self.assertEqual(read_backup(p)['favorites'],self.s['favorites'])
            restored=restore_backup(p,live,original,safe);self.assertEqual(restored['daily_goal'],15);self.assertEqual(read_backup(safe)['daily_goal'],30)
            self.assertEqual(json.loads(live.read_text()),restored)
            restored2=restore_backup(safe,live,restored,safe);self.assertEqual(restored2['daily_goal'],30);self.assertEqual(read_backup(safe)['daily_goal'],15)
    def test_invalid_backup_leaves_live_intact(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.json';live=Path(d)/'progress.json';safe=Path(d)/'safe.json';p.write_text('{}');live.write_text('unchanged')
            with self.assertRaises(ValueError):restore_backup(p,live,self.s,safe)
            self.assertEqual(live.read_text(),'unchanged');self.assertFalse(safe.exists())
    def test_reject_bad_state(self):
        rate(self.s,self.k,2,self.now);self.s['word_progress'][self.k]['due']='invalid'
        with self.assertRaises(ValueError):validate_progress(self.s)
    def test_ratings_persist(self):
        rate(self.s,self.k,3,self.now);rate(self.s,self.k,3,self.now+timedelta(days=3))
        self.assertEqual(self.s['word_progress'][self.k]['streak'],2)
        rate(self.s,self.k,0,self.now+timedelta(days=4));self.assertEqual(self.s['word_progress'][self.k]['streak'],0)
