# Kiến trúc OpenSwarm

```mermaid
flowchart LR
    C["SWOP · điều phối"] --> N["SN · peer, epoch và barrier"]
    C --> A["SL-A"]
    C --> B["SL-B"]
    X["ML-A"] <-->|"trọng số"| A
    Y["ML-B"] <-->|"trọng số"| B
    A <-->|"local/global"| B
    A -->|"ACK"| N
    B -->|"ACK"| N
    X -->|"receipt"| C
    Y -->|"receipt"| C
```

SN đăng ký peer và theo dõi heartbeat. SWOP mở vòng với roster và epoch dự kiến rồi theo dõi barrier. Mỗi ML client đọc dữ liệu cục bộ, huấn luyện từ base model, nộp contribution gồm trọng số và số mẫu thực dùng. SL leader tính Weighted FedAvg. SL gửi global cho client, báo ACK vào SN khi đạt điều kiện và chuyển trạng thái committed theo barrier của SN. SWOP còn kiểm cả completion receipt của client trước khi tiến vòng.

Hai máy IoT là kiến trúc mục tiêu. Host A chứa SN, SWOP, SL-A và ML-A; Host B chứa SL-B và ML-B. Cấu hình nghiên cứu được đo trên hai EC2 ARM64. [Triển khai hai host](ARM64_DEPLOYMENT.md)

Khi SN hoặc SL đổi epoch do restart, checkpoint trên đĩa không khôi phục coordination state trong RAM. Vận hành trong mạng riêng, với một controller và peer đáng tin. [Protocol](PROTOCOL.md)
