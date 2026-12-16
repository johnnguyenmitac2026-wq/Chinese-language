"""Pure-Python V0.44–0.48 helpers; no network or Kivy dependency."""
from datetime import datetime, timedelta, timezone, date
from collections import Counter
import random, re, math
from grammar import correct
from vocab_study import progress, now_utc

SKILLS = {'vocab':'Từ vựng','grammar':'Ngữ pháp','personal':'Từ cá nhân','listening':'Luyện nghe','speaking':'Nhận diện phát âm','tones':'Nhận biết thanh điệu','exam':'Thi luyện HSK'}

def day_key(now=None): return (now or now_utc()).astimezone().date().isoformat()

def add_seconds(state, seconds, now=None):
    seconds = min(30, max(0, int(seconds)))
    if seconds:
        days=state.setdefault('study_seconds',{}); key=day_key(now); days[key]=days.get(key,0)+seconds

def record_skill(state, skill, ok, now=None):
    if skill not in SKILLS: raise ValueError('Kỹ năng không hợp lệ')
    row=state.setdefault('skill_days',{}).setdefault(day_key(now),{}).setdefault(skill,{'correct':0,'total':0})
    row['total']+=1; row['correct']+=int(bool(ok))

def summary(state,index,days=7,now=None):
    today=(now or now_utc()).astimezone().date()
    dates=[(today-timedelta(days=i)).isoformat() for i in reversed(range(days))]
    calendar=[{'date':d,'seconds':state.get('study_seconds',{}).get(d,0),'words':sum(k in index.words for k in state.get('daily_words',{}).get(d,{}))} for d in dates]
    skills={k:{'total':0,'correct':0} for k in SKILLS}
    for d in dates:
        for k,v in state.get('skill_days',{}).get(d,{}).items():
            if k in skills:
                for f in ('total','correct'):skills[k][f]+=v[f]
    levels=[]
    for level,keys in index.by_level.items():
        counts=Counter(progress(state,k).get('rating',0) for k in keys if k in state.get('word_progress',{}))
        levels.append({'level':level,'total':len(keys),'new':len(keys)-sum(counts.values()),'learning':counts[0]+counts[1],'remembered':counts[2]+counts[3],'mastered':counts[3]})
    return calendar,skills,levels

def validate_extra(state):
    for name in ('study_seconds','skill_days','writing_counts'):
        if not isinstance(state.get(name,{}),dict):raise ValueError('Sai dữ liệu '+name)
    for d,n in state.get('study_seconds',{}).items():
        date.fromisoformat(d)
        if type(n) is not int or n<0:raise ValueError('Sai thời gian học')
    for d,rows in state.get('skill_days',{}).items():
        date.fromisoformat(d)
        if not isinstance(rows,dict):raise ValueError('Sai thống kê kỹ năng')
        for k,v in rows.items():
            if k not in SKILLS or not isinstance(v,dict) or any(type(v.get(f)) is not int for f in ('correct','total')) or not 0<=v['correct']<=v['total']:raise ValueError('Sai điểm kỹ năng')
    for ch,n in state.get('writing_counts',{}).items():
        if not is_hanzi(ch) or type(n) is not int or n<0:raise ValueError('Sai dữ liệu luyện viết')
    exams=state.get('exam_history',[])
    if not isinstance(exams,list) or len(exams)>100:raise ValueError('Sai lịch sử thi')
    for e in exams:
        if not isinstance(e,dict) or not isinstance(e.get('level'),str) or not isinstance(e.get('date'),str) or type(e.get('total')) is not int or type(e.get('correct')) is not int or not 0<=e['correct']<=e['total']:raise ValueError('Sai kết quả thi')
        date.fromisoformat(e['date'])
    return state

def is_hanzi(ch):return isinstance(ch,str) and len(ch)==1 and '\u3400'<=ch<='\u9fff'
def characters(index,level,traditional=False):
    return list(dict.fromkeys(ch for k in index.by_level.get(level,[]) for ch in (index.words[k][1].get('traditional') or index.words[k][1]['hanzi'] if traditional else index.words[k][1]['hanzi']) if is_hanzi(ch)))

# Pairs of monosyllabic examples; tones refer to dictionary pronunciation in isolation.
TONES=[('妈','mā','Mẹ',1),('麻','má','Cây gai',2),('马','mǎ','Ngựa',3),('骂','mà','Mắng',4),('八','bā','Tám',1),('拔','bá','Nhổ',2),('把','bǎ','Cầm, nắm',3),('爸','bà','Bố',4),('衣','yī','Áo',1),('姨','yí','Dì',2),('椅','yǐ','Ghế',3),('意','yì','Ý',4),('书','shū','Sách',1),('熟','shú','Chín, quen',2),('鼠','shǔ','Chuột',3),('树','shù','Cây',4)]
TONE_LABELS={1:'Thanh 1 – ngang cao',2:'Thanh 2 – đi lên',3:'Thanh 3 – xuống rồi lên (đọc riêng)',4:'Thanh 4 – đi xuống'}
TONE_CURVES={1:[(0,.8),(1,.8)],2:[(0,.35),(1,.85)],3:[(0,.5),(.45,.12),(1,.65)],4:[(0,.88),(1,.12)]}

