# Chạy OpenSwarm lần đầu

Bài thử dùng **TinyRegressor**, một mô hình hồi quy nhỏ với dữ liệu tổng hợp. Sau hai vòng, công cụ kiểm tra trọng số chung của hai client và tính lại Weighted FedAvg. Bạn cần Git, Python 3.11, Docker Engine chạy Linux containers và Docker Compose v2.24 trở lên. Cần quyền tải hoặc nạp sẵn [bốn OCI images ARM64 đúng phiên bản](../config/image-manifest.json). Chạy `docker version` phải thấy phần **Server**.

## Windows AMD64 với Docker Desktop

Mở **PowerShell** tại thư mục muốn lưu mã. Bật Linux containers và hỗ trợ chạy image `linux/arm64` qua giả lập.

```powershell
git --version
py -3.11 --version
docker version
docker compose version
git clone https://github.com/TheAnh-05-UIT/openswarm.git
Set-Location openswarm
$RunDir = Join-Path (Resolve-Path ..).Path ("smoke-output-" + [guid]::NewGuid().ToString("N"))
py -3.11 -B scripts/docker_smoke.py --output $RunDir --pull-missing
```

## Linux ARM64 native

Mở **Bash** tại thư mục muốn lưu mã. Cài [Docker Engine và Compose](install-docker.md), rồi dùng Docker context cục bộ. `uname -m` cần báo `aarch64` trên máy ARM64.

```bash
uname -m
git --version
python3.11 --version
docker version
docker compose version
git clone https://github.com/TheAnh-05-UIT/openswarm.git
cd openswarm
run_dir="$(cd .. && pwd)/smoke-output-$(python3.11 -c 'import uuid; print(uuid.uuid4().hex)')"
python3.11 -B scripts/docker_smoke.py --output "$run_dir" --pull-missing
```

Nếu đã có checkout, vào root OpenSwarm và chạy từ dòng đặt đường dẫn kết quả. Cờ `--pull-missing` tải image còn thiếu theo digest đã ghim. Bỏ cờ khi images đã có và bạn muốn chạy ngoại tuyến. Launcher tạo project mới, khai báo cấu hình cần thiết, chờ dịch vụ sẵn sàng và chạy trong mạng Docker nội bộ.

## Kiểm tra kết quả và chạy lại

- Mở `result.json` trong thư mục kết quả. Một bài thử đạt yêu cầu có `status: PASS`, `rounds: 2` và `running_containers_after: 0`.
- Xem `logs/verify.stdout` để đối chiếu hai vòng và bốn biên nhận hoàn thành. Xem `logs/verify-fedavg.stdout` để biết sai số khi tính lại kết quả tổng hợp.
- Launcher dừng container thuộc project của lần chạy và giữ thư mục kết quả. Nếu launcher bị gián đoạn, dùng tên project và Compose arguments đã ghi trong các JSON lệnh ở `logs/` để kiểm tra và dừng đúng project. Xem [vận hành một máy](LOCAL_DEPLOYMENT.md).
- Tạo lại đường dẫn kết quả bằng dòng gán biến trước mỗi lần chạy. Nếu lỗi xảy ra trước khi có `result.json`, mở `logs/` và kiểm lệnh bị lỗi. [Xử lý lỗi](TROUBLESHOOTING.md)

Khi đã hiểu bài thử, xem [tích hợp mô hình](CLIENT_INTEGRATION.md) để chạy CNN, hoặc [triển khai hai máy Linux ARM64](ARM64_DEPLOYMENT.md).
