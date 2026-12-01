> Cập nhật mới nhất: T01–T08 DONE trong phạm vi ghi rõ; T08 đã nạp Raw chính thức 2.272.919 dòng. T09–T17 TODO; chưa xây staging/Fact/Dimension/Mart/web.

# ExpressCourierDW v3.1 — Backlog và task nghiệm thu

Cập nhật 30/11/2026. Đọc `ExpressCourierDW_v3_1_CONTEXT_UPDATED.md` trước. Trạng thái chỉ phản ánh công việc có bằng chứng, không tự đánh dấu hoàn thành khi mới có đề xuất. Các task dưới đây là kế hoạch đề xuất, chưa phân công cho thành viên cụ thể và chưa chốt deadline.

**Trạng thái:** REVIEW = đã có đặc tả, chờ nghiệm thu; DONE = đã hoàn thành trong phạm vi ghi rõ; NEXT = task tiếp theo; TODO = chưa làm; BLOCKED = thiếu điều kiện. Mức P0 = cần cho bài bảo vệ, P1 = hoàn thiện thêm. Người dùng duyệt từng mốc trước khi chuyển giai đoạn.

## 1. Bảng task chính

| ID | Task | Phụ thuộc | Trạng thái | Đầu ra / điều kiện hoàn thành |
|---|---|---|---|---|
| T01 | Chốt quy trình nghiệp vụ | — | DONE | Chuyển phát qua kho, gom chuyến, chuyển kho nội thành, giao lại, hoàn, nhân sự, công suất; ghi trong CONTEXT và README |
| T02 | Sinh dữ liệu sạch, chèn lỗi, kiểm thử nguồn | T01 | DONE | ZIP v3.1, 16 CSV/bộ; log sạch 76/76 và đối chiếu raw 16/16; chưa phải kiểm thử DW |
| T03 | Xác định phòng ban, bài toán, đầu vào/đầu ra và câu hỏi | T01–02 | DONE (đặc tả) | Bảng phòng ban → người dùng → quyết định → câu hỏi cụ thể → câu trả lời mong muốn; ít nhất 2 câu hỏi đa dạng; kiểm tra có dữ liệu để trả lời |
| T04 | Đặc tả Measure và KPI | T03 | DONE (thiết kế) | Từ điển số đo, công thức, mốc thời gian, tử/mẫu số, đơn vị, grain, điều kiện hợp lệ, phép cộng dồn và ví dụ tính tay |
| T05 | Thiết kế mô hình chiều | T03–04 | DONE (thiết kế) | Fact, Dimension, grain, PK/FK, vai trò ngày, Bus Matrix; sơ đồ Fact kiểu Northwind tách khóa và Measure; không tạo bảng chỉ cho phong phú |
| T06 | Thiết kế Data Mart | T03–05 | DONE (thiết kế) | Mỗi Mart phục vụ câu hỏi/người dùng rõ ràng, grain, nguồn Fact/Dim, công thức, quy tắc tổng hợp; không nhân dòng |
| T07 | Chuẩn bị dự án và DB riêng | T03–06 | DONE (môi trường) | Backup repo phục hồi khớp hash; 2 SQL backup/restore/CHECKDB PASS; DB V3_1 rỗng/10 schema; dbt debug/parse/guard; 107 kiểm tra T07 PASS; xem T07_ENVIRONMENT_REPORT.md |
| T08 | Nạp Raw và ghi nhật ký | T07 | DONE (Raw) | 16 bảng/2.272.919 dòng; toàn bộ trường khớp nguồn; snapshot/audit, REUSED 0 dòng thêm, A→B→A/rollback/guard; 51 kiểm tra chính thức + 29 fixture cuối PASS; T08_RAW_LOAD_REPORT.md |
| T09 | Transform staging | T08 | DONE (Staging) | 16 nguồn/16 Staging; 2,270,049 giữ, 2,870 trùng loại, 0 cách ly; 58 dbt tests + 80 SQL checks PASS; snapshot/replay, audit/impact/NULL và bảo toàn nguồn; T09_STAGING_REPORT.md |
| T10 | Xây Dimension, Fact và khóa vật lý | T05,T09 | TODO | SQL/dbt tạo bảng đúng grain, Measure tự tính từ raw/stg; PK/FK thật trên SQL Server; test tồn tại khóa và chạy build lại |
| T11 | Xây Data Mart và truy vấn nghiệp vụ | T06,T10 | TODO | Mart được triển khai, trả lời câu hỏi bằng SQL có kết quả đối soát; tỷ lệ/TB tính đúng; mỗi kết luận gắn với quyết định |
| T12 | Kiểm thử tích hợp và nghiệp vụ | T08–11 | TODO | Test kỹ thuật, tình huống vận đơn, ca, chuyến, kho, tồn, giao lại, hoàn, dữ liệu bẩn; log có kết quả, lỗi chưa xử lý phải ghi rõ |
| T13 | Chốt kiến trúc web/Render | T03,T06 | TODO | Xác nhận cô cho phép web thay BI; chọn stack và cách đọc DW, kiểm tra kết nối Render, bảo mật, refresh, chi phí; không Streamlit/Power BI |
| T14 | Xây backend và giao diện phân tích | T11–13 | TODO | Web riêng có bộ lọc, dashboard theo câu hỏi, API/dữ liệu đọc từ chỉ tiêu chuẩn; không tính lại sai logic trong frontend |
| T15 | Deploy Render và đối soát web với SQL | T14 | TODO | URL hoạt động, cách cập nhật, xác nhận bộ lọc và số liệu khớp SQL; công bố mốc dữ liệu nếu dùng snapshot, không gọi là kết nối trực tiếp |
| T16 | Hoàn thiện báo cáo, sơ đồ và demo | T03–15 | TODO | Báo cáo đúng phiên bản, có ví dụ raw→Measure→quyết định, Fact rõ khóa/số đo, Bus Matrix, Mart, ảnh PK/FK, kết quả web và test; người dùng tự giải thích được |
| T17 | Rà soát cuối và bàn giao | T16 | TODO | Kiểm tra theo từng góp ý cô; chạy demo, kiểm tra phục hồi dự án, README, code, dữ liệu, báo cáo và giới hạn; ghi rõ việc còn thiếu |

