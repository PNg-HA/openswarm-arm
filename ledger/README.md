# OpenSwarm Ledger: Swarm Learning không cần bộ điều phối trung tâm

Thư mục này là một cách triển khai thứ hai, chạy song song với bộ compose ở thư mục gốc. Nó dùng các image [OpenSwarm](https://hub.docker.com/u/phamngha) multi-arch (`linux/arm64` và `linux/amd64`). Mỗi thiết bị là một nút đầy đủ. Các nút phối hợp qua một chuỗi Ethereum riêng thay vì qua SWOP và một SN chung.

| | Bộ compose gốc | OpenSwarm Ledger (thư mục này) |
|---|---|---|
| Điều phối | SWOP và một SN trên máy A | Mỗi máy có SN riêng. Trạng thái vòng nằm trên chuỗi Ethereum Clique mà mọi máy cùng giữ |
| Leader tổng hợp | Cố định theo số vòng | Bầu mỗi lần đồng bộ. Follower bầu lại khi leader không trả kết quả (`leader_failure_timeout`, 60 s) |
| Nút không liên lạc được | Vòng hết hạn, job dừng | Leader bỏ qua nút đó và tổng hợp phần còn lại |
| Mã hóa và xác thực | HTTP, phần lớn endpoint không xác thực | mTLS (HTTPS, hai chiều) giữa SL và SN và giữa các SL. geth tự mã hóa P2P |
| Phép tổng hợp | Weighted FedAvg | `mean` (mặc định), `coordmedian`, `geomedian`, `trimmed_mean`, `median`, `krum`, `multi_krum`, `dp_mean` |
| Framework ML | TensorFlow (User-TF) | scikit-learn trong ví dụ, thư viện client hỗ trợ cả PyTorch, TensorFlow, Hugging Face |
| Kích thước mô hình | Template TinyRegressor, trọng số tối đa 64 KiB | Không giới hạn cứng. Đã chạy LoRA cho Qwen3-0.6B trên amd64 |

## Đối chiếu với HPE Swarm Learning

| Thành phần HPE | Vai trò trong HPE | Trong thư mục này |
|---|---|---|
| SN | Nút blockchain. Giữ trạng thái swarm trên chain. Sentinel khởi tạo mạng | `geth` + `sn` trên mỗi máy. Nút 0 là sentinel |
| SL | Nối ML với swarm. Bầu admin mỗi lần sync, admin tổng hợp | `sl`, mỗi máy một SL |
| ML | Code huấn luyện của người dùng, gọi `SwarmCallback` | `ml` (ví dụ scikit-learn) |
| SWOP | Operator trên mỗi máy: nhận task rồi spawn SL và ML. **Không** điều phối vòng | `scripts/train.sh` trên mỗi máy spawn `sl` và `ml` |
| SWCI | CLI tạo task và giao task cho SWOP | Chưa có. Người vận hành chạy `train.sh` trên từng máy |

Bộ compose gốc của repo dùng SWOP làm bộ điều phối vòng và một SN giữ trạng thái trong RAM. Mô hình đó là federated learning có server điều phối. Thư mục này giữ đúng cấu trúc HPE: không có thành phần nào điều phối vòng, và trạng thái nằm trên chain mà mọi máy cùng giữ.

## Kiến trúc

```mermaid
flowchart LR
  subgraph A["Thiết bị A (nút 0, sentinel)"]
    MA["ML A"] <-->|"FIFO + file trọng số"| SA["SL A"]
    SA <-->|"HTTPS mTLS"| NA["SN A"]
    NA -->|"JSON-RPC 127.0.0.1"| GA["geth A, signer"]
  end
  subgraph B["Thiết bị B (nút 1)"]
    MB["ML B"] <-->|"FIFO + file trọng số"| SB["SL B"]
    SB <-->|"HTTPS mTLS"| NB["SN B"]
    NB -->|"JSON-RPC 127.0.0.1"| GB["geth B, signer"]
  end
  SA <-->|"HTTPS mTLS: file mô hình"| SB
  GA <-->|"devp2p RLPx, mã hóa"| GB
```

| Liên kết | Giao thức | Cổng mặc định |
|---|---|---|
| ML ↔ SL (cùng máy) | Named pipe, chỉ gửi tên file. Trọng số là file safetensors trên thư mục chung | không có cổng |
| SL → SN (cùng máy) | HTTPS REST, mTLS | `SN_PORT` 30304 |
| SL ↔ SL (giữa các máy) | HTTPS GET file mô hình, mTLS | `SL_PORT` 30305 |
| SN → geth (cùng máy) | JSON-RPC qua HTTP, chỉ nghe `127.0.0.1` | `RPC_PORT` 8545 |
| geth ↔ geth (giữa các máy) | devp2p (RLPx trên TCP, discovery UDP) | `P2P_PORT` 30303 |
| SN không sentinel → SN sentinel | HTTPS `GET /bc_info`, mTLS, chỉ lúc khởi động để lấy địa chỉ contract | `SN_PORT` của nút 0 |

Một lần đồng bộ: mỗi SL check in trên SN của mình. Hợp đồng `SwarmBlackboard` chọn một admin. Admin tải mô hình cục bộ của các nút khác qua HTTPS, bỏ qua nút không trả lời, tổng hợp, rồi đánh dấu kết quả sẵn sàng trên chuỗi. Các follower tải mô hình chung từ admin. Vì mọi SN đọc cùng một chuỗi, không cần SN nào làm trung tâm.

## Khả năng chịu lỗi

- **Chuỗi:** Clique cho mỗi signer ký tối đa 1 block trong mỗi `floor(N/2)+1` block liên tiếp. Với **2 nút**, khi một nút tắt thì chuỗi dừng: geth ghi `signed recently, must wait for others`. Chuỗi chạy tiếp khi nút đó quay lại và không mất dữ liệu. Với **3 nút**, chuỗi chịu được 1 nút tắt.
- **Leader:** follower bầu lại khi leader im lặng quá `leader_failure_timeout`. Leader bỏ qua nút không tải được mô hình.
- **SN:** SL chỉ nói chuyện với SN trên cùng máy. Nếu SN của một máy chết, máy đó rời job cho tới khi SN chạy lại. Các máy khác vẫn tiếp tục nếu chuỗi còn đủ signer.
- **Sentinel:** nút 0 deploy contract khi chuỗi mới. Các nút khác chỉ cần sentinel lúc khởi động SN lần đầu để đọc địa chỉ contract.

## Yêu cầu

- Mỗi máy: Linux `arm64` hoặc `amd64`, Docker Engine, Docker Compose v2.24 trở lên, `curl`, `python3`. RAM trống khoảng 1.5 GB cho ví dụ scikit-learn. Ổ đĩa trống ít nhất 1 GB: image chiếm khoảng 0.7 GB (đo trên rpi5: lớp base dùng chung 254 MB, SN thêm 105 MB, SL thêm 0, user-sklearn thêm 218 MB, cộng geth 97 MB), phần còn lại dành cho dữ liệu chain và kết quả job. Tải về 125 MB trên arm64.

## Image

`ledger/images.env` ghim theo digest. `new_chain.py` chép các dòng này vào `node.env` của từng nút. Mỗi tag là index `linux/arm64` + `linux/amd64`.

| Biến | Image | Nén arm64 / amd64 |
|---|---|---|
| `GETH_IMAGE` | `ethereum/client-go:v1.13.15` (geth và miner-gate) | – |
| `SN_IMAGE` | `phamngha/han-sn:v0.3.0` | 78 / 78 MB |
| `SL_IMAGE` | `phamngha/han-sl:v0.3.0` | 57 / 57 MB |
| `USER_IMAGE` | `phamngha/han-user-sklearn:v0.3.0` | 103 / 105 MB |

- Từ v0.3.0, ba image OpenSwarm dùng chung một lớp `han-base`, gồm Python 3.11 đã tỉa và
  `/opt/venv`. SL không thêm byte nào trên lớp đó.
- Một nút tải về 125 MB trên arm64. Với v0.2.2 con số là 180 MB.
- Image chạy được với root chỉ đọc (`read_only: true` trong `compose.yaml`). Bytecode chỉ biên
  dịch sẵn cho các module được import lúc khởi động.
- Cách build và số đo: [`PNg-HA/openswarm` › `docs/slim-images.md`](https://github.com/PNg-HA/openswarm/blob/main/docs/slim-images.md).
- Muốn dùng image tự build thì sửa `images.env` trước khi chạy `new_chain.py`. Với chuỗi đã tạo
  thì sửa `node.env` của từng nút.
- Máy vận hành (có thể là một trong các máy trên): `python3` 3.9 trở lên, `openssl`, `bash`, Docker.
- Các máy có địa chỉ IPv4 riêng định tuyến được tới nhau. Mở `P2P_PORT` (TCP và UDP), `SN_PORT` và `SL_PORT` giữa các máy. Không mở `RPC_PORT` ra ngoài.

## Chạy trên hai hoặc ba máy

**1. Tạo mạng mới** (một lần, trên máy vận hành). Nút đầu tiên là sentinel.

```bash
python3 ledger/new_chain.py --out ./ledger-net rpi5=192.168.1.10 opi5=192.168.1.11
```

Lệnh tạo `ledger-net/<tên>/` cho từng nút. Thư mục gồm keystore signer, mật khẩu, `nodekey`, `genesis.json`, chứng chỉ mTLS và `node.env`. Nó cũng tạo `ledger-net/ca-key.pem`, là khóa riêng của CA. Chỉ giữ khóa CA trên máy vận hành.

**2. Chép thư mục của từng nút sang đúng máy**, ví dụ:

```bash
scp -r ledger-net/opi5 user@192.168.1.11:~/openswarm/ledger-net/
```

Mỗi máy cần repo này và thư mục nút của chính nó. Người dùng chạy script trên máy đó phải đọc được các file trong thư mục nút.

**3. Khởi động geth và SN trên từng máy, cùng lúc.** Chuỗi chỉ ra block khi quá nửa số signer đang trực tuyến. Service `miner-gate` chỉ bật mining khi geth đã nối tới đủ signer khác, để các nút không tự tạo nhánh riêng lúc vừa khởi động. SN của nút không phải sentinel chờ cho tới khi sentinel đã deploy contract.

```bash
ledger/scripts/up.sh ledger-net/rpi5     # trên máy A
ledger/scripts/up.sh ledger-net/opi5     # trên máy B
ledger/scripts/status.sh ledger-net/opi5 # block tăng, peers = N-1, cùng địa chỉ contract
```

**4. Chạy một job** trên mọi máy, với cùng một tên context mới:

```bash
ledger/scripts/train.sh ledger-net/rpi5 digits-001   # trên máy A
ledger/scripts/train.sh ledger-net/opi5 digits-001   # trên máy B
```

Ví dụ huấn luyện bộ phân loại tuyến tính trên bộ chữ số có sẵn trong scikit-learn. Dữ liệu được chia lệch: nút 0 chủ yếu thấy chữ số 0 đến 4, nút 1 chủ yếu thấy 5 đến 9. Script in độ chính xác trước lần tổng hợp đầu và sau khi kết thúc. Sau swarm, các nút giữ cùng một mô hình (`coef_checksum` bằng nhau) và đoán tốt cả những chữ số mà dữ liệu của chúng gần như không có. Kết quả nằm trong `<thư mục nút>/jobs/<context>/`.

Biến tùy chọn cho `train.sh`: `ROUNDS` (30), `SYNC_EVERY` (5), `MERGE` (`mean`), `MIN_PEERS` (số nút), `USER_IMAGE` (image ML khác cùng giao thức).

**5. Dừng:** `ledger/scripts/down.sh <thư mục nút>`. Chuỗi, khóa và kết quả vẫn ở trong thư mục nút. Lần `up.sh` sau tiếp tục chuỗi cũ.

## Thử trên một máy

Dùng `--port-offset` để chạy nhiều nút trên cùng một máy, với cùng IP. Mỗi nút cộng thêm `10 × chỉ số` vào các cổng. Trên máy amd64, chạy `docker run --privileged --rm tonistiigi/binfmt --install arm64` trước và đặt `DOCKER_DEFAULT_PLATFORM=linux/arm64` nếu muốn thử bản arm64 qua giả lập.

```bash
IP=$(hostname -I | awk '{print $1}')
python3 ledger/new_chain.py --out ./ledger-local --port-offset a=$IP b=$IP
ledger/scripts/up.sh ledger-local/a && ledger/scripts/up.sh ledger-local/b
ledger/scripts/train.sh ledger-local/a t1 & ledger/scripts/train.sh ledger-local/b t1; wait
```

## Bảo mật

- Mọi container chạy bằng UID của người dùng gọi script, với `read_only`, `cap_drop: ALL` và `no-new-privileges`. ML không có mạng (`network_mode: none`).
- SN và SL từ chối kết nối không có chứng chỉ do CA của mạng ký. Chứng chỉ có SAN là IP của nút, và client kiểm tra hostname.
- JSON-RPC của geth chỉ nghe trên `127.0.0.1`. Tài khoản signer được mở khóa trong geth để SN gửi giao dịch, nên không mở cổng này ra ngoài.
- Thư mục nút chứa khóa riêng của signer và của chứng chỉ. Đặt quyền `700` và không đưa lên Git. `.gitignore` của repo đã chặn `*.pem`.

## Giới hạn

- Trên ledger Ethereum, chỉ `/swarmbb` (trạng thái huấn luyện) nằm trên chuỗi. `/swnet` và `/taskbb` của SN chưa có ánh xạ sang contract, nên chưa dùng được SWOP và SWCI kiểu HPE (tạo task trên chain, SWOP mỗi máy nhận task). `train.sh` thay vai trò SWOP trên từng máy.
- Ví dụ đã chạy trên `arm64` qua giả lập QEMU và trên `amd64`. Chưa đo trên Raspberry Pi hoặc Orange Pi thật.
- Mã nguồn image nằm ở repo OpenSwarm riêng. Thư mục này chỉ chứa cấu hình triển khai, script và kiểm thử.

## Kết quả đã chạy

### Hai Orange Pi thật (2026-12-22)

`oran51` (Ubuntu 22.04) và `oran52` (Ubuntu 24.04), arm64, 8 nhân, 16 GB, cùng LAN `192.168.50.0/24`, image v0.2.2, chuỗi mới tạo bằng `new_chain.py`:

| Bước | Thời gian |
|---|---|
| `up.sh` chạy song song trên 2 board: geth peer, ra block, sentinel deploy contract, cả 2 SN trả lời qua mTLS | 57 s |
| `train.sh` chạy song song, ví dụ digits, `ROUNDS=30`, `SYNC_EVERY=5`, 6 lần merge | 100 s (ML 91 s) |

| | oran51 (chủ yếu chữ số 0–4) | oran52 (chủ yếu chữ số 5–9) |
|---|---|---|
| Chỉ cục bộ, chữ số 0–4 | 0.982 | 0.649 |
| Chỉ cục bộ, chữ số 5–9 | 0.572 | 0.967 |
| Sau swarm, tất cả chữ số | 0.900 | 0.900 |
| `coef_checksum` | -9.91363234 | -9.91363234 |

Log SL mỗi board có 0 request `http://`, khoảng 200 request `https://` tới SN của chính nó (cổng 30304) và tới SL của board kia (cổng 30305). Từ oran52, SN của oran51 từ chối client không có chứng chỉ (curl exit 56) và HTTP thường (curl exit 52).

### Image v0.3.0 so với v0.2.2 trên Orange Pi 5 Pro và Raspberry Pi 5 (2026-12-23)

Job nhỏ nhất: ví dụ digits, 2 nút trên một board, 4 vòng, SN dùng ledger memory. Hardening giống `compose.yaml`: root chỉ đọc, `--cap-drop ALL`, giới hạn RAM SN 512 MB, SL 1 GB, ML 2 GB. Metric lấy mỗi giây. Script và số liệu thô: `bench/` trong `PNg-HA/openswarm`.

| | oran51 v0.2.2 | oran51 v0.3.0 | rpi5 v0.2.2 | rpi5 v0.3.0 |
|---|---|---|---|---|
| Import của SN khi khởi động (s, 3 lần) | 3.21–3.28 | 3.29–3.64 | 8.34–11.26 | 4.48–5.50 |
| Import của ML (s) | 3.11–3.35 | 2.80–2.89 | 7.37–10.47 | 4.08–4.85 |
| Cả job (s) | 9.47 | 9.80 | 18.96 | 15.12 |
| Accuracy cuối, cả 2 nút | 0.9185 | 0.9185 | 0.9185 | 0.9185 |
| `coef_checksum` | -0.03607117 | -0.03607117 | -0.03607117 | -0.03607117 |
| RAM đỉnh SN / SL / ML (MB) | 37 / 26 / 83 | 43 / 26 / 83 | 42 / 26 / 82 | 42 / 26 / 82 |

- **Kết quả huấn luyện giống hệt** giữa hai phiên bản.
- **rpi5 (thẻ microSD) có lợi nhiều nhất:** import nhanh khoảng 2 lần, cả job ngắn hơn 20%.
- **oran51 (eMMC) gần như không đổi.**
- **Lỗi framework gặp khi đo (chưa sửa):** trên rpi5, nếu ML khởi động trước khi cả hai SL đăng
  ký xong với SN, nút 1 treo sau LFDR. Lỗi này xảy ra với cả hai phiên bản. `train.sh` khởi động
  SL và ML cùng lúc (`up sl ml`), nên chưa loại trừ được việc nó cũng gặp lỗi này. Ở các lần chạy
  trên hai board ghi phía trên thì không gặp.

### Giả lập QEMU
2 nút `linux/arm64` trên một máy, giả lập bằng QEMU (WSL2, x86-64), image v0.2.2, ví dụ digits với `ROUNDS=30`, `SYNC_EVERY=5`, merge `mean`:

| | Nút 0 (chủ yếu chữ số 0–4) | Nút 1 (chủ yếu chữ số 5–9) |
|---|---|---|
| Chỉ huấn luyện cục bộ, đúng trên chữ số 0–4 | 0.982 | 0.649 |
| Chỉ huấn luyện cục bộ, đúng trên chữ số 5–9 | 0.572 | 0.967 |
| Sau swarm, chữ số 0–4 | 0.985 | 0.985 |
| Sau swarm, chữ số 5–9 | 0.836 | 0.836 |
| Sau swarm, tất cả chữ số | 0.911 | 0.911 |
| `coef_checksum` (mô hình cuối) | -6.81352767 | -6.81352767 |
| Số lần merge | 6 | 6 |

Hai nút kết thúc với cùng một mô hình. Mỗi nút đoán tốt hơn hẳn ở nhóm chữ số mà dữ liệu của nó gần như không có (nút 0: 0.572 → 0.836 trên 5–9; nút 1: 0.649 → 0.985 trên 0–4). Trong lần chạy này SL của nút 1 enroll trước, nên SN gán cho nó index 0 và SL nút 0 tự dùng index 1. Log SL có 0 request `http://`. Mọi lời gọi SL → SN và SL ↔ SL đều là `https://`. SN từ chối client không có chứng chỉ (curl exit 56) và HTTP thường (curl exit 52). Restart SN của sentinel giữ nguyên địa chỉ contract. Thời gian đo dưới QEMU chậm hơn nhiều so với board thật, nên không dùng làm số đo hiệu năng.

## Kiểm thử offline

```bash
python3 -B -m unittest discover -s ledger/tests -v
```

Các bài kiểm tra không gọi Docker. Chúng kiểm tra phép tính enode trên secp256k1, định dạng `extradata` của genesis Clique, quy tắc cổng, việc mọi biến của `compose.yaml` đều có nguồn, image ghim digest, RPC chỉ nghe loopback và hardening áp dụng cho mọi service.
