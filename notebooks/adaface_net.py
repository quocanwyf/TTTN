"""Kiến trúc IR-50 dùng để nạp checkpoint AdaFace (`adaface_ir50_ms1mv2.ckpt`).

Vì sao phải tự viết: checkpoint chỉ chứa TRỌNG SỐ, không chứa mã kiến trúc; repo gốc
`mk-minchul/AdaFace` (file `net.py`) không tải được trực tiếp từ máy này (GitHub bị chặn,
xem models/README.md §3). Thay vì đoán, kiến trúc dưới đây được DỰNG NGƯỢC TỪ CHÍNH
state_dict — mỗi tầng khớp đúng tên khoá và shape đã đọc được:

    model.input_layer.{0 Conv3x3(3->64,s1) | 1 BN | 2 PReLU}
    model.body.{0..23}.res_layer.{0 BN | 1 Conv3x3 | 2 BN | 3 PReLU | 4 Conv3x3(stride) | 5 BN}
    model.body.{0,3,7,21} = block đầu mỗi stage (stride 2); block 3/7/21 có
        shortcut_layer = Conv1x1 + BN (đổi số kênh), block 0 không có tham số shortcut
        => shortcut là MaxPool2d(1, stride) — đúng thiết kế BasicBlockIR của face.evoLVe.
    model.output_layer.{0 BN2d(512) | 1 Dropout | 2 Flatten | 3 Linear(25088->512) | 4 BN1d(512, affine=False)}

Phân bố block [3, 4, 14, 3] (= 24 block) khớp đúng số liệu đã kiểm ở models/README.md §3,
và `output_layer.3.weight` có shape (512, 25088) = 512×7×7 → xác nhận feature map cuối là
7×7, tức 4 lần giảm 2 lần từ 112 (112→56→28→14→7). Không có chỗ nào phải suy đoán.

`load_state_dict(strict=True)` ở `build_and_load()` chính là phép kiểm chứng: nếu kiến trúc
lệch dù một tầng, PyTorch sẽ báo lỗi missing/unexpected key ngay.
"""

from __future__ import annotations

import sys
import types
from collections import namedtuple
from pathlib import Path

import torch
from torch import nn

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CKPT = REPO_ROOT / "models" / "recognition" / "adaface_ir50_ms1mv2.ckpt"

Bottleneck = namedtuple("Bottleneck", ["in_channel", "depth", "stride"])


def _get_blocks(depths: list[int], channels: list[int]) -> list[Bottleneck]:
    """Sinh danh sách block phẳng: mỗi stage bắt đầu bằng 1 block stride 2 (đổi kênh),
    theo sau là các block stride 1 giữ nguyên kênh."""
    blocks: list[Bottleneck] = []
    in_channel = 64
    for depth, channel in zip(depths, channels):
        blocks.append(Bottleneck(in_channel, channel, 2))
        blocks.extend(Bottleneck(channel, channel, 1) for _ in range(depth - 1))
        in_channel = channel
    return blocks


class BasicBlockIR(nn.Module):
    """Residual block kiểu IR (Improved Residual): BN đứng TRƯỚC conv đầu tiên và block kết
    thúc bằng BN — khác ResNet gốc (Conv-BN-ReLU). Kích hoạt dùng PReLU thay ReLU."""

    def __init__(self, in_channel: int, depth: int, stride: int) -> None:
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

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.res_layer(x) + self.shortcut_layer(x)


class IRBackbone(nn.Module):
    def __init__(self, input_size: tuple[int, int] = (112, 112), depths=(3, 4, 14, 3)) -> None:
        super().__init__()
        assert input_size[0] in (112, 224), "checkpoint AdaFace IR-50 dùng ảnh 112x112"
        channels = [64, 128, 256, 512]
        self.input_layer = nn.Sequential(
            nn.Conv2d(3, 64, (3, 3), 1, 1, bias=False),
            nn.BatchNorm2d(64),
            nn.PReLU(64),
        )
        blocks = _get_blocks(list(depths), channels)
        self.body = nn.Sequential(*[BasicBlockIR(b.in_channel, b.depth, b.stride) for b in blocks])
        self.output_layer = nn.Sequential(
            nn.BatchNorm2d(512),
            nn.Dropout(0.4),
            nn.Flatten(),
            nn.Linear(512 * 7 * 7, 512),
            nn.BatchNorm1d(512, affine=False),
        )

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """Trả (embedding đã L2-normalize, norm trước khi normalize) — đúng chữ ký của
        AdaFace gốc. `norm` chính là đại lượng AdaFace dùng làm proxy chất lượng ảnh."""
        x = self.input_layer(x)
        x = self.body(x)
        x = self.output_layer(x)
        norm = torch.norm(x, 2, 1, True)
        return torch.div(x, norm), norm


def _install_lightning_stub() -> None:
    """Checkpoint được lưu bởi PyTorch Lightning nên pickle có tham chiếu tới
    `pytorch_lightning.callbacks.model_checkpoint.ModelCheckpoint` (nằm trong phần
    `callbacks`, KHÔNG liên quan tới trọng số). Môi trường `tttn` không cài Lightning, và
    cài thêm một framework train chỉ để đọc file là thừa → đăng ký module giả để unpickle
    đi qua được, sau đó chỉ lấy `state_dict`."""
    for name in (
        "pytorch_lightning",
        "pytorch_lightning.callbacks",
        "pytorch_lightning.callbacks.model_checkpoint",
    ):
        sys.modules.setdefault(name, types.ModuleType(name))

    class _CallbackStub:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __setstate__(self, state) -> None:
            self.__dict__.update(state if isinstance(state, dict) else {})

    sys.modules["pytorch_lightning.callbacks.model_checkpoint"].ModelCheckpoint = _CallbackStub


def load_backbone_state_dict(ckpt_path: Path | str = DEFAULT_CKPT) -> dict[str, torch.Tensor]:
    """Lấy đúng phần backbone: các khoá prefix `model.` (cắt 6 ký tự đầu) — theo đúng
    inference.py của repo gốc. Bỏ `head.*` (classifier train trên MS1MV2) và optimizer state."""
    _install_lightning_stub()
    checkpoint = torch.load(str(ckpt_path), map_location="cpu", weights_only=False)
    state = checkpoint["state_dict"]
    return {k[6:]: v for k, v in state.items() if k.startswith("model.")}


def build_ir50() -> IRBackbone:
    return IRBackbone(input_size=(112, 112), depths=(3, 4, 14, 3))


def build_and_load(ckpt_path: Path | str = DEFAULT_CKPT) -> IRBackbone:
    model = build_ir50()
    model.load_state_dict(load_backbone_state_dict(ckpt_path))  # strict=True: sai 1 tầng là báo lỗi
    return model.eval()


if __name__ == "__main__":
    net = build_and_load()
    n_params = sum(p.numel() for p in net.parameters())
    print(f"[✓] Nạp AdaFace IR-50 thành công (strict=True). Tham số: {n_params:,}")
    with torch.no_grad():
        feat, norm = net(torch.zeros(2, 3, 112, 112))
    print(f"    output feature {tuple(feat.shape)}, norm {tuple(norm.shape)}")
