# Kiểm tra một thay đổi

Từ root OpenSwarm dùng Python 3.11. Trên Windows, `BASH_BIN` có thể trỏ đến Git Bash nếu bài kiểm tra cần Bash. Kiểm tra cấu hình Compose cần CLI Docker Compose. Chạy demo container cần Docker Engine và quyền sử dụng OCI images đã ghim.

```bash
python3 -B tests/check_repository.py
python3 -B -m unittest discover -s tests -v
python3 -B tests/validate_compose.py
```

`OPENSWARM_TEST_EVIDENCE` cho phép đưa kết quả kiểm tra ra một thư mục do bạn chọn. Trên Windows, có thể thay `python3` bằng `py -3.11`.

Kiểm tra hai máy ngoại tuyến cần thư mục đã cấp quyền chứa `swop/profile.py`. Từ root OpenSwarm dùng Bash:

```bash
read -r -p 'Thư mục cha của package swop: ' SWOP_SOURCE
python3 -B multihost/tests/run_offline.py --swop-source "$SWOP_SOURCE"
```

Runner hai máy trả exit code khác 0 nếu còn bài bị bỏ qua. Kiểm tra cấu hình và kiểm thử ngoại tuyến xác minh quy tắc đóng gói, bố trí và định dạng. Để kiểm chứng trao đổi trọng số thực tế trên một máy, chạy [demo Docker](QUICKSTART.md) rồi xem log xác nhận và kết quả tính lại Weighted FedAvg.
