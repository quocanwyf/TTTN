# PHASE 3 — DEMO UI

## Mục tiêu phase

Mọi màn hình xuất hiện trong kịch bản demo đều chạy thật, không placeholder và không endpoint 501.

## Session 3.1 — Dashboard realtime

- [ ] Webcam preview và bbox đúng.
- [ ] Hiển thị đúng user/visitor/unknown/denied.
- [ ] Demo Mode không giữ state cũ trong WebSocket callback.
- [ ] Feed realtime đúng subject.
- [ ] Stats refresh sau access event.
- [ ] Stop/start và reconnect không tạo connection trùng.
- [ ] Hiển thị DB/camera error rõ.

## Session 3.2 — AccessLog và manual correction

- [ ] Danh sách hỗ trợ user và visitor.
- [ ] Filter ngày, subject và direction.
- [ ] Timezone Việt Nam đúng.
- [ ] Current status đúng.
- [ ] Manual correction chỉ Super Admin.
- [ ] Có source, note và created_by_admin.

## Session 3.3 — Unknown, visitor và settings

- [ ] Unknown list/review/delete/filter hoạt động.
- [ ] Visitor hiển thị host và trạng thái hiệu lực.
- [ ] Settings sửa threshold, T-absence, cooldown và retention.
- [ ] Validate từng config key.
- [ ] Config mới được áp dụng mà không sửa code.

## Session 3.4 — Excel và dọn menu demo

- [ ] Excel dùng đúng bộ lọc.
- [ ] Có tên/mã user hoặc visitor, timezone, camera, source, note.
- [ ] File mở được bằng Excel.
- [ ] Ẩn Evaluation/Benchmark và trang placeholder nếu chưa triển khai.

### Gate Phase 3

- Không còn thao tác trong kịch bản demo dẫn tới placeholder, 500 hoặc 501.
- Dashboard, lịch sử, statistics và Excel phản ánh cùng dữ liệu.

