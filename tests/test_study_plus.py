import copy,json,random,tempfile,unittest
from pathlib import Path
from datetime import datetime,timezone,timedelta
from study_plus import (add_seconds,record_skill,summary,validate_extra,characters,is_hanzi,STROKES,TONES,TONE_CURVES,make_exam,grade_exam,save_exam)
from vocab_study import WordIndex,rate,save_backup,read_backup

ROOT=Path(__file__).resolve().parents[1]
class StudyPlusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.idx=WordIndex(json.loads((ROOT/'assets/vocab_lessons.json').read_text(encoding='utf8')))
        cls.now=datetime(2026,12,14,10,tzinfo=timezone.utc)
    def test_activity(self):
        s={};add_seconds(s,20,self.now);add_seconds(s,999,self.now);add_seconds(s,-10,self.now)
        self.assertEqual(sum(s['study_seconds'].values()),50)
        cal,_,_=summary(s,self.idx,7,self.now);self.assertEqual(cal[-1]['seconds'],50);self.assertEqual(len(cal),7)
    def test_skill_window(self):
        s={};record_skill(s,'listening',True,self.now);record_skill(s,'listening',False,self.now);record_skill(s,'listening',True,self.now-timedelta(days=9))
        self.assertEqual(summary(s,self.idx,7,self.now)[1]['listening'],{'correct':1,'total':2})
        self.assertEqual(summary(s,self.idx,30,self.now)[1]['listening'],{'correct':2,'total':3})
    def test_level_progress(self):
        s={};k=next(iter(self.idx.by_level['HSK1']));rate(s,k,3,self.now)
        level=summary(s,self.idx,7,self.now)[2][0];self.assertEqual((level['new'],level['remembered'],level['mastered']),(299,1,1))
    def test_character_lists(self):
        self.assertIn('爱',characters(self.idx,'HSK1'));self.assertIn('愛',characters(self.idx,'HSK1',True))
        for lev in self.idx.by_level:
            cs=characters(self.idx,lev);self.assertEqual(len(cs),len(set(cs)));self.assertTrue(all(is_hanzi(c) for c in cs))
    def test_stroke_geometry(self):
        self.assertEqual(len(STROKES),16);self.assertEqual(len(STROKES['田'][1]),5)
        for ch,(rad,strokes) in STROKES.items():
            self.assertTrue(is_hanzi(ch));self.assertTrue(is_hanzi(rad))
            for stroke in strokes:self.assertTrue(len(stroke)>=2 and all(0<=v<=1 for p in stroke for v in p))
    def test_tones(self):
        self.assertEqual(len(TONES),16)
        for n in range(1,5):
            self.assertEqual(sum(t==n for _,_,_,t in TONES),4);self.assertIn(n,TONE_CURVES)
    def test_dialogues(self):
        data=json.loads((ROOT/'assets/listening_dialogues.json').read_text(encoding='utf8'));self.assertEqual(len(data),18);ids=set()
        for d in data:
            self.assertTrue(3<=len(d['questions'])<=5);self.assertTrue(d['lines']);self.assertTrue(d['topic']);self.assertNotIn(d['id'],ids);ids.add(d['id'])
            if d['id'].startswith('v045-'):self.assertEqual(len(d['lines']),len(d['translations']))
            for q in d['questions']:
                self.assertNotIn(q['id'],ids);ids.add(q['id']);self.assertIn(q['answer'],q['options']);self.assertEqual(len(q['options']),len(set(q['options'])))
        self.assertEqual(len({d['level'] for d in data}),6)
    def test_exam_all_levels_and_seeds(self):
        for lev in self.idx.by_level:
            for seed in range(8):
                qs=make_exam(self.idx,lev,random.Random(seed));n=20 if lev in ('HSK1','HSK2') else 25;self.assertEqual(len(qs),n);self.assertEqual(len({q['word_id'] for q in qs}),n)
                sections,ok=grade_exam(qs,{i:q['answer'] for i,q in enumerate(qs)});self.assertTrue(all(ok));self.assertEqual(sections['listening']['total'],10);self.assertEqual(sections['reading']['total'],10)
                self.assertFalse(any(grade_exam(qs,{})[1]));self.assertTrue(all(q.get('audioText') for q in qs if q['section']=='listening'))
    def test_exam_no_mutation(self):
        w=next(iter(self.idx.words.values()))[1];before=copy.deepcopy(w);make_exam(self.idx,'HSK1',random.Random(0));self.assertEqual(w,before)
    def test_exam_history(self):
        s={};save_exam(s,'HSK1',[True,False,True],self.now);self.assertEqual(s['exam_history'][0]['correct'],2);self.assertEqual(summary(s,self.idx,7,self.now)[1]['exam'],{'correct':2,'total':3})
    def test_backup_new_fields(self):
        s={'best':{}};add_seconds(s,10,self.now);record_skill(s,'tones',True,self.now);s['writing_counts']={'中':1};save_exam(s,'HSK1',[True,False],self.now)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'backup.json';save_backup(p,s);r=read_backup(p)
            for k in ('study_seconds','skill_days','writing_counts','exam_history'):self.assertEqual(s[k],r[k])
    def test_invalid_fields(self):
        for s in [{'study_seconds':{'2026-12-14':-1}},{'skill_days':{'2026-12-14':{'tones':{'correct':5,'total':2}}}},{'writing_counts':{'x':1}},{'exam_history':[{'level':'HSK1','date':'2026-12-14','total':2,'correct':3}]}]:
            with self.assertRaises(ValueError):validate_extra(s)

if __name__=='__main__':unittest.main()
