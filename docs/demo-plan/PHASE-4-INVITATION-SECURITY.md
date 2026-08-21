# PHASE 4 — INVITATION VÀ SECURITY CƠ SỞ

## Mục tiêu phase

Cư dân chỉ tự đăng ký bằng lời mời riêng; dữ liệu sinh trắc học không còn public trực tiếp.

## Session 4.1 — Enrollment invitation

- [x] Tạo bảng `enrollment_invitation`.
- [x] Admin tạo/list/revoke invitation.
- [x] Token ngẫu nhiên, chỉ lưu hash.
- [x] Token một lần, có expiry và chống submit đồng thời.
- [x] Invitation gắn cố định full_name, user_code, role và phone nếu cần.
- [x] API public kiểm tra token nhưng không lộ dữ liệu thừa.

## Session 4.2 — Self-service bằng token + QR

- [x] `/self-service` không token thì không đăng ký được.
- [x] Tên, mã cư dân và role chỉ đọc.
- [x] Submit bắt buộc token hợp lệ.
- [x] Token used được cập nhật cùng transaction tạo request.
- [x] Admin UI có nút tạo lời mời, link và QR.
- [x] Rate limit và giới hạn upload endpoint public.
- [x] Test token sai, hết hạn, revoked, dùng lại và concurrent submit.

## Session 4.3 — Privacy, RBAC và secret

- [x] Không mount public toàn bộ `/media`.
- [x] Ảnh enrollment/unknown chỉ đọc qua endpoint có JWT/RBAC.
- [x] Retention đọc config DB thật.
- [x] CORS chỉ cho origin cần thiết.
- [x] Camera list không public connection string.
- [x] System config và recognition test yêu cầu auth.
- [x] Không dùng JWT secret mặc định khi demo.
- [x] Đổi mật khẩu Super Admin và có UI đổi mật khẩu tối thiểu.
- [x] Media root resolve ổn định, không phụ thuộc working directory.

## Kết quả

- **Status:** `DONE` (2026-08-21).
- Gate API thật đạt: anonymous bị chặn ở camera/media/recognition; invitation revoked trả 410; hai submit đồng thời cùng token trả đúng `200,410`.

### Gate Phase 4

- Không invitation hợp lệ thì không thể tạo request.
- Identity trong invitation không thể sửa bằng request thủ công.
- Người chưa đăng nhập không xem được ảnh sinh trắc học.
