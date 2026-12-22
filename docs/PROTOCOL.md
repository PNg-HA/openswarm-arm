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

| Endpoint | Trách nhiệm | Xác thực |
|---|---|---|
| SN `GET /health` | Nhận diện dịch vụ, phiên bản API và epoch | Không |
| SN `POST /v1/peers` | Đăng ký nút, trả `X-Peer-Token` cho nút đó | Không |
| SN `GET /v1/peers`, `GET /v1/peers/{peer_id}` | Đọc danh sách và trạng thái hiện diện của các nút | Không |
| SN `POST /v1/peers/{peer_id}/heartbeat` | Gia hạn thời gian hiện diện | `X-Peer-Token` |
| SN `POST /v1/rounds`, `GET /v1/rounds/current`, `GET /v1/rounds/{round_id}` | Mở vòng và đọc trạng thái vòng | Không |
| SN `POST /v1/rounds/{round_id}/ready` | Nhận ACK của SL cho điểm đồng bộ | `X-Peer-Token` |
| SN `POST /v1/rounds/{round_id}/abort` | Hủy vòng đang chờ | Không |
| SL `GET /v1/ml/session`, `POST /v1/ml/updates` | Kiểm tra trọng số gốc và gửi cập nhật cục bộ | Không |
| SL `GET /v1/ml/global/{round_id}`, `POST /v1/ml/applied` | Tải trọng số chung và xác nhận đã áp dụng | Không |
| SL `POST /v1/ml/peer-updates` | Nhận cập nhật cục bộ do SL khác chuyển tới | Không |
| SL `POST /v1/ml/global` | Nhận trọng số chung do SL leader chuyển tới | Không |
| SWOP `POST /v1/controller/receipts` | Nhận biên nhận CNN gắn với nút, vòng, checksum và số mẫu đã dùng | Không |

Mọi endpoint chạy HTTP không mã hóa. Xem [mô hình bảo mật](#mô-hình-bảo-mật).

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
    P->>Q: Chuyển cập nhật của nút A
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

## Mô hình bảo mật

Cấu hình mẫu giả định mọi máy trong mạng riêng đều đáng tin. Các image hiện tại không có TLS, và hầu hết endpoint ghi không yêu cầu xác thực. Chỉ `heartbeat` và `ready` của SN kiểm tra `X-Peer-Token`, và token này đi qua HTTP dạng văn bản thường.

Một máy khác trong cùng mạng có thể:

| Hành động | Endpoint | Hậu quả |
|---|---|---|
| Hủy vòng đang chạy | SN `POST /v1/rounds/{round_id}/abort` | SWOP dừng job với `SN_ROUND_ABORTED` |
| Đăng ký trước tên của một nút thật | SN `POST /v1/peers` | Nút thật nhận `409 peer_exists` và không tham gia được |
| Gửi cập nhật giả trước nút thật | SL `POST /v1/ml/peer-updates` | Cập nhật giả được nhận trước. Cập nhật thật bị từ chối với `CONFLICTING_UPDATE`, nên trọng số chung bị sai hoặc vòng bị chặn |
| Gửi biên nhận giả trước client thật | SWOP `POST /v1/controller/receipts` | Biên nhận thật bị từ chối với `CONFLICTING_RECEIPT`. SWOP đối chiếu checksum với SL nên không nhận sai mô hình, nhưng job dừng |

Checksum SHA-256 trong IUTFW giúp phát hiện dữ liệu bị hỏng. Nó không chứng minh ai là bên gửi.

Cho tới khi image có xác thực và TLS:

- Chỉ mở các cổng SN, SL và SWOP cho đúng địa chỉ của máy còn lại. Docker publish cổng sẽ bỏ qua UFW, nên đặt quy tắc trong chain `DOCKER-USER` (xem [cài Docker](install-docker.md)).
- Khi hai máy đi qua mạng không tin cậy, nối chúng bằng một đường hầm mã hóa như WireGuard và dùng địa chỉ của đường hầm cho `HOST_A_IP` và `HOST_B_IP`.
- Không chuyển tiếp các cổng này ra Internet.