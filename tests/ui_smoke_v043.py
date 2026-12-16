"""Optional graphical smoke test; run with Kivy on desktop, not part of pure unittest."""
import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from kivy.clock import Clock
from main import ChineseApp

with tempfile.TemporaryDirectory() as root:
    class SmokeApp(ChineseApp):
        @property
        def user_data_dir(self): return root
    app=SmokeApp(); errors=[]
    def tap(text):
        next(w for w in app.shell.walk() if getattr(w,'text',None)==text).dispatch('on_release')
    def smoke(dt):
        try:
            assert app.screen=='home'
            k=next(iter(app.word_index.words))
            app.start_flashcards([k],app.show_home)
            tap('Lật thẻ · Xem nghĩa');tap('Đã nhớ')
            assert app.study['word_progress'][k]['rating']==2
            app.show_dictionary(query='愛');tap('Xem từ');tap('Thêm yêu thích')
            assert k in app.study['favorites']
            app.show_word_review();app.show_backup();app.show_profile();app.show_home()
        except Exception as e:errors.append(e)
        finally:app.stop()
    Clock.schedule_once(smoke,1);app.run()
    if errors:raise errors[0]
print('V0.43 UI smoke passed')