# Teaching centre-lines, normalized coordinates (top-left origin), not font outline data.
STROKES={
'一':('一',[[(.15,.5),(.85,.5)]]),
'二':('二',[[(.29,.32),(.71,.32)],[(.15,.72),(.85,.72)]]),
'三':('一',[[(.24,.23),(.76,.23)],[(.32,.49),(.68,.49)],[(.12,.78),(.88,.78)]]),
'十':('十',[[(.15,.43),(.85,.43)],[(.5,.12),(.5,.88)]]),
'人':('人',[[(.52,.13),(.46,.48),(.13,.87)],[(.48,.42),(.66,.68),(.87,.86)]]),
'大':('大',[[(.15,.37),(.85,.37)],[(.52,.12),(.47,.52),(.14,.87)],[(.49,.52),(.65,.72),(.87,.87)]]),
'小':('小',[[(.5,.15),(.5,.84),(.40,.89)],[(.31,.42),(.23,.62),(.12,.72)],[(.70,.42),(.87,.70)]]),
'中':('丨',[[(.2,.29),(.2,.68)],[(.2,.29),(.8,.29),(.8,.68)],[(.2,.68),(.8,.68)],[(.5,.1),(.5,.9)]]),
'口':('口',[[(.22,.22),(.22,.8)],[(.22,.22),(.78,.22),(.78,.8)],[(.22,.8),(.78,.8)]]),
'日':('日',[[(.27,.13),(.27,.87)],[(.27,.13),(.73,.13),(.73,.87)],[(.27,.50),(.73,.50)],[(.27,.87),(.73,.87)]]),
'木':('木',[[(.15,.35),(.85,.35)],[(.5,.12),(.5,.89)],[(.48,.37),(.32,.64),(.12,.8)],[(.52,.37),(.68,.65),(.88,.8)]]),
'上':('一',[[(.48,.12),(.48,.81)],[(.48,.42),(.78,.42)],[(.14,.81),(.86,.81)]]),
'下':('一',[[(.12,.22),(.88,.22)],[(.48,.22),(.48,.89)],[(.52,.43),(.76,.61)]]),
'山':('山',[[(.5,.13),(.5,.82)],[(.18,.38),(.18,.82),(.82,.82)],[(.82,.38),(.82,.82)]]),
'田':('田',[[(.19,.19),(.19,.81)],[(.19,.19),(.81,.19),(.81,.81)],[(.5,.19),(.5,.81)],[(.19,.5),(.81,.5)],[(.19,.81),(.81,.81)]]),
'土':('土',[[(.25,.40),(.75,.40)],[(.5,.12),(.5,.81)],[(.12,.81),(.88,.81)]])}

# Practice test, deliberately not an official HSK form or scale.
def make_exam(index, level, rng=None):
    rng=rng or random.Random(); keys=list(index.by_level.get(level,[])); rng.shuffle(keys)
    specs=[('listening','multiple_choice',10),('reading','multiple_choice',10)]
    if level not in ('HSK1','HSK2'):specs.append(('writing','reorder',5))
    out=[]; used=set()
    for section,kind,count in specs:
        n=0
        for k in keys:
            if k in used:continue
            qs=[q for q in index.words[k][1]['exercises'] if q['type']==kind and (section!='listening' or q.get('audioText')) and (kind!='multiple_choice' or len(set(q.get('options',[])))>=3 and q['answer'] in q['options']) and (kind!='reorder' or ''.join(q.get('tokens',[]))==q['answer'])]
            if not qs:continue
            q=dict(rng.choice(qs)); q['section']=section;q['word_id']=k
            if kind=='multiple_choice':q['options']=list(q['options']);rng.shuffle(q['options'])
            else:q['tokens']=list(q['tokens']);rng.shuffle(q['tokens']);
            if kind=='reorder' and len(set(q['tokens']))>1 and ''.join(q['tokens'])==q['answer']:q['tokens'].reverse()
            out.append(q);used.add(k);n+=1
            if n==count:break
        if n!=count:raise ValueError('Chưa đủ dữ liệu đề luyện '+level)
    return out

def grade_exam(questions,answers):
    sections={}; results=[]
    for i,q in enumerate(questions):
        a=answers.get(i,''); ok=bool(a.strip()) and correct(q,a)
        row=sections.setdefault(q['section'],{'total':0,'correct':0});row['total']+=1;row['correct']+=int(ok);results.append(ok)
    return sections,results

def save_exam(state,level,results,now=None):
    h=state.setdefault('exam_history',[]);h.append({'level':level,'date':day_key(now),'correct':sum(results),'total':len(results)});del h[:-100]
    for ok in results:record_skill(state,'exam',ok,now)
