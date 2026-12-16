"""Native offline vocabulary study screens (V0.40–V0.43)."""
from pathlib import Path
from datetime import datetime
from collections import Counter
from random import shuffle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.textinput import TextInput
from kivy.utils import platform
from answer_field import answer_field
from vocab_navigation import group_lessons, level_key, select_word_questions
from vocab_study import (WordIndex, init_state, migrate_reviews, progress, examples, rate, attempt,
                         due_words, daily_stats, toggle_favorite, RATINGS, save_backup, read_backup, restore_backup)

class VocabularyStudyUI:
    def init_word_study(self):
        self.word_index=WordIndex(self.vocab_lessons)
        init_state(self.study); migrate_reviews(self.study,self.word_index)
        self.backup_exporter=None

    def word_status(self,k):
        r=progress(self.study,k)
        return RATINGS[r['rating']] if r else 'Chưa học'

    def word_questions(self,keys):
        return [q for k in keys for q in select_word_questions(self.word_index.words[k][1])]

    def track_quiz_start(self,questions):
        self.word_quiz_remaining=Counter(self.word_index.questions[q['id']] for q in questions if q['id'] in self.word_index.questions)
        self.word_quiz_errors=Counter()

    def track_quiz_answer(self,q,ok):
        k=self.word_index.questions.get(q['id'])
        if k is None: return False
        self.word_quiz_remaining[k]-=1
        self.word_quiz_errors[k]+=int(not ok)
        attempt(self.study,k,ok,self.word_quiz_remaining[k]==0,self.word_quiz_errors[k]==0)
        return True

    def show_flashcards(self,*_):
        from main import button, label, card
        body=self.page('Flashcard',self.show_home,'Lật thẻ, tự đánh giá mức nhớ. Học theo HSK hoặc ôn từ đến hạn.')
        due=due_words(self.study,self.word_index)
        body.add_widget(button(f'Ôn đến hạn · {len(due)} từ',lambda *_:self.start_flashcards(due,self.show_flashcards),True))
        favorites=[k for k in self.word_index.words if k in self.study['favorites']]
        body.add_widget(button(f'Yêu thích · {len(favorites)} từ',lambda *_:self.start_flashcards(favorites,self.show_flashcards)))
        for level,lessons in group_lessons(self.vocab_lessons).items():
            body.add_widget(button(f'{level if level != "other" else "Bài học khác"} · {len(lessons)} bài',lambda _,lv=level:self.flashcard_lessons(lv)))

    def flashcard_lessons(self,level):
        from main import button,label
        body=self.page('Flashcard · '+level,self.show_flashcards)
        for lesson in group_lessons(self.vocab_lessons)[level]:
            keys=self.word_index.by_lesson[lesson['id']]
            body.add_widget(button(f'{lesson["title"]} · {len(keys)} từ',lambda _,ks=keys:self.start_flashcards(ks,lambda:self.flashcard_lessons(level))))

    def start_flashcards(self,keys,back,randomize=False):
        keys=list(dict.fromkeys(k for k in keys if k in self.word_index.words))
        if not keys: self.message('Chưa có thẻ','Không có từ vựng trong nhóm này.'); return
        if randomize: shuffle(keys)
        self.flash_keys=keys; self.flash_pos=0; self.flash_back=back; self.flash_revealed=False; self.flash_counts=Counter(); self.render_flashcard()

    def render_flashcard(self):
        from main import button,label,card,ProgressTrack
        k=self.flash_keys[self.flash_pos]; lesson,w=self.word_index.words[k]
        body=self.page('Flashcard',self.flash_back,f'{lesson["title"]} · Thẻ {self.flash_pos+1}/{len(self.flash_keys)}',active='practice')
        bar=ProgressTrack();bar.fraction=self.flash_pos/len(self.flash_keys);bar.refresh();body.add_widget(bar)
        c=card();c.add_widget(label(w['hanzi'],48));c.add_widget(self.speaker(w['hanzi']))
        c.add_widget(label('Mức nhớ: '+self.word_status(k),14))
        if self.flash_revealed:
            self.add_word_meaning(c,w)
            self.add_examples(c,w)
        else:
            c.add_widget(button('Lật thẻ · Xem nghĩa',lambda *_:self.flip_flashcard(),True))
        body.add_widget(c)
        if self.flash_revealed:
            body.add_widget(label('Bạn nhớ từ này đến mức nào?',16))
            grid=GridLayout(cols=2,spacing=dp(8),size_hint_y=None);grid.bind(minimum_height=grid.setter('height'))
            for i,caption in enumerate(RATINGS):
                grid.add_widget(button(caption,lambda _,n=i:self.rate_flashcard(n),i>=2))
            body.add_widget(grid)
        body.add_widget(button('Bỏ qua (không tính điểm)',lambda *_:self.advance_flashcard()))

    def flip_flashcard(self):
        self.flash_revealed=True;self.render_flashcard()

    def rate_flashcard(self,rating):
        if not self.flash_revealed or self.flash_pos>=len(self.flash_keys):return
        rate(self.study,self.flash_keys[self.flash_pos],rating);self.flash_counts[rating]+=1
        self.persist_study();self.advance_flashcard()

    def advance_flashcard(self):
        from main import button,label,card
        if self.flash_pos>=len(self.flash_keys):return
        self.flash_pos+=1;self.flash_revealed=False
        if self.flash_pos<len(self.flash_keys):self.render_flashcard();return
        body=self.page('Kết quả Flashcard',self.flash_back,active='practice');c=card()
        c.add_widget(label(f'Đã đánh giá {sum(self.flash_counts.values())}/{len(self.flash_keys)} từ',22))
        for i,name in enumerate(RATINGS):c.add_widget(label(f'{name}: {self.flash_counts[i]}'))
        body.add_widget(c);body.add_widget(button('Quay về',lambda *_:self.flash_back(),True))

    def add_word_meaning(self,c,w):
        from main import label
        if w.get('traditional'):c.add_widget(label('Phồn thể: '+w['traditional'],20))
        c.add_widget(label(w.get('pinyin',''),20));c.add_widget(label(w.get('meaning',''),18))
        if w.get('hanviet'):c.add_widget(label('Hán Việt: '+w['hanviet'],15))

    def add_examples(self,c,w):
        from main import label,card
        for n,(han,vi) in enumerate(examples(w),1):
            sub=card('#FCF8F5',10);sub.add_widget(label(f'Ví dụ {n}',13));sub.add_widget(label(han,21));sub.add_widget(label(vi,15));sub.add_widget(self.speaker(han));c.add_widget(sub)

    def show_dictionary(self,*_,query='',favorites=False,level=None,offset=0):
        from main import button,label,card
        keys=self.word_index.search(query,level,self.study['favorites'] if favorites else None)
        body=self.page('Từ yêu thích' if favorites else 'Từ điển offline',self.show_home)
        field=answer_field(font_name='StudyFont',font_size=sp(17),size_hint_y=None,height=dp(50),hint_text='Hán tự / Pinyin / Hán Việt / tiếng Việt',multiline=False)
        field.text=query;body.add_widget(field)
        def search(*_):self.show_dictionary(query=field.text,favorites=favorites,level=level)
        body.add_widget(button('Tìm kiếm',search,True))
        body.add_widget(button('Tất cả từ' if favorites else 'Từ yêu thích',lambda *_:self.show_dictionary(query=field.text,favorites=not favorites,level=level)))
        from kivy.uix.spinner import Spinner
        from main import StudyOption
        levels=['Tất cả HSK']+list(self.word_index.by_level)
        spinner=Spinner(text=level or levels[0],values=levels,font_name='StudyFont',option_cls=StudyOption,size_hint_y=None,height=dp(48))
        spinner.bind(text=lambda _,v:self.show_dictionary(query=field.text,favorites=favorites,level=None if v==levels[0] else v));body.add_widget(spinner)
        offset=min(offset,max(0,((len(keys)-1)//30)*30))
        body.add_widget(label(f'{len(keys)} kết quả · {offset+1 if keys else 0}–{min(offset+30,len(keys))}',14))
        back=lambda:self.show_dictionary(query=query,favorites=favorites,level=level,offset=offset)
        for k in keys[offset:offset+30]:
            lesson,w=self.word_index.words[k];c=card();c.add_widget(label(w['hanzi']+'  '+w['pinyin'],23));c.add_widget(label(w['meaning'],16))
            c.add_widget(label(f'{level_key(lesson)} · {self.word_status(k)}'+(' · Yêu thích' if k in self.study['favorites'] else ''),13))
            c.add_widget(button('Xem từ',lambda _,wk=k:self.show_word_detail(wk,back)));body.add_widget(c)
        nav=BoxLayout(size_hint_y=None,height=dp(54),spacing=dp(8))
        if offset:nav.add_widget(button('Trang trước',lambda *_:self.show_dictionary(query=query,favorites=favorites,level=level,offset=offset-30)))
        if offset+30<len(keys):nav.add_widget(button('Trang sau',lambda *_:self.show_dictionary(query=query,favorites=favorites,level=level,offset=offset+30),True))
        if nav.children:body.add_widget(nav)

    def show_word_detail(self,k,back):
        from main import button,label,card
        lesson,w=self.word_index.words[k];body=self.page('Chi tiết từ',back,lesson['title']);c=card();c.add_widget(label(w['hanzi'],42));c.add_widget(self.speaker(w['hanzi']));self.add_word_meaning(c,w)
        r=progress(self.study,k);c.add_widget(label(f'{self.word_status(k)} · Đúng {r.get("correct",0)}/{r.get("attempts",0)} · Sai {r.get("wrong",0)}',14))
        if r:c.add_widget(label('Ôn tiếp: '+datetime.fromisoformat(r['due']).astimezone().strftime('%d/%m/%Y %H:%M'),14))
        def favorite(*_):toggle_favorite(self.study,k);self.persist_study();self.show_word_detail(k,back)
        c.add_widget(button('Bỏ yêu thích' if k in self.study['favorites'] else 'Thêm yêu thích',favorite));body.add_widget(c);self.add_examples(body,w)
        detail=lambda:self.show_word_detail(k,back)
        body.add_widget(button('Luyện 5 câu',lambda *_:self.start_quiz(self.word_questions([k]),None,detail),True))
        body.add_widget(button('Flashcard',lambda *_:self.start_flashcards([k],detail)))
        from study_plus import is_hanzi
        for ch in dict.fromkeys(c for c in w['hanzi'] if is_hanzi(c)):
            body.add_widget(button('Luyện viết '+ch,lambda _,c=ch:self.write_character(c,detail)))

    def show_word_review(self,*_):
        from main import button,label,card
        due=due_words(self.study,self.word_index); records=self.study['word_progress']; all_keys=sorted((k for k in records if k in self.word_index.words),key=lambda k:(-records[k]['wrong'],records[k]['due']))
        body=self.page('Ôn tập từ vựng',self.show_review,f'{len(due)} từ đến hạn · {len(all_keys)} từ đã học',active='practice')
        for name,keys in [('Đến hạn',due),('Đã học (ưu tiên từ hay sai)',all_keys)]:
            if not keys:continue
            batch=keys[:15];body.add_widget(button(f'Flashcard {name} · {len(batch)} từ',lambda _,ks=batch:self.start_flashcards(ks,self.show_word_review),True))
            body.add_widget(button(f'Luyện 5 dạng · {name} · {len(batch)} từ',lambda _,ks=batch:self.start_quiz(self.word_questions(ks),None,self.show_word_review)))
        if not all_keys:body.add_widget(label('Hãy học từ mới hoặc đánh giá Flashcard trước.'))
        due_set=set(due)
        for k in (due+ [k for k in all_keys if k not in due_set])[:30]:
            w=self.word_index.words[k][1];r=records[k];c=card();c.add_widget(label(w['hanzi']+' · '+w['pinyin'],22));c.add_widget(label(f'{self.word_status(k)} · Sai {r["wrong"]} lần',14));c.add_widget(button('Xem từ',lambda _,wk=k:self.show_word_detail(wk,self.show_word_review)));body.add_widget(c)

    def show_backup(self,*_):
        from main import button,label
        body=self.page('Sao lưu và khôi phục',self.show_profile,active='profile')
        body.add_widget(label('Sao lưu điểm, lịch ôn, mức ghi nhớ, yêu thích và lịch sử học. Không sao lưu bộ từ cá nhân, nội dung ngữ pháp hoặc cài đặt. Lưu file ngoài ứng dụng để không mất khi gỡ cài đặt.'))
        body.add_widget(button('Xuất bản sao JSON',lambda *_:self.export_progress(),True))
        body.add_widget(button('Khôi phục từ file JSON',lambda *_:self.pick_lesson_file('Chọn bản sao tiến độ',['*.json'],self.confirm_restore)))
        safety=self.data_dir/'progress_before_restore.json'
        if safety.exists():body.add_widget(button('Khôi phục bản trước lần nhập gần nhất',lambda *_:self.confirm_restore(safety)))

    def export_progress(self):
        from main import button,label
        try:
            if self.backup_exporter and self.backup_exporter.pending is not None:return
            path=self.data_dir/'progress_export.json';save_backup(path,self.study)
            if platform=='android':
                from backup_android import BackupExporter
                if self.backup_exporter is None:self.backup_exporter=BackupExporter(lambda msg:self.message('Sao lưu',msg))
                self.backup_exporter.open(path);return
            c=BoxLayout(orientation='vertical',spacing=dp(8));c.add_widget(label('Nhập đường dẫn file JSON cần lưu'))
            field=TextInput(text=str(Path.home()/'xuezhongwen_progress.json'),multiline=False,size_hint_y=None,height=dp(50));c.add_widget(field)
            def export(*_):
                try:
                    dest=Path(field.text).expanduser()
                    if dest.exists():raise ValueError('Tệp đã tồn tại. Chọn tên mới để tránh ghi đè.')
                    save_backup(dest,self.study);self.dismiss();self.message('Đã sao lưu',str(dest))
                except Exception as e:self.message('Không xuất được',str(e))
            c.add_widget(button('Lưu',export,True));c.add_widget(button('Hủy',lambda *_:self.dismiss()));self.show_popup('Xuất bản sao',c)
        except Exception as e:self.message('Không xuất được',str(e))

    def confirm_restore(self,path):
        from main import button,label
        try: data=read_backup(path)
        except Exception as e:self.message('Bản sao không hợp lệ',str(e));return
        c=BoxLayout(orientation='vertical',spacing=dp(8));c.add_widget(label(f'Bản sao có {len(data.get("word_progress",{}))} từ đã học. Khôi phục sẽ thay thế tiến độ hiện tại. Bản hiện tại được lưu riêng trước khi thay thế.'))
        def restore(*_):
            try:
                # Capture input before safety snapshot, including when restoring that snapshot itself.
                self.study=restore_backup(path,self.progress_path,self.study,self.data_dir/'progress_before_restore.json')
                init_state(self.study);migrate_reviews(self.study,self.word_index);self.persist_study();self.dismiss();self.show_profile();self.message('Đã khôi phục','Tiến độ đã được khôi phục từ bản sao.')
            except Exception as e:self.message('Không khôi phục được',str(e))
        c.add_widget(button('Xác nhận thay thế',restore,True));c.add_widget(button('Hủy',lambda *_:self.dismiss()));self.show_popup('Khôi phục tiến độ',c)
