"""Test cho 2 cải tiến của nhóm ở Giai đoạn 6B (docs/09-DinhHuongGVHD.md §3.B):
B1 hợp nhất embedding đa frame theo chất lượng · B2 chuẩn hoá điểm theo cohort.

Test thuần numpy, không cần DB/model — kiểm đúng phần LOGIC mà nhóm tự viết (phần suy
luận model đã do 02_evaluate.py đo trên tập LFW).
"""

import numpy as np
import pytest

from app.services.access_control import FrameAccumulator
from app.services.matching import MIN_COHORT_SIZE, cohort_normalize, fuse_embeddings


def unit(vec) -> np.ndarray:
    vec = np.asarray(vec, dtype=np.float32)
    return vec / np.linalg.norm(vec)


class TestFuseEmbeddings:
    def test_tra_ve_vector_don_vi(self):
        fused = fuse_embeddings([unit([1, 0, 0]), unit([0, 1, 0])])
        assert np.isclose(np.linalg.norm(fused), 1.0)

    def test_trung_binh_deu_khi_khong_co_trong_so(self):
        fused = fuse_embeddings([unit([1, 0, 0]), unit([0, 1, 0])])
        assert np.allclose(fused, unit([1, 1, 0]), atol=1e-6)

    def test_frame_chat_luong_cao_keo_ket_qua_ve_phia_no(self):
        """Đây là điểm mấu chốt của B1: frame chất lượng cao (det_score × norm lớn) phải
        chi phối vector hợp nhất, thay vì mọi frame đóng góp như nhau."""
        good, bad = unit([1, 0, 0]), unit([0, 1, 0])
        fused = fuse_embeddings([good, bad], weights=[9.0, 1.0])
        assert float(fused @ good) > float(fused @ bad)
        assert float(fused @ good) > 0.97

    def test_thoai_lui_ve_trung_binh_deu_khi_moi_trong_so_bang_0(self):
        fused = fuse_embeddings([unit([1, 0, 0]), unit([0, 1, 0])], weights=[0.0, 0.0])
        assert np.allclose(fused, unit([1, 1, 0]), atol=1e-6)

    def test_bao_loi_khi_lech_so_luong_trong_so(self):
        with pytest.raises(ValueError):
            fuse_embeddings([unit([1, 0, 0])], weights=[1.0, 2.0])

    def test_bao_loi_khi_rong(self):
        with pytest.raises(ValueError):
            fuse_embeddings([])


class TestCohortNormalize:
    def test_bo_qua_khi_cohort_qua_nho(self):
        scores = {i: 0.5 for i in range(MIN_COHORT_SIZE - 1)}
        assert cohort_normalize(scores) == {}

    def test_diem_noi_bat_cho_z_cao(self):
        scores = {1: 0.80, 2: 0.10, 3: 0.12, 4: 0.09, 5: 0.11, 6: 0.10}
        z = cohort_normalize(scores)
        assert z[1] > 10
        assert all(z[u] < 0 for u in scores if u != 1)

    def test_bat_bien_voi_dich_chuyen_toan_cuc(self):
        """Frame thiếu sáng làm TẤT CẢ điểm tụt cùng một lượng — ngưỡng tuyệt đối sẽ bỏ sót,
        còn điểm chuẩn hoá cohort gần như không đổi. Đây là lý lẽ chính của B2."""
        base = {1: 0.70, 2: 0.20, 3: 0.22, 4: 0.19, 5: 0.21, 6: 0.20}
        dim = {u: s - 0.15 for u, s in base.items()}
        assert np.isclose(cohort_normalize(base)[1], cohort_normalize(dim)[1])

    def test_bat_bien_voi_co_gian_thang_diem(self):
        base = {1: 0.70, 2: 0.20, 3: 0.22, 4: 0.19, 5: 0.21, 6: 0.20}
        scaled = {u: s * 0.5 for u, s in base.items()}
        assert np.isclose(cohort_normalize(base)[1], cohort_normalize(scaled)[1])

    def test_bo_qua_khi_moi_diem_bang_nhau(self):
        assert cohort_normalize({i: 0.4 for i in range(8)}) == {}


class TestFrameAccumulatorBuffer:
    def test_giu_dung_cac_frame_lien_tiep(self):
        acc = FrameAccumulator(required=3)
        acc.observe(1, unit([1, 0, 0]), 10.0)
        acc.observe(1, unit([1, 0, 0]), 10.0)
        assert len(acc.embeddings) == 2
        confirmed = acc.observe(1, unit([0, 1, 0]), 10.0)
        assert confirmed
        assert len(acc.embeddings) == 3

    def test_doi_danh_tinh_thi_xoa_bo_dem(self):
        acc = FrameAccumulator(required=3)
        acc.observe(1, unit([1, 0, 0]), 10.0)
        acc.observe(2, unit([0, 1, 0]), 10.0)
        assert len(acc.embeddings) == 1

    def test_mat_khuon_mat_thi_xoa_bo_dem(self):
        acc = FrameAccumulator(required=3)
        acc.observe(1, unit([1, 0, 0]), 10.0)
        acc.observe(None)
        assert acc.embeddings == []

    def test_consume_fused_tra_vector_va_don_bo_dem(self):
        acc = FrameAccumulator(required=2)
        acc.observe(1, unit([1, 0, 0]), 9.0)
        assert acc.observe(1, unit([0, 1, 0]), 1.0)
        fused = acc.consume_fused()
        assert fused is not None and float(fused @ unit([1, 0, 0])) > 0.97
        assert acc.embeddings == []

    def test_van_chay_dung_voi_chu_ky_cu_khong_kem_embedding(self):
        """13 test guard của Giai đoạn 4 gọi observe(user_id) không kèm vector — phải giữ
        nguyên hành vi đếm, chỉ là không có gì để hợp nhất."""
        acc = FrameAccumulator(required=3)
        assert [acc.observe(7) for _ in range(3)] == [False, False, True]
        assert acc.consume_fused() is None
