"""Offline word index, spaced repetition and versioned progress backup."""
from datetime import datetime, timezone, timedelta, date
from collections import defaultdict
from pathlib import Path
import hashlib, json, re, unicodedata, math
from grammar import write_json
from vocab_navigation import level_key

RATINGS = ('Chưa nhớ', 'Hơi nhớ', 'Đã nhớ', 'Thành thạo')

def now_utc(): return datetime.now(timezone.utc)
def parse_time(s):
    t = datetime.fromisoformat(s)
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
def folded(s):
    return ''.join(c for c in unicodedata.normalize('NFD', str(s).casefold().replace('đ','d')) if not unicodedata.combining(c))
def word_id(lesson, word):
    for q in word.get('exercises', []):
        m = re.match(r'^APPVOC-(hsk\d+-\d+)-ex\d+-', q.get('id',''), re.I)
        if m: return m.group(1).lower()
    return 'word-'+hashlib.sha256('\0'.join([lesson['id'],word['hanzi'],word.get('pinyin',''),word.get('meaning','')]).encode()).hexdigest()[:32]

def examples(word):
    result=[]; seen=set()
    for q in word.get('exercises',[]):
        if q.get('type')=='zh_to_vi' and q['question'] not in seen:
            seen.add(q['question']); result.append((q['question'],q['answer']))
    if not result and word.get('tokens'): result.append((''.join(word['tokens']),word.get('translation','')))
    return result

class WordIndex:
    def __init__(self, lessons):
        self.words={}; self.questions={}; self.by_lesson=defaultdict(list); self.by_level=defaultdict(list); self.search_fields={}; self.exact_fields={}
        for lesson in lessons:
            for word in lesson['words']:
                k=word_id(lesson,word)
                if k in self.words: raise ValueError('Trùng ID từ: '+k)
                self.words[k]=(lesson,word); self.by_lesson[lesson['id']].append(k); self.by_level[level_key(lesson)].append(k)
                self.exact_fields[k]=[str(word.get(f,'')) for f in ('hanzi','traditional','pinyin','hanviet','meaning')]
                self.search_fields[k]=folded(' '.join(self.exact_fields[k]))
                for q in word.get('exercises',[]): self.questions[q['id']]=k
    def search(self,query='',level=None,favorites=None):
        raw=query.strip().casefold(); query=folded(raw); parts=query.split()
        keys=self.by_level.get(level,[]) if level else self.words
        matches=[k for k in keys if (favorites is None or k in favorites) and all(p in self.search_fields[k] or p in self.search_fields[k].replace(' ','') for p in parts)]
        if not query: return matches
        def rank(k):
            fields=self.exact_fields[k]
            if raw in [v.casefold() for v in fields[:4]]: return 0
            if query in [folded(v) for v in fields]: return 1
            if any(folded(v).startswith(query) for v in fields): return 2
            return 3
        return sorted(matches,key=rank)

def init_state(state):
    for k in ('word_progress','favorites','daily_words'): state.setdefault(k,{})
    state.setdefault('daily_goal',15)
    return state

def progress(state,k): return state.get('word_progress',{}).get(k,{})
def touch(state,k,now):
    init_state(state); r=state['word_progress'].setdefault(k,{'rating':0,'streak':0,'wrong':0,'correct':0,'attempts':0,'reviews':0,'due':now.isoformat()})
    r['last']=now.isoformat(); today=now.astimezone().date().isoformat(); state['daily_words'].setdefault(today,{})[k]=True
    return r

def schedule(r,rating,now):
    r['rating']=rating
    if rating==0: r['streak']=0; delay=timedelta(minutes=10)
    elif rating==1: r['streak']=0; delay=timedelta(days=1)
    else:
        r['streak']=min(5,r.get('streak',0)+1)
        delay=timedelta(days=([1,3,7,14,30] if rating==2 else [3,7,14,30,60])[r['streak']-1])
    r['due']=(now+delay).isoformat()

def rate(state,k,rating,now=None):
    if rating not in range(4): raise ValueError('Mức nhớ không hợp lệ')
    now=now or now_utc(); r=touch(state,k,now); r['reviews']+=1; schedule(r,rating,now)

def attempt(state,k,ok,finished=False,all_correct=False,now=None):
    now=now or now_utc(); r=touch(state,k,now); r['attempts']+=1; r['correct']+=int(ok); r['wrong']+=int(not ok)
    if not ok: schedule(r,0,now)
    elif finished and all_correct: schedule(r,2,now)

def due_words(state,index,now=None):
    now=now or now_utc(); records=state.get('word_progress',{})
    return sorted((k for k,r in records.items() if k in index.words and parse_time(r['due'])<=now),key=lambda k:(-records[k]['wrong'],records[k]['due'],k))

def toggle_favorite(state,k):
    f=init_state(state)['favorites']
    if k in f: del f[k]; return False
    f[k]=True; return True

def daily_stats(state,index,now=None):
    now=now or now_utc(); today=now.astimezone().date(); days=state.get('daily_words',{}); records=state.get('word_progress',{})
    n=sum(k in index.words for k in days.get(today.isoformat(),{})); streak=0; d=today
    if not days.get(d.isoformat()): d-=timedelta(days=1)
    while days.get(d.isoformat()): streak+=1; d-=timedelta(days=1)
    return {'today':n,'goal':state.get('daily_goal',15),'remembered':sum(k in index.words and r.get('rating',0)>=2 for k,r in records.items()),'due':len(due_words(state,index,now)), 'streak':streak,'studied':sum(k in index.words for k in records)}

