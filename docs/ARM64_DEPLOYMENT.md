# Triển khai trên hai máy Linux ARM64

Dùng một mạng riêng chung cho hai máy. TinyRegressor có runbook trong repository này. CNN cần thêm adapter, dữ liệu và bộ cấu hình triển khai riêng.

| Máy | Vai trò triển khai | Cổng riêng mặc định |
|---|---|---|
| A | SN, SWOP, SL-A, ML client A, dữ liệu A | SN 18000, SL-A 19001, SWOP 19200 |
| B | SL-B, ML client B, dữ liệu B | SL-B 19002 |

Chuẩn bị hai máy Linux ARM64, hai địa chỉ IPv4 riêng có thể định tuyến qua lại, tài nguyên đủ cho OCI images và đầu vào của job. Trên cả hai máy, chạy `uname -m`, `docker version` và `docker compose version`. Xem [cài Docker](install-docker.md). Dùng Docker Engine cục bộ và kiểm tra RAM, dung lượng đĩa, cổng đang sử dụng và quyền đọc/ghi thư mục gắn trước khi chạy.

## TinyRegressor

1. Tạo một profile và bộ cấu hình chung theo [runbook TinyRegressor](multi-host.md). Điền địa chỉ thật của mạng riêng vào các giá trị `HOST_A_IP` và `HOST_B_IP`. Cùng một job phải dùng cùng danh tính bộ cấu hình ở A và B.
2. Chuẩn bị các images Linux ARM64 và chạy bước kiểm tra trước khi khởi động trên mỗi máy. Giới hạn cổng dịch vụ cho hai máy trong mạng riêng.
3. Khởi động SN trên A. Khi SN sẵn sàng, khởi động SL-A và SL-B theo máy tương ứng. Kiểm tra rằng cả hai nút đã đăng ký đúng phiên.
4. Khởi động hai client. Sau khi cả hai báo sẵn sàng, khởi động controller trên A. Theo dõi trạng thái bằng lệnh `status.sh` và `logs.sh` trong runbook.
5. Thu nhật ký vòng, ACK, biên nhận và checkpoint của cả hai client. Dùng lệnh `stop.sh` theo đúng job được cấu hình.

## CNN NIDS

Topology tương tự, nhưng CNN cần bộ triển khai riêng với Compose từng máy, OCI images, adapter tương thích, checkpoint khởi tạo chung, dữ liệu và lịch phân bổ của từng client. Dùng trình tự khởi động đi cùng bộ triển khai CNN. [Hướng dẫn CNN](https://github.com/TheAnh-05-UIT/nids-ml-pipeline/blob/main/docs/OPENSWARM_INTEGRATION.md)

Thiết bị IoT ARM64 là đích triển khai. Thực nghiệm CNN được đo trên hai EC2 ARM64. Kết quả đó mô tả môi trường EC2; hiệu năng trên board vật lý cần phép đo riêng.
