"""Native Kivy screens for V0.44–0.48; audio recording is Android-only."""
import random, time
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.widget import Widget
from kivy.uix.scrollview import ScrollView
from kivy.graphics import Color, Line, Rectangle, Ellipse
from kivy.core.text import Label as CoreLabel
from kivy.utils import platform
from study_plus import (SKILLS, add_seconds, record_skill, summary, characters, is_hanzi,
                        STROKES, TONES, TONE_LABELS, TONE_CURVES, make_exam, grade_exam, save_exam)
from answer_field import answer_field

class StrokePad(Widget):
    def __init__(self,ch,**kwargs):
        super().__init__(size_hint_y=None,height=dp(270),**kwargs)
        self.ch=ch;self.mode='steps' if ch in STROKES else 'trace';self.step=0;self.ink=[];self.touch_id=None
        self.bind(pos=self.redraw,size=self.redraw);self.redraw()
    def bounds(self):
        s=min(self.width,self.height)-dp(10);s=max(1,s)
        return self.center_x-s/2,self.center_y-s/2,s
    def xy(self,p):
        x,y,s=self.bounds();return x+p[0]*s,y+(1-p[1])*s
    def coord(self,t):
        x,y,s=self.bounds();return (max(0,min(1,(t.x-x)/s)),max(0,min(1,1-(t.y-y)/s)))
    def redraw(self,*_):
        self.canvas.clear();x,y,s=self.bounds()
        with self.canvas:
            Color(1,1,1,1);Rectangle(pos=(x,y),size=(s,s))
            Color(.87,.75,.75,1);Line(rectangle=(x,y,s,s),width=1)
            for a,b in [((x+s/2,y),(x+s/2,y+s)),((x,y+s/2),(x+s,y+s/2)),((x,y),(x+s,y+s)),((x,y+s),(x+s,y))]:Line(points=[*a,*b],width=.8,dash_length=5,dash_offset=3)
            if self.mode=='trace':
                from main import FONT
                glyph=CoreLabel(text=self.ch,font_name=FONT,font_size=max(12,int(s*.78)));glyph.refresh();t=glyph.texture
                Color(.65,.65,.65,.34);Rectangle(texture=t,pos=(x+(s-t.width)/2,y+(s-t.height)/2),size=t.size)
            elif self.mode=='steps' and self.ch in STROKES:
                for i,stroke in enumerate(STROKES[self.ch][1][:self.step+1]):
                    Color(.79,.09,.19,.85 if i==self.step else .32)
                    pts=[v for p in stroke for v in self.xy(p)];Line(points=pts,width=dp(3.8),cap='round',joint='round')
                    if i==self.step:
                        a,b=self.xy(stroke[0]);Ellipse(pos=(a-dp(5),b-dp(5)),size=(dp(10),dp(10)))
            Color(.15,.11,.13,1)
            for stroke in self.ink:
                pts=[v for p in stroke for v in self.xy(p)]
                if len(pts)>=4:Line(points=pts,width=dp(2.7),cap='round',joint='round')
                else:Ellipse(pos=(pts[0]-dp(2),pts[1]-dp(2)),size=(dp(4),dp(4)))
    def on_touch_down(self,touch):
        if getattr(touch,'is_mouse_scrolling',False):return False
        if self.collide_point(*touch.pos) and self.touch_id is None:
            touch.grab(self);self.touch_id=touch.uid;self.ink.append([self.coord(touch)]);self.redraw();return True
        return super().on_touch_down(touch)
    def on_touch_move(self,touch):
        if touch.grab_current is self and self.touch_id==touch.uid:
            self.ink[-1].append(self.coord(touch));self.redraw();return True
        return super().on_touch_move(touch)
    def on_touch_up(self,touch):
        if touch.grab_current is self and self.touch_id==touch.uid:
            touch.ungrab(self);self.touch_id=None;return True
        return super().on_touch_up(touch)
    def clear(self):self.ink=[];self.touch_id=None;self.redraw()
    def undo(self):
        if self.ink:self.ink.pop();self.redraw()

