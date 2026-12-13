# Kiểm thử

Từ root OpenSwarm dùng Python 3.11 và Bash. Trên Windows đặt `BASH_BIN` tới Git Bash. Kiểm tra cấu hình Compose cần CLI, chạy container cần Docker Engine. Có thể chỉ định `OPENSWARM_TEST_EVIDENCE` để lưu log vào thư mục riêng.

```bash
python3 -B tests/check_repository.py
python3 -B -m unittest discover -s tests -v
python3 -B multihost/tests/run_offline.py --swop-source "$SWOP_SOURCE"
python3 -B tests/validate_compose.py
```

`SWOP_SOURCE` là thư mục nguồn đã được duyệt chứa `swop/profile.py`. Unit tests có thể dùng package qua `PYTHONPATH`. Runner multi-host trả khác 0 nếu còn skip. Compose config và fixture offline kiểm manifest và contract. Chứng cứ chạy hai host cần runtime native riêng.
