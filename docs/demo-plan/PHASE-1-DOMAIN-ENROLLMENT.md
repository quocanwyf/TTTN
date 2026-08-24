# PHASE 1 — DOMAIN VÀ ENROLLMENT

## Mục tiêu phase

Tạo được user và visitor hợp lệ bằng ảnh thật; approve/reject request chạy transaction an toàn.

## Session 1.1 — Chuẩn hóa domain

- [x] Đồng bộ `User`, `Visitor`, `FaceEmbedding`, `AccessLog`, `EnrollmentRequest` giữa SQL và SQLAlchemy.
- [x] Chốt `phone` chỉ giữ trong request; `User` không có cột `phone`.
- [x] Chốt status `PENDING/APPROVED/REJECTED`.
- [x] Giữ constraint một embedding/AccessLog chỉ thuộc user hoặc visitor.
- [x] Chuẩn hóa UTC khi lưu và ISO timezone khi trả API.

## Session 1.2 — Admin enrollment cư dân

- [x] Nhận 5-8 ảnh.
- [x] Validate extension, MIME, dung lượng, decode và đúng một khuôn mặt.
- [x] Không tạo User nếu dưới 5 ảnh hợp lệ.
- [x] Transaction User + files + embeddings.
- [x] Rollback và dọn file khi lỗi.
- [x] Reload embedding cache sau commit.
- [x] Test bằng ảnh người thật.

## Session 1.3 — Visitor có người bảo lãnh

- [x] `host_user_id` bắt buộc.
- [x] Host phải tồn tại, active và có role cư dân/nhân viên.
- [x] Validate `valid_from < valid_until`.
- [x] Transaction Visitor + files + embeddings.
- [x] Không tạo Visitor nếu toàn bộ ảnh lỗi.
- [x] Vô hiệu hóa visitor phải cập nhật matching/cache đúng.
- [x] Test visitor còn hạn, hết hạn và host inactive.

## Session 1.4 — Sửa request approval hiện tại

- [x] Frontend/backend/DB dùng cùng status.
- [x] Không truyền field không tồn tại vào User.
- [x] Approve chạy một transaction.
- [x] Không approve nếu không tạo được embedding nào.
- [x] Reject không tạo User.
- [x] Hai request trùng `user_code` được xử lý rõ.
- [x] Test submit, approve, reject và retry sau lỗi.

### Gate Phase 1

- Admin enroll user thành công.
- Tạo visitor có host thành công.
- Approve request tạo user và embedding thành công.
- User/visitor mới có mặt trong cache mà không restart backend.
