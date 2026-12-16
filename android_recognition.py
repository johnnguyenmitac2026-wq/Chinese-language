"""Android STT bridge. Poll state instead of receiving Java callbacks on a Python thread."""
from kivy.utils import platform

class MandarinRecognizer:
    def __init__(self):
        self.android = platform == 'android'
        self.bridge = None
        self.activity = None
        if self.android:
            from jnius import autoclass
            self.activity = autoclass('org.kivy.android.PythonActivity').mActivity
            self.bridge = autoclass('vn.hoctiengtrung.RecognitionBridge')

    def start(self):
        if not self.android:
            return False
        from android.permissions import Permission, check_permission, request_permissions
        if not check_permission(Permission.RECORD_AUDIO):
            request_permissions([Permission.RECORD_AUDIO])
            return False
        self.bridge.start(self.activity)
        return True

    def poll(self):
        if not self.android:
            return 'unsupported', ''
        # status 0 idle, 1 listening, 2 success, 3 error
        status = self.bridge.getStatus()
        if status == 2:
            return 'result', str(self.bridge.getResult() or '')
        if status == 3:
            return 'error', str(self.bridge.getError() or '')
        return 'listening' if status == 1 else 'idle', ''

    def cancel(self):
        if self.android:
            self.bridge.cancel(self.activity)
