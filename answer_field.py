"""Use the Android system editor for keyboard composition in exercise answers."""
from kivy.clock import Clock
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.utils import platform


class AndroidAnswerField(BoxLayout):
    text = StringProperty('')

    def __init__(self, hint_text, multiline, **kwargs):
        from main import button
        from jnius import autoclass
        super().__init__(**kwargs)
        self.editor = autoclass('vn.hoctiengtrung.AnswerEditor')()
        self.activity = autoclass('org.kivy.android.PythonActivity').mActivity
        self.hint = hint_text
        self.multiline = multiline
        self.control = button(hint_text, self.open_editor)
        self.control.size_hint_y = 1
        self.add_widget(self.control)
        self.bind(text=self.refresh)
        self.pending = None

    def refresh(self, _, value):
        self.control.text = value or self.hint

    def open_editor(self, *_):
        if self.pending is None:
            self.editor.open(self.activity, self.hint, self.text, self.multiline)
            self.pending = Clock.schedule_interval(self.collect, 0.1)

    def collect(self, _):
        if not self.editor.isFinished():
            return
        if self.editor.wasAccepted():
            self.text = str(self.editor.getAnswer())
        self.pending = None
        return False


def answer_field(**kwargs):
    if platform == 'android':
        kwargs.pop('font_name', None)
        kwargs.pop('font_size', None)
        return AndroidAnswerField(**kwargs)
    return TextInput(**kwargs)
