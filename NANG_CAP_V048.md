# XueZhongWen 0.48 — nâng cấp 0.44 đến 0.48

Từ mã nguồn 0.43, giữ nguyên package, Android API 34, NDK, workflow build và kho HSK1–5 (245 bài, 3.652 mục, 54.780 bài tập).

## V0.44 — Thống kê
- Trang chủ → Thống kê; Hồ sơ → Thống kê chi tiết. Bộ lọc 7/30 ngày, lịch hoạt động, từ đã học theo ngày, thời gian ứng dụng ở foreground, tỷ lệ đúng từng kỹ năng, mức nhớ theo HSK.
- Thời gian mở app là ước lượng (không đo sự tập trung); chỉ tính từ phiên bản này, không suy diễn số liệu cũ. Mức nhớ và lịch từ đã có được tái sử dụng. Ghi nhận kỹ năng khi nộp câu trả lời; Flashcard tự đánh giá không được tính là câu hỏi đúng/sai.
- Lưu `study_seconds`, `skill_days`, `writing_counts`, `exam_history` trong tiến độ và bản sao lưu; tương thích bản sao cũ.

## V0.45 — Hội thoại
- 18 đoạn (6 cũ + 12 mới), 3 đoạn cho mỗi Level 1–6. Chủ đề cuộc sống, công việc, nhà máy; mỗi đoạn 3–4 câu hỏi (tổng 55 câu). Mức độ chỉ là phân nhóm học, không phải chứng nhận theo danh sách HSK chính thức.
- Chọn tốc độ 0.5/0.75/1/1.25/1.5x, hiện/ẩn lời thoại trước khi trả lời, bản dịch cho 12 đoạn mới. Giữ câu hỏi và ID cũ. 1 giọng đọc Android TTS; tốc độ thực tế tùy engine. Có thể offline nếu cài dữ liệu giọng Trung offline.

## V0.46 — Luyện viết
- Trang chủ → Luyện viết, chọn chữ cơ bản hoặc chữ trong bộ HSK; tìm chữ, đổi giản thể/phồn thể, phân trang. Cũng có nút luyện viết từ chi tiết từ điển.
- 16 chữ cơ bản có đường nét hướng dẫn tự biên soạn (không phải bộ dữ liệu nét chuẩn hình học): 一 二 三 十 人 大 小 中 口 日 木 上 下 山 田 土. Chấm đỏ đánh dấu điểm bắt đầu, nút nét trước/nét tiếp.
- Tất cả chữ còn lại trong kho dùng hình chữ từ font sẵn có để đồ hoặc tự viết. Hoàn tác, xóa bảng, nghe chữ, tự đánh dấu đã luyện. Không nhận dạng chữ viết tay, không tự chấm thứ tự nét. Cuộn bằng thanh bên phải để không xung đột với thao tác viết.

## V0.47 — Thanh điệu
- Trang chủ → Thanh điệu hoặc Phát âm → Luyện 4 thanh điệu. 16 âm mẫu, đường cao độ minh họa (không phải đo cao độ âm thanh), nghe mẫu, ghi âm tối đa 20 giây và nghe lại, 8 câu nghe nhận biết thanh.
- Micro dùng Android MediaRecorder, một file tạm riêng trong cache, xóa khi rời màn hình, chuyển nền hoặc ghi lại. Cần quyền micro. Không gửi bản ghi đi. Không đo F0 hay chấm điểm thanh điệu từ bản ghi; nhận biết thanh được chấm theo lựa chọn.
- Thanh 3 minh họa khi đọc riêng; thanh nhẹ không có cao độ cố định. TTS phụ thuộc thiết bị.

## V0.48 — Thi luyện HSK
- Đề ngẫu nhiên từ kho ví dụ/bài tập có sẵn. HSK1–2: 20 câu/15 phút (10 nghe, 10 đọc). HSK3–5: 25 câu/20 phút (10 nghe, 10 đọc, 5 xếp câu). Khi có kho từ HSK6, có thể tạo đề luyện tương tự nếu đủ câu.
- Chuyển câu, xem câu đã trả lời, nộp bài, tính câu bỏ trống là sai, tự nộp khi hết giờ ở màn hình thi, xem đáp án sai và điểm theo phần. Rời màn hình có thể tiếp tục trong cùng phiên app; thời hạn vẫn chạy. Chưa lưu đề dang dở khi tắt app. Lịch sử tối đa 100 kết quả đã nộp.
- Đây là đề luyện nội bộ, không phải đề chính thức, chưa mô phỏng trọn cấu trúc/điểm HSK. Phần nghe/đọc dùng chọn nghĩa tiếng Việt, phần viết dùng xếp câu, không chấm viết luận.

## Kiểm tra và build
```
python -m unittest discover -s tests -v
python -m compileall -q .
```
55 kiểm thử Python qua (43 cũ + 12 mới). Kiểm tra ZIP, đối chiếu dữ liệu từ vựng, ngữ pháp, workflow. Chưa chạy giao diện Kivy hoặc build APK, chưa xác minh Java bridge trên thiết bị. Build với GitHub Actions như 0.43. Sao lưu tiến độ trước khi cài, dùng cùng chữ ký để cài đè; không gỡ app trước khi sao lưu. Không ghi đè dữ liệu từ vựng người dùng. Bộ từ cá nhân nhập và cài đặt vẫn ngoài phạm vi sao lưu tiến độ, như 0.43.
