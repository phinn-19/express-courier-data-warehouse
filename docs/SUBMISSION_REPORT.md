# Phiếu bàn giao ExpressCourierDW v3.1 — Nhóm 06

## Cập nhật bàn giao cuối — 01/12/2026

- Thông tin nhóm và phân công đã chốt theo báo cáo V5. README đã có hướng dẫn Restore và chạy Web local.
- SQL Server 2022: backup `ExpressCourierDW_V3_1_Submission_20261201_165438.bak` (khoảng 4,17 GiB) đã phục hồi thành công trên cùng instance, sang `ExpressCourierDW_V3_1_RESTORE_TEST`, trong 75,819 giây (546.497 trang). Đối chiếu 12 Dimension, 6 Fact, 4 Mart/9 View, 1.289.914 dòng Fact, View giao nhận 91.204 dòng; không ghi đè nguồn. Đây là kết quả do nhóm cung cấp, không phải rebuild ETL hoặc kiểm thử trên máy giảng viên.
- Backend tối ưu đọc chunk snapshot trong một truy vấn và lập chỉ mục ngày trong bộ nhớ. Log máy nhóm: 44/44 tests PASS, 1 warning, 8,01 giây. Hai file runtime của bản bàn giao khớp Git blob trên commit `0e9c48e8189998f2b5c90ef98d8d096d3ff68edc` thuộc `feature/v3-1-t07`. Website đã được nhóm mở thử, mất khoảng một phút, có lúc cần Làm mới hai lần để hiển thị đủ dữ liệu. Render Free có cold start sau 15 phút không truy cập. Không cần bật máy nguồn liên tục để đọc snapshot đã lưu.
- Kiểm tra source cuối do nhóm chạy: 60 Python files, 20 dependencies, fingerprint T09 `eed89ef835a5225f66cb80c7081fb0da5085ffe82d1a7baa08465e364983c4e2`, 32/32 CSV hash, 15 badges, 12 execution plans, README links PASS. Các kiểm tra tĩnh không phải SQL rebuild.
- Hình thức nộp chính: `Nhom06.zip` có source và backup trong `backup/`, kèm checksum backup riêng. GitHub source-only là phương án bổ sung; không đưa `.bak` lên Git. Chưa xác nhận upload ZIP, nhánh GitHub bản nộp hay Web chạy trên máy mới. Full ETL rebuild vẫn chưa hỗ trợ an toàn.

Các mục kiểm tra/đóng gói trước đây dưới đây là lịch sử theo từng giai đoạn, không ghi đè trạng thái cập nhật cuối ở trên.

Ngày bàn giao: 01/12/2026, giờ Việt Nam.

Repository mã nguồn: [https://github.com/phinn-19/express-courier-data-warehouse](https://github.com/phinn-19/express-courier-data-warehouse).

Website demo: [https://expresscourier-bi.onrender.com/](https://expresscourier-bi.onrender.com/), URL do chủ dự án xác nhận. Chưa kiểm chứng trạng thái online từ môi trường đóng gói bị hạn chế mạng.

Đề tài xây kho dữ liệu chuyển phát nhanh dùng dữ liệu mô phỏng Hà Nội/TP.HCM trong 2024–2025, cutoff 01/01/2026; 16 CSV nguồn, Python/dbt/SQL Server, 12 Dimension SCD 0/1, 6 Fact, 4 Mart logic/9 View và FastAPI Web BI/OLAP/What-if. Cloud dùng snapshot PostgreSQL nén theo chunk, đồng bộ riêng từ local.

Evidence lịch sử đã đối chiếu ghi nhận 18 PK, 48 FK trusted, tổng 1.289.914 hàng Fact ở các grain khác nhau; PASS T10C local, T11 local, T12 SQL và Index benchmark kept. Chi tiết phạm vi kết quả nằm trong README và `evidence/accepted/ORIGINS.json`; kết quả kiểm tra mới nằm trong SUBMISSION_READINESS.

## Thông tin thành viên và phân công

**Nhóm 06 – Nhóm lớp 01**

Giảng viên hướng dẫn: TS. Nguyễn Thị Thu Hiên.

| STT | Họ và tên | MSSV | Vai trò chính | Công việc được phân công | Tỷ lệ đóng góp |
|---:|---|---|---|---|---:|
| 1 | Bùi Phương Minh | B23DCKD043 | Thiết kế và phát triển hệ thống | Phân tích yêu cầu nghiệp vụ.<br>Thiết kế kiến trúc và mô hình kho dữ liệu đa chiều.<br>Hoàn thiện bộ sinh dữ liệu, quy trình nạp, làm sạch, chuẩn hóa và biến đổi dữ liệu.<br>Xây dựng Dimension, Fact, Data Mart và KPI.<br>Phát triển website phân tích, OLAP, What-if và triển khai Render. | 25% |
| 2 | Vũ Thị Thùy Dung | B23DCKD018 | Xây dựng và xử lý dữ liệu | Xây dựng kịch bản mô phỏng nghiệp vụ.<br>Thiết kế cấu trúc dữ liệu nguồn và bộ sinh dữ liệu.<br>Tham gia xây dựng quy trình nạp và xử lý dữ liệu. | 25% |
| 3 | Nguyễn Mạnh Hùng | B23DCKD027 | Tích hợp, kiểm thử và tối ưu hệ thống | Thiết lập môi trường cơ sở dữ liệu.<br>Tích hợp và kiểm tra khả năng thực thi pipeline.<br>Kiểm thử chất lượng dữ liệu và đối soát kết quả Fact, Data Mart.<br>Đánh giá hiệu năng truy vấn trước và sau tối ưu.<br>Kiểm tra và bàn giao sản phẩm. | 25% |
| 4 | Vũ Thị Hoài | B23DCKD023 | Trực quan hóa và xây dựng báo cáo | Trình bày các chỉ số và biểu đồ phân tích.<br>Tổng hợp nội dung thiết kế, triển khai và kết quả thực nghiệm.<br>Tổng hợp hình ảnh minh chứng và hoàn thiện báo cáo. | 25% |

Phân công và tỷ lệ đóng góp thống nhất theo Phiếu phân công nhiệm vụ & đánh giá nhóm trong báo cáo học phần. Tỷ lệ đóng góp không phải điểm đánh giá cá nhân.

Repository mở đọc public khi kiểm tra; main vẫn mô tả hệ thống cũ. Backend đã push vào nhánh `feature/v3-1-t07`; chưa xác nhận nhánh bản nộp sạch. Bản ZIP đầy đủ là phương án nộp chính.

Đây là phiếu kỹ thuật kèm source, không thay thế báo cáo học phần theo mẫu của giảng viên. Khi hoàn thiện báo cáo học phần, giữ link GitHub/demo trên, đối chiếu danh sách nhóm/phân công chính thức và phạm vi v3.1; không dùng mô tả hệ thống cũ làm phiên bản cuối. Không sửa/push sau hết ngày 01/12/2026 nếu chưa được phép.
