"""Safe YouTube link parsing and external browser/YouTube app launching."""
from urllib.parse import urlsplit, parse_qs
import re

_ALLOWED_HOSTS = {'youtube.com', 'www.youtube.com', 'm.youtube.com', 'youtu.be', 'www.youtu.be', 'music.youtube.com'}


def youtube_url(value):
    """Return a validated HTTPS YouTube video URL, or an empty string."""
    if not isinstance(value, str) or len(value) > 2048:
        return ''
    value = value.strip()
    try:
        p = urlsplit(value)
        if p.scheme != 'https' or p.hostname not in _ALLOWED_HOSTS:
            return ''
        if p.username or p.password or p.port not in (None, 443):
            return ''
        if p.hostname in ('youtu.be', 'www.youtu.be'):
            if not p.path.strip('/'):
                return ''
        elif not (p.path == '/watch' and 'v=' in ('&'+p.query) or p.path.startswith(('/shorts/', '/live/', '/embed/'))):
            return ''
        return value
    except (ValueError, TypeError):
        return ''


def open_youtube(value):
    """Open the video outside this Kivy app (YouTube or a browser)."""
    link = youtube_url(value)
    if not link:
        return False
    from kivy.utils import platform
    try:
        if platform == 'android':
            from jnius import autoclass
            Intent = autoclass('android.content.Intent')
            Uri = autoclass('android.net.Uri')
            Activity = autoclass('org.kivy.android.PythonActivity')
            intent = Intent(Intent.ACTION_VIEW, Uri.parse(link))
            Activity.mActivity.startActivity(intent)
            return True
        import webbrowser
        return bool(webbrowser.open(link))
    except Exception:
        return False


def youtube_video_id(value):
    """Return validated 11-character YouTube video ID, or empty string."""
    url = youtube_url(value)
    if not url:
        return ''
    p = urlsplit(url)
    if p.hostname in ('youtu.be', 'www.youtu.be'):
        candidate = p.path.strip('/').split('/')[0]
    elif p.path == '/watch':
        candidate = parse_qs(p.query).get('v', [''])[0]
    elif p.path.startswith(('/shorts/', '/live/', '/embed/')):
        candidate = p.path.strip('/').split('/')[1]
    else:
        return ''
    return candidate if re.fullmatch(r'[a-zA-Z0-9_-]{11}', candidate) else ''
