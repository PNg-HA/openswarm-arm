# Kết quả đã đo

Mọi số liệu dưới đây lấy từ các lần chạy thật. Số đo thô và script nằm trong
[`PNg-HA/openswarm`](https://github.com/PNg-HA/openswarm) (thư mục `bench/`) và
[`PNg-HA/openswarm-vfl`](https://github.com/PNg-HA/openswarm-vfl) (thư mục `results/`).

## Hai Orange Pi 5 Pro (2026-12-22)

`oran51` (Ubuntu 22.04) và `oran52` (Ubuntu 24.04): arm64, 8 nhân, 16 GB, cùng LAN `192.168.50.0/24`. Image v0.2.2,
chuỗi mới tạo bằng `new_chain.py`. Ví dụ digits, `ROUNDS=30`, `SYNC_EVERY=5`, 6 lần merge.

| Bước | Thời gian |
|---|---|
| `up.sh` chạy song song trên 2 board: geth peer, ra block, sentinel deploy contract, cả 2 SN trả lời qua mTLS | 57 s |
| `train.sh` chạy song song | 100 s (ML 91 s) |

| | oran51 (chủ yếu chữ số 0–4) | oran52 (chủ yếu chữ số 5–9) |
|---|---|---|
| Chỉ cục bộ, chữ số 0–4 | 0.982 | 0.649 |
| Chỉ cục bộ, chữ số 5–9 | 0.572 | 0.967 |
| Sau swarm, tất cả chữ số | 0.900 | 0.900 |
| `coef_checksum` | -9.91363234 | -9.91363234 |

- Mỗi nút giỏi ở nhóm chữ số mà dữ liệu của nó có nhiều, và kém ở nhóm kia. Sau swarm cả hai đạt 0.900 và giữ
  cùng một mô hình. Kiến thức đã đi từ nút này sang nút kia mà không chuyển dữ liệu.
- Log SL mỗi board có 0 request `http://` và khoảng 200 request `https://` tới SN của chính nó (cổng 30304) và
  tới SL của board kia (cổng 30305).
- Từ oran52, SN của oran51 từ chối client không có chứng chỉ (curl exit 56) và HTTP thường (curl exit 52).
- Lần chạy này dùng `nodeWeightage` khoảng 64, nên [phép tổng hợp thiên về phần của leader](ARCHITECTURE.md#phép-tổng-hợp)
  trong mỗi vòng. Kết quả hội tụ về cùng mô hình, nhưng không phải trung bình theo số mẫu.

## Giả lập QEMU

2 nút `linux/arm64` trên một máy (WSL2, x86-64), image v0.2.2, cùng cấu hình digits.

| | Nút 0 (chủ yếu chữ số 0–4) | Nút 1 (chủ yếu chữ số 5–9) |
|---|---|---|
| Chỉ cục bộ, chữ số 0–4 | 0.982 | 0.649 |
| Chỉ cục bộ, chữ số 5–9 | 0.572 | 0.967 |
| Sau swarm, chữ số 0–4 | 0.985 | 0.985 |
| Sau swarm, chữ số 5–9 | 0.836 | 0.836 |
| Sau swarm, tất cả chữ số | 0.911 | 0.911 |
| `coef_checksum` | -6.81352767 | -6.81352767 |
| Số lần merge | 6 | 6 |

- Trong lần chạy này SL của nút 1 enroll trước, nên SN gán cho nó index 0 và nút 0 tự dùng index 1.
- Restart SN của sentinel giữ nguyên địa chỉ contract.
- Thời gian dưới QEMU chậm hơn nhiều so với board thật. Không dùng làm số đo hiệu năng.

## Image v0.3.0 so với v0.2.2 trên Orange Pi 5 Pro và Raspberry Pi 5 (2026-12-23)

Job nhỏ nhất: digits, 2 nút trên một board, 4 vòng, SN dùng ledger bộ nhớ. Hardening giống `compose.yaml`: root chỉ
đọc, `--cap-drop ALL`, giới hạn RAM SN 512 MB, SL 1 GB, ML 2 GB. Metric lấy mỗi giây (`bench/mon.sh`).
Orange Pi 5 Pro dùng eMMC. Raspberry Pi 5 dùng thẻ microSD.

| | oran51 v0.2.2 | oran51 v0.3.0 | rpi5 v0.2.2 | rpi5 v0.3.0 |
|---|---|---|---|---|
| Import của SN khi khởi động (s, 3 lần) | 3.21–3.28 | 3.29–3.64 | 8.34–11.26 | 4.48–5.50 |
| Import của ML (s) | 3.11–3.35 | 2.80–2.89 | 7.37–10.47 | 4.08–4.85 |
| Cả job (s) | 9.47 | 9.80 | 18.96 | 15.12 |
| Accuracy cuối, cả 2 nút | 0.9185 | 0.9185 | 0.9185 | 0.9185 |
| `coef_checksum` | -0.03607117 | -0.03607117 | -0.03607117 | -0.03607117 |
| RAM đỉnh SN / SL / ML (MB) | 37 / 26 / 83 | 43 / 26 / 83 | 42 / 26 / 82 | 42 / 26 / 82 |

- Kết quả huấn luyện giống hệt giữa hai phiên bản. RAM không đổi.
- Raspberry Pi 5 (microSD) được lợi nhiều nhất: import nhanh khoảng 2 lần, cả job ngắn hơn 20%. Orange Pi 5 Pro
  (eMMC) gần như không đổi.
- Tải về mỗi nút (SN + SL + ML, lớp chung tính một lần): **180 MB → 125 MB** trên arm64.
- Dung lượng trên đĩa đo trên rpi5: lớp base dùng chung 254 MB, SN thêm 105 MB, SL thêm 0, user-sklearn thêm 218 MB.

## Ba Orange Pi 5, học dọc theo modal (2026-12-23)

Cùng chuỗi, SN, mTLS và cơ chế bầu leader, nhưng mỗi board giữ một modal (ảnh, âm thanh, chữ) của cùng các
mẫu và không có gì để lấy trung bình. Xem [`openswarm-vfl`](https://github.com/PNg-HA/openswarm-vfl).

| Đo | Kết quả |
|---|---|
| Chuỗi 3 signer lên | 251 s. Một board kẹt ở block 0, `miner-gate` dial lại và gỡ được |
| Leader | Xoay vòng đủ 3 board trong 20 vòng, không có sự kiện leader hỏng |
| Một vòng | Trung vị 76 s: 58.8 s huấn luyện, 16.5 s phối hợp qua chuỗi (block 3 s) |
| Kết quả | Loss từng bước trùng bit-for-bit với huấn luyện tập trung. Exact match 1.00 trên 100 mẫu |

## Chưa đo

- Tắt leader giữa vòng trên board (xem [khi leader hỏng](ARCHITECTURE.md#khi-leader-hỏng)).
- Job nhiều vòng trên ba board với job scikit-learn. Mới đo hai board.
- Hiệu năng của `han-user-hf` trên arm64. Đã chạy trên amd64.
- Chuỗi chạy liên tục nhiều ngày.
