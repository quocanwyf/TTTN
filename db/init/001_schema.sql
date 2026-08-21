-- Schema: Hệ thống điểm danh & kiểm soát ra vào bằng nhận dạng khuôn mặt
-- Nguồn: docs/06-Database.md v1.2 (mentor review 13/07/2026)
-- Thứ tự tạo bảng tôn trọng phụ thuộc FK: Admin, Camera -> User -> FaceEmbedding, AccessLog, ...
-- Đây là nguồn schema duy nhất cho fresh DB; mọi bảng/cột phải được khai báo trực tiếp tại đây.

CREATE EXTENSION IF NOT EXISTS vector;

-- =========================================================
-- 7. Enrollment Invitation + Request (Self-Service)
-- =========================================================
CREATE TABLE enrollment_invitation (
    invitation_id BIGSERIAL PRIMARY KEY,
    token_hash VARCHAR(64) NOT NULL UNIQUE,
    full_name VARCHAR(100) NOT NULL,
    user_code VARCHAR(30) NOT NULL,
    email VARCHAR(100), phone VARCHAR(20),
    role VARCHAR(20) NOT NULL CHECK (role IN ('resident', 'staff', 'contractor')),
    expires_at TIMESTAMPTZ NOT NULL,
    is_revoked BOOLEAN NOT NULL DEFAULT FALSE,
    used_at TIMESTAMPTZ,
    created_by BIGINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_enrollment_invitation_expiry ON enrollment_invitation (expires_at);

CREATE TABLE enrollment_request (
    request_id BIGSERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    user_code VARCHAR(30) NOT NULL,
    email VARCHAR(100),
    phone VARCHAR(20),
    role VARCHAR(20) NOT NULL DEFAULT 'resident' CHECK (role IN ('resident', 'staff', 'contractor')),
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED')),
    notes VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE enrollment_request_image (
    image_id BIGSERIAL PRIMARY KEY,
    request_id BIGINT NOT NULL REFERENCES enrollment_request(request_id) ON DELETE CASCADE,
    image_path VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- =========================================================
-- 1. Admin
-- =========================================================
CREATE TABLE admin (
    admin_id      BIGSERIAL PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    email         VARCHAR(100) NOT NULL,
    full_name     VARCHAR(100) NOT NULL,
    role          VARCHAR(20)  NOT NULL CHECK (role IN ('super_admin', 'staff')),
    is_active     BOOLEAN      NOT NULL DEFAULT true,
    must_change_password BOOLEAN NOT NULL DEFAULT true,
    token_version INT NOT NULL DEFAULT 0,
    created_at    TIMESTAMP    NOT NULL DEFAULT now(),
    updated_at    TIMESTAMP    NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX ux_admin_username ON admin (username);
CREATE UNIQUE INDEX ux_admin_email ON admin (email);
ALTER TABLE enrollment_invitation ADD CONSTRAINT fk_enrollment_invitation_admin FOREIGN KEY (created_by) REFERENCES admin(admin_id);

-- =========================================================
-- 6. Camera (tạo sớm vì AccessLog/UnknownLog FK tới đây)
-- =========================================================
CREATE TABLE camera (
    camera_id         SERIAL PRIMARY KEY,
    camera_name       VARCHAR(50)  NOT NULL,
    location          VARCHAR(100),
    connection_string VARCHAR(255) NOT NULL,
    status            VARCHAR(20)  NOT NULL DEFAULT 'OFFLINE' CHECK (status IN ('ONLINE', 'OFFLINE', 'ERROR')),
    last_heartbeat    TIMESTAMP,
    updated_at        TIMESTAMP    NOT NULL DEFAULT now()
);
CREATE INDEX ix_camera_status ON camera (status);

-- =========================================================
-- 2. User
-- =========================================================
CREATE TABLE "user" (
    user_id     BIGSERIAL PRIMARY KEY,
    user_code   VARCHAR(30)  NOT NULL,
    full_name   VARCHAR(100) NOT NULL,
    email       VARCHAR(100) UNIQUE,
    role        VARCHAR(20)  NOT NULL DEFAULT 'resident' CHECK (role IN ('resident', 'staff', 'contractor')),
    is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
    created_by  BIGINT       NOT NULL REFERENCES admin (admin_id)
);
CREATE UNIQUE INDEX ux_user_code ON "user" (user_code);
CREATE INDEX ix_user_is_active ON "user" (is_active);
CREATE INDEX ix_user_fullname ON "user" (full_name);

-- =========================================================
-- 3. FaceEmbedding
-- =========================================================
CREATE TABLE visitor (
    visitor_id   BIGSERIAL PRIMARY KEY,
    full_name    VARCHAR(100) NOT NULL,
    phone        VARCHAR(20),
    host_user_id BIGINT NOT NULL REFERENCES "user"(user_id),
    valid_from   TIMESTAMPTZ NOT NULL DEFAULT now(),
    valid_until  TIMESTAMPTZ NOT NULL,
    is_active    BOOLEAN NOT NULL DEFAULT TRUE,
    created_by   BIGINT NOT NULL REFERENCES admin(admin_id),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ck_visitor_valid_range CHECK (valid_from < valid_until)
);

CREATE TABLE face_embedding (
    embedding_id      BIGSERIAL PRIMARY KEY,
    user_id           BIGINT REFERENCES "user"(user_id),
    visitor_id        BIGINT REFERENCES visitor(visitor_id),
    embedding_vector  VECTOR(512) NOT NULL,
    source_image_path VARCHAR(255) NOT NULL,
    is_active         BOOLEAN   NOT NULL DEFAULT true,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Ràng buộc: Một embedding chỉ thuộc về user hoặc visitor, không phải cả hai (hoặc không ai)
ALTER TABLE face_embedding ADD CONSTRAINT chk_embedding_subject CHECK (
    (user_id IS NOT NULL AND visitor_id IS NULL) OR 
    (user_id IS NULL AND visitor_id IS NOT NULL)
);

CREATE INDEX ix_face_embedding_user ON face_embedding (user_id);
CREATE INDEX ix_face_embedding_visitor ON face_embedding (visitor_id);
CREATE INDEX ix_face_embedding_active ON face_embedding (is_active);

-- =========================================================
-- 4. AccessLog (immutable, chỉ INSERT)
-- =========================================================
CREATE TABLE access_log (
    access_log_id    BIGSERIAL PRIMARY KEY,
    user_id          BIGINT      REFERENCES "user" (user_id),
    visitor_id       BIGINT      REFERENCES visitor (visitor_id),
    event_time       TIMESTAMPTZ NOT NULL DEFAULT now(),
    direction        VARCHAR(10) NOT NULL CHECK (direction IN ('IN', 'OUT')),
    camera_id        INT         REFERENCES camera (camera_id),
    source           VARCHAR(10) NOT NULL DEFAULT 'AUTO' CHECK (source IN ('AUTO', 'MANUAL')),
    created_by_admin BIGINT      REFERENCES admin (admin_id),
    note             VARCHAR(255),
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_accesslog_subject CHECK (
        (user_id IS NOT NULL AND visitor_id IS NULL) OR 
        (user_id IS NULL AND visitor_id IS NOT NULL)
    )
);
CREATE INDEX ix_accesslog_user_time ON access_log (user_id, event_time DESC);
CREATE INDEX ix_accesslog_visitor_time ON access_log (visitor_id, event_time DESC);
CREATE INDEX ix_accesslog_time ON access_log (event_time);

-- =========================================================
-- 5. UnknownLog
-- =========================================================
CREATE TABLE unknown_log (
    unknown_log_id      BIGSERIAL PRIMARY KEY,
    image_path          VARCHAR(255) NOT NULL,
    captured_at         TIMESTAMPTZ  NOT NULL DEFAULT now(),
    camera_id           INT          NOT NULL REFERENCES camera (camera_id),
    max_similarity_score FLOAT,
    is_reviewed         BOOLEAN      NOT NULL DEFAULT false
);
CREATE INDEX ix_unknownlog_captured_at ON unknown_log (captured_at);
CREATE INDEX ix_unknownlog_camera ON unknown_log (camera_id);

-- =========================================================
-- 7. SystemConfig
-- =========================================================
CREATE TABLE system_config (
    config_key   VARCHAR(50) PRIMARY KEY,
    config_value VARCHAR(255) NOT NULL,
    description  VARCHAR(255),
    updated_at   TIMESTAMP    NOT NULL DEFAULT now(),
    updated_by   BIGINT       REFERENCES admin (admin_id)
);

-- =========================================================
-- 8. EvaluationResult
-- =========================================================
CREATE TABLE evaluation_result (
    evaluation_id          BIGSERIAL PRIMARY KEY,
    model_name             VARCHAR(50) NOT NULL,
    model_type             VARCHAR(20) NOT NULL CHECK (model_type IN ('detection', 'recognition')),
    test_condition         VARCHAR(50) NOT NULL,
    status                 VARCHAR(10) NOT NULL DEFAULT 'RUNNING' CHECK (status IN ('RUNNING', 'DONE', 'FAILED')),
    avg_inference_time_ms  FLOAT,
    accuracy               FLOAT,
    precision_score        FLOAT,
    recall_score           FLOAT,
    f1_score               FLOAT,
    far                    FLOAT,
    frr                    FLOAT,
    fps                    FLOAT,
    evaluated_at           TIMESTAMP NOT NULL DEFAULT now(),
    evaluated_by           BIGINT    NOT NULL REFERENCES admin (admin_id)
);
CREATE INDEX ix_evalresult_model ON evaluation_result (model_name, model_type);
CREATE INDEX ix_evalresult_condition ON evaluation_result (test_condition);

-- =========================================================
-- 9. PasswordResetToken
-- =========================================================
CREATE TABLE password_reset_token (
    token_id   BIGSERIAL PRIMARY KEY,
    admin_id   BIGINT       NOT NULL REFERENCES admin (admin_id),
    token_hash VARCHAR(255) NOT NULL,
    expires_at TIMESTAMP    NOT NULL,
    is_used    BOOLEAN      NOT NULL DEFAULT false,
    created_at TIMESTAMP    NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX ux_resettoken_hash ON password_reset_token (token_hash);
CREATE INDEX ix_resettoken_admin ON password_reset_token (admin_id);

CREATE TABLE refresh_session (
    session_id BIGSERIAL PRIMARY KEY,
    admin_id BIGINT NOT NULL REFERENCES admin(admin_id),
    jti_hash VARCHAR(64) NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    is_revoked BOOLEAN NOT NULL DEFAULT FALSE,
    replaced_by_hash VARCHAR(64),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    revoked_at TIMESTAMPTZ
);
CREATE INDEX ix_refresh_session_admin ON refresh_session(admin_id);

CREATE TABLE audit_log (
    audit_id BIGSERIAL PRIMARY KEY,
    admin_id BIGINT REFERENCES admin(admin_id),
    action VARCHAR(80) NOT NULL,
    target_type VARCHAR(50),
    target_id VARCHAR(80),
    details JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_audit_log_created ON audit_log(created_at DESC);

-- =========================================================
-- 10. BenchmarkReport
-- =========================================================
CREATE TABLE benchmark_report (
    benchmark_id    BIGSERIAL PRIMARY KEY,
    report_name     VARCHAR(100) NOT NULL,
    evaluation_ids  JSONB        NOT NULL,
    created_by      BIGINT       NOT NULL REFERENCES admin (admin_id),
    created_at      TIMESTAMP    NOT NULL DEFAULT now()
);

-- =========================================================
-- Seed: SystemConfig mặc định + 1 super_admin (đổi mật khẩu ngay sau khi chạy demo)
-- password mặc định: "ChangeMe123" (bcrypt) - CHỈ DÙNG DEV, đổi trước khi bảo vệ
-- =========================================================
INSERT INTO system_config (config_key, config_value, description) VALUES
    ('matching_threshold', '0.35', 'Ngưỡng similarity cho matching — chọn ở Giai đoạn 6B bằng quét ROC/F1 macro trên LFW (notebooks/06_threshold_metrics.py): F1 đạt cực đại trên cả dải [0.23, 0.47], lấy điểm giữa cho bền vững'),
    ('t_absence_seconds', '4', 'Thời gian vắng mặt tối thiểu trước khi tính là rời khỏi khung hình (presence tracking)'),
    ('cooldown_minutes', '5', 'Thời gian cooldown giữa 2 sự kiện AccessLog liên tiếp của cùng 1 user'),
    ('unknown_retention_days', '30', 'Số ngày giữ lại UnknownLog trước khi bị retention job xóa'),
    ('unknown_cooldown_seconds', '60', 'Cooldown giữa 2 UnknownLog liên tiếp của cùng 1 camera (BR-12 anti-spam)'),
    -- Cải tiến B2 (Giai đoạn 6B): mặc định TẮT. Trên tập LFW, ngưỡng tuyệt đối đã đạt FAR = 0
    -- nên chuẩn hoá cohort không còn gì để cải thiện; giữ lại để bật khi triển khai thật
    -- (gallery lớn hơn, điều kiện chụp lệch nhau giữa các user) — xem docs/12-KetQuaThucNghiem.md
    ('cohort_norm_enabled', 'false', 'Bật chuẩn hoá điểm theo cohort (cải tiến B2, T-norm) khi so khớp'),
    ('cohort_z_threshold', '3.0', 'Ngưỡng z tối thiểu khi cohort_norm_enabled = true (số độ lệch chuẩn so với các danh tính khác)');

INSERT INTO admin (username, password_hash, email, full_name, role, must_change_password) VALUES
    ('superadmin', '$2b$12$TXc8JKRyuzta.BenJzyEieSrO0p34oaRUB6igQOCA5kfY1OcutuMW', 'superadmin@tttn.local', 'Super Admin', 'super_admin', true);

-- Camera duy nhất dùng cho demo (Giai đoạn 4+): webcam tích hợp của máy dev/demo,
-- connection_string='0' khớp quy ước OpenCV VideoCapture(0) đã dùng ở
-- notebooks/01_webcam_pipeline_demo.py (Giai đoạn 2). Không có API POST /cameras
-- (ngoài phạm vi CRUD theo docs/07-RestApi.md mục 6) nên camera được provision qua seed.
INSERT INTO camera (camera_name, location, connection_string, status) VALUES
    ('Webcam Laptop', 'Demo cục bộ', '0', 'OFFLINE');