**Tiến độ hiện tại: 9/17 task DONE trong phạm vi đặc tả/nguồn/môi trường/Raw/Staging, 8 task TODO. T10 chưa triển khai.** Không phải phần trăm công sức, vì task có độ lớn khác nhau.

## 2. Chi tiết task và tiêu chí nghiệm thu (P0 trừ khi có ghi khác)

| Task | Công việc cụ thể | Minh chứng cần lưu |
|---|---|---|
| T03.1 | Mô tả doanh nghiệp giả định và đối tượng sử dụng; phân biệt lấy, kho, chuyển, giao, hoàn, kế hoạch nhân sự | Bảng vai trò/phòng ban và quyết định |
| T03.2 | Viết đầu vào, vấn đề, đầu ra nghiệp vụ (không chỉ DW/Mart/web) | Bảng input → problem → output |
| T03.3 | Đề xuất vài câu hỏi khác nhau, cùng người dùng chọn; nêu thời gian, khu vực, đơn vị so sánh, quyết định; không chốt số câu hỏi theo v2 | Danh sách câu hỏi đã duyệt và mã Qxx |
| T03.4 | Mapping từng câu hỏi với trường nguồn thực tế, xác định chỗ thiếu dữ liệu hoặc giả định | Ma trận Qxx → file/cột → thông tin cần bổ sung |
| T04.1 | Định nghĩa từng số đo bằng ví dụ 1 vận đơn/1 chuyến/1 ngày kho/1 ca; phân biệt pending, failed, completed | Từ điển Measure, ví dụ tính tay |
| T04.2 | Quy định số đo cộng được, tồn tại thời điểm, tỷ lệ/trung bình có trọng số, NULL và mẫu số hợp lệ | Quy tắc tổng hợp và test ví dụ |
| T04.3 | Chốt so sánh năm/tháng/tuần cùng kỳ, cách gán ngày sự kiện, tuần ISO/năm ISO nếu dùng | Quy ước lịch; không so tuần biên thiếu ngày như tuần đầy đủ |
| T05.1 | Chọn quy trình cần Fact, xác định một dòng đại diện gì; sau đó chọn Dimension và Measure | Fact specification, grain duyệt trước |
| T05.2 | Chọn PK/FK, khóa nghiệp vụ, Unknown, role-playing date, surrogate key ổn định; chỉ dùng SCD khi có nhu cầu | Đặc tả PK/FK và lifecycle của khóa |
| T05.3 | Bus Matrix và sơ đồ Fact/Dim tách khóa và Measure theo ý cô; kiểm tra không join khác grain gây nhân dòng | Sơ đồ đọc được, định nghĩa từng Measure |
| T06.1 | Xác định grain, bộ lọc, trường cần lưu, nguồn của từng Mart | Mart specification; mapping phòng ban/Qxx |
| T06.2 | Thiết kế cách dùng chung KPI giữa SQL và web, tổng tử/mẫu số, tồn không cộng qua ngày | Hợp đồng dữ liệu báo cáo |
| T07.1 | Sao lưu baseline, xác minh cấu trúc thư mục, kiểm tra phiên bản môi trường và tạo DB riêng | README setup, không ghi đè DB cũ |
| T07.2 | Cấu hình dbt, schema raw/stg/dw/mart/audit và vùng cách ly; Git ignore secrets/data lớn | Lệnh chạy và kết nối thử |
| T08.1 | Kiểm tra hash và số dòng, nạp 16 CSV nguyên bản, lưu tên batch/file/version | SQL counts, audit log |
| T08.2 | Kiểm tra nạp lại file hiện hành, thay phiên bản, quay lại bản cũ, lỗi giữa chừng rollback | Log replay và A→B→A; xác định rõ snapshot hay append |
| T09.1 | TRIM, chuẩn hóa trạng thái, parse ISO/DD/MM; phân biệt missing với NULL hợp lệ | Mẫu trước/sau, parse error log |
| T09.2 | Dedup có kiểm tra xung đột, xử lý cân nặng, mã tham chiếu lạ, thời gian sai thứ tự | Số lỗi phát hiện, lý do xử lý |
| T09.3 | Đối soát raw→stg theo từng bảng; kiểm tra bên ngoài với reference_clean và injected_errors.csv, không dùng trong mô hình transform | Bảng accepted/duplicate/quarantine; giải thích chênh lệch |
| T10.1 | Dựng Dimension và Fact từ staging, tính Measure từ mốc nghiệp vụ | SQL/dbt models và mẫu truy vết |
| T10.2 | Khai báo PK/FK vật lý bằng phương án tương thích SQL Server/dbt; kiểm tra `sys.key_constraints`, `sys.foreign_keys`, cột khóa và constraint enable/trusted; kiểm tra insert khóa mồ côi bị từ chối trong DB thử | Ảnh/SQL kiểm chứng khóa, test lỗi FK |
| T10.3 | Chạy build lại và kiểm tra không mất constraint, khóa không đổi vô lý khi nguồn danh mục thay đổi | Hai lần chạy, đối soát khóa/dòng, không bịa test đã chạy |
| T11.1 | Tính Mart theo từng Qxx; kiểm tra mỗi Fact tổng hợp về đúng grain trước khi ghép | SQL truy vấn và bảng kết quả |
| T11.2 | Tính tay vài ví dụ, đối soát với Fact và giải thích ý nghĩa nghiệp vụ | Kết quả + hành động quản lý có điều kiện |
| T12.1 | Test nhiều kiện/chuyến, ca không chồng, phân loại không vượt công suất, IN/OUT hợp lệ và tồn không âm | Log kiểm thử nghiệp vụ |
| T12.2 | Test giao lần 2/3, nhập lại kho, chuyển hoàn và hoàn thực sự, pending cuối kỳ | Truy vết ít nhất một ca mẫu mỗi nhánh |
| T12.3 | Test tỷ lệ, trung bình có trọng số, tồn tại thời điểm, không cộng giờ chuyến lặp, số mẫu loại do lỗi | Đối soát KPI với truy vấn độc lập |
| T12.4 | Full build, regression, lỗi còn lại và giới hạn | Log pass/fail, không chỉ đếm số test |
| T13.1 | Hỏi cô về thay BI bằng web và mức liên kết mong muốn; xác minh khả năng truy cập SQL Server từ Render | Quyết định kiến trúc được duyệt |
| T13.2 | Chọn stack riêng (FastAPI/React/Recharts là ứng viên), thiết kế API hoặc snapshot có version, secret/HTTPS/refresh | Sơ đồ luồng đọc dữ liệu, không mở SQL Server gia đình ra Internet tùy tiện |
| T14.1 | Backend chỉ đọc hoặc cung cấp dữ liệu đã chuẩn hóa từ DW/Mart, kiểm tra lọc và truy vấn có tham số | API contract + test |
| T14.2 | Dashboard theo Qxx, có định nghĩa KPI, khoảng thời gian, filter và nhãn mô phỏng | UI và ảnh demo |
| T15.1 | Deploy Render theo cấu hình đã chọn, kiểm tra truy cập và làm mới | URL, cấu hình triển khai, mốc refresh |
| T15.2 | So sánh web với SQL cùng bộ lọc, kiểm tra tháng/tuần/kho/năm, NULL và tỷ lệ | Bảng đối soát giá trị; sửa lỗi trước demo |
| T16.1 | Viết chương bài toán, mô hình và triển khai theo mẫu học phần, cập nhật phân công thực tế | Báo cáo tiếng Việt dễ hiểu |
| T16.2 | Sơ đồ Northwind-style, Bus Matrix, bảng Measure, ảnh SQL có PK/FK, kết quả phân tích và giới hạn | Hình và bảng khớp code |
| T16.3 | Chuẩn bị demo một vận đơn đi qua nhiều kho và giao lại, từ raw đến dashboard; tập trả lời vì sao cần từng bảng/số đo | Kịch bản demo và câu hỏi tự kiểm tra |
| T17.1 | Đối chiếu đầy đủ góp ý giảng viên; kiểm tra file chạy lại, đóng gói và nhật ký hạn chế | Checklist nghiệm thu cuối, handoff cập nhật |

