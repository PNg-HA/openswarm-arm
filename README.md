# OpenSwarm Independent

OpenSwarm phối hợp nhiều client huấn luyện trên dữ liệu cục bộ. **SN** giữ danh sách peer, epoch và rào đồng bộ. **SWOP** mở vòng, theo dõi tiến độ và kiểm tra điều kiện hoàn thành. **SL** trao đổi và tổng hợp trọng số tại peer được chọn. **ML client** chạy optimizer tại chỗ. **User-TF** cung cấp giao diện huấn luyện và trao đổi trọng số cho TensorFlow.

Checkout này chứa Compose, cấu hình, công cụ vận hành và kiểm thử. Các package SN, SL, SWOP và User-TF chạy từ OCI images ARM64 được cung cấp riêng. Bản thử độc lập dùng TinyRegressor. Bản thử CNN trên một máy dùng dữ liệu tổng hợp từ [NIDS ML Pipeline](https://github.com/TheAnh-05-UIT/nids-ml-pipeline).

- [Bắt đầu](docs/QUICKSTART.md) · [Chạy trên một host](docs/LOCAL_DEPLOYMENT.md)
- [Kiến trúc](docs/ARCHITECTURE.md) · [Protocol và vòng huấn luyện](docs/PROTOCOL.md)
- [Cấu hình](docs/CONFIGURATION.md) · [Triển khai hai host ARM64](docs/ARM64_DEPLOYMENT.md)
- [Tích hợp client](docs/CLIENT_INTEGRATION.md) · [Kiểm thử](docs/TESTING.md) · [Xử lý lỗi](docs/TROUBLESHOOTING.md)

Bản Docker mẫu dùng wrapper Bash trên Linux ARM64. [Launcher smoke](docs/QUICKSTART.md#smoke-tinyregressor-qua-docker-desktop) cũng hỗ trợ Docker Desktop với Linux containers ARM64 giả lập trên Windows AMD64. Các API thuộc mạng lab riêng. Một controller điều phối vòng, peer SL đảm nhiệm tổng hợp, coordination state nằm trong RAM. Hai EC2 ARM64 là môi trường đo của nghiên cứu CNN. Tham chiếu [hồ sơ image](config/image-manifest.json), [MIT License](LICENSE) và [NOTICE](NOTICE.md) để phân biệt phạm vi mã nguồn và runtime.
