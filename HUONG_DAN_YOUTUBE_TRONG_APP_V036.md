# xuezhongwen v0.3.6 — YouTube ngay trong ứng dụng

## Thay đổi
- Nút trong trang chi tiết ngữ pháp: **▶ Xem video trong ứng dụng**.
- Khi nhấn, Android mở một hộp thoại toàn màn hình nằm trong xuezhongwen, chứa Android System WebView với trình phát nhúng YouTube.
- Có nút **Đóng ✕** hoặc Back để quay lại bài học. Khi đóng WebView, video được dừng và trình phát được giải phóng.
- Sử dụng chính Android System WebView, không thêm thư viện video vào APK, không đóng gói video offline.
- Duy trì package Android `vn.tuhoc.hoctiengtrung`; đổi phiên bản thành `0.3.6`.
- Giữ phần học từ vựng, ngữ pháp, điểm, ôn tập và nguồn dữ liệu Excel/JSON.

## Cách cung cấp link video
Nhập URL YouTube vào trường `video_url` trong JSON hoặc cột `VideoURL` của sheet `Lessons` trong Excel.
Định dạng hỗ trợ:
- `https://www.youtube.com/watch?v=dQw4w9WgXcQ`
- `https://youtu.be/dQw4w9WgXcQ`
- `https://www.youtube.com/shorts/dQw4w9WgXcQ`
- `https://www.youtube.com/live/dQw4w9WgXcQ`

Không thêm URL vào bài học nào thì bài đó không hiển thị nút video.
Để bảo đảm video có thể xem: dùng video công khai cho phép **nhúng (embedding)**. Video bị giới hạn tuổi, riêng tư hoặc chặn nhúng có thể không phát được trong WebView, dù link bên ngoài vẫn mở được.

## Các file thay đổi
- `android_src/vn/hoctiengtrung/YouTubeWebViewBridge.java`: trình phát WebView trong app, nút đóng, hỗ trợ fullscreen, giải phóng WebView.
- `youtube_webview.py`: cầu nối pyjnius gọi Java từ Kivy.
- `youtube_links.py`: trích xuất và kiểm tra YouTube video ID.
- `grammar_ui.py`: đổi nút và luồng mở video trong app.
- `main.py`: dọn dẹp trình phát khi app đóng.
- `buildozer.spec`: phiên bản 0.3.6.
- `tests/test_grammar.py`: kiểm thử URL/ID YouTube.

## Build và kiểm tra
1. Cập nhật toàn bộ source ZIP lên repo (đặc biệt thư mục `android_src`).
2. GitHub Actions → Build Android APK → Run workflow.
3. Sau khi build, giải nén Artifact, kiểm tra APK và cài trên Android.
4. Nhập Excel/JSON chứa `VideoURL` của một video public cho phép nhúng.
5. Mở bài học → nhấn **Xem video trong ứng dụng** → kiểm tra Play, Back, Đóng và mở lại.
6. Cần Android System WebView hoạt động và Internet.

## Tình trạng kiểm thử
- Đã chạy unit tests Python: 20/20 đạt và kiểm tra biên dịch Python.
- **Chưa** biên dịch Java/Android SDK hoặc chạy APK thực tế trong môi trường này. Cần thử sau khi GitHub build.
- YouTube yêu cầu `Referer` đối với embed; cầu nối dùng `WebView.loadUrl()` với header `Referer` theo danh tính gói Android.
