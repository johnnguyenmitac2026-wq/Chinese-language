"""Warm red/cream native Kivy dashboard inspired by the supplied reference image.
All metrics are derived from actual saved study data; no fictional streaks/ranks.
"""
from kivy.metrics import dp, sp
from kivy.utils import get_color_from_hex as color
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.label import Label
from kivy.graphics import Color, RoundedRectangle

CREAM='#FCF8F5'; RED='#CB1830'; DARK_RED='#A40D25'; INK='#241D20'; MUTED='#665D61'; WHITE='#FFFFFF'

def surface(widget, bg, radius=19):
    with widget.canvas.before:
        Color(*color(bg)); rect=RoundedRectangle(radius=[dp(radius)])
    def update(*_):rect.pos=widget.pos;rect.size=widget.size
    widget.bind(pos=update,size=update);update();return widget

def txt(value,size=15,fg=INK,height=None,align='left',bold=False):
    # Chinese font already registered by main.py
    w=Label(text=str(value),font_name='StudyFont',font_size=sp(size),bold=bold,color=color(fg),
            size_hint_y=None,height=dp(height or (size*1.7)),halign=align,valign='middle',shorten=True,shorten_from='right')
    w.bind(size=lambda widget,*_:setattr(widget,'text_size',(max(1,widget.width),widget.height)))
    return w

def panel(bg=WHITE,padding=14,radius=19):
    w=BoxLayout(orientation='vertical',spacing=dp(5),padding=dp(padding),size_hint_y=None)
    w.bind(minimum_height=w.setter('height'))
    return surface(w,bg,radius)

def tap(text, action, bg=WHITE,fg=INK, height=45, size=14):
    b=Button(text=text,font_name='StudyFont',font_size=sp(size),bold=True,size_hint_y=None,height=dp(height),
             background_normal='',background_down='',background_color=(0,0,0,0),color=color(fg))
    surface(b,bg,14);b.bind(on_release=lambda *_:action());return b

def stats_cell(value,name,emoji):
    card=panel(padding=6);card.size_hint_y=1
    card.add_widget(txt(value,21,INK,32,'center'))
    card.add_widget(txt(name,10,MUTED,22,'center'))
    return card

class LogoAvatar(ButtonBehavior, Image):
    def __init__(self, action, **kwargs):
        from pathlib import Path
        super().__init__(source=str(Path(__file__).resolve().parent / 'assets' / 'app_icon.png'),
                         fit_mode='contain', **kwargs)
        self.action = action

    def on_release(self):
        self.action()


class FeatureCard(ButtonBehavior, BoxLayout):
    """Click-ready native card; no invisible button covering its labels."""
    def __init__(self, glyph, title, subtitle, action, accent, **kwargs):
        super().__init__(orientation='horizontal', spacing=dp(8),
                         padding=[dp(12), dp(10), dp(9), dp(10)],
                         size_hint_y=None, height=dp(76), **kwargs)
        surface(self, WHITE, 14)
        self.action = action
        icon_bg = BoxLayout(size_hint=(None, None), size=(dp(34), dp(40)),
                            padding=[dp(2), dp(2)], pos_hint={'center_y': .5})
        surface(icon_bg, accent[1], 12)
        icon_bg.add_widget(txt(glyph, 22, accent[0], 40, 'center', True))
        self.add_widget(icon_bg)
        texts = BoxLayout(orientation='vertical', spacing=dp(0))
        texts.add_widget(Widget())
        texts.add_widget(txt(title, 14, INK, 28, 'left', True))
        texts.add_widget(txt(subtitle, 10, MUTED, 26))
        texts.add_widget(Widget())
        self.add_widget(texts)

    def on_release(self):
        self.action()


def feature_card(icon, title, subtitle, action, accent):
    return FeatureCard(icon, title, subtitle, action, accent)

def navbar(app,active='home'):
    bar=BoxLayout(size_hint_y=None,height=dp(62),spacing=dp(3),padding=[dp(7),dp(7),dp(7),dp(9)])
    surface(bar,WHITE,0)
    actions=[('家','Trang chủ',app.show_home,'home'),('书','Bài học',app.app_vocab_levels,'lessons'),
             ('练','Luyện tập',app.open_dashboard_practice,'practice'),('我','Hồ sơ',app.show_profile,'profile')]
    for symbol,name,fn,key in actions:
        fg=RED if key==active else MUTED
        btn=tap(symbol+'\n'+name,fn,'#F9E6E9' if key==active else WHITE,fg,48,12)
        btn.size_hint_y=1
        btn.halign='center'
        bar.add_widget(btn)
    return bar

