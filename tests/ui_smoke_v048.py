"""Optional Kivy smoke test; requires Kivy/display. Not executed by unittest."""
import sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from kivy.clock import Clock
from main import ChineseApp
from study_plus import make_exam
from study_plus_ui import StrokePad

with tempfile.TemporaryDirectory() as root:
    class SmokeApp(ChineseApp):
        @property
        def user_data_dir(self):return root
    app=SmokeApp();errors=[]
    def smoke(dt):
        try:
            app.show_statistics();app.show_writing();app.writing_list('HSK1');app.write_character('中',app.show_writing)
            assert any(isinstance(w,StrokePad) for w in app.shell.walk())
            app.show_tones();app.tone_practice(1);app.dialogue_menu();app.show_exam()
            qs=make_exam(app.word_index,'HSK1');app._exam={'level':'HSK1','questions':qs,'answers':{0:qs[0]['answer']},'choices':{},'position':0,'deadline':time.monotonic()+900}
            app.render_exam();app.exam_question_list();app.finish_exam();assert app.study['exam_history'][-1]['correct']==1
            app.show_exam_history();app.show_home()
        except Exception as e:errors.append(e)
        finally:app.stop()
    Clock.schedule_once(smoke,1);app.run()
    if errors:raise errors[0]
print('V0.48 UI smoke passed')