def next_lesson(state,index,lessons):
    for l in lessons:
        if any(progress(state,k).get('rating',0)<2 for k in index.by_lesson[l['id']]): return l
    return lessons[0] if lessons else None

def migrate_reviews(state,index):
    init_state(state)
    if state.get('word_review_migrated'): return
    for qid,rec in state.get('review',{}).items():
        k=index.questions.get(qid)
        if not k: continue
        r=state['word_progress'].setdefault(k,{'rating':0,'streak':0,'wrong':0,'correct':0,'attempts':0,'reviews':0,'due':rec['due']})
        r['wrong']+=rec.get('wrong',0); r['attempts']+=rec.get('wrong',0); r['due']=min((r['due'],rec['due']),key=parse_time)
    state['word_review_migrated']=True

BACKUP_FORMAT='xuezhongwen-progress'
MAX_BACKUP=20*1024*1024

def validate_progress(state):
    if not isinstance(state,dict): raise ValueError('Tiến độ không hợp lệ')
    if not any(k in state for k in ('best','review','vocab','word_progress')): raise ValueError('Không phải dữ liệu tiến độ')
    for k in ('best','app_vocab_best','pronunciation_best','listening_best'):
        values=state.get(k,{})
        if not isinstance(values,dict) or any(type(v) not in (int,float) or not math.isfinite(v) or v<0 or (k!='listening_best' and v>100) for v in values.values()): raise ValueError('Điểm không hợp lệ: '+k)
    for k in ('vocab','favorites'):
        if not isinstance(state.get(k,{}),dict) or any(type(v) is not bool for v in state.get(k,{}).values()): raise ValueError('Danh sách không hợp lệ: '+k)
    for k in ('review','word_progress','daily_words'):
        if not isinstance(state.get(k,{}),dict): raise ValueError('Sai kiểu dữ liệu: '+k)
    for r in state.get('review',{}).values():
        if not isinstance(r,dict) or not isinstance(r.get('question'),dict) or any(not isinstance(r['question'].get(f),str) for f in ('id','type','question','answer')): raise ValueError('Câu ôn không hợp lệ')
        for f in ('wrong','streak'):
            if type(r.get(f)) is not int or r[f]<0: raise ValueError('Số lần ôn không hợp lệ')
        parse_time(r['due'])
        q=r['question']; typ=q['type']
        if typ=='multiple_choice' and (not isinstance(q.get('options'),list) or q['answer'] not in q['options'] or any(not isinstance(x,str) for x in q['options'])): raise ValueError('Trắc nghiệm ôn tập không hợp lệ')
        if typ=='reorder' and (not isinstance(q.get('tokens'),list) or not q['tokens'] or any(not isinstance(x,str) for x in q['tokens'])): raise ValueError('Mảnh ghép ôn tập không hợp lệ')
        if 'acceptedAnswers' in q and (not isinstance(q['acceptedAnswers'],list) or any(not isinstance(x,str) for x in q['acceptedAnswers'])): raise ValueError('Đáp án ôn tập không hợp lệ')
    for r in state.get('word_progress',{}).values():
        if not isinstance(r,dict) or type(r.get('rating')) is not int or r['rating'] not in range(4): raise ValueError('Mức nhớ không hợp lệ')
        for f in ('streak','wrong','correct','attempts','reviews'):
            if type(r.get(f)) is not int or r[f]<0: raise ValueError('Thống kê từ không hợp lệ')
        if r['correct']+r['wrong']!=r['attempts']: raise ValueError('Số lần trả lời không khớp')
        parse_time(r['due'])
    for d,values in state.get('daily_words',{}).items():
        date.fromisoformat(d)
        if not isinstance(values,dict) or any(v is not True for v in values.values()): raise ValueError('Lịch học không hợp lệ')
    if type(state.get('daily_goal',15)) is not int or not 1<=state.get('daily_goal',15)<=500: raise ValueError('Mục tiêu không hợp lệ')
    from study_plus import validate_extra
    return validate_extra(state)

def save_backup(path,state):
    validate_progress(state)
    payload={'format':BACKUP_FORMAT,'version':1,'created':now_utc().isoformat(),'progress':state}
    if len(json.dumps(payload,ensure_ascii=False,indent=2).encode('utf-8'))>MAX_BACKUP: raise ValueError('Bản sao quá 20 MB')
    write_json(path,payload)
def read_backup(path):
    if Path(path).stat().st_size>MAX_BACKUP: raise ValueError('Bản sao quá 20 MB')
    data=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(data,dict) or data.get('format')!=BACKUP_FORMAT or data.get('version')!=1: raise ValueError('Không đúng bản sao tiến độ XueZhongWen')
    state=validate_progress(data['progress'])
    for k in ('best','review','vocab','pronunciation_best','listening_best'): state.setdefault(k,{})
    return init_state(state)

def restore_backup(path,progress_path,current,safety_path):
    restored=read_backup(path); save_backup(safety_path,current); write_json(progress_path,restored); return restored
