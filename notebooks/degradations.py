"""Bộ suy giảm chất lượng ảnh có kiểm soát — dùng cho Giai đoạn 6B (B2 ablation + B3 phân tích).

VÌ SAO CẦN: LFW (bản funneled) là ảnh web đã căn giữa, đa số chính diện, đủ sáng. Đo
baseline trên đó cho F1 macro ≈ 0.9996 và MỌI biến thể cải tiến đều chạm trần 1.0000 — bảng
ablation trở nên vô nghĩa vì không còn dư địa để cải thiện. Đó không phải bằng chứng rằng
cải tiến vô dụng, mà là bằng chứng rằng PHÉP ĐO quá dễ so với bài toán thật: camera ra/vào
phải xử lý mặt ở xa 2-3 m, thiếu sáng, nhoè chuyển động — đúng những điều kiện LFW không có.

Cách xử lý (nêu rõ trong quyển): sinh các phiên bản suy giảm CÓ KIỂM SOÁT của tập probe,
mô phỏng từng điều kiện bất lợi, rồi đo lại. Ưu điểm so với việc đi chụp thêm ảnh: biết
CHÍNH XÁC biến nào thay đổi và thay đổi bao nhiêu, nên kết luận "model sập vì mặt nhỏ" hay
"sập vì thiếu sáng" là kết luận nhân quả chứ không phải tương quan.

HẠN CHẾ PHẢI GHI RÕ: đây là suy giảm TỔNG HỢP, không thay thế được dữ liệu thật.
Blur Gauss không giống hệt nhoè chuyển động; hạ gamma + nhiễu không tái tạo đúng nhiễu
cảm biến trong tối; thu nhỏ ảnh không giống mất chi tiết do quang học ở khoảng cách xa.
Kết luận rút ra là về XU HƯỚNG và THỨ HẠNG (điều kiện nào hại nhất, cải tiến nào chịu
được suy giảm tốt hơn), không phải con số tuyệt đối cho một hiện trường cụ thể.

Gallery enrollment KHÔNG bao giờ bị suy giảm — ngoài đời ảnh đăng ký được chụp trong điều
kiện tốt, có người kiểm soát; chỉ ảnh probe từ camera mới chịu điều kiện xấu.
"""

from __future__ import annotations

import hashlib

import cv2
import numpy as np


def blur(img: np.ndarray, ksize: int) -> np.ndarray:
    """Mô phỏng mất nét / nhoè chuyển động. ksize lẻ, càng lớn càng nhoè."""
    k = int(ksize) | 1
    return cv2.GaussianBlur(img, (k, k), 0)


def downscale(img: np.ndarray, target_width: int) -> np.ndarray:
    """Mô phỏng khuôn mặt ở XA: thu nhỏ ảnh xuống rồi phóng ngược lại kích thước gốc.
    Thông tin đã mất ở bước thu nhỏ không quay lại được — đúng bản chất của việc mặt chỉ
    còn vài chục pixel khi người đứng cách camera 2-3 m."""
    h, w = img.shape[:2]
    if target_width >= w:
        return img.copy()
    scale = target_width / w
    small = cv2.resize(img, (target_width, max(1, int(round(h * scale)))), interpolation=cv2.INTER_AREA)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)


def low_light(img: np.ndarray, gain: float, noise_sigma: float = 6.0, seed: int = 0) -> np.ndarray:
    """Mô phỏng thiếu sáng: giảm độ sáng theo hệ số `gain` (<1) rồi cộng nhiễu Gauss —
    trong tối, cảm biến phải tăng ISO nên tỉ lệ tín hiệu/nhiễu tụt, không chỉ đơn thuần tối đi."""
    rng = np.random.default_rng(seed)
    out = img.astype(np.float32) * float(gain)
    out += rng.normal(0.0, noise_sigma, size=out.shape)
    return np.clip(out, 0, 255).astype(np.uint8)


def jpeg(img: np.ndarray, quality: int) -> np.ndarray:
    """Mô phỏng nén mạnh trên đường truyền (frame webcam gửi qua WebSocket dưới dạng JPEG)."""
    ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR) if ok else img.copy()


