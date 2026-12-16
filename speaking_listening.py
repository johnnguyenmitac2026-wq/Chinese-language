"""Kivy screens for speaking (two reveal-on-demand modes) and listening."""
import json
from pathlib import Path
import random
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from answer_field import answer_field
from kivy.utils import platform
from grammar import review_answer
from practice_engine import collect_items, listening_question, answer_ok, speech_match, chinese_only

LISTEN_TYPES = [
    ('choose', 'Nghe chọn nghĩa'),
    ('fill', 'Nghe điền chữ'),
    ('reorder', 'Nghe xếp câu'),
    ('comprehension', 'Nghe hiểu')
]

class SpeakingListeningUI:
    def lesson_items(self):
        return collect_items(self.grammar, self.entries)

    def safe_tts(self, han):
        if platform == 'android':
            self.play_answer(han)
        else:
            self.message('Nghe mẫu', 'Âm thanh mẫu sử dụng Android TTS; Windows chỉ kiểm tra được giao diện và bài tập.')

    def open_pronunciation(self, *_):
        from main import button, label, card
        body = self.page('Phát âm', self.show_home, 'Chọn một cách luyện nói tiếng Trung.', active='practice')
        c = card('#F1E8FC')
        c.add_widget(label('1. Nhìn tiếng Việt → Nói tiếng Trung', 19))
        c.add_widget(label('Chỉ hiển thị nghĩa tiếng Việt. Đọc tiếng Trung bằng micro; mở chữ Hán khi cần gợi ý.', 14))
        c.add_widget(button('Chọn cấp độ HSK', lambda *_: self.speaking_levels('translate'), True))
        body.add_widget(c)
        c = card('#FFF1E3')
        c.add_widget(label('2. Nghe tiếng Trung → Nói lại', 19))
        c.add_widget(label('Mặc định ẩn cả chữ Hán và Pinyin. Nghe mẫu, ghi âm rồi đối chiếu khi cần.', 14))
        c.add_widget(button('Chọn cấp độ HSK', lambda *_: self.speaking_levels('repeat'), True))
        body.add_widget(c)
        body.add_widget(button('Luyện 4 thanh điệu và ghi âm',lambda *_:self.show_tones(),True))
        body.add_widget(label('Lưu ý: điểm nói dựa trên văn bản nhận dạng, không đánh giá chính xác thanh điệu.', 13))

    def speaking_levels(self, mode):
        from main import button, label, card
        body=self.page('Chọn cấp phát âm', self.open_pronunciation,
                       'Nhìn Việt → Nói Trung' if mode=='translate' else 'Nghe Trung → Nói lại', active='practice')
        body.add_widget(button('Tất cả cấp độ', lambda *_: self.start_speaking(mode), True))
        for level in self.grammar.get('levels', []):
            c=card();c.add_widget(label(level['name'],19))
            c.add_widget(button('Luyện cấp này',lambda _, n=level['name']:self.start_speaking(mode, level=n)))
            body.add_widget(c)

    def start_speaking(self, mode, review_ids=None, level=None):
        items = self.lesson_items()
        if review_ids is not None:
            items = [x for x in items if x['id'] in review_ids]
        if level is not None:
            items = [x for x in items if x['level'] == level]
        if not items:
            self.message('Chưa có dữ liệu', 'Cần nhập dữ liệu từ vựng hoặc ngữ pháp có ví dụ.'); return
        self.speak_mode = mode
        self.speak_items = items[:]
        random.shuffle(self.speak_items)
        self.speak_items = self.speak_items[:10]
        self.speak_index = 0
        self.speak_points = 0
        self.speak_item_points = 0
        self.speak_recognizer = None
        self._speak_event = None
        self.show_speak_card()

    def stop_recognition(self):
        if getattr(self, '_speak_event', None) is not None:
            self._speak_event.cancel(); self._speak_event = None
        if getattr(self, 'speak_recognizer', None):
            try: self.speak_recognizer.cancel()
            except Exception: pass
        self.speak_recognizer = None

    def show_speak_card(self):
        from main import button, label, card
        self.stop_recognition()
        item = self.speak_items[self.speak_index]
        self.speak_item_points = 0
        mode = self.speak_mode
        title = 'Nhìn Việt → Nói Trung' if mode == 'translate' else 'Nghe Trung → Nói lại'
        body = self.page(title, self.open_pronunciation, f'Câu {self.speak_index+1}/{len(self.speak_items)} • {item["level"]}', active='practice')
        box = card(); body.add_widget(box)
        if mode == 'translate':
            box.add_widget(label('Hãy nói câu tiếng Trung có nghĩa:', 14))
            box.add_widget(label(item['vi'], 23))
            box.add_widget(label('Không hiện chữ Hán trước khi bạn muốn xem gợi ý.', 12))
        else:
            box.add_widget(label('Nghe mẫu tiếng Trung và đọc lại bằng micro.', 17))
            box.add_widget(button('Nghe câu tiếng Trung', lambda *_: self.safe_tts(item['han']), True))
        self.speak_hint = card('#FFF1E3')
        self.speak_hint.add_widget(label(item['han'], 27))
        self.speak_hint.add_widget(label(item['pinyin'], 17))
        if mode == 'repeat': self.speak_hint.add_widget(label(item['vi'], 14))
        self.hint_shown = False
        self.hint_container = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(0))
        self.hint_button = button('Hiện chữ Hán / Pinyin', lambda *_: self.toggle_speak_hint())
        body.add_widget(self.hint_button)
        body.add_widget(self.hint_container)
        self._speaking_hint_widget = self.speak_hint
        body.add_widget(button('Bấm micro để nói tiếng Trung', lambda *_: self.begin_speech(), True))
        self.speak_status = label('Microphone nhận dạng tiếng Trung (zh-CN).', 14)
        body.add_widget(self.speak_status)
        body.add_widget(label('Nhận dạng sai có thể do micro, tiếng ồn hoặc thiếu bộ nhận dạng; bạn vẫn có thể luyện lại.', 12))
        self.speak_next_box = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(0))
        body.add_widget(self.speak_next_box)
        body.add_widget(button('Bỏ qua câu này', lambda *_: self.next_speak_card()))

    def toggle_speak_hint(self):
        self.hint_shown = not self.hint_shown
        self.hint_container.clear_widgets()
        if self.hint_shown:
            self.hint_container.add_widget(self._speaking_hint_widget)
            self.hint_container.height = self._speaking_hint_widget.height
            # Height is bound via minimum_height in card(); use fixed minimum after render.
            self._speaking_hint_widget.bind(height=lambda w,v: setattr(self.hint_container, 'height', v))
        else: self.hint_container.height = 0
        self.hint_button.text = 'Ẩn chữ Hán / Pinyin' if self.hint_shown else 'Hiện chữ Hán / Pinyin'

    def begin_speech(self):
        if platform != 'android':
            self.message('Windows Test Mode', 'Nhận dạng tiếng Trung cần Android. Các màn hình và dữ liệu vẫn có thể kiểm tra trên Windows.')
            return
        self.stop_recognition()
        try:
            if self.speech: self.speech.stop()
            from android_recognition import MandarinRecognizer
            self.speak_recognizer = MandarinRecognizer()
            if not self.speak_recognizer.start():
                self.speak_status.text = 'Hãy cấp quyền Microphone và bấm lại nút nói.'
                return
            self.speak_status.text = 'Đang nghe... hãy đọc rõ tiếng Trung.'
            self._speak_event = Clock.schedule_interval(self.poll_speech, .3)
        except Exception as exc:
            self.speak_status.text = 'Microphone không khả dụng. Kiểm tra quyền và dịch vụ nhận dạng.'

    def poll_speech(self, dt):
        if self.speak_recognizer is None: return False
        try: state, result = self.speak_recognizer.poll()
        except Exception:
            self.speak_status.text = 'Lỗi nhận dạng tiếng Trung.'
            self.stop_recognition(); return False
        if state == 'result':
            self.stop_recognition()
            self.evaluate_speech(result)
            return False
        if state == 'error':
            self.speak_status.text = result
            self.stop_recognition()
            return False
        return True

    def evaluate_speech(self, heard):
        from main import button, label, card
        item = self.speak_items[self.speak_index]
        score = speech_match(item['han'], heard)
        ok = score >= 80
        self.speak_points += max(0, score - self.speak_item_points)
        self.speak_item_points = max(self.speak_item_points, score)
        self.speak_status.text = f'Nhận dạng: {heard}\nMức độ khớp chữ Hán: {score}/100 (không phải điểm thanh điệu).'
        record = {'id':'SPEAK-'+self.speak_mode+'-'+item['id'], 'question':item['vi'],
                  'answer':item['han'], 'type':'speaking'}
        review_answer(self.study, record, heard, ok)
        self.log_skill('speaking',ok)
        best = self.study.setdefault('pronunciation_best', {})
        best[record['id']] = max(best.get(record['id'], 0), score)
        self.persist_study()
        self.speak_next_box.clear_widgets()
        panel = card('#E7F5EB' if ok else '#FFF1E3')
        panel.add_widget(label('Câu chuẩn: ' + item['han'], 20))
        panel.add_widget(label('Pinyin: ' + item['pinyin'], 15))
        panel.add_widget(button('Nghe mẫu lại', lambda *_: self.safe_tts(item['han'])))
        panel.add_widget(button('Câu tiếp theo', lambda *_: self.next_speak_card(), True))
        self.speak_next_box.add_widget(panel)
        self.speak_next_box.bind(minimum_height=self.speak_next_box.setter('height'))

    def next_speak_card(self):
        self.stop_recognition()
        self.speak_index += 1
        if self.speak_index >= len(self.speak_items):
            from main import button, label, card
            body = self.page('Hoàn thành phát âm', self.open_pronunciation, active='practice')
            c = card(); c.add_widget(label(f'Điểm nhận dạng trung bình: {round(self.speak_points / len(self.speak_items))}/100', 19))
            c.add_widget(label('Kết quả này chưa đo độ chuẩn thanh điệu.', 14)); body.add_widget(c)
            body.add_widget(button('Luyện tiếp', lambda *_: self.start_speaking(self.speak_mode), True))
        else: self.show_speak_card()

    def open_listening(self, *_):
        from main import button, label, card
        body = self.page('Luyện nghe', self.show_home, 'Chọn một dạng luyện nghe HSK.', active='practice')
        for typ, name in LISTEN_TYPES:
            c = card()
            c.add_widget(label(name, 19))
            c.add_widget(label('Nghe một hội thoại rồi trả lời các câu hỏi.' if typ == 'comprehension' else 'Nghe câu tiếng Trung và làm bài.', 13))
            c.add_widget(button('Chọn cấp độ HSK', lambda _, t=typ: self.listening_levels(t), True))
            body.add_widget(c)

    def listening_levels(self, kind):
        from main import button, label, card
        body=self.page('Chọn cấp luyện nghe', self.open_listening,
                       dict(LISTEN_TYPES).get(kind,'Luyện nghe'), active='practice')
        body.add_widget(button('Tất cả cấp độ',lambda *_:self.start_listening(kind),True))
        for level in self.grammar.get('levels', []):
            c=card();c.add_widget(label(level['name'],19))
            c.add_widget(button('Luyện cấp này',lambda _, n=level['name']:self.start_listening(kind,level=n)))
            body.add_widget(c)

    def dialogue_menu(self, review_ids=None, level=None):
        from main import button, label
        path = Path(__file__).parent / 'assets' / 'listening_dialogues.json'
        dialogues = json.loads(path.read_text(encoding='utf-8'))
        body = self.page('Chọn hội thoại', self.open_listening, active='practice')
        available = False
        for dialogue in dialogues:
            if level and dialogue['level'] != level:
                continue
            questions = [q for q in dialogue['questions'] if review_ids is None or q['id'] in review_ids]
            if questions:
                available = True
                body.add_widget(button(dialogue['title'] + f" · {dialogue.get('topic','Tổng hợp')} · {len(questions)} câu hỏi",
                    lambda _, d=dialogue, qs=questions: self.open_dialogue(d, qs)))
        if review_ids:
            old_ids = review_ids.intersection(item['id'] for item in self.lesson_items())
            if old_ids:
                available = True
                body.add_widget(button('Ôn câu nghe đã lưu', lambda *_:
                    self.start_sentence_listening('comprehension', old_ids)))
        if not available:
            body.add_widget(label('Chưa có hội thoại cho lựa chọn này.'))

    def open_dialogue(self, dialogue, questions):
        from main import button, label, StudyOption, vertical
        from kivy.uix.spinner import Spinner
        audio = ' '.join(dialogue['lines'])
        body = self.page(dialogue['title'], self.open_listening, active='practice')
        speed=Spinner(text='1.0',values=['0.5','0.75','1.0','1.25','1.5'],font_name='StudyFont',option_cls=StudyOption,size_hint_y=None,height=dp(48))
        body.add_widget(label('Tốc độ đọc (x)',14));body.add_widget(speed)
        body.add_widget(button('Nghe hội thoại', lambda *_: self.play_answer(audio,float(speed.text)), True))
        transcript=vertical();shown=[False]
        def toggle(*_):
            shown[0]=not shown[0];transcript.clear_widgets()
            if shown[0]:
                for i,line in enumerate(dialogue['lines']):
                    transcript.add_widget(label(('A: ' if i%2==0 else 'B: ')+line,19))
                    if i<len(dialogue.get('translations',[])):transcript.add_widget(label(dialogue['translations'][i],14))
            reveal.text='Ẩn lời thoại' if shown[0] else 'Hiện lời thoại'
        reveal=button('Hiện lời thoại',toggle);body.add_widget(reveal);body.add_widget(transcript)
        def begin(*_):
            self.listening_data = []
            for question in questions:
                options = question['options'][:]
                random.shuffle(options)
                self.listening_data.append(dict(question, id='LIST-comprehension-' + question['id'],
                    level=dialogue['level'], title=dialogue['title'], audio_text=audio,
                    type='comprehension', options=options, rate=float(speed.text)))
            self.listening_kind = 'comprehension'
            self.listening_index = self.listening_score = 0
            self.show_listening_card()
        body.add_widget(button('Trả lời câu hỏi', begin))

    def start_listening(self, kind, review_ids=None, level=None):
        if kind == 'comprehension':
            return self.dialogue_menu(review_ids, level)
        self.start_sentence_listening(kind, review_ids, level)

    def start_sentence_listening(self, kind, review_ids=None, level=None):
        data = self.lesson_items()
        if review_ids is not None:
            data = [x for x in data if x['id'] in review_ids]
        if level is not None:
            data = [x for x in data if x['level'] == level]
        if kind in ('fill', 'reorder'):
            data = [x for x in data if len(chinese_only(x['han'])) >= (2 if kind == 'fill' else 3)]
        else:
            unique = {x['vi'] for x in self.lesson_items()}
            if len(unique) < 2:
                self.message('Thiếu dữ liệu', 'Cần ít nhất 2 câu có nghĩa khác nhau.'); return
        if not data:
            self.message('Thiếu dữ liệu', 'Cần thêm câu tiếng Trung vào bài học.'); return
        random.shuffle(data)
        self.listening_kind = kind; self.listening_data = data[:10]
        self.listening_pool = self.lesson_items()
        self.listening_index = 0; self.listening_score = 0
        self.show_listening_card()

    def show_listening_card(self):
        from main import button, label, card
        item = self.listening_data[self.listening_index]
        q = item if 'audio_text' in item else listening_question(item, self.listening_pool, self.listening_kind, self.listening_index+7)
        self.listening_q = q
        self.listening_answer = ''; self.listening_tokens = []; self.listening_locked = False
        body = self.page('Luyện nghe', self.open_listening,
                         f'Câu {self.listening_index+1}/{len(self.listening_data)} · {item["level"]}', active='practice')
        box = card();body.add_widget(box)
        box.add_widget(label(q['question'], 19))
        box.add_widget(button('Nghe / nghe lại', lambda *_: self.play_answer(q['audio_text'],q.get('rate',1.0)), True))
        self.listen_input = None
        if q['type'] in ('choose', 'comprehension'):
            for opt in q['options']:
                box.add_widget(button(opt, lambda _, value=opt: self.set_listen_answer(value)))
            self.listen_answer_label = label('Chưa chọn đáp án.', 13)
            box.add_widget(self.listen_answer_label)
        elif q['type'] == 'fill':
            self.listen_input = answer_field(font_name='StudyFont',font_size=sp(20),size_hint_y=None,
                                          height=dp(60),multiline=False,hint_text='Nhập chữ Hán còn thiếu')
            box.add_widget(self.listen_input)
        else:
            self.listen_answer_label = label('Thứ tự đã chọn: ', 16)
            box.add_widget(self.listen_answer_label)
            bank=GridLayout(cols=4, spacing=dp(5), size_hint_y=None)
            bank.bind(minimum_height=bank.setter('height'))
            for i, token in enumerate(q['tokens']):
                bank.add_widget(button(token, lambda _, n=i:self.pick_listen_token(n)))
            box.add_widget(bank)
            box.add_widget(button('Xóa câu đã xếp', lambda *_: self.clear_listen_tokens()))
        box.add_widget(button('Kiểm tra', lambda *_: self.check_listening(), True))
        self.listen_feedback = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(0))
        self.listen_feedback.bind(minimum_height=self.listen_feedback.setter('height'))
        body.add_widget(self.listen_feedback)

    def set_listen_answer(self, value):
        if self.listening_locked: return
        self.listening_answer = value
        self.listen_answer_label.text = 'Đã chọn: ' + value

    def pick_listen_token(self, idx):
        if self.listening_locked or idx in self.listening_tokens: return
        self.listening_tokens.append(idx)
        self.listen_answer_label.text = 'Thứ tự đã chọn: ' + ''.join(self.listening_q['tokens'][i] for i in self.listening_tokens)

    def clear_listen_tokens(self):
        if self.listening_locked: return
        self.listening_tokens=[]
        self.listen_answer_label.text='Thứ tự đã chọn: '

    def check_listening(self):
        from main import button, label, card
        if self.listening_locked: return
        q = self.listening_q
        answer = (self.listen_input.text if self.listen_input is not None else
                  ''.join(q['tokens'][i] for i in self.listening_tokens) if q['type']=='reorder' else
                  self.listening_answer)
        if not answer.strip():
            self.message('Chưa có đáp án', 'Hãy chọn, nhập hoặc sắp xếp đáp án trước.');return
        self.listening_locked = True
        ok = answer_ok(q,answer)
        if ok: self.listening_score += 10
        rec={'id':q['id'], 'question':q['question']+' ('+q['audio_text']+')',
             'answer':q['answer'],'type':'listening'}
        review_answer(self.study,rec,answer,ok)
        self.log_skill('listening',ok)
        self.persist_study()
        feedback = card('#E7F5EB' if ok else '#FFF1E3')
        feedback.add_widget(label('Đúng! +10 điểm' if ok else 'Chưa đúng, đã lưu để ôn tập.', 17))
        if 'title' in q:
            feedback.add_widget(label('Đáp án: ' + q['answer'], 17))
        else:
            feedback.add_widget(label('Câu nghe: '+q['audio_text'], 20))
            feedback.add_widget(label('Pinyin: '+q['pinyin'], 15))
            feedback.add_widget(label('Nghĩa: '+q['meaning'], 15))
        feedback.add_widget(button('Câu tiếp theo', lambda *_: self.next_listening(), True))
        self.listen_feedback.add_widget(feedback)

    def next_listening(self):
        self.listening_index += 1
        if self.listening_index >= len(self.listening_data):
            from main import button, label, card
            body = self.page('Kết quả luyện nghe', self.open_listening, active='practice')
            c=card(); c.add_widget(label(f'Bạn đạt {self.listening_score}/{len(self.listening_data)*10} điểm',21));body.add_widget(c)
            best=self.study.setdefault('listening_best',{})
            best[self.listening_kind]=max(best.get(self.listening_kind,0),self.listening_score)
            self.persist_study()
            body.add_widget(button('Luyện tiếp',lambda *_:self.start_listening(self.listening_kind),True))
        else: self.show_listening_card()
