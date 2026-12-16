# XueZhongWen V0.43 – tổng hợp nâng cấp V0.40–0.43

## Cài đặt và build
- Giải nén ZIP, thay mã nguồn cũ trong repository (giữ các tệp ẩn `.github`).
- `buildozer.spec`: chỉ đổi `version = 0.43`; giữ package `vn.tuhoc.hoctiengtrung`, API 34, NDK, kiến trúc, cấu hình build và quyền cũ.
- Chạy GitHub Actions **Build Android APK** như trước. Trên Android, cập nhật APK bằng cùng chữ ký ứng dụng để giữ dữ liệu. Không gỡ ứng dụng trước khi sao lưu tiến độ.
- Desktop: `python -m pip install -r requirements-desktop.txt`, `python main.py`.

## Trang chủ
Đỏ/kem, thanh điều hướng Trang chủ – Bài học – Luyện tập – Hồ sơ, mục tiêu ngày (mặc định 15 từ, chỉnh trong Hồ sơ), nút tiếp tục bài còn từ chưa nhớ, số từ đã nhớ, từ đến hạn và chuỗi ngày học. Các con số lấy từ dữ liệu đã lưu, không phải số minh họa. Một từ được tính vào mục tiêu ngày khi đã đánh giá Flashcard hoặc trả lời ít nhất một câu luyện tập. Không có nút giả cho Luyện viết, Thi thử HSK, AI; các chức năng đó chưa nằm trong V0.43.

## V0.40 Flashcard
Chọn HSK → bài; có thể học bộ yêu thích hoặc từ đến hạn. Lật thẻ để xem giản thể, phồn thể, Pinyin từ, Hán Việt, nghĩa, ví dụ và bản dịch. Phát âm bằng Android TTS. Bốn nút đánh giá mức nhớ, nút bỏ qua không tính điểm. Có nút Flashcard trong mỗi bài và chi tiết từ.

## V0.41 Từ điển
Tìm kiếm offline theo giản thể/phồn thể/Pinyin/Hán Việt/nghĩa Việt, hỗ trợ không dấu và lọc cấp độ, ưu tiên khớp chính xác, 30 kết quả mỗi trang. Chi tiết từ có ví dụ, phát âm, trạng thái ghi nhớ, yêu thích và nút luyện 5 câu. Dùng dữ liệu từ vựng ứng dụng; không phải từ điển ngoài 3.652 mục.

## V0.42 Ôn tập thông minh
Tiến độ gắn với ID từ ổn định, không thay đổi ID bài tập. Flashcard và luyện 5 câu dùng chung lịch ôn.
- Chưa nhớ hoặc trả lời sai: 10 phút.
- Hơi nhớ: 1 ngày.
- Đã nhớ hoặc hoàn thành tất cả câu của từ trong một lượt mà không sai: 1/3/7/14/30 ngày theo chuỗi thành công.
- Thành thạo: 3/7/14/30/60 ngày theo chuỗi thành công.
- Ưu tiên số lần sai, rồi hạn ôn. Mỗi lượt ôn theo menu Ôn từ vựng lấy tối đa 15 từ; có thể luyện 5 dạng hoặc Flashcard.
- Từ sai cũ có ID khớp được chuyển vào hồ sơ từ một lần, không xóa lịch sử. Điểm bài học cũ vẫn giữ nguyên; không suy diễn mức nhớ từng từ từ điểm tổng bài học.
- Từ đã nhớ trên trang chủ = mức Đã nhớ hoặc Thành thạo. Chuỗi ngày dựa trên ngày địa phương có hoạt động từ vựng ứng dụng.

## V0.43 Sao lưu
Hồ sơ → Sao lưu và khôi phục. Xuất JSON ra vị trí tự chọn trên Android thông qua Storage Access Framework (không yêu cầu quyền truy cập toàn bộ bộ nhớ). Trên desktop, nhập đường dẫn tệp mới.
- Lưu tiến độ (điểm, mức nhớ, câu sai, yêu thích, mục tiêu và lịch sử từ đã học), không bao gồm bộ từ cá nhân đã nhập, ngữ pháp nhập riêng hoặc cài đặt.
- Khôi phục **thay thế** tiến độ, có xác nhận. Kiểm tra định dạng/kiểu dữ liệu trước khi thay thế, lưu bản `progress_before_restore.json` trong dữ liệu ứng dụng để hoàn tác. Nên giữ bản xuất ngoài ứng dụng khi đổi máy/gỡ cài đặt. Giới hạn tệp sao lưu 20 MB.
- Không cần mạng cho các chức năng trên. TTS phụ thuộc bộ giọng đọc Android và dữ liệu giọng cài trên máy.

## Kiểm thử
`python -m unittest discover -s tests -v`: 43 kiểm thử, gồm 28 cũ và 15 mới.
`python -m compileall -q .`: kiểm tra cú pháp.
Khi cài Kivy trên desktop có thể chạy `python tests/ui_smoke_v043.py` và `python tests/ui_smoke.py` để kiểm tra tương tác. Chưa chạy smoke test Kivy, build APK hoặc kiểm thử SAF/TTS trên Android trong môi trường hiện tại.

Dữ liệu `assets/vocab_lessons.json` được giữ nguyên từng byte so với ZIP HSK_classes: 245 bài, 3.652 từ và 54.780 câu hỏi. Không bổ sung HSK6 trong bản này.
