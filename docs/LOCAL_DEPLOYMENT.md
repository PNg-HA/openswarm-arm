# Vận hành OpenSwarm trên một máy

Mẫu Compose tạo SN, hai SL, hai client và một controller trên cùng mạng Docker nội bộ. [Chạy nhanh](QUICKSTART.md) là lựa chọn để xác minh hai vòng với dữ liệu tổng hợp. Launcher tự tạo cấu hình của phiên, thu log và dừng các container thuộc project.

Khi cần điều khiển từng bước trên Linux ARM64, dùng [runbook một máy](single-host.md). Từ root OpenSwarm, chuẩn bị `.env` từ `.env.example`, đặt `RUN_ID` mới và xác nhận chỉ có một controller. Runbook hướng dẫn các lệnh kiểm tra cấu hình, khởi động, xem log, kiểm chứng và dừng. [Tham số cấu hình](CONFIGURATION.md)

Mỗi lần chạy, đối chiếu ba phần trước khi kết luận thành công: nhật ký vòng, checkpoint hai client và kết quả tính lại Weighted FedAvg. Với CNN, xem [tích hợp mô hình](CLIENT_INTEGRATION.md).
