# Cấu hình

Launcher trong [Chạy nhanh](QUICKSTART.md) tự tạo cấu hình. Khi chạy từng bước theo [runbook một máy](single-host.md), sao chép [mẫu .env](../.env.example) thành `.env` tại root và dùng `RUN_ID` mới. Chỉ đặt `EXCLUSIVE_OWNER_ACK=true` khi một controller duy nhất có quyền mở vòng. Các giá trị trong bảng dành cho TinyRegressor.

| Biến | Kiểu hoặc giá trị mẫu | Ý nghĩa |
|---|---|---|
| `RUN_ID` | Chuỗi trống, yêu cầu `YYYYMMDDtHHMMSSz-xxxxxxxx` | Job mới, 8 ký tự hex ở cuối |
| `EXCLUSIVE_OWNER_ACK` | Boolean dạng chuỗi, bắt buộc `true` | Một controller giữ quyền mở vòng |
| `IMAGE_NAMESPACE`, `*_VERSION` | `24520115`, `v0.1.0-arm64` | Namespace và tags mẫu |
| `SN_PORT`, `SL_PORT`, `CONTROLLER_PORT` | Số nguyên 8000, 9000, 9200 | Port nội bộ |
| `ROUNDS`, `SAMPLES_A`, `SAMPLES_B` | Số nguyên 2, 16, 32 | Số vòng và số mẫu thử |
| `DATA_SEED_A`, `DATA_SEED_B` | Số nguyên 100, 200 | Seed dữ liệu |
| `EPOCHS`, `BATCH_SIZE`, `LEARNING_RATE` | 2, 16, 0.05 | Thiết lập optimizer cho mẫu |
| `STARTUP_TIMEOUT`, `ROUND_TIMEOUT` | 600 giây mỗi biến | Giới hạn thời gian chờ khởi động và một vòng |

Hai máy dùng [profile mẫu](../multihost/profile.template.json) và [env A](../multihost/env.host-a.example), [env B](../multihost/env.host-b.example). Công cụ nhập cấu hình sinh thông số riêng từng máy từ bộ cấu hình đã xác minh. Cần mã bộ cấu hình, mã lần chạy, thư mục job và hai IP riêng. Xem [runbook](multi-host.md) để kiểm cổng, thư mục gắn và log trước khi chạy.
