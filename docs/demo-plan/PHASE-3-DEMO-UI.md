# PHASE 3 — DEMO UI

## Mục tiêu phase

Mọi màn hình xuất hiện trong kịch bản demo đều chạy thật, không placeholder và không endpoint 501.

## Session 3.1 — Dashboard realtime

- [x] Webcam preview và bbox đúng.
- [x] Hiển thị đúng user/visitor/unknown/denied.
- [x] Demo Mode không giữ state cũ trong WebSocket callback.
- [x] Feed realtime đúng subject.
- [x] Stats refresh sau access event.
- [x] Stop/start và reconnect không tạo connection trùng.
- [x] Hiển thị DB/camera error rõ.

## Session 3.2 — AccessLog và manual correction

- [x] Danh sách hỗ trợ user và visitor.
- [x] Filter ngày, subject và direction.
- [x] Timezone Việt Nam đúng.
- [x] Current status đúng.
- [x] Manual correction chỉ Super Admin.
- [x] Có source, note và created_by_admin.

## Session 3.3 — Unknown, visitor và settings

- [x] Unknown list/review/delete/filter hoạt động.
- [x] Visitor hiển thị host và trạng thái hiệu lực.
- [x] Settings sửa threshold, T-absence, cooldown và retention.
- [x] Validate từng config key.
- [x] Config mới được áp dụng mà không sửa code.

## Session 3.4 — Excel và dọn menu demo

- [x] Excel dùng đúng bộ lọc.
- [x] Có tên/mã user hoặc visitor, timezone, camera, source, note.
- [x] File mở được bằng Excel.
- [x] Ẩn Evaluation/Benchmark và trang placeholder nếu chưa triển khai.

### Gate Phase 3

- Không còn thao tác trong kịch bản demo dẫn tới placeholder, 500 hoặc 501.
- Dashboard, lịch sử, statistics và Excel phản ánh cùng dữ liệu.
