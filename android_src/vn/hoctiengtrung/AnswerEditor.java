package vn.hoctiengtrung;

import android.app.Activity;
import android.app.AlertDialog;
import android.text.InputType;
import android.view.WindowManager;
import android.widget.EditText;

public class AnswerEditor {
    private volatile boolean finished;
    private boolean accepted;
    private String answer = "";

    public boolean isFinished() { return finished; }
    public boolean wasAccepted() { return accepted; }
    public String getAnswer() { return answer; }

    public void open(Activity activity, String hint, String initial, boolean multiline) {
        finished = false;
        accepted = false;
        activity.runOnUiThread(() -> {
            if (activity.isFinishing() || activity.isDestroyed()) {
                finished = true;
                return;
            }
            EditText field = new EditText(activity);
            field.setInputType(InputType.TYPE_CLASS_TEXT |
                    (multiline ? InputType.TYPE_TEXT_FLAG_MULTI_LINE : 0));
            field.setHint(hint);
            field.setText(initial);
            field.setSelection(field.length());
            AlertDialog dialog = new AlertDialog.Builder(activity)
                    .setTitle(hint)
                    .setView(field)
                    .setNegativeButton("Hủy", null)
                    .setPositiveButton("Xong", (d, which) -> {
                        answer = field.getText().toString();
                        accepted = true;
                    }).create();
            dialog.setOnDismissListener(d -> finished = true);
            field.requestFocus();
            dialog.getWindow().setSoftInputMode(
                    WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE |
                    WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
            dialog.show();
        });
    }
}
