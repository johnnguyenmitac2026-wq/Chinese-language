package vn.hoctiengtrung;

import android.app.Activity;
import android.app.Dialog;
import android.content.DialogInterface;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.net.Uri;
import android.util.Log;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import java.util.HashMap;
import java.util.Map;
import java.util.regex.Pattern;

/** YouTube embedded player inside an Android Dialog over the Kivy activity.
 * Video never ships in the APK. Uses the system WebView, not a new video library.
 */
public final class YouTubeWebViewBridge {
    private static final String TAG = "XuezhongwenYouTube";
    private static final Pattern VIDEO_ID = Pattern.compile("[A-Za-z0-9_-]{11}");
    private static Dialog dialog;
    private static WebView player;
    private static WebChromeClient.CustomViewCallback customCallback;
    private static View customView;
    private static FrameLayout fullScreenHost;

    private YouTubeWebViewBridge() {}

    private static int dp(Activity a, int n) {
        return (int)(n * a.getResources().getDisplayMetrics().density + 0.5f);
    }

    /** Called from Python: accepts only a validated YouTube 11-character video ID. */
    public static void open(final Activity activity, final String id) {
        if (activity == null || id == null || !VIDEO_ID.matcher(id).matches()) return;
        activity.runOnUiThread(new Runnable() {
            @Override public void run() {
                try {
                    closeOnUiThread();
                    final Dialog d = new Dialog(activity);
                    d.requestWindowFeature(Window.FEATURE_NO_TITLE);
                    LinearLayout layout = new LinearLayout(activity);
                    layout.setOrientation(LinearLayout.VERTICAL);
                    layout.setBackgroundColor(Color.rgb(252, 248, 245));

                    LinearLayout toolbar = new LinearLayout(activity);
                    toolbar.setGravity(Gravity.CENTER_VERTICAL);
                    toolbar.setPadding(dp(activity, 16), dp(activity, 7), dp(activity, 12), dp(activity, 7));
                    TextView title = new TextView(activity);
                    title.setText("Video bài giảng · xuezhongwen");
                    title.setTextSize(17);
                    title.setTypeface(null, Typeface.BOLD);
                    title.setTextColor(Color.rgb(67, 25, 33));
                    toolbar.addView(title, new LinearLayout.LayoutParams(0, dp(activity, 52), 1));
                    Button close = new Button(activity);
                    close.setText("Đóng ✕");
                    close.setAllCaps(false);
                    close.setTextColor(Color.rgb(183, 26, 49));
                    toolbar.addView(close);
                    layout.addView(toolbar, new LinearLayout.LayoutParams(-1, -2));

                    // Overlay remains inside this app. WebView itself uses Android's system component.
                    FrameLayout videoContainer = new FrameLayout(activity);
                    WebView web = new WebView(activity);
                    web.setBackgroundColor(Color.BLACK);
                    WebSettings settings = web.getSettings();
                    settings.setJavaScriptEnabled(true); // Required for YouTube embed player.
                    settings.setDomStorageEnabled(true);
                    settings.setMediaPlaybackRequiresUserGesture(true);
                    settings.setAllowFileAccess(false);
                    settings.setAllowContentAccess(false);
                    settings.setJavaScriptCanOpenWindowsAutomatically(false);
                    web.setWebViewClient(new WebViewClient() {
                        @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                            Uri uri = request.getUrl();
                            // Don't convert clicks on YouTube branding into an in-app web browser.
                            if ("www.youtube.com".equals(uri.getHost()) && uri.getPath() != null && uri.getPath().startsWith("/embed/")) return false;
                            try { activity.startActivity(new Intent(Intent.ACTION_VIEW, uri)); }
                            catch (Exception ex) { Log.w(TAG, "Could not open related link", ex); }
                            return true;
                        }
                        @Override public boolean shouldOverrideUrlLoading(WebView view, String url) {
                            if (url.startsWith("https://www.youtube.com/embed/")) return false;
                            try { activity.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url))); }
                            catch (Exception ex) { Log.w(TAG, "Could not open related link", ex); }
                            return true;
                        }
                    });
                    fullScreenHost = videoContainer;
                    web.setWebChromeClient(new WebChromeClient() {
                        @Override public void onShowCustomView(View view, CustomViewCallback callback) {
                            if (customView != null) { callback.onCustomViewHidden(); return; }
                            customView = view;
                            customCallback = callback;
                            web.setVisibility(View.GONE);
                            videoContainer.addView(view, new FrameLayout.LayoutParams(-1, -1));
                        }
                        @Override public void onHideCustomView() {
                            leaveFullscreen();
                        }
                    });
                    videoContainer.addView(web, new FrameLayout.LayoutParams(-1, -1));
                    layout.addView(videoContainer, new LinearLayout.LayoutParams(-1, 0, 1));
                    TextView note = new TextView(activity);
                    note.setText("Cần kết nối mạng. Một số video không cho phép phát nhúng.");
                    note.setTextSize(12);
                    note.setTextColor(Color.rgb(113, 95, 98));
                    note.setGravity(Gravity.CENTER);
                    note.setPadding(dp(activity, 10), dp(activity, 8), dp(activity, 10), dp(activity, 12));
                    layout.addView(note);
                    d.setContentView(layout);
                    d.setCancelable(true);
                    d.setOnDismissListener(new DialogInterface.OnDismissListener() {
                        @Override public void onDismiss(DialogInterface ignored) { dispose(); }
                    });
                    close.setOnClickListener(new View.OnClickListener() {
                        @Override public void onClick(View ignored) { d.dismiss(); }
                    });
                    dialog = d;
                    player = web;
                    d.show();
                    Window w = d.getWindow();
                    if (w != null) {
                        w.setLayout(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT);
                        w.setBackgroundDrawableResource(android.R.color.transparent);
                    }
                    Map<String, String> headers = new HashMap<>();
                    // YouTube's embedded player requires HTTP Referer client identification.
                    headers.put("Referer", "https://" + activity.getPackageName());
                    web.loadUrl("https://www.youtube.com/embed/" + id + "?playsinline=1&autoplay=0", headers);
                } catch (Throwable err) {
                    Log.e(TAG, "Failed to show YouTube WebView", err);
                    closeOnUiThread();
                    Toast.makeText(activity, "Không thể mở trình phát. Hãy kiểm tra Android System WebView.", Toast.LENGTH_LONG).show();
                }
            }
        });
    }

    public static void close(final Activity activity) {
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override public void run() { closeOnUiThread(); }
        });
    }

    private static void leaveFullscreen() {
        if (customView != null) {
            if (customView.getParent() instanceof ViewGroup) ((ViewGroup)customView.getParent()).removeView(customView);
            customView = null;
        }
        if (player != null) player.setVisibility(View.VISIBLE);
        if (customCallback != null) {
            WebChromeClient.CustomViewCallback cb = customCallback;
            customCallback = null;
            try { cb.onCustomViewHidden(); } catch (Throwable ignored) {}
        }
    }

    private static void closeOnUiThread() {
        if (dialog != null) {
            Dialog old = dialog;
            dialog = null;
            try { old.dismiss(); } catch (Throwable ignored) {}
        }
        dispose();
    }

    private static void dispose() {
        leaveFullscreen();
        fullScreenHost = null;
        if (player != null) {
            WebView old = player;
            player = null;
            try {
                old.stopLoading();
                old.loadUrl("about:blank");
                if (old.getParent() instanceof ViewGroup) ((ViewGroup)old.getParent()).removeView(old);
                old.destroy();
            } catch (Throwable e) { Log.w(TAG, "WebView dispose failed", e); }
        }
    }
}
