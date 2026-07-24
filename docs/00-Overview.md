# PROJECT OVERVIEW & ARCHITECTURE
## Hệ Thống Điểm Danh & Kiểm Soát Ra Vào Bằng Nhận Dạng Khuôn Mặt

**Phiên bản:** 1.0 (tạo mới trong đợt mentor review 13/07/2026)
**Mục đích:** Điểm vào duy nhất của bộ tài liệu — index, kiến trúc tổng thể, các quyết định đã chốt, các việc còn phải chốt, và roadmap triển khai. Đọc file này trước khi đọc 7 tài liệu chi tiết.

---

## 1. INDEX BỘ TÀI LIỆU

| # | File | Nội dung | Phiên bản |
|---|---|---|---|
| 00 | `00-Overview.md` | Tổng quan, kiến trúc, roadmap (file này) | 1.0 |
| 01 | `01-Requirement.md` | System Analysis: mục tiêu, stakeholder, FR/NFR, Business Rules, Constraints, Risks, Acceptance Criteria, Q&A bảo vệ | 2.2 |
| 02 | `02-UseCase.md` | 23 Use Case + PlantUML Use Case Diagram | 1.2 |
| 03 | `03-UserFlow.md` | 7 User Flow chính (Mermaid + PlantUML Activity) | 1.2 |
| 04 | `04-Sequence.md` | 9 Sequence Diagram chi tiết giữa các service | 1.2 |
| 05 | `05-StateMachine.md` | 4 State Machine: AccessLog, Recognition Pipeline, Unknown, Login | 1.2 |
| 06 | `06-Database.md` | 10 entity, chuẩn hóa 3NF, ER Diagram, redundancy check | 1.2 |
| 07 | `07-RestApi.md` | Đặc tả REST API đầy đủ + phân định kênh WebSocket | 1.2 |

**Chuỗi truy vết (traceability):** Đề tài → FR/BR (01) → UC (02) → Flow (03) → Sequence (04) → State (05) → Schema (06) → API (07). Khi sửa một quyết định nghiệp vụ, sửa từ 01 rồi lan xuống theo thứ tự này.

---

## 2. KIẾN TRÚC TỔNG THỂ

```plantuml
@startuml Architecture_Overview
skinparam componentStyle rectangle

package "Frontend (React SPA)" {
  [Dashboard] as FE
}

package "Backend (FastAPI)" {
  [REST API\n(CRUD/Auth/Stats)] as REST
  [WebSocket Handler\n(streaming + push events)] as WS
  [AI Engine\nSCRFD -> Align -> ArcFace -> Match] as AI
  [State Machines\n(n-frame / presence / cooldown)] as SM
  [Scheduler\n(retention cleanup)] as SCHED
  [Embedding Cache\n(in-memory)] as CACHE
}

database "PostgreSQL\n+ pgvector" as DB
[Webcam] as CAM
[Storage ảnh\n(enrollment / unknown)] as FILES

CAM --> WS : frames
FE <--> REST : HTTPS + JWT
FE <--> WS : ws (events realtime)
WS --> AI
AI --> CACHE : match với embedding active
CACHE --> DB : load/reload khi\nenrollment/soft-delete
AI --> SM
SM --> DB : INSERT AccessLog/UnknownLog
SCHED --> DB : xóa Unknown quá hạn
SCHED --> FILES
REST --> DB
AI --> FILES : lưu ảnh crop

note bottom of AI
  Train/fine-tune: Google Colab (GPU)
  Serve: local conda env, load checkpoint
  (.pth/.onnx) — pin version 2 môi trường
end note
@enduml
```

**Tech stack đã chốt:**

| Tầng | Công nghệ | Ghi chú |
|---|---|---|
| Detection | SCRFD (baseline) vs YOLOv11n-face (so sánh) | YOLO thiếu landmark → cần align riêng, nêu hạn chế khi so sánh |
| Recognition | ArcFace 512-d (baseline) vs FaceNet (so sánh) | Matching: cosine similarity, **max per user** (không average) |
| Backend | FastAPI (REST + WebSocket) | Python, chạy local trong conda env |
| Frontend | React SPA | Dashboard quản trị |
| Database | PostgreSQL + pgvector | Brute-force đủ cho 150–400 vector; embedding cache in-memory cho hot-path |
| Auth | JWT (access 30–60p + refresh 7 ngày), bcrypt, RBAC 2 role | `super_admin` / `staff` |
| Train | Google Colab → export checkpoint → local | Pin version thư viện ở cả 2 môi trường |

