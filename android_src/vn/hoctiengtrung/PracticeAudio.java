package vn.hoctiengtrung;

import android.app.Activity;
import android.media.MediaRecorder;
import android.media.MediaPlayer;
import java.io.File;

/** One private temporary clip; all methods called on Kivy's Python thread. */
public final class PracticeAudio {
    private static MediaRecorder recorder;
    private static MediaPlayer player;
    private static File file;
    private static long started;
    private PracticeAudio() {}
    public static synchronized String start(Activity caller) {
        clear();
        try {
            file = new File(caller.getCacheDir(), "tone-practice.m4a");
            recorder = new MediaRecorder();
            recorder.setAudioSource(MediaRecorder.AudioSource.MIC);
            recorder.setOutputFormat(MediaRecorder.OutputFormat.MPEG_4);
            recorder.setAudioEncoder(MediaRecorder.AudioEncoder.AAC);
            recorder.setOutputFile(file.getAbsolutePath());
            recorder.prepare(); recorder.start(); started=android.os.SystemClock.elapsedRealtime();
            return "";
        } catch (Exception e) { clear(); return "Không ghi âm được: " + e.getClass().getSimpleName(); }
    }
    public static synchronized String finish() {
        if (recorder == null) return "Chưa bắt đầu ghi âm.";
        boolean ok = true;
        try { recorder.stop(); } catch (Exception e) { ok=false; }
        finally { try { recorder.release(); } catch (Exception ignored) {} recorder=null; }
        if (!ok || file == null || file.length()==0 || android.os.SystemClock.elapsedRealtime()-started<500) {
            clear(); return "Bản ghi quá ngắn hoặc không hợp lệ.";
        }
        return "";
    }
    public static synchronized String play() {
        if (recorder != null || file == null || !file.exists()) return "Chưa có bản ghi để nghe.";
        stopPlayer();
        try { player=new MediaPlayer();player.setDataSource(file.getAbsolutePath());player.prepare();player.start();return ""; }
        catch (Exception e) { stopPlayer();return "Không phát được bản ghi."; }
    }
    public static synchronized void stopPlayer() { if(player!=null){try{player.release();}catch(Exception ignored){}player=null;} }
    public static synchronized void clear() {
        if(recorder!=null){try{recorder.stop();}catch(Exception ignored){}try{recorder.release();}catch(Exception ignored){}recorder=null;}
        stopPlayer(); if(file!=null){file.delete();file=null;}
    }
}
