"""Native Kivy screens for grammar and dashboard; existing vocabulary stays intact."""
from datetime import datetime, timezone
from threading import Thread
from pathlib import Path
import json, random, hashlib
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.textinput import TextInput
from answer_field import answer_field
from kivy.uix.filechooser import FileChooserListView
from kivy.utils import platform, get_color_from_hex as color
from vocab_exercises import word_exercises
from vocab_navigation import group_lessons, level_key, select_word_questions
from grammar import load, write_json, correct, review_answer

from speaking_listening import SpeakingListeningUI
from vocab_study_ui import VocabularyStudyUI
from vocab_study import daily_stats, progress
from study_plus_ui import StudyPlusUI

class GrammarUI(StudyPlusUI, VocabularyStudyUI, SpeakingListeningUI):
    def init_grammar(self):
        from main import ROOT
        self.vocab_lessons = json.loads((ROOT / 'assets/vocab_lessons.json').read_text(encoding='utf-8'))
        previous = self.data_dir / 'app_vocab_lessons.json'
        if previous.exists():
            old_lessons = json.loads(previous.read_text(encoding='utf-8'))
            meanings = {w['translation'] for lesson in self.vocab_lessons for w in lesson['words']}
            for title, records in old_lessons.items():
                words = []
                for entry in records.values():
                    pieces, translation, accepted = entry['example']
                    word = dict(entry, tokens=pieces.split('|'), translation=translation, accepted=accepted)
                    word['exercises'] = word_exercises(word, meanings, 'excel:' + title)
                    words.append(word)
                self.vocab_lessons.append(dict(id='excel:' + title, title=title, words=words))
        self.grammar_path=self.data_dir/'grammar.json'; self.progress_path=self.data_dir/'progress.json'
        try: self.grammar=load(self.grammar_path)
        except Exception: self.grammar=load(ROOT/'assets/grammar.json')
        try: self.study=json.loads(self.progress_path.read_text(encoding='utf-8'))
        except Exception: self.study={}
        self.study.setdefault('best',{}); self.study.setdefault('review',{}); self.study.setdefault('vocab',{}); self.study.setdefault('pronunciation_best',{}); self.study.setdefault('listening_best',{})
        self.screen='home'; self.importing=False
        self.init_word_study()
        self.remote_path=self.data_dir/'grammar_remote.json'
        try: self.remote_url=json.loads(self.remote_path.read_text(encoding='utf-8')).get('url','')
        except Exception: self.remote_url=''
        if self.remote_url: Clock.schedule_once(lambda dt:self.sync_grammar(self.remote_url,False),1)
    def persist_study(self):
        try: write_json(self.progress_path,self.study)
        except OSError as e: self.message('Không lưu được tiến độ',str(e))
    def vocab_key(self,e):
        return hashlib.sha256((e.hanzi+'\0'+e.meaning).encode()).hexdigest()
    def record_vocab(self,e,ok):
        if ok:
            self.study['vocab'][self.vocab_key(e)]=True; self.persist_study()
    def lessons(self): return [l for level in self.grammar['levels'] for l in level['lessons']]
    def page(self,title,back,subtitle='',active='lessons'):
        from main import button, label, vertical, rounded
        self.leave_plus_page(); self.stop_recognition(); self.page_back=back; self.shell.clear_widgets(); self.screen='grammar'; outer=BoxLayout(orientation='vertical',spacing=dp(8),padding=dp(12))
        rounded(outer,'#FCF8F5',0); self.shell.add_widget(outer)
        head=BoxLayout(size_hint_y=None,height=dp(52),spacing=dp(10)); b=button('‹',lambda *_:back()); b.size_hint_x=None;b.width=dp(48);head.add_widget(b);head.add_widget(label(title,22));outer.add_widget(head)
        scroll=ScrollView(do_scroll_x=False); body=vertical();body.spacing=dp(10);scroll.add_widget(body);outer.add_widget(scroll)
        if subtitle: body.add_widget(label(subtitle,13))
        from home_redesign import navbar
        outer.add_widget(navbar(self,active))
        return body
    def show_home(self,*_):
        from home_redesign import dashboard
        self.leave_plus_page();dashboard(self)

    def open_dashboard_practice(self,*_):
        from main import button
        body = self.page('Luyện tập', self.show_home, active='practice')
        for title, action in [('Từ vựng và ghép từ', self.show_vocabulary),
                              ('Flashcard', self.show_flashcards),
                              ('Từ điển offline', self.show_dictionary),
                              ('Phát âm', self.open_pronunciation),
                              ('Luyện nghe', self.open_listening),
                              ('Ôn tập thông minh', self.show_review),
                              ('Luyện viết chữ Hán', self.show_writing),
                              ('Luyện thanh điệu', self.show_tones),
                              ('Thi luyện HSK', self.show_exam)]:
            body.add_widget(button(title, lambda _, open_screen=action: open_screen()))

    def show_profile(self,*_):
        from main import label,card,button
        done=sum(self.study['best'].get(l['id'],0)>=60 for l in self.lessons())
        learned=sum(self.vocab_key(e) in self.study['vocab'] for e in self.entries)
        body=self.page('Hồ sơ học tập',self.show_home,active='profile')
        for name,value in [('Từ đã học',str(learned)),('Bài ngữ pháp hoàn thành',str(done)),
                           ('Điểm tích lũy',str(sum(self.study['best'].values())+10*learned)),
                           ('Câu trong danh sách ôn tập',str(len(self.study['review'])))]:
            c=card();c.add_widget(label(name,14));c.add_widget(label(value,25));body.add_widget(c)
        stats=daily_stats(self.study,self.word_index)
        for name,value in [('Từ HSK đã học',stats['studied']),('Từ HSK đã nhớ',stats['remembered']),('Từ cần ôn',stats['due']),('Hôm nay',f'{stats["today"]}/{stats["goal"]} từ'),('Ngày học liên tiếp',stats['streak'])]:
            c=card();c.add_widget(label(name,14));c.add_widget(label(str(value),25));body.add_widget(c)
        from kivy.uix.spinner import Spinner
        from main import StudyOption
        goal=Spinner(text=str(stats['goal']),values=['5','10','15','20','30','50'],font_name='StudyFont',option_cls=StudyOption,size_hint_y=None,height=dp(48))
        def set_goal(_,value):
            self.study['daily_goal']=int(value);self.persist_study();self.show_profile()
        goal.bind(text=set_goal);body.add_widget(label('Mục tiêu số từ/ngày',14));body.add_widget(goal)
        body.add_widget(button('Ôn tập thông minh',lambda *_:self.show_review(),True))
        body.add_widget(button('Thống kê chi tiết',lambda *_:self.show_statistics(),True))
        body.add_widget(button('Sao lưu và khôi phục',lambda *_:self.show_backup()))

    def show_vocabulary(self, *_):
        from main import button
        body = self.page('Từ vựng', self.show_home)
        body.add_widget(button('Từ vựng ứng dụng', lambda *_: self.app_vocab_levels(), True))
        body.add_widget(button('Từ vựng của bạn', lambda *_: self.show_personal_vocabulary()))
        body.add_widget(button('Flashcard',lambda *_:self.show_flashcards()))
        body.add_widget(button('Từ điển offline',lambda *_:self.show_dictionary()))

    def app_vocab_levels(self):
        from main import button, card, label
        body = self.page('Từ vựng ứng dụng', self.show_vocabulary)
        scores = self.study.get('app_vocab_best', {})
        for key, lessons in group_lessons(self.vocab_lessons).items():
            level = card()
            title = 'Bài học khác' if key == 'other' else key
            level.add_widget(label(title, 22))
            done = sum(scores.get(lesson['id'], 0) >= 60 for lesson in lessons)
            count = sum(len(lesson['words']) for lesson in lessons)
            level.add_widget(label(f'{count} từ · {done}/{len(lessons)} bài hoàn thành', 14))
            level.add_widget(button('Xem bài học', lambda _, k=key: self.app_vocab_topics(k), True))
            body.add_widget(level)

    def app_vocab_topics(self, level):
        from main import button, card, label
        lessons = group_lessons(self.vocab_lessons).get(level, [])
        title = 'Bài học khác' if level == 'other' else level
        body = self.page(title, self.app_vocab_levels, f'{len(lessons)} bài học')
        for lesson in lessons:
            key, title, words = lesson['id'], lesson['title'], lesson['words']
            item = card()
            item.add_widget(label(title, 20))
            score = self.study.get('app_vocab_best', {}).get(key, 0)
            item.add_widget(label(f'{len(words)} từ · Điểm cao nhất: {score}/100', 14))
            item.add_widget(button('Học bài', lambda _, k=key: self.app_vocab_lesson(k), True))
            body.add_widget(item)

    def app_vocab_lesson(self, key):
        from main import button, card, label
        lesson = next(item for item in self.vocab_lessons if item['id'] == key)
        body = self.page(lesson['title'], lambda: self.app_vocab_topics(level_key(lesson)))
        body.add_widget(button('Flashcard bài này',lambda *_:self.start_flashcards(self.word_index.by_lesson[key],lambda:self.app_vocab_lesson(key))))
        for word_key,word in zip(self.word_index.by_lesson[key],lesson['words']):
            hanzi = word['hanzi']
            item = card()
            practice = button(hanzi, lambda _, selected=word: self.start_quiz(
                select_word_questions(selected), None, lambda: self.app_vocab_lesson(key)))
            practice.font_size = sp(28)
            item.add_widget(practice)
            traditional = word.get('traditional')
            if traditional:
                item.add_widget(label('Phồn thể: ' + traditional, 20))
            item.add_widget(label(word['pinyin'], 18))
            item.add_widget(label(word['meaning']))
            if word['hanviet']:
                item.add_widget(label('Hán Việt: ' + word['hanviet'], 14))
            item.add_widget(self.speaker(hanzi))
            item.add_widget(label('Mức nhớ: '+self.word_status(word_key),14))
            item.add_widget(button('Chi tiết · Yêu thích',lambda _,wk=word_key:self.show_word_detail(wk,lambda:self.app_vocab_lesson(key))))
            body.add_widget(item)
        body.add_widget(button('Bắt đầu luyện tập', lambda *_: self.start_quiz(
            [q for word in lesson['words'] for q in select_word_questions(word)],
            {'id': key, 'score_group': 'app_vocab_best'},
            lambda: self.app_vocab_lesson(key)), True))

    def show_personal_vocabulary(self,*_):
        self.leave_plus_page();self.shell.clear_widgets();self.shell.add_widget(self.vocab_root);self.screen='vocab'
    def show_levels(self,*_):
        from main import button,label,card
        body=self.page('Ngữ pháp',self.show_home,'Chọn cấp độ phù hợp với bạn.');
        for level in self.grammar['levels']:
            c=card();c.add_widget(label(level['name'],19));done=sum(self.study['best'].get(l['id'],0)>=60 for l in level['lessons']);c.add_widget(label(f'{done}/{len(level["lessons"])} bài hoàn thành',13));c.add_widget(button('Xem bài học  ›',lambda _,l=level:self.show_level(l),True));body.add_widget(c)
        body.add_widget(button('Nhập Excel / JSON',lambda *_:self.import_grammar()))
        body.add_widget(button('Tải JSON từ GitHub',lambda *_:self.remote_grammar()))
    def show_level(self,level):
        from main import button,label,card
        body=self.page(level['name'],self.show_levels)
        for l in level['lessons']:
            c=card();c.add_widget(label(l['title'],19));c.add_widget(label(l['hantu']+' · '+l['pinyin'],16));c.add_widget(label('Điểm cao nhất: '+str(self.study['best'].get(l['id'],0)),13));c.add_widget(button('Học bài  ›',lambda _,lesson=l:self.show_lesson(lesson,level),True));body.add_widget(c)
        if not level['lessons']: body.add_widget(label('Chưa có bài học. Hãy nhập thêm dữ liệu.'))
    def speaker(self,text):
        from main import button, ROOT
        from kivy.uix.image import Image
        b=button('',lambda *_:self.speak_grammar(text),True)
        b.size_hint_x=None; b.width=dp(56)
        icon=Image(source=str(ROOT/'assets/speaker.png'),size_hint=(None,None),size=(dp(30),dp(30)))
        b.add_widget(icon); b.bind(center=lambda w,v:setattr(icon,'center',v));icon.center=b.center
        return b
    def speak_grammar(self,text):
        if platform=='android': self.play_answer(text)
        else: self.message('Phát âm','Chức năng dùng bộ giọng tiếng Trung của Android. Hãy thử trên điện thoại.')
    def launch_lesson_video(self, url):
        from youtube_webview import open_in_app
        if not open_in_app(url):
            self.message('Không mở được video', 'Không thể mở WebView trên thiết bị này. Hãy cập nhật Android System WebView và kiểm tra liên kết video.')

    def show_lesson(self,l,level):
        from main import button,label,card
        body=self.page(l['title'],lambda:self.show_level(level),level['name']);c=card();c.add_widget(label(l['hantu'],40));c.add_widget(label(l['pinyin'],20));c.add_widget(label(l['meaning'],16));c.add_widget(self.speaker(l['hantu']));body.add_widget(c)
        c=card();c.add_widget(label('Cách sử dụng',19));c.add_widget(label(l['description']));body.add_widget(c)
        c=card('#FFF0F1');c.add_widget(label('CÔNG THỨC',13));c.add_widget(label(l['formula'],20));body.add_widget(c)
        if l.get('notes'): body.add_widget(label('Lưu ý: '+l['notes'],14))
        if l.get('video_url'):
            from youtube_links import youtube_url
            url = youtube_url(l['video_url'])
            if url:
                c=card('#FFF0F1');c.add_widget(label('Video hướng dẫn trên YouTube',18));c.add_widget(label('Xem video ngay trong ứng dụng, không cần chuyển sang YouTube.',13));c.add_widget(button('▶ Xem video trong ứng dụng',lambda *_ ,u=url:self.launch_lesson_video(u),True));body.add_widget(c)
        for e in l.get('examples',[]):
            c=card();c.add_widget(label(e['hantu'],25));c.add_widget(label(e['pinyin'],15));c.add_widget(label(e['meaning'],15));c.add_widget(self.speaker(e['hantu']));body.add_widget(c)
        body.add_widget(button('Bắt đầu luyện tập  →',lambda *_:self.start_quiz(l['exercises'],l,lambda:self.show_lesson(l,level)),True))
    def start_quiz(self,questions,lesson,back):
        self.quiz=list(questions)
        if not self.quiz:self.message('Chưa có câu hỏi','Bài này chưa có câu hỏi.');return
        self.track_quiz_start(self.quiz)
        self.quiz_lesson=lesson;self.quiz_back=back;self.quiz_index=0;self.quiz_score=0;self.quiz_wrong=[];self.render_quiz()
    def render_quiz(self):
        from main import button,label,card,vertical,ProgressTrack
        q=self.quiz[self.quiz_index];body=self.page('Luyện tập',self.quiz_back,f'Câu {self.quiz_index+1}/{len(self.quiz)}'); self.quiz_locked=False;self.quiz_answer='';self.quiz_selected=[]
        bar=ProgressTrack();bar.fraction=self.quiz_index/len(self.quiz);body.add_widget(bar);bar.refresh()
        c=card();body.add_widget(c); names={'multiple_choice':'Trắc nghiệm','fill_blank':'Điền từ','reorder':'Sắp xếp câu','zh_to_vi':'Dịch Trung → Việt','vi_to_zh':'Dịch Việt → Trung'};c.add_widget(label(q.get('instruction', names[q['type']]),13));c.add_widget(label(q['question'],25));
        if q['type']=='zh_to_vi':c.add_widget(self.speaker(q['question']))
        self.quiz_input=None;self.quiz_buttons=[]
        if q['type']=='multiple_choice':
            opts=q['options'][:];random.shuffle(opts)
            for opt in opts:
                b=button(opt,lambda w,o=opt:self.choose_option(o));self.quiz_buttons.append((b,opt));c.add_widget(b)
        elif q['type']=='reorder':
            self.quiz_tokens=q['tokens'][:];random.shuffle(self.quiz_tokens);self.quiz_selected_box=vertical();self.quiz_bank=GridLayout(cols=3,spacing=dp(6),size_hint_y=None);self.quiz_bank.bind(minimum_height=self.quiz_bank.setter('height'));c.add_widget(label('Đáp án của bạn',13));c.add_widget(self.quiz_selected_box);c.add_widget(self.quiz_bank);self.render_quiz_tokens()
        else:
            self.quiz_input=answer_field(font_name='StudyFont',font_size=sp(20),size_hint_y=None,height=dp(95),hint_text='Nhập đáp án',multiline=True);c.add_widget(self.quiz_input)
        self.quiz_check=button('Kiểm tra đáp án',lambda *_:self.submit_quiz(),True);c.add_widget(self.quiz_check);self.quiz_feedback=vertical();body.add_widget(self.quiz_feedback)
    def choose_option(self,opt):
        if self.quiz_locked:return
        self.quiz_answer=opt
        for b,v in self.quiz_buttons:b.background_color=color('#BBD8FF' if v==opt else '#EAF0FA')
    def render_quiz_tokens(self):
        from main import button,label
        self.quiz_selected_box.clear_widgets();self.quiz_bank.clear_widgets();self.quiz_selected_box.add_widget(label(''.join(self.quiz_tokens[i] for i in self.quiz_selected) or 'Chưa chọn từ',22))
        for i,t in enumerate(self.quiz_tokens):
            b=button(t,lambda _,n=i:self.toggle_quiz_token(n));b.disabled=i in self.quiz_selected;self.quiz_bank.add_widget(b)
        self.quiz_selected_box.add_widget(button('Xóa lựa chọn',lambda *_:self.reset_quiz_tokens()))
    def toggle_quiz_token(self,i):
        if not self.quiz_locked and i not in self.quiz_selected:self.quiz_selected.append(i);self.render_quiz_tokens()
    def reset_quiz_tokens(self):
        if not self.quiz_locked:self.quiz_selected=[];self.render_quiz_tokens()
    def submit_quiz(self):
        from main import button,label,card
        if self.quiz_locked:return
        q=self.quiz[self.quiz_index];a=self.quiz_input.text if self.quiz_input else (''.join(self.quiz_tokens[i] for i in self.quiz_selected) if q['type']=='reorder' else self.quiz_answer)
        if not a.strip() or (q['type']=='reorder' and len(self.quiz_selected)!=len(self.quiz_tokens)):self.message('Chưa hoàn thành','Hãy nhập hoặc chọn đủ đáp án.');return
        self.quiz_locked=True;self.quiz_check.disabled=True
        if self.quiz_input:self.quiz_input.disabled=True
        ok=correct(q,a);self.quiz_score+=int(ok)
        if not ok:self.quiz_wrong.append(q)
        is_word=self.track_quiz_answer(q,ok)
        self.log_skill('vocab' if is_word else 'grammar',ok)
        if not is_word:review_answer(self.study,q,a,ok)
        self.persist_study();c=card('#DFF3E7' if ok else '#FCE4E2');c.add_widget(label('Chính xác!' if ok else 'Chưa đúng · Đã lưu để ôn',20));c.add_widget(label('Đáp án: '+q['answer'],19));
        if q.get('explanation'):c.add_widget(label(q['explanation'],14))
        if q.get('pinyin'):c.add_widget(label(q['pinyin'],14))
        audio=q.get('audioText') or (q['answer'] if q['type'] in ('vi_to_zh','reorder','fill_blank') else q['question'] if q['type']=='zh_to_vi' else '')
        if audio:c.add_widget(self.speaker(audio))
        c.add_widget(button('Tiếp theo  →',lambda *_:self.advance_quiz(),True));self.quiz_feedback.add_widget(c)
    def advance_quiz(self):
        if not self.quiz_locked:return
        self.quiz_index+=1
        if self.quiz_index<len(self.quiz):self.render_quiz();return
        self.show_results()
    def show_results(self):
        from main import button,label,card
        score=round(100*self.quiz_score/len(self.quiz));l=self.quiz_lesson
        if l:
            scores = self.study.setdefault(l.get('score_group', 'best'), {})
            scores[l['id']] = max(score, scores.get(l['id'], 0))
            self.persist_study()
        body=self.page('Kết quả',self.quiz_back);c=card();c.add_widget(label(f'{score}/100',42));c.add_widget(label(f'Đúng {self.quiz_score}/{len(self.quiz)} · Sai {len(self.quiz_wrong)}'));body.add_widget(c)
        for q in self.quiz_wrong:body.add_widget(label(q['question']+' → '+q['answer'],15))
        body.add_widget(button('Luyện lại',lambda *_:self.start_quiz(self.quiz,l,self.quiz_back),True));body.add_widget(button('Quay về',lambda *_:self.quiz_back()))
    def due_questions(self):
        now=datetime.now(timezone.utc)
        return [r['question'] for r in sorted(self.study['review'].values(), key=lambda r:(-r['wrong'],r['due']))
                if datetime.fromisoformat(r['due'])<=now]
    def review_pronunciation(self, mode, due_only=False):
        records=self.study['review']; prefix='SPEAK-'+mode+'-'
        ids={k[len(prefix):] for k,r in records.items() if k.startswith(prefix) and
             (not due_only or datetime.fromisoformat(r['due'])<=datetime.now(timezone.utc))}
        if ids:self.start_speaking(mode,ids)
        else:self.message('Chưa có câu ôn', 'Không tìm thấy câu cần ôn cho chế độ này.')
    def review_listening(self, typ, due_only=False):
        records=self.study['review']; prefix='LIST-'+typ+'-'
        ids={k[len(prefix):] for k,r in records.items() if k.startswith(prefix) and
             (not due_only or datetime.fromisoformat(r['due'])<=datetime.now(timezone.utc))}
        if ids:self.start_listening(typ,ids)
        else:self.message('Chưa có câu ôn', 'Không tìm thấy câu cần ôn cho dạng bài này.')
    def show_review(self,*_):
        from main import button,label,card
        body=self.page('Ôn tập thông minh',self.show_home)
        records=self.study['review'];due=self.due_questions()
        stats=daily_stats(self.study,self.word_index)
        body.add_widget(button(f'Ôn từ vựng · {stats["due"]} từ đến hạn',lambda *_:self.show_word_review(),True))
        records={k:r for k,r in records.items() if k not in self.word_index.questions}
        due=[q for q in due if q['id'] not in self.word_index.questions]
        body.add_widget(label(f'{len(due)} câu đến hạn · {len(records)} câu đã lưu',16))
        grammar_all=[r['question'] for r in records.values() if r['question'].get('type') in
                     ('multiple_choice','fill_blank','reorder','zh_to_vi','vi_to_zh')]
        grammar_due=[q for q in due if q.get('type') in
                     ('multiple_choice','fill_blank','reorder','zh_to_vi','vi_to_zh')]
        if grammar_due:body.add_widget(button('Ôn ngữ pháp đến hạn',lambda *_:self.start_quiz(grammar_due,None,self.show_review),True))
        if grammar_all:body.add_widget(button('Ôn toàn bộ ngữ pháp sai',lambda *_:self.start_quiz(grammar_all,None,self.show_review)))
        for mode,name in [('translate','Nhìn Việt → Nói Trung'),('repeat','Nghe Trung → Nói lại')]:
            if any(k.startswith('SPEAK-'+mode+'-') for k in records):
                body.add_widget(button('Ôn phát âm: '+name,lambda _,m=mode:self.review_pronunciation(m)))
        for typ,name in [('choose','Chọn nghĩa'),('fill','Điền chữ'),('reorder','Xếp câu'),('comprehension','Nghe hiểu')]:
            if any(k.startswith('LIST-'+typ+'-') for k in records):
                body.add_widget(button('Ôn nghe: '+name,lambda _,t=typ:self.review_listening(t)))
        for r in sorted(records.values(),key=lambda r:-r['wrong']):
            c=card();c.add_widget(label(r['question']['question'],18));c.add_widget(label(f'Sai {r["wrong"]} lần · Đúng liên tiếp {r["streak"]}'))
            c.add_widget(label('Ôn tiếp: '+datetime.fromisoformat(r['due']).astimezone().strftime('%d/%m %H:%M'),13));body.add_widget(c)
    def import_grammar(self):
        self.pick_lesson_file('Chọn dữ liệu ngữ pháp', ['*.xlsx', '*.json'], self.load_grammar_file)

    def pick_lesson_file(self, title, filters, load_file):
        from main import button
        if self.importing:return
        if platform=='android':
            from android_picker import DocumentPicker
            if self.picker is None:self.picker=DocumentPicker(self.data_dir,self.choose_sheet,lambda msg:self.message('Lỗi chọn tệp',msg))
            self.picker.selected=load_file;self.picker.open();return
        c=BoxLayout(orientation='vertical');chooser=FileChooserListView(path=str(Path.home()),filters=filters);c.add_widget(chooser)
        def selected(*_):
            if chooser.selection:self.dismiss();load_file(chooser.selection[0])
        c.add_widget(button('Nhập',selected,True));c.add_widget(button('Hủy',lambda *_:self.dismiss()));self.show_popup(title,c)
    def load_grammar_file(self,path):self.grammar_task(lambda:load(path))
    def grammar_task(self,task,interactive=True):
        if self.importing:return
        self.importing=True
        def work():
            try:
                data=task();write_json(self.grammar_path,data);Clock.schedule_once(lambda dt:self.grammar_done(data,interactive),0)
            except Exception as e:
                msg=str(e);Clock.schedule_once(lambda dt:self.grammar_failed(msg,interactive),0)
        Thread(target=work,daemon=True).start()
    def grammar_done(self,data,interactive=True):
        self.importing=False;self.grammar=data
        if interactive:self.show_levels();self.message('Đã cập nhật','Dữ liệu mới đã được lưu. Tiến độ theo ID được giữ nguyên.')
        elif self.screen=='home' and not self.popup:self.show_home()
    def grammar_failed(self,msg,interactive=True):
        self.importing=False
        if interactive:self.message('Không cập nhật được',msg+'\nDữ liệu cũ vẫn được giữ.')
    def remote_grammar(self):
        from main import button,label
        c=BoxLayout(orientation='vertical',spacing=dp(10));c.add_widget(label('Dán URL JSON công khai trên raw.githubusercontent.com.'));field=TextInput(text=self.remote_url,font_name='StudyFont',size_hint_y=None,height=dp(90),multiline=True);c.add_widget(field)
        def fetch(*_):
            from urllib.parse import urlparse
            url=field.text.strip();p=urlparse(url)
            if p.scheme!='https' or p.netloc!='raw.githubusercontent.com':self.message('URL không hợp lệ','Cần URL HTTPS raw.githubusercontent.com.');return
            self.dismiss()
            self.remote_url=url
            write_json(self.remote_path,{'url':url})
            self.sync_grammar(url,True)
        def disable(*_):
            self.remote_url='';write_json(self.remote_path,{'url':''});self.dismiss()
        c.add_widget(button('Lưu URL và tải dữ liệu',fetch,True));c.add_widget(button('Tắt đồng bộ tự động',disable));c.add_widget(button('Hủy',lambda *_:self.dismiss()));self.show_popup('GitHub',c)
    def sync_grammar(self,url,interactive):
        def task():
            from urllib.request import urlopen
            from grammar import validate
            with urlopen(url,timeout=20) as r: raw=r.read(20*1024*1024+1)
            if len(raw)>20*1024*1024:raise ValueError('JSON quá lớn')
            return validate(json.loads(raw.decode('utf-8-sig')))
        self.grammar_task(task,interactive)
