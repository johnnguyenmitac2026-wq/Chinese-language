# xuezhongwen 0.3.5 — Video YouTube mở ngoài ứng dụng

## Thay đổi
- Mỗi bài ngữ pháp có thể có trường tùy chọn `video_url`.
- Khi trường này chứa URL video YouTube HTTPS hợp lệ, giao diện bài học hiển thị nút **Xem bài giảng trên YouTube**.
- Android sử dụng Intent ACTION_VIEW để mở YouTube hoặc trình duyệt, không nhúng video vào APK.
- Nếu không có URL, giao diện bài học không hiển thị nút.
- Không thay đổi package Android hoặc dữ liệu tiến độ. Phiên bản tăng từ 0.3.4 lên 0.3.5.

## JSON
Trong từng object bài học (cạnh `title`, `description`), bổ sung:

```json
"video_url": "https://www.youtube.com/watch?v=VIDEO_ID"
```

`VIDEO_ID` là mã thật của video bạn chọn; đây chỉ là đường dẫn mẫu, không phải video có sẵn.

## Excel
Trong sheet `Lessons`, thêm cột `VideoURL` (đã thêm vào file `assets/Grammar.xlsx` mẫu); điền URL video cho đúng dòng bài học. Cột này không bắt buộc, Excel cũ vẫn nhập được.

## Giới hạn
- Chỉ hỗ trợ liên kết https://youtube.com, www.youtube.com, m.youtube.com, music.youtube.com hoặc https://youtu.be.
- Video ở chế độ riêng tư, video đã xóa hoặc hạn chế vùng có thể không xem được.
- Điện thoại phải có YouTube hoặc trình duyệt và kết nối mạng để xem.
- Không có video được chọn/đính kèm sẵn; bạn tự thêm liên kết vào JSON/Excel.
- Chưa build APK hoặc kiểm thử trên Android thật; mới kiểm thử logic và cú pháp Python.
