# xuezhongwen v0.3.7 — Phát âm & Luyện nghe

## Phát âm

Chọn ô **Phát âm** → chọn một trong hai chế độ → chọn cấp độ ngữ pháp:

1. **Nhìn tiếng Việt → Nói tiếng Trung**: màn hình hiển thị **chỉ nghĩa tiếng Việt** trước khi nói. Người học nhấn micro và nói câu tiếng Trung. Chữ Hán và Pinyin được ẩn mặc định; chỉ xuất hiện khi nhấn **Hiện chữ Hán / Pinyin**. Có thể ẩn lại bằng cùng nút.
2. **Nghe tiếng Trung → Nói lại**: màn hình không hiện câu Hán/Pinyin mặc định. Người học nhấn **Nghe câu tiếng Trung** để nghe qua Android TTS rồi nhấn micro nói lại. Nút **Hiện/Ẩn chữ Hán / Pinyin** dùng khi cần gợi ý, đồng thời hiện nghĩa tiếng Việt ở chế độ này.

Kết quả nhận dạng tiếng Trung thông qua Android SpeechRecognizer. Điểm khớp chữ Hán tính bằng so sánh văn bản; **không phải điểm đo thanh điệu, trọng âm hay chất lượng phát âm thực tế**. Microphone chỉ bật khi người dùng bấm nút; app không lưu bản ghi âm. Android có thể xử lý giọng nói qua dịch vụ của thiết bị và có thể cần Internet.

Nếu lần đầu chưa cấp quyền micro, nhấn nút ghi âm, cấp quyền rồi nhấn lại.

## Luyện nghe

Ô **Luyện nghe** gồm bốn chế độ: chọn nghĩa, điền chữ Hán, xếp câu và nghe hiểu. Chọn chế độ → chọn cấp HSK → nghe tiếng Trung (TTS) → trả lời → xem đáp án, Pinyin, nghĩa tiếng Việt. Mỗi lượt tối đa 10 câu, mỗi câu đúng 10 điểm.

**Nguồn bài tập:** ví dụ trong bộ ngữ pháp đang nhập và dữ liệu từ vựng hiện có. Để có nhiều bài nghe tự nhiên hơn, bổ sung thêm ví dụ vào Excel/JSON như trước. TTS không thay thế các bản ghi hội thoại nhiều người. Ở phiên bản này, "nghe hiểu" dùng các câu ngắn chọn nghĩa, chưa phải bài nghe hội thoại dài.

Các câu sai của hai tính năng đều được lưu trong tiến độ và xuất hiện trong **Ôn tập thông minh**, có nút ôn riêng theo dạng bài. Tiến độ cũ được giữ theo ID dữ liệu.

## Windows 11 và Android

Windows: chạy `python main.py` với `requirements-desktop.txt` để kiểm tra bố cục, dữ liệu và các câu hỏi. Micro và Android TTS sẽ báo chỉ hỗ trợ Android. 

Android: build APK từ source; quyền `RECORD_AUDIO` được khai báo và xin khi người dùng nhấn micro. Thiết bị phải có dịch vụ nhận dạng tiếng Trung và bộ giọng tiếng Trung cho TTS. Thử trên điện thoại thật vì chưa có Android SDK hoặc máy thử nghiệm ở môi trường tạo bản này.

## APK nhẹ

Dùng Android TTS và nhận dạng giọng nói hệ thống. Không kèm MP3, video hay model nhận dạng AI trong APK. Video YouTube WebView và các chức năng từ vựng/ngữ pháp từ v0.3.6 được giữ nguyên.

## Những giới hạn cần biết

- Chưa có chấm thanh điệu chuyên dụng.
- Chưa tự động phát audio chất lượng cao từ server / MP3 / hội thoại nhiều người.
- Cần test thực tế quyền micro, bộ nhận dạng, xử lý âm thanh và bố cục Android.
- Câu sai khi luyện nói và nghe được lưu ở phần ôn tập chung, với nút ôn theo từng kiểu; không nên dùng bài kiểm tra ngữ pháp để ôn câu nói.
