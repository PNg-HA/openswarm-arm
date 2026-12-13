# Giao thức một vòng huấn luyện

| Endpoint | Trách nhiệm |
|---|---|
| SN `GET /health` | Service, API version và epoch |
| SN `POST /v1/peers`, `POST /v1/peers/{peer_id}/heartbeat` | Đăng ký và giữ lease bằng `X-Peer-Token` |
| SN `POST /v1/rounds`, `GET /v1/rounds/current` | Mở và đọc trạng thái vòng |
| SL `GET /v1/ml/session`, `POST /v1/ml/updates` | Kiểm base và nhận local payload |
| SL `GET /v1/ml/global/{round_id}`, `POST /v1/ml/applied` | Lấy global và xác nhận đã áp dụng |
| SN `POST /v1/rounds/{round_id}/ready` | ACK của SL cho barrier |
| SWOP `POST /v1/controller/receipts` | Receipt của CNN client gắn peer, round, digest và exposure |

```mermaid
sequenceDiagram
    participant C as SWOP
    participant N as SN
    participant P as SL leader
    participant Q as SL peer
    participant M as Các ML clients
    C->>N: Mở vòng cho roster
    M->>P: Nộp local contribution qua SL sở hữu
    Q->>P: Gửi contribution của peer
    P->>P: Weighted FedAvg theo số mẫu thực
    P->>Q: Phân phối global
    P-->>M: Client lấy global qua SL sở hữu
    M->>P: Xác nhận áp dụng qua SL sở hữu
    P->>N: ACK
    Q->>N: ACK
    M->>C: Completion receipts
    C->>N: Kiểm barrier trước vòng tiếp theo
```

IUTFW chứa metadata có giới hạn và các khối float32 little-endian. Kiểm descriptor, thứ tự tên, shape, dtype, base version, epoch, producer và checksum. SWOP chỉ tiến vòng khi barrier và receipts khớp với model đã committed. Contribution thiếu, stale hoặc xung đột bị chặn. Replay giống hệt có tính idempotent trong phạm vi đã xác minh. Khi request ghi trả lỗi mơ hồ, đối chiếu journal và trạng thái thay vì tự gửi lại mutation.
