"""Giai đoạn 6D §3.1 — Định nghĩa biến thể kiến trúc (E0–E5) cho chưng cất.

`IRBackbone` gốc (`adaface_net.py`) đã tham số hoá sẵn `depths`, nhưng đầu ra (head) bị
hardcode `Flatten + Linear(25088->512)`. File này thêm ĐÚNG một trục biến thiên nữa — kiểu
head — và ghép với `depths` thành 6 biến thể của `docs/13-KeHoachNghienCuu.md` §3.2:

    E0  (3,4,14,3) flatten_fc   — đối chứng: chưng cất KHÔNG đổi kiến trúc (N3)
    E1  (3,4,14,3) gap_fc       — 25088->512 có cần thật không?
    E2  (3,4,14,3) gdc_fc       — GDC ~26k tham số có tái tạo được hiệu ứng vị trí (D1)?
    E3  (3,4,8,3)  flatten_fc   — stage sâu nhất (stage3) có dư thừa?
    E4  (2,3,4,2)  flatten_fc   — giới hạn nén ở đâu?
    E5  (3,4,8,3)  gdc_fc       — E2 + E3 gộp, hai cách cắt có cộng dồn?

Ba kiểu head dùng chung quy ước: layer 0 LUÔN là `BatchNorm2d(512)` ngay sau backbone — đây
là chỗ trọng số kế thừa được từ teacher bất kể head nào (`inherit_from_teacher`), vì shape
(512,) không đổi theo head.

    flatten_fc (gốc AdaFace): BN2d(512) -> Dropout -> Flatten -> Linear(25088,512) -> BN1d
    gap_fc      (E1): BN2d(512) -> AdaptiveAvgPool2d(1) -> Dropout -> Flatten -> Linear(512,512) -> BN1d
    gdc_fc      (E2): BN2d(512) -> DepthwiseConv2d(512,512,k=7,groups=512) -> BN2d(512) -> Flatten -> Linear(512,512) -> BN1d

Số tham số head (không phụ thuộc depths, chỉ phụ thuộc kích thước kênh 512 và feature map
7x7 — không đổi giữa các biến thị vì mọi depths vẫn giữ đúng 4 lần giảm 2 lần 112->7):
    flatten_fc = 1024 (BN2d) + 12,845,568 (Linear 25088x512+512) = 12,846,592
    gap_fc     = 1024 (BN2d) + 262,656   (Linear 512x512+512)    = 263,680
    gdc_fc     = 1024 + 25,088 (depthwise, bias=False) + 1024 + 262,656 = 289,792
Ba con số này khớp đúng bảng "Head:" của `docs/13` §3.2 — dùng làm phép tự kiểm ở `__main__`.

KHÔNG train một trọng số nào ở đây — file này chỉ định nghĩa kiến trúc + kế thừa trọng số.
Việc train (chưng cất) nằm ở `notebooks/14_distill.py`.

--- Nhóm THÊM (E6-E8, `docs/13-KeHoachNghienCuu.md` §3.3, hoãn cho tới khi G1 xác nhận
H_info thắng — đã xác nhận ở `docs/14` §5/§7, D5) — thêm 2 trục biến thiên nữa:

    E6  (3,4,14,3) flatten_fc, block=se — SE gate mỗi residual block, KHỞI TẠO IDENTITY
        TUYỆT ĐỐI (không xấp xỉ): res = res_layer(x); gate = se(res) với se_fc2 khởi tạo
        weight=0/bias=0 -> gate=0 mọi nơi lúc train bắt đầu -> res*(1+gate) = res*1 = res
        hệt BasicBlockIR gốc. Nếu SE vô dụng, model coi như E0 suốt quá trình train (không
        có gì để mất); nếu có ích, gate sẽ tự học lệch khỏi 0.
    E7  (3,4,14,3) head=fusion — nhánh hợp nhất đa tầng: tap output ngay sau block CUỐI của
        stage2/stage3/stage4 (không phải sau head) -> mỗi tap qua BN2d riêng + GAP -> nối
        128+256+512=896 chiều -> Dropout -> Linear(896,512) -> BN1d. Kiểm tra trực tiếp giả
        thuyết D2/D3/D4/D5 (H_info thắng, thông tin mất sớm ở tầng nông) bằng cách cho head
        nhìn thấy CẢ tầng nông lẫn tầng sâu, không chỉ tầng sâu nhất như mọi head khác.
    E8  (3,4,18,3) flatten_fc — đối chứng ÂM: THÊM 4 block vào stage3 (14->18, ngược hướng
        E3 vốn CẮT 14->8) — kiểm tra "thêm block có tự động tốt hơn không, hay chỉ tốn thêm
        tham số" (N4 — kỳ vọng kết quả âm hoặc trung tính là kết quả hợp lệ, không phải lỗi).
"""

