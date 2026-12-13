# Triển khai trên hai máy Linux ARM64

Kiểm `uname -m`, `docker version` và `docker compose version` trên cả hai máy. Dùng [hướng dẫn cài Docker](install-docker.md) nếu máy chưa có runtime. Chuẩn bị OCI image đúng manifest, dung lượng theo bundle, hai đường IP riêng và firewall chỉ cho nguồn private cần thiết.

```mermaid
flowchart LR
 subgraph A["Host A · HOST_A_PRIVATE_IP"]
  S["SN"] --> C["SWOP"]
  M["ML-A · dataset A"] --- P["SL-A"]
 end
 subgraph B["Host B · HOST_B_PRIVATE_IP"]
  Q["SL-B"] --- O["ML-B · dataset B"]
 end
 P <-->|"mạng riêng"| Q
 Q --> S
```

Host A dùng các cổng mẫu 18000, 19001 và 19200. Host B dùng 19002. Đặt IP riêng vào `HOST_A_IP` và `HOST_B_IP`. [Runbook hai host](multi-host.md) hướng dẫn import, kiểm tra và khởi động profile TinyRegressor. Khởi động SN trên A, kiểm epoch và health, rồi khởi động SL-A và SL-B. Sau khi xác minh danh sách peer, khởi động hai client. Đợi cả hai client sẵn sàng rồi mới khởi động controller trên A. Thu checkpoint, log, ACK và receipt, rồi dừng đúng job.

Hai EC2 ARM64 là môi trường đã đo cho CNN của nghiên cứu. Để chạy CNN trên hai host cần bootstrap, dữ liệu, adapter và cấu hình native được cung cấp riêng. Bài thử CNN trên một máy dùng dữ liệu tổng hợp và OCI images phù hợp. Xem [hướng dẫn CNN](https://github.com/TheAnh-05-UIT/nids-ml-pipeline/blob/main/docs/OPENSWARM_INTEGRATION.md).
