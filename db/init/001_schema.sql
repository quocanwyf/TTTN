-- Schema: Hệ thống điểm danh & kiểm soát ra vào bằng nhận dạng khuôn mặt
-- Nguồn: docs/06-Database.md v1.2 (mentor review 13/07/2026)
-- Thứ tự tạo bảng tôn trọng phụ thuộc FK: Admin, Camera -> User -> FaceEmbedding, AccessLog, ...

CREATE EXTENSION IF NOT EXISTS vector;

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
    created_at    TIMESTAMP    NOT NULL DEFAULT now(),
    updated_at    TIMESTAMP    NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX ux_admin_username ON admin (username);
CREATE UNIQUE INDEX ux_admin_email ON admin (email);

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
    email       VARCHAR(100),
    is_active   BOOLEAN      NOT NULL DEFAULT true,
    created_at  TIMESTAMP    NOT NULL DEFAULT now(),
    updated_at  TIMESTAMP    NOT NULL DEFAULT now(),
    created_by  BIGINT       NOT NULL REFERENCES admin (admin_id)
);
CREATE UNIQUE INDEX ux_user_code ON "user" (user_code);
CREATE UNIQUE INDEX ux_user_email ON "user" (email) WHERE email IS NOT NULL;
CREATE INDEX ix_user_is_active ON "user" (is_active);
CREATE INDEX ix_user_fullname ON "user" (full_name);

-- =========================================================
-- 3. FaceEmbedding
-- =========================================================
CREATE TABLE face_embedding (
    embedding_id       BIGSERIAL PRIMARY KEY,
    user_id            BIGINT       NOT NULL REFERENCES "user" (user_id),
    embedding_vector   VECTOR(512)  NOT NULL,
    source_image_path  VARCHAR(255) NOT NULL,
    is_active          BOOLEAN      NOT NULL DEFAULT true,
    created_at         TIMESTAMP    NOT NULL DEFAULT now()
);
CREATE INDEX ix_faceembedding_user_id ON face_embedding (user_id);
CREATE INDEX ix_faceembedding_active ON face_embedding (is_active);

-- =========================================================
-- 4. AccessLog (immutable, chỉ INSERT)
-- =========================================================
CREATE TABLE access_log (
    access_log_id    BIGSERIAL PRIMARY KEY,
    user_id          BIGINT      NOT NULL REFERENCES "user" (user_id),
    event_time       TIMESTAMP   NOT NULL DEFAULT now(),
    direction        VARCHAR(10) NOT NULL CHECK (direction IN ('IN', 'OUT')),
    camera_id        INT         REFERENCES camera (camera_id),
    source           VARCHAR(10) NOT NULL DEFAULT 'AUTO' CHECK (source IN ('AUTO', 'MANUAL')),
    created_by_admin BIGINT      REFERENCES admin (admin_id),
    note             VARCHAR(255),
    created_at       TIMESTAMP   NOT NULL DEFAULT now()
);
CREATE INDEX ix_accesslog_user_time ON access_log (user_id, event_time DESC);
CREATE INDEX ix_accesslog_time ON access_log (event_time);

-- =========================================================
-- 5. UnknownLog
-- =========================================================
CREATE TABLE unknown_log (
    unknown_log_id      BIGSERIAL PRIMARY KEY,
    image_path          VARCHAR(255) NOT NULL,
    captured_at         TIMESTAMP    NOT NULL DEFAULT now(),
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
    ('matching_threshold', '0.55', 'Ngưỡng similarity cho matching (chọn qua ROC/F1 ở Giai đoạn 6)'),
    ('t_absence_seconds', '4', 'Thời gian vắng mặt tối thiểu trước khi tính là rời khỏi khung hình (presence tracking)'),
    ('cooldown_minutes', '5', 'Thời gian cooldown giữa 2 sự kiện AccessLog liên tiếp của cùng 1 user'),
    ('unknown_retention_days', '30', 'Số ngày giữ lại UnknownLog trước khi bị retention job xóa'),
    ('unknown_cooldown_seconds', '60', 'Cooldown giữa 2 UnknownLog liên tiếp của cùng 1 camera (BR-12 anti-spam)');

INSERT INTO admin (username, password_hash, email, full_name, role) VALUES
    ('superadmin', '$2b$12$TXc8JKRyuzta.BenJzyEieSrO0p34oaRUB6igQOCA5kfY1OcutuMW', 'superadmin@tttn.local', 'Super Admin', 'super_admin');

-- Camera duy nhất dùng cho demo (Giai đoạn 4+): webcam tích hợp của máy dev/demo,
-- connection_string='0' khớp quy ước OpenCV VideoCapture(0) đã dùng ở
-- notebooks/01_webcam_pipeline_demo.py (Giai đoạn 2). Không có API POST /cameras
-- (ngoài phạm vi CRUD theo docs/07-RestApi.md mục 6) nên camera được provision qua seed.
INSERT INTO camera (camera_name, location, connection_string, status) VALUES
    ('Webcam Laptop', 'Demo cục bộ', '0', 'OFFLINE');
