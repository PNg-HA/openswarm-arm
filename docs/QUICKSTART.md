# Chạy OpenSwarm độc lập

Dùng Linux ARM64, Git, Bash, Docker Engine và Compose v2.24+. Xem [cài Docker](install-docker.md) và [dung lượng cùng phiên bản mẫu](single-host.md). Từ thư mục cha của checkout:

```bash
git clone https://github.com/TheAnh-05-UIT/openswarm.git
cd openswarm
cp -n .env.example .env
```

Sửa `.env` tại root. Chọn `RUN_ID` mới và xác nhận `EXCLUSIVE_OWNER_ACK=true` khi chỉ có một controller. Giữ cấu hình TinyRegressor cho lần thử đầu.

```bash
bash scripts/check.sh
bash scripts/start.sh
bash scripts/logs.sh
```

Khi controller và hai client đã hoàn tất, chạy từ cùng thư mục:

```bash
bash scripts/verify.sh
bash scripts/verify-fedavg.sh
bash scripts/stop.sh
```

Kỳ vọng hai vòng, receipt của hai client mỗi vòng, global checkpoint khớp và replay FedAvg thành công. `start.sh` có thể pull image. Lưu logs trước khi dừng đúng job. Nếu cần gỡ tài nguyên, dùng [hướng dẫn gỡ theo ownership](remove-deployment.md). Đây là mẫu TinyRegressor. Cấu hình [CNN](CLIENT_INTEGRATION.md) có bộ mô hình và dữ liệu riêng.

## Smoke TinyRegressor qua Docker Desktop

Cần Python 3.11, Docker Desktop đang chạy Linux containers và hỗ trợ giả lập `linux/arm64` trên Windows AMD64. Từ root OpenSwarm, đặt `$RunDir` thành đường dẫn **chưa tồn tại** trên ổ đĩa còn dung lượng. Chạy trong PowerShell:

```powershell
docker version
docker compose version
py -3.11 -B scripts/docker_smoke.py --output $RunDir --pull-missing
```

Trên Linux có Engine cục bộ, dùng `python3.11` và giá trị output tương ứng. Launcher lấy pin từ [manifest TinyRegressor](../config/image-manifest.json), kiểm digest của image dùng cho từng service và chỉ pull image thiếu theo digest khi bật `--pull-missing`. Nó tạo cấu hình và project mới, dùng mạng nội bộ, chờ health trước khi huấn luyện, chạy hai verifier và dừng container thuộc project. Kiểm `result.json`, `logs/verify.stdout`, `logs/verify-fedavg.stdout` và `logs/running-after.stdout` dưới output. Mỗi lệnh có JSON chứa exit code. Giữ output để đọc log khi gặp lỗi. Dùng đường dẫn mới cho lần chạy tiếp.

Các wrapper ở phần Linux ARM64 yêu cầu Docker Engine cục bộ qua Unix socket. Kết quả Docker Desktop dùng giả lập và chỉ xác minh smoke trên một máy. Xem [tích hợp CNN](CLIENT_INTEGRATION.md) để chạy fixture khác.