P1 tùy thời gian: benchmark có phương pháp và môi trường ghi rõ, CI/CD, tự động cập nhật lịch, triển khai mô hình lịch sử nếu thực sự có nhu cầu. Không thêm công nghệ hoặc SCD2 chỉ để tăng độ phức tạp.

## 3. Bàn giao sau T09 (trạng thái hiện hành)

T09 DONE ngày 30/11/2026. Xem T09_STAGING_REPORT.md và T09_EVIDENCE_SUMMARY.json:
16 nguồn/16 Staging; 58/58 dbt tests và 80/80 SQL checks PASS;
snapshot UUID cố định trên mọi kết nối, đối soát đủ 16 bảng, cờ chất lượng/audit/impact,
chạy lại cùng phiên bản không nhân bản và bảo toàn Raw/legacy. Đối soát độc lập sau Transform:
7.299 mục lỗi được phát hiện, 1,040 ô không thể phục hồi giữ NULL + ERROR.
T10 là bước phụ thuộc tiếp theo, vẫn TODO; chỉ làm khi có yêu cầu mới.

### Mốc T08 lịch sử

T08 DONE ngày 30/11/2026. Xem T08_RAW_LOAD_REPORT.md và T08_EVIDENCE_SUMMARY.json:
16 bảng Raw, 2.272.919 dòng chính thức; nạp lại 0 dòng thêm; A→B→A, rollback, guard và reader nhất quán PASS.
T09 là bước phụ thuộc tiếp theo, vẫn TODO; chỉ bắt đầu khi có yêu cầu mới.