---

## 3. CÁC QUYẾT ĐỊNH LỚN ĐÃ CHỐT (tóm tắt, chi tiết trong 01)

1. **Access Control theo số lần** (theo góp ý GVHD): mỗi lượt ra/vào = 1 bản ghi `AccessLog` immutable (chỉ INSERT), `direction` xác định bằng **đảo chiều so với sự kiện gần nhất**; không giới hạn số lần/ngày, không reset theo ngày.
2. **3 lớp chống nhiễu:** n-frame (3 frame liên tiếp, đếm-trước-kiểm-sau) → presence tracking (T_absence 3–5s) → cooldown (5 phút).
3. **State không persist:** INSIDE/OUTSIDE derive runtime từ bản ghi mới nhất — single source of truth.
4. **FR-16 Hiệu chỉnh thủ công** (mentor review): chống rủi ro direction desync khi camera bỏ sót sự kiện; sự kiện `source=MANUAL` có audit.
5. **BR-12 Unknown anti-spam** (mentor review): 1 UnknownLog/track session + cooldown 60s/camera.
6. **Enrollment:** 5–8 ảnh/người, tối thiểu **5 ảnh hợp lệ** qua detect mới tạo user.
7. **Soft-delete** user + embedding (1 transaction), giữ nguyên lịch sử.
8. **Threshold không hardcode:** chọn qua ROC/F1 trên test set độc lập (không trùng enrollment set).
9. **Không train from scratch** — pretrained + fine-tune; Colab train / local serve.

## 4. VIỆC CÒN PHẢI CHỐT / LÀM (trước & trong khi code)

- [ ] **Chốt cấu hình máy demo** (CPU/GPU) — quyết định trực tiếp khả năng đạt FPS ≥ 15; nêu trong báo cáo.
- [ ] **Chốt version thư viện** (`torch`, `insightface`, `ultralytics`, `onnxruntime`...) chung cho Colab & local → `environment.yml`.
- [ ] **Kế hoạch thu thập dữ liệu:** 30–50 người × (5–8 ảnh enrollment + 10–15 ảnh test đa điều kiện) + tập ảnh "người lạ" đo FAR. Cần form consent đơn giản (dữ liệu sinh trắc học).
- [ ] **Giá trị T_absence cụ thể** (3–5s) — tinh chỉnh qua thực nghiệm, lưu vào `SystemConfig`.
- [ ] **Threshold ban đầu** — chạy UC-17 trên test set để lấy giá trị từ ROC/F1 trước khi demo.
- [ ] Cấu trúc repo đề xuất: `backend/` (FastAPI + AI engine), `frontend/` (React), `notebooks/` (Colab experiments), `models/` (checkpoints, versioned), `docs/` (bộ tài liệu này), `data/` (gitignore ảnh).

## 5. ROADMAP ĐỀ XUẤT (mapping với FR)

| Giai đoạn | Nội dung | FR liên quan |
|---|---|---|
| 1. Setup | Conda env, PostgreSQL + pgvector, skeleton FastAPI/React, load model pretrained chạy thử 1 ảnh | — |
| 2. Pipeline core | Detect → align → embed → match (max-similarity) trên webcam, đo FPS sớm | FR-02, FR-03 |
| 3. Enrollment + CRUD | API users/embeddings, form đăng ký, soft-delete/restore | FR-01, FR-15 |
| 4. Access logic | 3 guard + đảo chiều direction + AccessLog + WebSocket push + UnknownLog (kèm BR-12) | FR-04, FR-05, FR-16 |
| 5. Dashboard | Auth (JWT/RBAC), lịch sử, thống kê, current-status, camera monitor, retention job | FR-06, FR-14 |
| 6. Thực nghiệm | Thu test set, UC-17/18, chọn threshold, so sánh model theo điều kiện | FR-07, FR-08 |
| 7. Hoàn thiện | Error handling 3 tình huống hạ tầng, test case cho 3 guard, viết báo cáo, chuẩn bị Q&A | AC#4, AC#8 |

> **Nguyên tắc:** làm pipeline (giai đoạn 2) và đo FPS **sớm nhất có thể** — đây là rủi ro kỹ thuật lớn nhất (FPS ≥ 15 không GPU); nếu không đạt, còn thời gian đổi phương án (giảm resolution, skip frame, ONNX runtime).
