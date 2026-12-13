# Xử lý lỗi

| Triệu chứng | Kiểm tra |
|---|---|
| Docker Engine unavailable | Chạy `docker version`, kiểm daemon và context; Compose config có thể vẫn chạy |
| Sai kiến trúc | Kiểm host aarch64 và Linux ARM64 OCI digest |
| Connection refused hoặc trùng port | Kiểm private interface, published ports và listeners |
| Sai peer hoặc epoch | Đối chiếu SN health, roster, heartbeat và callback từng peer |
| Sai tensor/model hash | Đối chiếu bootstrap, descriptor, dtype và tensor order |
| Timeout, stale round hoặc thiếu receipt | Đọc SN barrier, SL pending/committed và controller journal trước khi retry |
| Global diverges | So digest của cả hai client và replay FedAvg |

Xem log và dừng đúng job theo [một host](single-host.md) hoặc [hai host](multi-host.md).
