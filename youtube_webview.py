"""Android System WebView bridge for playing YouTube lessons inside xuezhongwen.

Does not ship any video files or add video-player Python dependencies.
"""
from kivy.utils import platform
from youtube_links import youtube_video_id


def open_in_app(url):
    """Open YouTube video inside Android app. Returns False on unsupported platforms."""
    video_id = youtube_video_id(url)
    if not video_id or platform != 'android':
        return False
    try:
        from jnius import autoclass
        activity = autoclass('org.kivy.android.PythonActivity').mActivity
        bridge = autoclass('vn.hoctiengtrung.YouTubeWebViewBridge')
        bridge.open(activity, video_id)
        return True
    except Exception:
        import logging
        logging.exception('Failed to open in-app YouTube WebView')
        return False


def close_player():
    if platform != 'android':
        return
    try:
        from jnius import autoclass
        activity = autoclass('org.kivy.android.PythonActivity').mActivity
        autoclass('vn.hoctiengtrung.YouTubeWebViewBridge').close(activity)
    except Exception:
        import logging
        logging.exception('Failed to close in-app YouTube WebView')
