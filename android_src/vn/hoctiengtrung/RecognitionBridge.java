package vn.hoctiengtrung;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Build;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.os.Bundle;
import android.util.Log;
import java.util.ArrayList;

/** Android speech recognition; Python only polls primitive/string fields. */
public final class RecognitionBridge {
    private static SpeechRecognizer recognizer;
    private static volatile int status = 0; // 0 idle, 1 listening, 2 result, 3 error
    private static volatile String result = "";
    private static volatile String error = "";
    private static int epoch = 0;
    private RecognitionBridge() {}

    public static int getStatus() { return status; }
    public static String getResult() { return result; }
    public static String getError() { return error; }

    public static void start(final Activity activity) {
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override public void run() {
                destroy();
                status = 0; result = ""; error = "";
                if (Build.VERSION.SDK_INT >= 23 &&
                    activity.checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
                    error = "Chưa cấp quyền microphone"; status = 3; return;
                }
                if (!SpeechRecognizer.isRecognitionAvailable(activity)) {
                    error = "Thiết bị chưa có dịch vụ nhận dạng giọng nói"; status = 3; return;
                }
                try {
                    final int current = ++epoch;
                    recognizer = SpeechRecognizer.createSpeechRecognizer(activity);
                    recognizer.setRecognitionListener(new RecognitionListener() {
                        @Override public void onReadyForSpeech(Bundle b) {}
                        @Override public void onBeginningOfSpeech() {}
                        @Override public void onRmsChanged(float r) {}
                        @Override public void onBufferReceived(byte[] b) {}
                        @Override public void onEndOfSpeech() {}
                        @Override public void onPartialResults(Bundle b) {}
                        @Override public void onEvent(int type, Bundle b) {}
                        @Override public void onError(int code) {
                            if (current != epoch) return;
                            error = "Nhận dạng chưa thành công (mã " + code + "). Hãy thử nói lại.";
                            status = 3;
                            ++epoch;
                            destroyRecognizerOnly();
                        }
                        @Override public void onResults(Bundle b) {
                            if (current != epoch) return;
                            ArrayList<String> texts = b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                            result = (texts != null && !texts.isEmpty()) ? texts.get(0) : "";
                            if (result.isEmpty()) {
                                error = "Không nghe rõ lời nói"; status = 3;
                            } else { status = 2; }
                            ++epoch;
                            destroyRecognizerOnly();
                        }
                    });
                    Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
                    intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
                    intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "zh-CN");
                    intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, "zh-CN");
                    intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
                    status = 1;
                    recognizer.startListening(intent);
                } catch (Throwable e) {
                    Log.e("XuezhongwenSTT", "start failed", e);
                    error = "Không khởi động được microphone"; status = 3;
                    destroyRecognizerOnly();
                }
            }
        });
    }

    private static void destroyRecognizerOnly() {
        if (recognizer != null) {
            try { recognizer.destroy(); } catch (Throwable e) { Log.w("XuezhongwenSTT", "destroy failed", e); }
            recognizer = null;
        }
    }
    private static void destroy() { ++epoch; destroyRecognizerOnly(); }
    public static void cancel(final Activity activity) {
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override public void run() { destroy(); status = 0; result = ""; error = ""; }
        });
    }
}
