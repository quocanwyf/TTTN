# DEMO IMPLEMENTATION PLAN

## Mục tiêu

Hoàn thiện pipeline webcam end-to-end để demo và phản biện. `docs` mô tả nghiệp vụ; code, test và hành vi chạy thật mới xác nhận một hạng mục đã hoàn thành.

ESP32-CAM không nằm trên đường găng và được xếp cuối.

## Trạng thái hiện tại

- **Phase hiện tại:** Phase 6 — Deferred
- **Session tiếp theo:** Session 6.16 — validation multi-camera/RTSP; ESP32-CAM vẫn làm cuối
- **Trạng thái:** `PHASE_6_PARTIAL` — release `DEMO_READY` giữ nguyên; anti-spoof đã đạt monitor cho live sáng/màn hình, các gate phần cứng còn `BLOCKED`
- **File cần đọc khi bắt đầu session mới:** file này, `SESSION-LOG.md`, và file phase hiện tại
- **Nguồn trạng thái chi tiết:** [`SESSION-LOG.md`](./SESSION-LOG.md)

## Luồng demo bắt buộc

```text
Đăng ký
├─ Admin đăng ký trực tiếp cư dân/nhân viên
├─ Admin tạo invitation token + QR cho cư dân tự đăng ký
└─ Admin đăng ký visitor + người bảo lãnh

Nhận dạng
├─ User active                         -> GRANTED -> AccessLog
├─ Visitor còn hạn + host hợp lệ       -> GRANTED -> AccessLog
├─ User inactive / visitor hết hạn     -> DENIED, không thành Unknown
└─ Không có danh tính hợp lệ           -> UNKNOWN -> UnknownLog

Access Control
├─ 3 frame liên tiếp
├─ Presence tracking
├─ Cooldown
├─ Direction IN/OUT
└─ Manual correction
```

## Thứ tự phase

1. [`PHASE-0-BASELINE.md`](./PHASE-0-BASELINE.md) — test, build, runtime lỗi chắc chắn, fresh DB.
2. [`PHASE-1-DOMAIN-ENROLLMENT.md`](./PHASE-1-DOMAIN-ENROLLMENT.md) — domain, cư dân, visitor, request approval.
3. [`PHASE-2-RECOGNITION-PIPELINE.md`](./PHASE-2-RECOGNITION-PIPELINE.md) — matching, authorization, webcam, AccessLog, Unknown.
4. [`PHASE-3-DEMO-UI.md`](./PHASE-3-DEMO-UI.md) — Dashboard, lịch sử, thống kê, settings, Excel.
5. [`PHASE-4-INVITATION-SECURITY.md`](./PHASE-4-INVITATION-SECURITY.md) — invitation QR, privacy, RBAC và vận hành cơ sở.
6. [`PHASE-5-VALIDATION-DEMO.md`](./PHASE-5-VALIDATION-DEMO.md) — soak test, rehearsal, video dự phòng, phản biện.
7. [`PHASE-6-DEFERRED.md`](./PHASE-6-DEFERRED.md) — tính năng hoãn; ESP32-CAM ở cuối cùng.

## Quy tắc track session

Khi bắt đầu một session:

1. Đọc `README.md`, `SESSION-LOG.md` và đúng file phase hiện tại.
2. Đổi `Status` trong `SESSION-LOG.md` thành `IN_PROGRESS`.
3. Chỉ chọn một session con có gate cụ thể.
4. Không chuyển phase nếu gate phase hiện tại chưa đạt.

Khi kết thúc một session:

1. Ghi file đã thay đổi.
2. Ghi lệnh kiểm chứng và kết quả thật.
3. Ghi lỗi/blocker còn lại.
4. Chỉ đánh dấu `[x]` khi đã chạy kiểm chứng.
5. Cập nhật `Phase hiện tại` và `Session tiếp theo` trong file này.

## Định nghĩa `DEMO_READY`

- Fresh DB dựng được.
- Backend, model và embedding cache khởi động được.
- Backend test và frontend build đều xanh.
- Enroll được user và visitor bằng ảnh thật.
- Invitation token dùng đúng một lần.
- Webcam nhận user và visitor.
- Inactive/expired bị từ chối đúng.
- Unknown tạo đúng một log mỗi track.
- IN/OUT, presence, cooldown và manual correction hoạt động.
- Dashboard, lịch sử, thống kê và Excel đúng timezone Việt Nam.
- Chạy liên tục ít nhất 30 phút không crash.
- Có video demo dự phòng.

## Bàn giao demo

- Runbook và câu trả lời phản biện: [`DEMO-RUNBOOK.md`](./DEMO-RUNBOOK.md).
- Video dự phòng: [`../../demo-artifacts/TTTN-demo-backup.mp4`](../../demo-artifacts/TTTN-demo-backup.mp4).
- Bằng chứng Phase 5: [`PHASE-5-VALIDATION-DEMO.md`](./PHASE-5-VALIDATION-DEMO.md)
  và [`SESSION-LOG.md`](./SESSION-LOG.md).
