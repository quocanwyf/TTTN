# PHASE 1 — DOMAIN VÀ ENROLLMENT

## Mục tiêu phase

Tạo được user và visitor hợp lệ bằng ảnh thật; approve/reject request chạy transaction an toàn.

## Session 1.1 — Chuẩn hóa domain

- [ ] Đồng bộ `User`, `Visitor`, `FaceEmbedding`, `AccessLog`, `EnrollmentRequest` giữa SQL và SQLAlchemy.
- [ ] Chốt có lưu `phone` trong User hay chỉ giữ trong request.
- [ ] Chốt status `PENDING/APPROVED/REJECTED`.
- [ ] Giữ constraint một embedding/AccessLog chỉ thuộc user hoặc visitor.
- [ ] Chuẩn hóa UTC khi lưu và ISO timezone khi trả API.

## Session 1.2 — Admin enrollment cư dân

- [ ] Nhận 5-8 ảnh.
- [ ] Validate extension, MIME, dung lượng, decode và đúng một khuôn mặt.
- [ ] Không tạo User nếu dưới 5 ảnh hợp lệ.
- [ ] Transaction User + files + embeddings.
- [ ] Rollback và dọn file khi lỗi.
- [ ] Reload embedding cache sau commit.
- [ ] Test bằng ảnh người thật.

## Session 1.3 — Visitor có người bảo lãnh

- [ ] `host_user_id` bắt buộc.
- [ ] Host phải tồn tại, active và có role được phép bảo lãnh.
- [ ] Validate `valid_from < valid_until`.
- [ ] Transaction Visitor + files + embeddings.
- [ ] Không tạo Visitor nếu toàn bộ ảnh lỗi.
- [ ] Vô hiệu hóa visitor phải cập nhật matching/cache đúng.
- [ ] Test visitor còn hạn, hết hạn và host inactive.

## Session 1.4 — Sửa request approval hiện tại

- [ ] Frontend/backend/DB dùng cùng status.
- [ ] Không truyền field không tồn tại vào User.
- [ ] Approve chạy một transaction.
- [ ] Không approve nếu không tạo được embedding nào.
- [ ] Reject không tạo User.
- [ ] Hai request trùng `user_code` được xử lý rõ.
- [ ] Test submit, approve, reject và retry sau lỗi.

### Gate Phase 1

- Admin enroll user thành công.
- Tạo visitor có host thành công.
- Approve request tạo user và embedding thành công.
- User/visitor mới có mặt trong cache mà không restart backend.

