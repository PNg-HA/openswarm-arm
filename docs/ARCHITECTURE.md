# Kiến trúc OpenSwarm

OpenSwarm tách luồng điều phối khỏi luồng trao đổi trọng số. SN quản lý thành viên và session. SWOP theo dõi training round. SL leader tổng hợp trọng số. ML client huấn luyện tại chỗ và dùng User-TF để tích hợp TensorFlow với runtime.

```mermaid
flowchart LR
    C["SWOP"] -.->|"mở và theo dõi vòng"| N["SN"]
    C -.->|"kiểm tra phiên và phiên bản"| A["SL-A"]
    C -.->|"kiểm tra phiên và phiên bản"| B["SL-B"]
    X["ML client A"] <-->|"trọng số"| A
    Y["ML client B"] <-->|"trọng số"| B
    A <-->|"cập nhật và trọng số chung"| B
    A -.->|"ACK"| N
    B -.->|"ACK"| N
    X -.->|"biên nhận"| C
    Y -.->|"biên nhận"| C
```

Mỗi client có SL của mình và chỉ đọc dữ liệu đã phân bổ cho nó. Trên hai máy, máy A đặt SN, SWOP, SL-A và ML client A. Máy B đặt SL-B và ML client B. Trên một máy, các thành phần nằm trong cùng mạng Docker. [Triển khai hai máy](ARM64_DEPLOYMENT.md)

## Từ trọng số khởi tạo đến vòng kế tiếp

1. **Chuẩn bị:** Client và SL thống nhất danh tính mô hình, định dạng tensor và checkpoint khởi tạo. SN theo dõi các nút còn kết nối qua thông báo định kỳ.
2. **Mở vòng:** SWOP yêu cầu SN mở vòng với danh sách nút tham gia. SN chỉ nhận danh sách này (`participants`). Phiên bản và checksum của mô hình gốc do từng SL giữ trong session và SWOP đối chiếu qua `GET /v1/ml/session` trước khi mở vòng.
3. **Trao đổi:** Client huấn luyện cục bộ và gửi trọng số kèm số mẫu. Trong cấu hình mẫu, leader luân phiên theo thứ tự SL-A, SL-B. Leader dùng số mẫu để tổng hợp Weighted FedAvg khi đã có đủ cập nhật.
4. **Đồng bộ:** Hai SL cung cấp cùng trọng số chung. Client kiểm tra và áp dụng mô hình. SN ghi nhận ACK của SL tại điểm đồng bộ. SWOP đối chiếu trạng thái và các biên nhận hoàn thành theo cấu hình trước khi tiến vòng.

Checkpoint lưu trọng số, còn thông tin điều phối đang chạy nằm trong RAM. Khi dịch vụ mất phiên, kiểm tra danh tính phiên và trạng thái đã xác nhận trước khi sử dụng kết quả. Phiên cũ có thể phải kết thúc và job mới cần mã phiên và thư mục kết quả riêng. Xem [giao thức và định danh](PROTOCOL.md) và [cấu hình](CONFIGURATION.md).
