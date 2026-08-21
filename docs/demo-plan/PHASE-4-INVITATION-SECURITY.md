# PHASE 4 — INVITATION VÀ SECURITY CƠ SỞ

## Mục tiêu phase

Cư dân chỉ tự đăng ký bằng lời mời riêng; dữ liệu sinh trắc học không còn public trực tiếp.

## Session 4.1 — Enrollment invitation

- [ ] Tạo bảng `enrollment_invitation`.
- [ ] Admin tạo/list/revoke invitation.
- [ ] Token ngẫu nhiên, chỉ lưu hash.
- [ ] Token một lần, có expiry và chống submit đồng thời.
- [ ] Invitation gắn cố định full_name, user_code, role và phone nếu cần.
- [ ] API public kiểm tra token nhưng không lộ dữ liệu thừa.

## Session 4.2 — Self-service bằng token + QR

- [ ] `/self-service` không token thì không đăng ký được.
- [ ] Tên, mã cư dân và role chỉ đọc.
- [ ] Submit bắt buộc token hợp lệ.
- [ ] Token used được cập nhật cùng transaction tạo request.
- [ ] Admin UI có nút tạo lời mời, link và QR.
- [ ] Rate limit và giới hạn upload endpoint public.
- [ ] Test token sai, hết hạn, revoked, dùng lại và concurrent submit.

## Session 4.3 — Privacy, RBAC và secret

- [ ] Không mount public toàn bộ `/media`.
- [ ] Ảnh enrollment/unknown chỉ đọc qua endpoint có JWT/RBAC.
- [ ] Retention đọc config DB thật.
- [ ] CORS chỉ cho origin cần thiết.
- [ ] Camera list không public connection string.
- [ ] System config và recognition test yêu cầu auth.
- [ ] Không dùng JWT secret mặc định khi demo.
- [ ] Đổi mật khẩu Super Admin và có UI đổi mật khẩu tối thiểu.
- [ ] Media root resolve ổn định, không phụ thuộc working directory.

### Gate Phase 4

- Không invitation hợp lệ thì không thể tạo request.
- Identity trong invitation không thể sửa bằng request thủ công.
- Người chưa đăng nhập không xem được ảnh sinh trắc học.

