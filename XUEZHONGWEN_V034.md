# xuezhongwen v0.3.4

- Đổi tên ứng dụng hiển thị trên Android từ Hoc Tieng Trung sang **xuezhongwen**.
- Thêm logo chữ **忍** màu kem trên nền đỏ làm icon Android (`assets/app_icon.png`).
- Đổi tên trên trang chủ và tiêu đề phần từ vựng; avatar ở trang chủ dùng icon mới.
- Giữ nguyên package ID `vn.tuhoc.hoctiengtrung` để người dùng có thể cập nhật app cũ (nếu ký cùng chứng chỉ).
- Giữ nguyên hệ thống từ vựng, ngữ pháp, luyện tập, ôn tập, dữ liệu và GitHub Actions.
- Version tăng lên 0.3.4 để tránh cài đè với version cũ cùng mã phiên bản.

## Build
Upload source vào GitHub, chạy GitHub Actions: Build Android APK. File thành phẩm trong Artifacts `xuezhongwen-APK`.

**Ghi chú:** Chưa kiểm thử APK chạy trên Android; nếu chứng chỉ ký khác bản cũ, cần dùng keystore cũ hoặc sao lưu dữ liệu trước khi gỡ app.
