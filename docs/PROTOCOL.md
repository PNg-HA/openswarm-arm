# Giao thức một training round

Khi theo dõi một round, kiểm tra đúng job và SN epoch trước khi so sánh round ID, phiên bản model và checksum. Các giá trị này xác định cập nhật thuộc phiên nào và được tính từ trọng số gốc nào. Các API bên dưới dùng trong mạng riêng.

| Khái niệm | Ý nghĩa |
|---|---|
| Session | Trạng thái làm việc của một SL gắn với job, danh sách nút, mô hình và phiên SN |
| Epoch của SN | Danh tính phiên của dịch vụ, dùng để tách trạng thái mới với trạng thái cũ. Epoch huấn luyện ML là một lượt đi qua dữ liệu huấn luyện |
| Round ID | Số thứ tự vòng phối hợp giữa các nút |
| Model version | Phiên bản trọng số. Mỗi vòng kiểm tra phiên bản gốc trước khi nhận cập nhật |
| Contribution | Trọng số mô hình cục bộ và số mẫu thực dùng, gắn với nút và vòng gửi |
| Checksum | Giá trị băm để kiểm tra các bên có đang xử lý cùng nội dung trọng số |
| IUTFW | Định dạng trao đổi trọng số gồm metadata và khối tensor float32 little-endian theo tên, thứ tự và kích thước đã thống nhất |
| ACK | Xác nhận của SL gửi tới SN |
| Completion receipt | Biên nhận hoàn thành từ client gửi cho bộ điều phối, gắn với vòng và trọng số đã áp dụng |
| Barrier | Điểm đồng bộ do SN theo dõi. SWOP còn kiểm các biên nhận theo cấu hình trước khi tiến vòng |

## API theo thành phần

| Endpoint | Trách nhiệm |
|---|---|
| SN `GET /health` | Nhận diện dịch vụ, phiên bản API và epoch |
| SN `POST /v1/peers`, `POST /v1/peers/{peer_id}/heartbeat` | Đăng ký nút và gia hạn thời gian hiện diện với `X-Peer-Token` |
| SN `POST /v1/rounds`, `GET /v1/rounds/current` | Mở vòng và đọc trạng thái vòng |
| SL `GET /v1/ml/session`, `POST /v1/ml/updates` | Kiểm tra trọng số gốc và gửi cập nhật cục bộ |
| SL `GET /v1/ml/global/{round_id}`, `POST /v1/ml/applied` | Tải trọng số chung và xác nhận đã áp dụng |
| SN `POST /v1/rounds/{round_id}/ready` | Nhận ACK của SL cho điểm đồng bộ |
| SWOP `POST /v1/controller/receipts` | Nhận biên nhận CNN gắn với nút, vòng, checksum và số mẫu đã dùng |

```mermaid
sequenceDiagram
    participant C as SWOP
    participant N as SN
    participant A as ML client A
    participant P as SL-A · leader vòng này
    participant Q as SL-B
    participant B as ML client B
    C->>N: Mở vòng cho danh sách tham gia
    A->>P: Trọng số cục bộ và số mẫu
    B->>Q: Trọng số cục bộ và số mẫu
    Q->>P: Chuyển cập nhật của nút B
    P->>P: Tổng hợp Weighted FedAvg
    P->>Q: Phân phối trọng số chung
    A->>P: Lấy trọng số và xác nhận áp dụng
    B->>Q: Lấy trọng số và xác nhận áp dụng
    P->>N: ACK
    Q->>N: ACK
    A->>C: Biên nhận hoàn thành
    B->>C: Biên nhận hoàn thành
    C->>N: Kiểm tra điểm đồng bộ
```

Khi đọc IUTFW, chương trình kiểm metadata của mô hình, thứ tự tensor, kiểu, kích thước, phiên bản gốc, epoch, bên tạo và checksum. Cập nhật thiếu, cũ hoặc xung đột bị chặn. Một số yêu cầu hỗ trợ idempotency, tức là gửi lại cùng nội dung theo quy tắc của endpoint vẫn giữ cùng kết quả. Nếu một yêu cầu ghi trả lỗi khiến bạn chưa biết thay đổi đã được ghi nhận hay chưa, đối chiếu nhật ký và trạng thái phiên trước khi gửi lại. [Tích hợp mô hình](CLIENT_INTEGRATION.md)
