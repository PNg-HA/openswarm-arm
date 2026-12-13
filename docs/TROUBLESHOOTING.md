# Xử lý lỗi

Bắt đầu từ lệnh đầu tiên bị lỗi trong thư mục kết quả. File JSON trong `logs/` ghi lệnh, mã thoát và thời gian. Đọc cả `.stdout` và `.stderr` cùng tên để xác định bước gặp lỗi.

| Triệu chứng | Việc cần kiểm tra |
|---|---|
| Docker không phản hồi | Chạy `docker version` và kiểm tra phần Server. Kiểm Docker context đang dùng |
| Image thiếu hoặc sai kiến trúc | Đối chiếu digest và nền tảng `linux/arm64`. Trên Windows AMD64, kiểm Docker Desktop chạy Linux containers và có khả năng giả lập ARM64 |
| Thư mục kết quả đã có | Chọn thư mục mới theo [Quickstart](QUICKSTART.md). Giữ lần chạy cũ để đọc log |
| SN hoặc SL chưa sẵn sàng | Xem log và health của dịch vụ. Đối chiếu epoch, danh sách tham gia và mã job |
| Không kết nối được giữa hai máy | Kiểm IP riêng, cổng đã gắn, định tuyến và quyền truy cập theo [hướng dẫn ARM64](ARM64_DEPLOYMENT.md) |
| Sai mô hình hoặc checksum | Kiểm checkpoint khởi tạo, mô tả mô hình và thứ tự tensor ở cả hai phía |
| Vòng bị timeout hoặc thiếu biên nhận | Đọc nhật ký và điểm đồng bộ SN, trạng thái SL và biên nhận client trước khi quyết định chạy lại |
| Hai client nhận trọng số khác nhau | Đối chiếu checksum cùng phiên bản và tính lại phép tổng hợp từ cập nhật của từng client |

Dừng đúng project theo [vận hành một máy](LOCAL_DEPLOYMENT.md) hoặc [runbook hai máy](multi-host.md).