class ToneCurve(Widget):
    def __init__(self,tone,**kwargs):
        super().__init__(size_hint_y=None,height=dp(90),**kwargs);self.tone=tone;self.bind(size=self.draw,pos=self.draw);self.draw()
    def draw(self,*_):
        self.canvas.clear();x=self.x+dp(18);y=self.y+dp(12);w=max(1,self.width-dp(36));h=max(1,self.height-dp(24))
        with self.canvas:
            Color(.87,.8,.8,1)
            for i in range(5):Line(points=[x,y+i*h/4,x+w,y+i*h/4],width=.8)
            Color(.8,.09,.19,1);Line(points=[z for a,b in TONE_CURVES[self.tone] for z in (x+a*w,y+b*h)],width=dp(3),cap='round')

class StudyPlusUI:
    def init_plus(self):
        self._foreground=True;self._time_mark=time.monotonic();self._time_unsaved=0
        self._exam=None;self._exam_timer=None;self._exam_view=None
        self._record_bridge=None;self._record_timeout=None;self._recording=False
        self._time_event=Clock.schedule_interval(self._time_tick,15)
    def _time_tick(self,*_):
        now=time.monotonic();elapsed=now-getattr(self,'_time_mark',now);self._time_mark=now
        if getattr(self,'_foreground',False):
            delta=min(30,max(0,int(elapsed)));add_seconds(self.study,delta);self._time_unsaved+=delta
            if self._time_unsaved>=30:self.persist_study();self._time_unsaved=0
    def plus_pause(self):
        if not hasattr(self,'_time_mark'):return
        self._time_tick();self._foreground=False;self.persist_study();self._time_unsaved=0;self.clear_recording()
    def plus_resume(self):
        self._time_mark=time.monotonic();self._foreground=True
    def plus_stop(self):
        self.plus_pause()
        if getattr(self,'_time_event',None):self._time_event.cancel()
        if getattr(self,'_exam_timer',None):self._exam_timer.cancel()
    def leave_plus_page(self):
        self.clear_recording();self._exam_view=None
        if getattr(self,'speech',None):self.speech.stop()
        if getattr(self,'_exam_timer',None):self._exam_timer.cancel();self._exam_timer=None
    def log_skill(self,skill,ok):record_skill(self.study,skill,ok)
    def show_statistics(self,*_,days=7):
        from main import button,label,card,ProgressTrack
        self._time_tick();self.persist_study();self._time_unsaved=0
        calendar,skills,levels=summary(self.study,self.word_index,days)
        body=self.page('Thống kê học tập',self.show_home,active='profile')
        body.add_widget(label('Thời gian mở ứng dụng khi ở foreground; chỉ ghi nhận từ V0.44.',13))
        row=BoxLayout(size_hint_y=None,height=dp(52),spacing=dp(6))
        for n in (7,30):row.add_widget(button(f'{n} ngày',lambda _,d=n:self.show_statistics(days=d),days==n))
        body.add_widget(row)
        c=card();seconds=sum(d['seconds'] for d in calendar);c.add_widget(label(f'{seconds//3600} giờ {(seconds%3600)//60} phút',28));c.add_widget(label(f'{sum(d["words"] for d in calendar)} lượt từ/ngày (mỗi từ tính một lần mỗi ngày)',14));body.add_widget(c)
        peak=max(1,max(d['seconds'] for d in calendar));c=card();c.add_widget(label('Lịch hoạt động',20))
        for d in calendar:
            c.add_widget(label(f'{d["date"][5:]}  ·  {d["seconds"]//60} phút  ·  {d["words"]} từ',13));b=ProgressTrack();b.fraction=d['seconds']/peak;c.add_widget(b);b.refresh()
        body.add_widget(c)
        c=card();c.add_widget(label('Tỷ lệ trả lời đúng theo kỹ năng',20))
        for k,v in skills.items():
            c.add_widget(label(f'{SKILLS[k]}: {v["correct"]}/{v["total"]}'+(f' · {round(100*v["correct"]/v["total"])}%' if v['total'] else ' · Chưa có dữ liệu'),14))
        c.add_widget(label('Điểm nói là độ khớp văn bản; không phải điểm thanh điệu.',12));body.add_widget(c)
        for row in levels:
            c=card();c.add_widget(label(row['level'],20));c.add_widget(label(f'Đã nhớ {row["remembered"]}/{row["total"]} · Thành thạo {row["mastered"]}',16));c.add_widget(label(f'Đang học {row["learning"]} · Chưa học {row["new"]}',13));b=ProgressTrack();b.fraction=row['remembered']/max(1,row['total']);c.add_widget(b);b.refresh();body.add_widget(c)
        body.add_widget(label(f'Lượt tự đánh dấu hoàn thành viết: {sum(self.study.get("writing_counts",{}).values())}',15))
        body.add_widget(button('Lịch sử thi luyện HSK',lambda *_:self.show_exam_history()))

    def show_writing(self,*_):
        from main import button,label
        body=self.page('Luyện viết chữ Hán',self.show_home,'Bảng ô vuông · đồ chữ · tự viết',active='practice')
        body.add_widget(button(f'{len(STROKES)} chữ cơ bản có hướng dẫn từng nét và bộ thủ',lambda *_:self.writing_list('basic'),True))
        for level in self.word_index.by_level:
            if level!='other':body.add_widget(button(level+' · Chữ trong từ vựng',lambda _,l=level:self.writing_list(l)))
        body.add_widget(label('Chữ ngoài bộ nét mẫu chỉ có hình chữ để đồ theo hoặc tự viết. Không có chấm nét tự động.',13))
    def writing_list(self,level,traditional=False,offset=0,query=''):
        from main import button,label
        chars=list(STROKES) if level=='basic' else characters(self.word_index,level,traditional)
        if query:chars=[ch for ch in chars if ch in query]
        offset=max(0,min(offset,max(0,(len(chars)-1)//48*48)))
        body=self.page('Chọn chữ · '+('Cơ bản' if level=='basic' else level),self.show_writing,active='practice')
        if level!='basic':body.add_widget(button('Đang dùng phồn thể · Đổi giản thể' if traditional else 'Đang dùng giản thể · Đổi phồn thể',lambda *_:self.writing_list(level,not traditional)))
        field=answer_field(font_name='StudyFont',font_size=sp(18),hint_text='Nhập chữ muốn luyện',multiline=False,size_hint_y=None,height=dp(48));field.text=query;body.add_widget(field)
        body.add_widget(button('Tìm chữ',lambda *_:self.writing_list(level,traditional,0,field.text.strip())))
        body.add_widget(label(f'{len(chars)} chữ · {offset+1 if chars else 0}–{min(offset+48,len(chars))}',13))
        grid=GridLayout(cols=4,spacing=dp(6),size_hint_y=None);grid.bind(minimum_height=grid.setter('height'));body.add_widget(grid)
        back=lambda:self.writing_list(level,traditional,offset,query)
        for ch in chars[offset:offset+48]:grid.add_widget(button(ch,lambda _,c=ch:self.write_character(c,back)))
        if offset:body.add_widget(button('Trang trước',lambda *_:self.writing_list(level,traditional,offset-48,query)))
        if offset+48<len(chars):body.add_widget(button('Trang sau',lambda *_:self.writing_list(level,traditional,offset+48,query)))
    def write_character(self,ch,back):
        from main import button,label,card
        if not is_hanzi(ch):return
        body=self.page('Luyện viết · '+ch,back,active='practice')
        # Do not let the ScrollView steal finger drawing gestures; scrollbar still scrolls.
        for widget in self.shell.walk():
            if isinstance(widget,ScrollView):widget.scroll_type=['bars'];widget.bar_width=dp(12)
        body.add_widget(label('Vuốt thanh cuộn bên phải để xem các nút dưới bảng.',12))
        info=STROKES.get(ch);status=label('',15)
        matches=[self.word_index.words[k][1] for k in self.word_index.search(ch)[:12]]
        exact=next((w for w in matches if ch in (w['hanzi'],w.get('traditional'))),None)
        if exact:body.add_widget(label(f'{ch} · {exact["pinyin"]} · {exact["meaning"]}',19))
        pad=StrokePad(ch);body.add_widget(status);body.add_widget(pad)
        def refresh():
            status.text=(f'Bộ thủ: {info[0]} · Nét {pad.step+1}/{len(info[1])} (chấm đỏ là điểm bắt đầu)' if pad.mode=='steps' else 'Đồ theo hình chữ' if pad.mode=='trace' else 'Tự viết không có mẫu')
        def mode(name):pad.mode=name;pad.clear();refresh()
        if info:
            row=BoxLayout(size_hint_y=None,height=dp(52),spacing=dp(6))
            def step(d):pad.step=max(0,min(len(info[1])-1,pad.step+d));pad.mode='steps';pad.redraw();refresh()
            row.add_widget(button('Nét trước',lambda *_:step(-1)));row.add_widget(button('Nét tiếp',lambda *_:step(1),True));body.add_widget(row)
        row=BoxLayout(size_hint_y=None,height=dp(52),spacing=dp(6));row.add_widget(button('Đồ chữ',lambda *_:mode('trace')));row.add_widget(button('Tự viết',lambda *_:mode('free')));body.add_widget(row)
        row=BoxLayout(size_hint_y=None,height=dp(52),spacing=dp(6));row.add_widget(button('Hoàn tác',lambda *_:pad.undo()));row.add_widget(button('Xóa bảng',lambda *_:pad.clear()));body.add_widget(row)
        body.add_widget(button('Nghe chữ',lambda *_:self.safe_tts(ch)))
        def done(*_):
            if not pad.ink:self.message('Chưa viết','Hãy viết trên bảng trước.');return
            c=self.study.setdefault('writing_counts',{});c[ch]=c.get(ch,0)+1;self.persist_study();pad.clear();self.message('Đã lưu','Đã ghi nhận một lượt tự luyện. Không chấm đúng sai nét viết.')
        body.add_widget(button('Đánh dấu đã luyện',done,True));refresh()

    def clear_recording(self):
        timer=getattr(self,'_record_timeout',None)
        if timer:timer.cancel();self._record_timeout=None
        bridge=getattr(self,'_record_bridge',None)
        if bridge:
            try:bridge.clear()
            except Exception:pass
        self._recording=False
    def _audio_bridge(self):
        if platform!='android':raise RuntimeError('Ghi âm chỉ hỗ trợ Android.')
        from jnius import autoclass
        if not self._record_bridge:self._record_bridge=autoclass('vn.hoctiengtrung.PracticeAudio')
        return self._record_bridge,autoclass('org.kivy.android.PythonActivity').mActivity
    def show_tones(self,*_):
        from main import button,label,card
        body=self.page('Luyện thanh điệu',self.open_pronunciation,'Nghe mẫu, ghi âm và tự so sánh.',active='practice')
        for t in range(1,5):
            c=card();c.add_widget(label(TONE_LABELS[t],18));c.add_widget(ToneCurve(t));c.add_widget(button('Luyện thanh '+str(t),lambda _,n=t:self.tone_practice(n),True));body.add_widget(c)
        body.add_widget(label('Thanh nhẹ không có đường cao độ cố định. Thanh 3 trong câu có thể biến điệu.',13))
        body.add_widget(button('Kiểm tra nghe nhận biết 4 thanh',lambda *_:self.start_tone_quiz(),True))
    def tone_practice(self,tone,index=0):
        from main import button,label,card
        rows=[r for r in TONES if r[3]==tone];han,py,vi,_=rows[index]
        body=self.page(TONE_LABELS[tone],self.show_tones,active='practice');c=card();c.add_widget(label(han,54));c.add_widget(label(py+' · '+vi,23));c.add_widget(ToneCurve(tone));body.add_widget(c)
        status=label('Chưa có bản ghi · tối đa 20 giây',14);body.add_widget(status)
        def model(*_):
            if self._recording:return
            if self._record_bridge:self._record_bridge.stopPlayer()
            self.play_answer(han,.75)
        sample=button('Nghe mẫu chậm',model,True);body.add_widget(sample)
        def end(*_):
            if not self._recording:return
            self._recording=False
            if self._record_timeout:self._record_timeout.cancel();self._record_timeout=None
            try:
                error=str(self._record_bridge.finish());status.text=error or 'Đã ghi âm. Hãy nghe lại và so sánh.';replay.disabled=bool(error)
            except Exception as e:status.text=str(e);replay.disabled=True
            rec.text='Ghi âm lại';sample.disabled=False
        def start(*_):
            if self._recording:end();return
            try:
                bridge,activity=self._audio_bridge()
                from android.permissions import Permission,check_permission,request_permissions
                if not check_permission(Permission.RECORD_AUDIO):request_permissions([Permission.RECORD_AUDIO]);status.text='Cấp quyền micro rồi bấm ghi âm lại.';return
                if self.speech:self.speech.stop()
                error=str(bridge.start(activity))
                if error:status.text=error;return
                self._recording=True;status.text='Đang ghi âm…';rec.text='Dừng ghi âm';sample.disabled=True;replay.disabled=True;self._record_timeout=Clock.schedule_once(end,20)
            except Exception as e:status.text=str(e)
        def play(*_):
            try:
                if self.speech:self.speech.stop()
                error=str(self._record_bridge.play());status.text=error or 'Đang phát bản ghi của bạn.'
            except Exception as e:status.text=str(e)
        rec=button('Ghi âm',start,True);body.add_widget(rec);replay=button('Nghe giọng của tôi',play);replay.disabled=True;body.add_widget(replay)
        body.add_widget(button('Âm tiếp theo',lambda *_:self.tone_practice(tone,(index+1)%len(rows))))
        body.add_widget(label('Đường cao độ chỉ minh họa thanh mẫu. Ứng dụng không đo F0 hoặc chấm phát âm tự động. Bản ghi tạm được xóa khi rời màn hình.',13))
    def start_tone_quiz(self):
        if platform!='android':self.message('Cần Android','Bài nhận biết thanh điệu cần giọng đọc TTS tiếng Trung.');return
        self._tone_items=random.sample(TONES,8);self._tone_pos=0;self._tone_score=0;self.tone_question()
    def tone_question(self):
        from main import button,label,card
        han,py,vi,t=self._tone_items[self._tone_pos];body=self.page('Nghe nhận biết thanh',self.show_tones,f'Câu {self._tone_pos+1}/8',active='practice')
        body.add_widget(button('Nghe âm',lambda *_:self.play_answer(han,.85),True));locked=[False];c=card();body.add_widget(c)
        def choose(n):
            if locked[0]:return
            locked[0]=True;ok=n==t;self._tone_score+=int(ok);self.log_skill('tones',ok);self.persist_study();c.clear_widgets();c.add_widget(label(('Đúng! ' if ok else 'Chưa đúng. ')+f'{han} · {py} · {TONE_LABELS[t]}',18));c.add_widget(ToneCurve(t));c.add_widget(button('Tiếp theo',lambda *_:self.next_tone(),True))
        for n in range(1,5):c.add_widget(button(TONE_LABELS[n],lambda _,v=n:choose(v)))
    def next_tone(self):
        from main import label,button
        self._tone_pos+=1
        if self._tone_pos<len(self._tone_items):self.tone_question();return
        body=self.page('Kết quả nhận biết thanh',self.show_tones,active='practice');body.add_widget(label(f'{self._tone_score}/8 câu đúng',30));body.add_widget(button('Luyện lại',lambda *_:self.start_tone_quiz(),True))

    def show_exam(self,*_):
        from main import button,label
        body=self.page('Thi luyện HSK',self.show_home,'Đề tự tạo từ kho HSK. Không phải đề thi chính thức.',active='practice')
        body.add_widget(label('HSK1–2: 20 câu / 15 phút. HSK3 trở lên: 25 câu / 20 phút. Nghe, đọc và xếp câu (từ HSK3). Không quy đổi điểm chính thức.',14))
        if self._exam:
            body.add_widget(button('Tiếp tục đề đang làm · '+self._exam['level'],lambda *_:self.render_exam(),True));body.add_widget(button('Bỏ đề đang làm',lambda *_:self.discard_exam()));return
        for level in self.word_index.by_level:
            if level!='other':body.add_widget(button('Bắt đầu '+level,lambda _,l=level:self.start_exam(l),True))
        body.add_widget(button('Lịch sử kết quả',lambda *_:self.show_exam_history()))
    def discard_exam(self):
        self._exam=None;self.show_exam()
    def start_exam(self,level):
        try:qs=make_exam(self.word_index,level)
        except ValueError as e:self.message('Thiếu dữ liệu',str(e));return
        if platform!='android':self.message('Cần Android','Đề có phần nghe sử dụng Android TTS.');return
        self._exam={'level':level,'questions':qs,'answers':{},'choices':{},'position':0,'deadline':time.monotonic()+(900 if len(qs)==20 else 1200)};self.render_exam()
    def render_exam(self):
        from main import button,label,card
        e=self._exam
        if not e:return self.show_exam()
        if time.monotonic()>=e['deadline']:return self.finish_exam()
        qs=e['questions'];i=e['position'];q=qs[i];section={'reading':'Đọc','listening':'Nghe','writing':'Xếp câu'}[q['section']]
        body=self.page('Thi luyện '+e['level'],self.show_exam,f'Câu {i+1}/{len(qs)} · {section}',active='practice')
        self._exam_view=label('',16);body.add_widget(self._exam_view)
        if q['section']=='listening':body.add_widget(button('Nghe câu hỏi',lambda *_:self.play_answer(q['audioText']),True));body.add_widget(label('Chọn nghĩa đúng của câu vừa nghe.',16))
        else:body.add_widget(label(q['question'],22))
        if q['type']=='multiple_choice':
            buttons=[]
            def pick(v):
                e['answers'][i]=v
                for b,o in buttons:b.text=('✓ ' if o==v else '')+o
            for opt in q['options']:
                b=button(('✓ ' if e['answers'].get(i)==opt else '')+opt,lambda _,o=opt:pick(o));buttons.append((b,opt));body.add_widget(b)
        else:
            selected=e['choices'].setdefault(i,[]);preview=label('',20);body.add_widget(preview);bank=GridLayout(cols=3,spacing=dp(5),size_hint_y=None);bank.bind(minimum_height=bank.setter('height'));body.add_widget(bank)
            def update():
                text=''.join(q['tokens'][j] for j in selected);preview.text=text or 'Chưa xếp câu';e['answers'][i]=text if len(selected)==len(q['tokens']) else '';bank.clear_widgets()
                for j,tok in enumerate(q['tokens']):
                    b=button(tok,lambda _,n=j:choose(n));b.disabled=j in selected;bank.add_widget(b)
            def choose(j):
                if j not in selected:selected.append(j);update()
            def reset(*_):selected.clear();update()
            body.add_widget(button('Xóa lựa chọn',reset));update()
        row=BoxLayout(size_hint_y=None,height=dp(52),spacing=dp(6))
        def move(d):e['position']=max(0,min(len(qs)-1,i+d));self.render_exam()
        b=button('Câu trước',lambda *_:move(-1));b.disabled=i==0;row.add_widget(b);b=button('Câu sau',lambda *_:move(1),True);b.disabled=i==len(qs)-1;row.add_widget(b);body.add_widget(row)
        body.add_widget(button('Danh sách câu',lambda *_:self.exam_question_list()))
        body.add_widget(button('Nộp bài',lambda *_:self.confirm_exam(),True))
        self._exam_timer=Clock.schedule_interval(self.exam_tick,1);self.exam_tick()
    def exam_tick(self,*_):
        e=self._exam
        if not e or self._exam_view is None:return False
        remaining=max(0,int(e['deadline']-time.monotonic()+.999));answered=sum(bool(v) for v in e['answers'].values());self._exam_view.text=f'{remaining//60:02d}:{remaining%60:02d} · Đã trả lời {answered}/{len(e["questions"])}'
        if remaining==0:self.finish_exam();return False
    def exam_question_list(self):
        from main import button,label
        e=self._exam
        if not e:return self.show_exam()
        body=self.page('Danh sách câu',self.render_exam,active='practice');self._exam_view=label('',16);body.add_widget(self._exam_view)
        grid=GridLayout(cols=4,spacing=dp(6),size_hint_y=None);grid.bind(minimum_height=grid.setter('height'));body.add_widget(grid)
        def jump(i):e['position']=i;self.render_exam()
        for i,q in enumerate(e['questions']):grid.add_widget(button(f'{i+1}'+(' ✓' if e['answers'].get(i) else ''),lambda _,n=i:jump(n)))
        self._exam_timer=Clock.schedule_interval(self.exam_tick,1);self.exam_tick()
    def confirm_exam(self):
        from main import button,label
        c=BoxLayout(orientation='vertical',spacing=dp(8));c.add_widget(label('Nộp bài và xem đáp án? Các câu chưa trả lời tính sai.'));c.add_widget(button('Nộp bài',lambda *_:self.finish_exam(),True));c.add_widget(button('Tiếp tục làm',lambda *_:self.dismiss()));self.show_popup('Xác nhận',c)
    def finish_exam(self):
        from main import button,label,card
        e=self._exam
        if not e:return
        self._exam=None
        if self.popup:self.dismiss()
        sections,results=grade_exam(e['questions'],e['answers']);save_exam(self.study,e['level'],results);self.persist_study()
        body=self.page('Kết quả '+e['level'],self.show_exam,active='practice');body.add_widget(label(f'{sum(results)}/{len(results)} · {round(100*sum(results)/len(results))}%',33));body.add_widget(label('Điểm luyện tập nội bộ, không phải điểm thi HSK chính thức.',13))
        for k,v in sections.items():body.add_widget(label(f'{ {"listening":"Nghe","reading":"Đọc","writing":"Xếp câu"}[k] }: {v["correct"]}/{v["total"]}',18))
        for i,(q,ok) in enumerate(zip(e['questions'],results)):
            if ok:continue
            c=card();c.add_widget(label(f'Câu {i+1} · '+q['question'],17));c.add_widget(label('Bạn trả lời: '+(e['answers'].get(i) or '(Bỏ trống)'),14));c.add_widget(label('Đáp án: '+q['answer'],16));
            if q.get('audioText'):c.add_widget(button('Nghe câu mẫu',lambda _,a=q['audioText']:self.play_answer(a)))
            body.add_widget(c)
        body.add_widget(button('Làm đề khác',lambda *_:self.show_exam(),True))
    def show_exam_history(self):
        from main import label,card
        body=self.page('Lịch sử thi luyện',self.show_exam,active='practice')
        h=self.study.get('exam_history',[])
        if not h:body.add_widget(label('Chưa có kết quả thi luyện.'))
        for r in reversed(h):
            c=card();c.add_widget(label(f'{r["level"]} · {r["date"]}',18));c.add_widget(label(f'{r["correct"]}/{r["total"]} câu đúng',15));body.add_widget(c)
