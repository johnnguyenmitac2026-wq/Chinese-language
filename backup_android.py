"""Export progress via Android's user-selected Storage Access Framework URI."""
from kivy.clock import Clock
from datetime import datetime
from threading import Thread

class BackupExporter:
    REQUEST=4813
    def __init__(self,notify):
        from android import activity
        self.notify=notify;self.pending=None;activity.bind(on_activity_result=self.on_result)
    def open(self,path):
        if self.pending is not None:return
        from android.runnable import run_on_ui_thread
        self.pending=str(path)
        @run_on_ui_thread
        def launch():
            try:
                from jnius import autoclass
                Intent=autoclass('android.content.Intent');activity=autoclass('org.kivy.android.PythonActivity').mActivity
                intent=Intent(Intent.ACTION_CREATE_DOCUMENT);intent.addCategory(Intent.CATEGORY_OPENABLE);intent.setType('application/json')
                intent.putExtra(Intent.EXTRA_TITLE,'xuezhongwen_progress_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.json')
                intent.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION);activity.startActivityForResult(intent,self.REQUEST)
            except Exception as exc:self.finish('Không mở được trình lưu: '+str(exc))
        launch()
    def finish(self,message):
        def done(dt):self.pending=None;self.notify(message)
        Clock.schedule_once(done,0)
    def on_result(self,request,result,intent):
        if request!=self.REQUEST:return
        if result!=-1 or intent is None:self.pending=None;return
        try:
            from jnius import autoclass
            uri=str(intent.getData().toString());activity=autoclass('org.kivy.android.PythonActivity').mActivity;copier=autoclass('vn.hoctiengtrung.DocumentCopy');path=self.pending
            def work():
                try:copier.exportFile(activity,path,uri);self.finish('Đã lưu bản sao tại vị trí bạn chọn.')
                except Exception as exc:self.finish('Không lưu được: '+str(exc))
            Thread(target=work,daemon=True).start()
        except Exception as exc:self.finish('Không lưu được: '+str(exc))
    def close(self):
        from android import activity
        activity.unbind(on_activity_result=self.on_result)