def dashboard(app):
    from vocab_study import daily_stats, next_lesson
    app.stop_recognition();app.shell.clear_widgets();app.screen='home'
    outer=BoxLayout(orientation='vertical');surface(outer,CREAM,0);app.shell.add_widget(outer)
    scroll=ScrollView(do_scroll_x=False,bar_width=dp(3));body=BoxLayout(orientation='vertical',padding=[dp(14),dp(12),dp(14),dp(16)],spacing=dp(10),size_hint_y=None)
    body.bind(minimum_height=body.setter('height'));scroll.add_widget(body);outer.add_widget(scroll)
    header=BoxLayout(size_hint_y=None,height=dp(68),spacing=dp(10))
    names=BoxLayout(orientation='vertical',spacing=dp(0));names.add_widget(txt('学中文  ·  XueZhongWen',21,RED,36,bold=True));names.add_widget(txt('Học tiếng Trung mỗi ngày',12,MUTED,25));header.add_widget(names)
    header.add_widget(LogoAvatar(app.show_profile,size_hint=(None,1),width=dp(58)));body.add_widget(header)
    stats=daily_stats(app.study,app.word_index);next_item=next_lesson(app.study,app.word_index,app.vocab_lessons)
    hero=panel(RED,18,22);hero.add_widget(txt('MỤC TIÊU HÔM NAY',13,'#FFE8E8',28,bold=True));hero.add_widget(txt(f'{stats["today"]} / {stats["goal"]} từ',30,WHITE,45,bold=True))
    track=BoxLayout(size_hint_y=None,height=dp(9));surface(track,'#E46978',5)
    fraction=min(1,stats['today']/max(1,stats['goal']));fill=Widget(size_hint_x=fraction);surface(fill,WHITE,5);track.add_widget(fill);track.add_widget(Widget(size_hint_x=1-fraction));hero.add_widget(track)
    hero.add_widget(txt('Đã luyện hoặc đánh giá thẻ hôm nay',11,'#FFE8E8',25))
    if next_item:hero.add_widget(tap('Tiếp tục '+next_item['title'],lambda:app.app_vocab_lesson(next_item['id']),WHITE,DARK_RED,48,14))
    else:hero.add_widget(tap('Bắt đầu học',app.show_vocabulary,WHITE,DARK_RED,48,14))
    body.add_widget(hero)
    row=BoxLayout(size_hint_y=None,height=dp(79),spacing=dp(7))
    for args in [(str(stats['remembered']),'Từ đã nhớ','学'),(str(stats['due']),'Cần ôn tập','练'),(str(stats['streak']),'Ngày liên tiếp','日')]:row.add_widget(stats_cell(*args))
    body.add_widget(row);body.add_widget(txt('Chức năng học tập',20,INK,38,bold=True))
    grid=GridLayout(cols=2,spacing=dp(8),size_hint_y=None,row_force_default=True,row_default_height=dp(82));grid.bind(minimum_height=grid.setter('height'))
    grid.bind(width=lambda widget,w:setattr(widget,'cols',2 if w>=dp(300) else 1))
    features=[('词','Từ vựng','HSK và bộ từ riêng',app.show_vocabulary,('#CB1830','#F9E6E9')),
              ('语','Ngữ pháp','Cấu trúc và bài tập',app.show_levels,('#2563EB','#E8F0FD')),
              ('卡','Flashcard','Lật thẻ · ghi nhớ',app.show_flashcards,('#7947B2','#F0E9FB')),
              ('听','Luyện nghe','Nghe và trả lời',app.open_listening,('#168B7D','#E5FAF3')),
              ('音','Phát âm','Nói và nhận diện',app.open_pronunciation,('#BD6A22','#FFF0DE')),
              ('话','Hội thoại','Nghe hiểu đoạn hội thoại',lambda:app.listening_levels('comprehension'),('#2563EB','#E8F0FD')),
              ('查','Từ điển','Tra cứu offline',app.show_dictionary,('#168B7D','#E5FAF3')),
              ('练','Ôn tập',f'{stats["due"]} từ đến hạn',app.show_review,('#CB1830','#F9E6E9')),
              ('存','Sao lưu','Xuất và khôi phục',app.show_backup,('#7947B2','#F0E9FB')),
              ('写','Luyện viết','Nét chữ · tự viết',app.show_writing,('#7947B2','#F0E9FB')),
              ('调','Thanh điệu','Nghe · ghi âm',app.show_tones,('#BD6A22','#FFF0DE')),
              ('考','Thi luyện HSK','Đề luyện có thời gian',app.show_exam,('#CB1830','#F9E6E9')),
              ('计','Thống kê','Lịch học · kỹ năng',app.show_statistics,('#168B7D','#E5FAF3')),
              ('我','Hồ sơ','Mục tiêu và tiến độ',app.show_profile,('#BD6A22','#FFF0DE'))]
    for f in features:grid.add_widget(feature_card(*f))
    body.add_widget(grid);outer.add_widget(navbar(app,'home'))