### Mốc T07 lịch sử

T07 đã nghiệm thu môi trường ngày 30/11/2026, nhánh feature/v3-1-t07.
Xem T07_ENVIRONMENT_REPORT.md và T07_EVIDENCE_SUMMARY.json để phân biệt số đo,
kết quả kiểm tra và dự toán tại mốc T07. Trạng thái T08 mới nhất nằm ở phần trên.
T09–T12 chưa triển khai. Giữ nguyên thiết kế T03–T06.

## 4. Nhật ký tiến độ (cập nhật mỗi phiên)

| Ngày | Task | Trạng thái | Bằng chứng / thay đổi | Việc tiếp theo |
|---|---|---|---|---|
| 30/11/2026 | T01 | DONE | Quy trình chuyển phát qua kho, gom chuyến, trung chuyển nội thành đã thống nhất làm nền | T02 |
| 30/11/2026 | T02 | DONE | ZIP v3.1; manifest, log nguồn sạch 76/76, raw 16/16 | T03 |
| 30/11/2026 | T03 | SUPERSEDED (lịch sử) | Mốc trước khi chốt câu hỏi | Đã thay thế |

Mỗi lần kết thúc chat: cập nhật trạng thái, tên file/commit, log thực tế, quyết định mới, blocker và task tiếp theo. Không ghi DONE khi mới tạo code mà chưa chạy nghiệm thu tương ứng. Cập nhật CONTEXT nếu thay đổi quy trình hoặc kiến trúc.

| 30/11/2026 | T03 | DONE (đặc tả) | 8 câu hỏi, Q4c hiệu chỉnh | T04 |
| 30/11/2026 | T04–T05 | DONE (thiết kế) | Đặc tả đã cập nhật, chưa chạy SQL | T06 |
| 30/11/2026 | T06 | DONE (thiết kế) | T06_MART_CONTRACT: 4 Mart logic, 9 view | T07 audit |

| 30/11/2026 | T07 | DONE (môi trường) | Repo backup 26.785 file khớp hash; SQL backup COPY_ONLY/CHECKSUM + VERIFYONLY/restore/CHECKDB; DB V3_1 rỗng/10 schema; 107 kiểm tra cuối PASS; nhánh feature/v3-1-t07; không commit/push | T08 TODO, chờ yêu cầu mới |

| 30/11/2026 | T08 | DONE (Raw) | 16 bảng/2.272.919 dòng; so sánh tất cả trường; nạp lại REUSED/0 dòng thêm; A→B→A/rollback/guard/reader; 51 kiểm tra chính thức + 29 fixture cuối PASS; data dùng 821.938 MiB; xem T08_RAW_LOAD_REPORT.md | T09 TODO, chờ yêu cầu mới |

| 30/11/2026 | T09 | DONE (Staging) | 55 model, 58 dbt tests, 80 SQL checks, 15 tình huống PASS; 2,270,049 giữ + 2,870 trùng + 0 cách ly; snapshot/replay/Raw/legacy/đối soát độc lập; T09_STAGING_REPORT.md | T10 TODO, chờ yêu cầu mới |
