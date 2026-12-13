# Tích hợp một mô hình vào OpenSwarm

Trước hết, xác định mô hình có thể xuất và nạp cùng một tập tensor trên hai client hay không. Hai client phải dùng cùng kiến trúc, tên và thứ tự tensor, kích thước, kiểu dữ liệu và checkpoint khởi tạo. Với CNN NIDS, hai phía còn phải thống nhất cách tạo và chuẩn hóa tensor đầu vào. Runtime và adapter phải hiểu cùng định dạng IUTFW, các định danh vòng và quy tắc xác nhận.

## Chu trình tích hợp

| Bước | Việc cần làm trong adapter hoặc cấu hình |
|---|---|
| Khai báo mô hình | Cố định mô tả kiến trúc và định dạng trọng số. Xác minh các tensor tải được trên cả hai client |
| Khởi tạo | Dùng một checkpoint chung. Đối chiếu checksum và phiên bản gốc khi mở vòng |
| Huấn luyện cục bộ | Đọc đúng tập của client và chạy optimizer theo cấu hình. Ghi số mẫu thực tế đã dùng |
| Gửi cập nhật | Bọc trọng số theo định dạng trao đổi và gửi kèm số mẫu, job, nút, vòng và phiên bản gốc cho SL của mình |
| Nhận mô hình chung | Kiểm vòng, phiên bản, checksum và tensor trước khi nạp trọng số. Dùng trọng số mới làm gốc của vòng sau |
| Xác nhận | Client xác nhận đã áp dụng và gửi biên nhận. Sau khi đối chiếu các xác nhận, bộ điều phối mới đánh dấu vòng hoàn thành |
| Kiểm chứng | Lấy trọng số cục bộ và số mẫu để tính lại Weighted FedAvg. So sánh kết quả với checkpoint chung của cả hai phía |

Chạy với môi trường đã xác minh trước khi đổi kiến trúc. Với mô hình khác, cần adapter tương thích, checkpoint khởi tạo mới và bài thử đối chiếu tensor/biên nhận. Hai ví dụ hiện có dùng TensorFlow.

## Hai ví dụ để học theo

- **TinyRegressor:** Chạy [Quickstart](QUICKSTART.md) với dữ liệu tổng hợp. Xem [profile](../config/profile.template.json), [script khởi tạo](../config/initialize.py) và [script tính lại FedAvg](../config/verify_fedavg.py). Runtime chạy từ OCI images được cấp riêng.
- **CNN NIDS:** Xem [hướng dẫn tích hợp](https://github.com/TheAnh-05-UIT/nids-ml-pipeline/blob/main/docs/OPENSWARM_INTEGRATION.md), [adapter phía client](https://github.com/TheAnh-05-UIT/nids-ml-pipeline/blob/main/src/nids_ml/adapters/swarm/client.py) và [định dạng tensor](https://github.com/TheAnh-05-UIT/nids-ml-pipeline/blob/main/src/nids_ml/adapters/swarm/contract.py). [Công cụ OpenSwarm tạo layout CNN](../multihost/nids_contract.py) dùng để chuẩn bị cấu hình ngoại tuyến. [Bài kiểm thử layout](../multihost/tests/test_nids_contract.py) kiểm vai trò nút và vị trí gắn dữ liệu. Chạy CNN hai vòng trên một máy bằng Docker theo hướng dẫn NIDS.

Đọc [giao thức](PROTOCOL.md) trước khi thay đổi cách đóng gói hoặc thời điểm gửi biên nhận. Chính sách giữ hay khởi tạo lại optimizer thuộc cấu hình huấn luyện của adapter.
