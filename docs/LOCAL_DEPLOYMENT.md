# Vận hành OpenSwarm trên một máy

Mẫu Compose chạy SN, hai SL, hai client và controller trong cùng mạng Docker. Dùng [Quickstart](QUICKSTART.md) để thử hai round với dữ liệu tổng hợp. Launcher tạo cấu hình, thu log và dừng các container thuộc project của lần chạy.

Để tự cấu hình `.env`, khởi động từng dịch vụ hoặc dừng job trên Linux ARM64, làm theo [hướng dẫn một máy](single-host.md). Với CNN, xem [tích hợp model](CLIENT_INTEGRATION.md).

Sau khi chạy, đối chiếu log từng round, checkpoint hai client và kết quả tính lại Weighted FedAvg.