# Bậc suy giảm dùng cho chế độ "mixed": frame trong cùng một chuỗi sẽ rơi vào các bậc khác
# nhau -> chất lượng dao động giữa các frame, đúng tình huống mà cải tiến B1 (gộp có trọng
# số chất lượng) được thiết kế để xử lý.
MIXED_LEVELS: list[tuple[str, dict]] = [
    ("clean", {}),
    ("blur7", {"blur": 7}),
    ("small40", {"downscale": 40}),
    ("dark35", {"low_light": 0.35}),
    ("small32_blur5", {"downscale": 32, "blur": 5}),
]

# Bậc NẶNG hơn. Lý do phải có: ở mức `mixed`, chỉ riêng việc gộp nhiều frame đã kéo F1 lên
# 1.0000 nên không còn dư địa để phân biệt "gộp đều" với "gộp có trọng số" — hai cột bằng
# nhau không chứng minh được gì. Ở mức này chuỗi luôn có ít nhất một frame rất xấu, đúng
# kịch bản mà trọng số chất lượng phải phát huy tác dụng.
MIXED_HARD_LEVELS: list[tuple[str, dict]] = [
    ("small28", {"downscale": 28}),
    ("blur13", {"blur": 13}),
    ("dark15", {"low_light": 0.15}),
    ("small24_blur7", {"downscale": 24, "blur": 7}),
    ("dark25_jpeg15", {"low_light": 0.25, "jpeg": 15}),
]

# Các mức dùng cho phân tích "model sập ở đâu" (B3) — mỗi lần chỉ đổi MỘT biến, tăng dần.
CONDITION_PRESETS: dict[str, dict] = {
    "clean": {},
    "blur3": {"blur": 3},
    "blur7": {"blur": 7},
    "blur11": {"blur": 11},
    "small64": {"downscale": 64},
    "small48": {"downscale": 48},
    "small32": {"downscale": 32},
    "small24": {"downscale": 24},
    "dark50": {"low_light": 0.50},
    "dark35": {"low_light": 0.35},
    "dark20": {"low_light": 0.20},
    "jpeg30": {"jpeg": 30},
    "jpeg10": {"jpeg": 10},
}


def apply_ops(img: np.ndarray, ops: dict, seed: int = 0) -> np.ndarray:
    """Áp dụng theo thứ tự cố định: thu nhỏ -> nhoè -> thiếu sáng -> nén. Thứ tự này mô
    phỏng đúng chuỗi vật lý (khoảng cách -> quang học -> phơi sáng -> mã hoá truyền)."""
    out = img
    if "downscale" in ops:
        out = downscale(out, ops["downscale"])
    if "blur" in ops:
        out = blur(out, ops["blur"])
    if "low_light" in ops:
        out = low_light(out, ops["low_light"], seed=seed)
    if "jpeg" in ops:
        out = jpeg(out, ops["jpeg"])
    return out


def stable_seed(key: str) -> int:
    """Seed suy ra TỪ TÊN ẢNH (không phải từ bộ đếm) -> chạy lại script bao nhiêu lần cũng
    ra đúng cùng mức suy giảm cho cùng ảnh, kể cả khi đổi thứ tự duyệt."""
    return int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16)


def pick_mixed_level(key: str, levels: list[tuple[str, dict]] | None = None) -> tuple[str, dict]:
    levels = levels or MIXED_LEVELS
    return levels[stable_seed(key) % len(levels)]


def resolve(spec: str, key: str) -> tuple[str, dict]:
    """spec = 'mixed' / 'mixed_hard' (bốc theo seed của từng ảnh) hoặc tên một preset cố định."""
    if spec == "mixed":
        return pick_mixed_level(key, MIXED_LEVELS)
    if spec == "mixed_hard":
        return pick_mixed_level(key, MIXED_HARD_LEVELS)
    if spec not in CONDITION_PRESETS:
        raise SystemExit(f"[x] Không có preset suy giảm '{spec}'. Có: mixed, " + ", ".join(CONDITION_PRESETS))
    return spec, CONDITION_PRESETS[spec]
