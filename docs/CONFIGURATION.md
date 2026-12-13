# Cấu hình

Dùng [mẫu .env một host](../.env.example) tại root. Giá trị trong mẫu là tham số bài thử TinyRegressor.

| Biến | Kiểu hoặc giá trị mẫu | Ý nghĩa |
|---|---|---|
| `RUN_ID` | Chuỗi trống, yêu cầu `YYYYMMDDtHHMMSSz-xxxxxxxx` | Job mới, 8 ký tự hex ở cuối |
| `EXCLUSIVE_OWNER_ACK` | Boolean dạng chuỗi, bắt buộc `true` | Một controller giữ quyền mở vòng |
| `IMAGE_NAMESPACE`, `*_VERSION` | `24520115`, `v0.1.0-arm64` | Namespace và tags mẫu |
| `SN_PORT`, `SL_PORT`, `CONTROLLER_PORT` | Số nguyên 8000, 9000, 9200 | Port nội bộ |
| `ROUNDS`, `SAMPLES_A`, `SAMPLES_B` | Số nguyên 2, 16, 32 | Số vòng và số mẫu thử |
| `DATA_SEED_A`, `DATA_SEED_B` | Số nguyên 100, 200 | Seed dữ liệu |
| `EPOCHS`, `BATCH_SIZE`, `LEARNING_RATE` | 2, 16, 0.05 | Thiết lập optimizer cho mẫu |
| `STARTUP_TIMEOUT`, `ROUND_TIMEOUT` | 600 giây mỗi biến | Deadline |

Hai host dùng [profile template](../multihost/profile.template.json) và [env A](../multihost/env.host-a.example), [env B](../multihost/env.host-b.example). Công cụ import sinh cấu hình theo host từ bundle đã xác minh. Cần bundle ID, run ID, job root và hai IP riêng. Kiểm port bind, mount và logging trong [runbook](multi-host.md).
