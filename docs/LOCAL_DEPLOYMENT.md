# Triển khai một host

Mẫu Compose tạo SN, hai SL peers, hai client và một controller trên Docker network nội bộ. Từ root OpenSwarm làm theo [Quickstart](QUICKSTART.md). [Runbook một host](single-host.md) có health dependencies, log rotation và cleanup theo ownership. Khi hoàn thành, đối chiếu journal, checkpoint hai client và replay. CNN loopback chạy bằng Python với SDK đã được cung cấp riêng. [Tích hợp client](CLIENT_INTEGRATION.md)
