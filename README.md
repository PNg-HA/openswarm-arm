# OpenSwarm Independent

OpenSwarm giúp nhiều thiết bị cùng huấn luyện một mô hình khi mỗi thiết bị có dữ liệu riêng. Ví dụ, hai nút mạng IoT có thể học từ lưu lượng ở hai vị trí khác nhau. Mỗi nút xử lý dữ liệu tại chỗ và gửi trọng số mô hình đã cập nhật cùng số mẫu đã dùng. Thiết kế này giảm nhu cầu tập trung dữ liệu thô. Việc chia sẻ trọng số vẫn có thể làm lộ thông tin, nên hệ thống mẫu chạy trên mạng riêng giữa các nút được tin cậy.

## Các cách tổ chức huấn luyện

| Cách huấn luyện | Dữ liệu và nơi huấn luyện | Trao đổi và tổng hợp |
|---|---|---|
| Tập trung (Centralized Learning) | Gom dữ liệu về một nơi để huấn luyện một mô hình | Chuyển dữ liệu đến nơi huấn luyện |
| Cục bộ (Local Learning) | Mỗi nút dùng dữ liệu riêng để huấn luyện mô hình riêng | Các nút huấn luyện độc lập |
| Federated Learning, kiểu máy chủ trung tâm | Các nút giữ dữ liệu cục bộ và huấn luyện tại chỗ | Máy chủ nhận cập nhật, tổng hợp và gửi mô hình chung |
| Swarm Learning trong OpenSwarm | Các nút giữ dữ liệu cục bộ và huấn luyện tại chỗ | Bộ điều phối quản lý vòng. Một nút SL được chọn để tổng hợp trọng số |

Swarm Learning là cách tổ chức học cộng tác giữa các nút. Trong triển khai này, **SWOP điều phối tập trung**, còn **SL leader tổng hợp tại nút được chọn**. Vai trò leader luân phiên theo danh sách nút tham gia.

## Kiến trúc hai thiết bị

```mermaid
flowchart LR
  subgraph A["Thiết bị A"]
    SN["SN"]
    C["SWOP"]
    SA["SL-A"]
    MA["ML Client A"]
    DA[("Dữ liệu A")]
    DA -->|"đọc tại chỗ"| MA
    MA <-->|"trọng số"| SA
    C -.->|"điều phối"| SN
    SA -.->|"trạng thái"| SN
  end
  subgraph B["Thiết bị B"]
    SB["SL-B"]
    MB["ML Client B"]
    DB[("Dữ liệu B")]
    DB -->|"đọc tại chỗ"| MB
    MB <-->|"trọng số"| SB
  end
  SB -.->|"trạng thái"| SN
  SA <-->|"trọng số giữa các nút"| SB
```

| Thành phần | Vai trò | Tương tác chính |
|---|---|---|
| SN | Quản lý danh sách nút, mã phiên của dịch vụ và điểm đồng bộ | SWOP, SL |
| SWOP | Bắt đầu vòng, theo dõi tiến độ và xác nhận vòng đủ điều kiện hoàn thành | SN, SL, ML client |
| SL | Nhận trọng số từ client, trao đổi với SL khác và tổng hợp khi được chọn làm leader | SN, SL khác, ML client |
| ML client | Đọc dữ liệu tại chỗ, huấn luyện và áp dụng trọng số chung | SL của mình, bộ điều phối qua biên nhận |
| User-TF | Cung cấp lớp tích hợp TensorFlow và trao đổi trọng số | ML client, SL |

### Một vòng huấn luyện

1. Hai client nạp cùng trọng số khởi tạo. SWOP bắt đầu vòng với danh sách nút tham gia và phiên bản mô hình gốc.
2. Mỗi client huấn luyện trên dữ liệu cục bộ rồi gửi trọng số và số mẫu thực tế cho SL của mình.
3. SL leader nhận đủ cập nhật, tính trọng số chung rồi phân phối cho SL còn lại. Trong cấu hình hai nút mẫu, SL-A dẫn vòng đầu, SL-B dẫn vòng sau.
4. Hai client áp dụng trọng số chung. SWOP kiểm tra điểm đồng bộ và các biên nhận hoàn thành theo cấu hình trước khi mở vòng kế tiếp. Đây là bước riêng sau khi leader tính xong trọng số.

### Weighted FedAvg

Với trọng số mô hình cục bộ `wᵢ` và số mẫu đã huấn luyện `nᵢ`, leader tính từng phần tử của mô hình chung theo công thức `w = Σ(nᵢ × wᵢ) / Σnᵢ`. Ví dụ minh họa, nếu một tham số có giá trị 2 tại nút dùng 30 mẫu và 6 tại nút dùng 10 mẫu, kết quả là `(30 × 2 + 10 × 6) / 40 = 3`. Giá trị 2 và 6 là tham số mô hình. Số mẫu quyết định tỷ lệ đóng góp vào phép tính.

## Bắt đầu từ đâu

| Bạn muốn | Đọc tiếp |
|---|---|
| Chạy bài thử độc lập với TinyRegressor | [Chạy nhanh](docs/QUICKSTART.md) |
| Hiểu phiên làm việc, luồng điều phối và các điểm đồng bộ | [Kiến trúc](docs/ARCHITECTURE.md) · [Giao thức](docs/PROTOCOL.md) |
| Chạy CNN hoặc học cách nối một mô hình vào hệ thống | [Tích hợp mô hình](docs/CLIENT_INTEGRATION.md) |
| Chuẩn bị hai máy Linux ARM64 | [Triển khai hai máy](docs/ARM64_DEPLOYMENT.md) |
| Kiểm tra một lần chạy hoặc xử lý lỗi | [Kiểm thử](docs/TESTING.md) · [Xử lý lỗi](docs/TROUBLESHOOTING.md) |

Repository cung cấp [Docker Compose](compose.yaml), [cấu hình và công cụ xác minh](config/), [lệnh vận hành](scripts/), [công cụ triển khai hai máy](multihost/) và [kiểm thử](tests/). Tài liệu nằm trong [docs/](docs/). Các dịch vụ SN, SL, SWOP và User-TF chạy từ [OCI images đã ghim phiên bản](config/image-manifest.json) được cung cấp riêng. Phương án chạy trực tiếp qua Python cần SDK tương ứng. Phần CNN và xử lý dữ liệu nằm trong [NIDS ML Pipeline](https://github.com/TheAnh-05-UIT/nids-ml-pipeline).

```text
openswarm/
├── compose.yaml   # Các dịch vụ của bài thử một máy
├── config/        # Profile, phiên bản image và mã kiểm chứng
├── scripts/       # Khởi động, bài thử, nhật ký và dừng phiên
├── multihost/     # Cấu hình và công cụ cho hai máy
├── tests/         # Kiểm tra cấu hình và mã vận hành
└── docs/          # Hướng dẫn theo từng kiểu triển khai
```

Bài thử Docker một máy đã được kiểm chứng với Linux containers ARM64 giả lập trên Windows AMD64. Nghiên cứu CNN hai nút chạy trên EC2 ARM64. Trạng thái điều phối nằm trong RAM và việc mất phiên có thể yêu cầu bắt đầu job mới. Xem [LICENSE](LICENSE) và [NOTICE](NOTICE.md) để biết phạm vi mã nguồn và điều kiện riêng của runtime.
