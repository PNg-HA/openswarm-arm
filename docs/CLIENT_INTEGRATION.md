# Tích hợp ML client

Hai client khởi tạo cùng model descriptor và base tensors. Mỗi client kiểm owner, vòng và phiên bản base, huấn luyện đúng local dataset rồi gửi IUTFW cùng số mẫu optimizer đã dùng. Client tiếp nhận global theo round ID, kiểm digest, áp dụng weights và báo hoàn thành. Adam reset hoặc giữ trạng thái do profile của adapter quy định. Xem [protocol](PROTOCOL.md) và [CNN trên OpenSwarm](https://github.com/TheAnh-05-UIT/nids-ml-pipeline/blob/main/docs/OPENSWARM_INTEGRATION.md).
