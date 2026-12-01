"""Update only the requested CONTEXT/TASKS after final T09 acceptance is DONE."""
from __future__ import annotations
import hashlib
import json
import re
import zipfile
from environment import ROOT
from t09_support import EVIDENCE,dump

def update():
    s=json.loads((ROOT/'docs/v3_1/T09_EVIDENCE_SUMMARY.json').read_text(encoding='utf-8'))
    if s['status']!='DONE':raise RuntimeError('T09_DONE_EVIDENCE_REQUIRED')
    context_path=ROOT/'docs/v3_1/ExpressCourierDW_v3_1_CONTEXT_UPDATED.md'
    tasks_path=ROOT/'docs/v3_1/ExpressCourierDW_v3_1_TASKS_UPDATED.md'
    context=context_path.read_text(encoding='utf-8');tasks=tasks_path.read_text(encoding='utf-8')
    if context.startswith('# CẬP NHẬT T09'):raise RuntimeError('T09_CONTEXT_ALREADY_UPDATED')
    backup=EVIDENCE/'context_tasks_before_T09.zip'
    if backup.exists():raise RuntimeError('T09_DOC_CHECKPOINT_ALREADY_EXISTS')
    with zipfile.ZipFile(backup,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for p in (context_path,tasks_path):z.write(p,p.name)
    with zipfile.ZipFile(backup) as z:
        assert all(z.read(p.name)==p.read_bytes() for p in (context_path,tasks_path))
    t=s['row_totals'];a=s['SQL_acceptance'];d=s['dbt_tests']
    prefix=f'''# CẬP NHẬT T09 ĐÃ NGHIỆM THU — 30/11/2026

T09 DONE trong phạm vi Staging; ưu tiên phần này hơn trạng thái lịch sử bên dưới.
T03–T06 giữ nguyên. T10 trở đi TODO, chưa bắt đầu; không tự chuyển giai đoạn.

| Nội dung | Kết quả thực tế |
|---|---|
| dbt | 16 nguồn, 16 Staging và {s['technical_model_count']} model kỹ thuật; 55/55 model và {d['passed']}/{d['total']} test PASS trên SQL Server |
| Snapshot | `{s['binding']['snapshot_id']}` — READY; version `{s['binding']['dataset_version']}` |
| Đọc nhất quán | UUID cố định cho cả lượt, điều kiện snapshot trên mọi nguồn và pre-hook binding; 4 kết nối/16 nguồn không phụ thuộc SESSION_CONTEXT; loại trừ 297 fixture; active switch thử trong transaction rollback PASS |
| Đối soát | {t['raw']:,} Raw = {t['retained']:,} giữ + {t['duplicates_removed']:,} trùng loại + {t['quarantined']:,} cách ly; mỗi dòng đúng một nhóm cuối cùng |
| Chất lượng | VALID {t['retained_quality']['VALID']:,}; NORMALIZED {t['retained_quality']['NORMALIZED']:,}; RETAINED_INVALID {t['retained_quality']['RETAINED_INVALID']:,}; NULL/ERROR/N/A/chưa phát sinh riêng |
| Nghiệp vụ | 100 OUT sai thành NULL/UNKNOWN_PRESENCE, không tự suy còn kho; 47 ready năm 2026 giữ nguyên; 773 chuyến chuyển hỗn hợp; WORKED/OFF/ABSENT; hard capacity khác định mức |
| Phạm vi ảnh hưởng | Cờ theo trường/quan hệ; lỗi nhân viên/ca chỉ Q6 theo ngày tin cậy, khu vực/dịch vụ theo ngày tạo, OUT từ IN đã xác minh; thiếu mốc thì mở rộng scope; không loại cả dòng vì một trường lỗi |
| Audit | TransformRun/TransformPublication, dq_issue, DQIssueHistory, dq_impact, quarantine; chạy lại cùng processing version không đổi count/checksum hoặc thêm khóa ledger |
| Nghiệm thu | {a['passed']}/{a['total']} SQL checks; {len(s['scenario_checks']['checks'])} tình huống; dbt {d['passed']}/{d['total']}; snapshot/replay PASS; không cộng các lượt lặp thành test độc lập |
| Đối soát độc lập | 7.299/7.299 mục chèn lỗi được phát hiện sau Transform; {s['irrecoverable_cells_compared_to_clean']:,} ô không thể phục hồi giữ NULL + ERROR; 0 thay đổi ngoài giải thích; không dùng clean/journal làm nguồn sửa |
| Dung lượng | Data dùng {s['capacity_final']['data_used_mib']:.3f} MiB; data peak quan sát {s['capacity_peak_observed']['data_used_mib']:.3f} MiB, log peak {s['capacity_peak_observed']['log_used_mib']:.3f} MiB; mẫu danh nghĩa mỗi 2 giây, không phải đỉnh tuyệt đối |
| Bảo toàn | Tất cả trường/metadata Raw so lại CSV; ZIP không đổi hash; catalog/cột/khóa/FK/số dòng legacy không đổi; không commit/push; nhánh feature/v3-1-t07 |
| Bàn giao | T09_STAGING_REPORT.md, T09_EVIDENCE_SUMMARY.json, sql/v3_1/T09_Reconcile.sql và logs/t09 |
| Tiếp theo | T10 TODO; chưa tạo Fact/Dimension/Data Mart/web. Reader downstream phải kiểm tra publication SUCCESS và cùng _run_id ở đủ 16 bảng |

Giữ 8 câu hỏi, 6 Fact, 12 Dimension, 4 Mart và 9 view báo cáo đã duyệt.
Các bảng kỹ thuật T09 không phải Fact/Dimension/Mart bổ sung. Chỉ dùng cờ cho đúng Measure,
không lọc bỏ toàn bộ RETAINED_INVALID hoặc công bố tồn/backlog đầy đủ khi coverage chưa đủ.

---

'''
    context=prefix+context
    context=context.replace('T01–T08 DONE trong phạm vi ghi rõ; T08 đã nạp Raw chính thức 2.272.919 dòng. T09–T17 TODO; chưa xây staging/Fact/Dimension/Mart/web.',
      'T01–T09 DONE trong phạm vi ghi rõ; T09 đã nghiệm thu Staging và cờ chất lượng. T10–T17 TODO; chưa xây Fact/Dimension/Mart/web.')
    row=f"| T09 | Transform staging | T08 | DONE (Staging) | 16 nguồn/16 Staging; {t['retained']:,} giữ, {t['duplicates_removed']:,} trùng loại, {t['quarantined']:,} cách ly; {d['passed']} dbt tests + {a['passed']} SQL checks PASS; snapshot/replay, audit/impact/NULL và bảo toàn nguồn; T09_STAGING_REPORT.md |"
    tasks,count=re.subn(r'^\| T09 \| Transform staging \| T08 \| TODO \|.*$',row,tasks,flags=re.MULTILINE)
    if count!=1:raise RuntimeError('EXPECTED_ONE_T09_TODO_ROW')
    tasks=re.sub(r'\*\*Tiến độ hiện tại:.*?\*\*','**Tiến độ hiện tại: 9/17 task DONE trong phạm vi đặc tả/nguồn/môi trường/Raw/Staging, 8 task TODO. T10 chưa triển khai.**',tasks,count=1)
    tasks=tasks.replace('## 3. Bàn giao sau T08 (trạng thái hiện hành)',f'''## 3. Bàn giao sau T09 (trạng thái hiện hành)

T09 DONE ngày 30/11/2026. Xem T09_STAGING_REPORT.md và T09_EVIDENCE_SUMMARY.json:
16 nguồn/16 Staging; {d['passed']}/{d['total']} dbt tests và {a['passed']}/{a['total']} SQL checks PASS;
snapshot UUID cố định trên mọi kết nối, đối soát đủ 16 bảng, cờ chất lượng/audit/impact,
chạy lại cùng phiên bản không nhân bản và bảo toàn Raw/legacy. Đối soát độc lập sau Transform:
7.299 mục lỗi được phát hiện, {s['irrecoverable_cells_compared_to_clean']:,} ô không thể phục hồi giữ NULL + ERROR.
T10 là bước phụ thuộc tiếp theo, vẫn TODO; chỉ làm khi có yêu cầu mới.

### Mốc T08 lịch sử''')
    tasks+=f"\n| 30/11/2026 | T09 | DONE (Staging) | 55 model, {d['passed']} dbt tests, {a['passed']} SQL checks, {len(s['scenario_checks']['checks'])} tình huống PASS; {t['retained']:,} giữ + {t['duplicates_removed']:,} trùng + {t['quarantined']:,} cách ly; snapshot/replay/Raw/legacy/đối soát độc lập; T09_STAGING_REPORT.md | T10 TODO, chờ yêu cầu mới |\n"
    context_path.write_text(context,encoding='utf-8');tasks_path.write_text(tasks,encoding='utf-8')
    dump(EVIDENCE/'context_tasks_update.json',{'status':'PASS','backup':str(backup),'files':[str(context_path),str(tasks_path)],'T09':'DONE','T10':'TODO',
      'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (context_path,tasks_path)}})
    print('Updated CONTEXT/TASKS: T09 DONE; T10 TODO; original documents checkpointed')

if __name__=='__main__':update()