from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import nn

from adaface_net import DEFAULT_CKPT, BasicBlockIR, _get_blocks, load_backbone_state_dict

CHANNELS = [64, 128, 256, 512]
TEACHER_DEPTHS = (3, 4, 14, 3)
FUSION_TAP_CHANNELS = (128, 256, 512)  # kênh cuối stage2/stage3/stage4 — cố định, không phụ thuộc depths

HEAD_PARAM_BUDGET = {
    "flatten_fc": 12_846_592,
    "gap_fc": 263_680,
    "gdc_fc": 289_792,
    "fusion": 461_056,  # 1792 (3×BN2d) + 459264 (Linear 896->512) — xem docstring đầu file
}


class SEBasicBlockIR(nn.Module):
    """E6 — BasicBlockIR + cổng Squeeze-Excitation trên nhánh residual, KHỞI TẠO IDENTITY
    TUYỆT ĐỐI: `se_fc2` khởi tạo weight=0/bias=0 -> gate=0 mọi nơi lúc train bắt đầu ->
    res*(1+gate) = res*1 -> forward giống hệt `BasicBlockIR` gốc cho tới khi gate tự học
    lệch khỏi 0. Giữ nguyên tên submodule `res_layer`/`shortcut_layer` để
    `inherit_from_teacher()` copy được trọng số teacher không đổi gì (generic theo tên khoá)."""

    def __init__(self, in_channel: int, depth: int, stride: int, se_reduction: int = 16) -> None:
        super().__init__()
        if in_channel == depth:
            self.shortcut_layer = nn.MaxPool2d(1, stride)
        else:
            self.shortcut_layer = nn.Sequential(
                nn.Conv2d(in_channel, depth, (1, 1), stride, bias=False),
                nn.BatchNorm2d(depth),
            )
        self.res_layer = nn.Sequential(
            nn.BatchNorm2d(in_channel),
            nn.Conv2d(in_channel, depth, (3, 3), (1, 1), 1, bias=False),
            nn.BatchNorm2d(depth),
            nn.PReLU(depth),
            nn.Conv2d(depth, depth, (3, 3), stride, 1, bias=False),
            nn.BatchNorm2d(depth),
        )
        hidden = max(1, depth // se_reduction)
        self.se_pool = nn.AdaptiveAvgPool2d(1)
        self.se_fc1 = nn.Conv2d(depth, hidden, 1)
        self.se_act = nn.PReLU(hidden)
        self.se_fc2 = nn.Conv2d(hidden, depth, 1)
        nn.init.zeros_(self.se_fc2.weight)
        nn.init.zeros_(self.se_fc2.bias)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        res = self.res_layer(x)
        gate = self.se_fc2(self.se_act(self.se_fc1(self.se_pool(res))))
        res = res * (1.0 + gate)
        return res + self.shortcut_layer(x)


class FusionHead(nn.Module):
    """E7 — hợp nhất tap stage2+3+4: mỗi tap qua BN2d riêng (chuẩn hoá độc lập vì 3 tầng có
    thống kê activation khác hẳn nhau) + GAP -> nối 896 chiều -> Dropout -> Linear(896,512)
    -> BN1d. Không có `output_layer.0 = BN2d(512)` như 3 head kia nên `inherit_from_teacher`
    không copy được gì cho head này (đúng dự kiến — kiến trúc khác hẳn, train từ đầu)."""

    def __init__(self, tap_channels: tuple[int, ...] = FUSION_TAP_CHANNELS, out_dim: int = 512) -> None:
        super().__init__()
        self.bns = nn.ModuleList([nn.BatchNorm2d(c) for c in tap_channels])
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.dropout = nn.Dropout(0.4)
        self.fc = nn.Linear(sum(tap_channels), out_dim)
        self.bn1d = nn.BatchNorm1d(out_dim, affine=False)

    def forward(self, taps: list[torch.Tensor]) -> torch.Tensor:
        pooled = [self.pool(bn(t)).flatten(1) for bn, t in zip(self.bns, taps)]
        x = torch.cat(pooled, dim=1)
        x = self.dropout(x)
        return self.bn1d(self.fc(x))


def build_head(head_type: str) -> nn.Module:
    if head_type == "flatten_fc":
        return nn.Sequential(
            nn.BatchNorm2d(512),
            nn.Dropout(0.4),
            nn.Flatten(),
            nn.Linear(512 * 7 * 7, 512),
            nn.BatchNorm1d(512, affine=False),
        )
    if head_type == "gap_fc":
        return nn.Sequential(
            nn.BatchNorm2d(512),
            nn.AdaptiveAvgPool2d(1),
            nn.Dropout(0.4),
            nn.Flatten(),
            nn.Linear(512, 512),
            nn.BatchNorm1d(512, affine=False),
        )
    if head_type == "gdc_fc":
        return nn.Sequential(
            nn.BatchNorm2d(512),
            nn.Conv2d(512, 512, kernel_size=7, groups=512, bias=False),
            nn.BatchNorm2d(512),
            nn.Flatten(),
            nn.Linear(512, 512),
            nn.BatchNorm1d(512, affine=False),
        )
    if head_type == "fusion":
        return FusionHead()
    raise ValueError(f"head_type không hợp lệ: {head_type!r} (flatten_fc | gap_fc | gdc_fc | fusion)")


def _stage_end_indices(depths: tuple[int, ...]) -> list[int]:
    """Chỉ số block (0-based, phẳng trong `body`) là block CUỐI của mỗi stage — dùng để tap
    ở E7 (fusion). Vd depths=(3,4,14,3) -> [2, 6, 20, 23]."""
    starts = _block_stage_starts(depths)
    ends = starts[1:] + [sum(depths)]
    return [e - 1 for e in ends]


class StudentNet(nn.Module):
    """Giống `adaface_net.IRBackbone` về input_layer/body, nhưng head có thể thay bằng
    GAP/GDC/fusion, block có thể có SE gate (E6), và số block mỗi stage (`depths`) có thể
    khác teacher (ít hơn = nhóm BỚT E1-E5, nhiều hơn = đối chứng âm E8)."""

    def __init__(
        self,
        depths: tuple[int, int, int, int] = TEACHER_DEPTHS,
        head_type: str = "flatten_fc",
        block_type: str = "plain",
    ) -> None:
        super().__init__()
        self.depths = tuple(depths)
        self.head_type = head_type
        self.block_type = block_type
        self.input_layer = nn.Sequential(
            nn.Conv2d(3, 64, (3, 3), 1, 1, bias=False),
            nn.BatchNorm2d(64),
            nn.PReLU(64),
        )
        blocks = _get_blocks(list(depths), CHANNELS)
        block_cls = SEBasicBlockIR if block_type == "se" else BasicBlockIR
        self.body = nn.Sequential(*[block_cls(b.in_channel, b.depth, b.stride) for b in blocks])
        self.output_layer = build_head(head_type)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        x = self.input_layer(x)
        if self.head_type == "fusion":
            tap_idx = set(_stage_end_indices(self.depths)[1:])  # bỏ tap stage1, giữ 2/3/4
            taps: list[torch.Tensor] = []
            for i, block in enumerate(self.body):
                x = block(x)
                if i in tap_idx:
                    taps.append(x)
            x = self.output_layer(taps)
        else:
            x = self.body(x)
            x = self.output_layer(x)
        norm = torch.norm(x, 2, 1, True)
        return torch.div(x, norm), norm

    def param_count(self) -> int:
        return sum(p.numel() for p in self.parameters())


@dataclass(frozen=True)
class VariantSpec:
    name: str
    depths: tuple[int, int, int, int]
    head_type: str
    question: str
    block_type: str = "plain"  # "plain" | "se" (E6)


VARIANTS: dict[str, VariantSpec] = {
    "E0": VariantSpec("E0", TEACHER_DEPTHS, "flatten_fc", "đối chứng — chưng cất không đổi kiến trúc (N3, bắt buộc)"),
    "E1": VariantSpec("E1", TEACHER_DEPTHS, "gap_fc", "25088->512 có cần thật không?"),
    "E2": VariantSpec("E2", TEACHER_DEPTHS, "gdc_fc", "GDC ~26k tham số có tái tạo được hiệu ứng vị trí (D1)?"),
    "E3": VariantSpec("E3", (3, 4, 8, 3), "flatten_fc", "stage3 (sâu nhất) có dư thừa?"),
    "E4": VariantSpec("E4", (2, 3, 4, 2), "flatten_fc", "giới hạn nén ở đâu (IR-26)?"),
    "E5": VariantSpec("E5", (3, 4, 8, 3), "gdc_fc", "E2 + E3 gộp — hai cách cắt có cộng dồn?"),
    "E0_aug": VariantSpec(
        "E0_aug",
        TEACHER_DEPTHS,
        "flatten_fc",
        "cùng kiến trúc hệt E0 — chỉ khác 50% ảnh train là bản suy giảm (docs/15 §8, §2): "
        "khoảng cách 15.3pp F1 mixed_hard của E0 so với teacher gốc là do KIẾN TRÚC hay do "
        "quy trình chưng cất chỉ thấy ảnh sạch (\"distillation forgetting\")?",
    ),
    "E6": VariantSpec(
        "E6", TEACHER_DEPTHS, "flatten_fc",
        "SE gate/mỗi residual block (khởi tạo identity tuyệt đối) — thêm ~0.5% tham số có "
        "giúp gì không, hay chỉ tốn thêm mà không đổi gì?",
        block_type="se",
    ),
    "E7": VariantSpec(
        "E7", TEACHER_DEPTHS, "fusion",
        "nhánh hợp nhất đa tầng (tap stage2+3+4) — D2-D5 xác nhận H_info thắng (thông tin mất "
        "sớm ở tầng nông): cho head nhìn thấy CẢ tầng nông lẫn tầng sâu có tận dụng được phần "
        "thông tin đó không, thay vì chỉ dùng tầng sâu nhất như mọi head khác?",
    ),
    "E8": VariantSpec(
        "E8", (3, 4, 18, 3), "flatten_fc",
        "đối chứng ÂM — THÊM 4 block vào stage3 (14->18, ngược hướng E3 vốn CẮT 14->8): thêm "
        "block có tự động tốt lên không, hay chỉ tốn thêm tham số (N4)?",
    ),
    "E7b": VariantSpec(
        "E7b", TEACHER_DEPTHS, "fusion",
        "GIỐNG HỆT kiến trúc E7 (fusion đa tầng) — chỉ train NHIỀU EPOCH HƠN (12 thay vì 3) để "
        "kiểm tra công bằng: E7 gốc dừng ở loss 0.644 (còn giảm đều, chưa hội tụ, head 461k "
        "tham số train từ đầu) nên F1 mixed_hard 0.3166 của nó KHÔNG kết luận được gì về giá trị "
        "ý tưởng fusion, chỉ nói lên 3 epoch không đủ. Checkpoint riêng (E7b.pt), không ghi đè E7.pt.",
    ),
    "E0_aug_ext": VariantSpec(
        "E0_aug_ext", TEACHER_DEPTHS, "flatten_fc",
        "GIỐNG HỆT kiến trúc + dữ liệu E0_aug (50% ảnh train suy giảm, target=teacher-trên-ảnh-"
        "suy-giảm) — chỉ train NHIỀU EPOCH HƠN (9 thay vì 3) để kiểm tra 1 trong 2 giả thuyết còn "
        "treo ở docs/15 §9.3 cho 7.8pp chưa giải thích được của E0_aug so với teacher gốc: "
        "loss đã gần hội tụ ở 3 epoch (0.106, gần floor 0.094 của E0 thuần) nên dự đoán chủ quan "
        "là 'thêm epoch' KHÔNG phải nguyên nhân chính. Checkpoint riêng (E0_aug_ext.pt), không "
        "ghi đè E0_aug.pt.",
    ),
}


def build_student(spec: VariantSpec | str) -> StudentNet:
    if isinstance(spec, str):
        spec = VARIANTS[spec]
    return StudentNet(depths=spec.depths, head_type=spec.head_type, block_type=spec.block_type)


def _block_stage_starts(depths: tuple[int, ...]) -> list[int]:
    starts, idx = [], 0
    for d in depths:
        starts.append(idx)
        idx += d
    return starts


def inherit_from_teacher(student: StudentNet, teacher_state: dict[str, torch.Tensor]) -> int:
    """Kế thừa trọng số teacher cho các phần SHAPE KHỚP (docs/13 §3.1 mẹo #1):
      - input_layer: luôn giống hệt, copy toàn bộ.
      - output_layer.0 (BN2d(512) đầu head): shape (512,) không đổi theo head, copy toàn bộ.
      - body: block thứ `j` của stage `i` chỉ copy được nếu `j` cũng tồn tại ở teacher tại
        đúng stage đó — vì channel progression [64,128,256,512] CỐ ĐỊNH ở mọi biến thể, block
        cùng vị trí luôn cùng shape. Các block bị cắt (student có ít hơn) không có gì để copy;
        các layer head không cùng shape (Linear/Conv của GAP/GDC) giữ nguyên khởi tạo ngẫu nhiên.

    Trả về số tensor đã copy — dùng để log, không phải để kiểm tra tính đúng đắn (số tensor
    khác nhau tuỳ head/depths là dự kiến).
    """
    student_state = student.state_dict()
    copied = 0

    for k in student_state:
        if k.startswith("input_layer.") and k in teacher_state:
            student_state[k] = teacher_state[k].clone()
            copied += 1

    # output_layer: copy MỌI tham số cùng tên cùng shape. BN2d(512) ở index 0 luôn khớp
    # (mọi head). Với head "flatten_fc" (E0/E3/E4), TOÀN BỘ head trùng cấu trúc teacher
    # (BN2d, Dropout, Flatten, Linear(25088,512), BN1d) nên copy được hết — quan trọng nhất
    # là Linear(25088,512), 12.85M/~13M tham số của head. Với "gap_fc"/"gdc_fc" (E1/E2/E5),
    # Linear/Conv có shape khác hẳn nên tự động BỊ BỎ QUA, giữ khởi tạo ngẫu nhiên — đúng ý.
    for k, v in teacher_state.items():
        if k.startswith("output_layer.") and k in student_state and student_state[k].shape == v.shape:
            student_state[k] = v.clone()
            copied += 1

    t_starts = _block_stage_starts(TEACHER_DEPTHS)
    s_starts = _block_stage_starts(student.depths)
    for stage_i in range(4):
        n_copy = min(TEACHER_DEPTHS[stage_i], student.depths[stage_i])
        for off in range(n_copy):
            prefix_t = f"body.{t_starts[stage_i] + off}."
            prefix_s = f"body.{s_starts[stage_i] + off}."
            for tk, tv in teacher_state.items():
                if not tk.startswith(prefix_t):
                    continue
                sk = prefix_s + tk[len(prefix_t) :]
                if sk in student_state and student_state[sk].shape == tv.shape:
                    student_state[sk] = tv.clone()
                    copied += 1

    student.load_state_dict(student_state)
    return copied


def _self_check() -> None:
    teacher_state = load_backbone_state_dict(DEFAULT_CKPT)
    print(f"{'variant':<4} {'depths':<14} {'head':<11} {'params':>12} {'head_budget_ok':>15} {'inherited':>10}")
    for name, spec in VARIANTS.items():
        student = build_student(spec)
        expected_head = HEAD_PARAM_BUDGET[spec.head_type]
        actual_head = sum(p.numel() for p in student.output_layer.parameters())
        ok = "OK" if actual_head == expected_head else f"LỆCH({actual_head})"
        copied = inherit_from_teacher(build_student(spec), teacher_state)
        with torch.no_grad():
            feat, norm = student(torch.zeros(2, 3, 112, 112))
        assert feat.shape == (2, 512) and norm.shape == (2, 1), f"{name}: shape output sai {feat.shape}"
        n_blocks = sum(spec.depths)
        print(
            f"{name:<4} {str(spec.depths):<14} {spec.head_type:<11} {student.param_count():>12,} "
            f"{ok:>15} {copied:>10}  ({n_blocks} block) — {spec.question}"
        )


if __name__ == "__main__":
    _self_check()
