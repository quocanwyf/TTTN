"""Giai đoạn 6A — Mổ kiến trúc 2 model ONNX (SCRFD detector + ArcFace embedder) để TỰ
XÁC MINH kiến trúc thay vì tin suông paper/docs của insightface (xem docs/09-DinhHuongGVHD.md
mục 3.A và docs/08-ExecutionPlan.md Giai đoạn 6A).

Script này KHÔNG dùng thư viện insightface (vốn đã bọc sẵn logic decode output) mà đọc
thẳng file .onnx bằng `onnx` (duyệt graph tĩnh: input/output/node/initializer) và chạy
inference thật bằng `onnxruntime` (CPUExecutionProvider — ở đây chỉ cần đọc đúng cấu
trúc/shape, không đo tốc độ, nên không cần khởi động CUDA cho phức tạp thêm).

Chạy: conda run -n tttn python notebooks/03_model_anatomy.py [--models-dir ...] [--out data/logs/model_anatomy.txt]

Giả thuyết cần xác minh (đọc kỹ trước khi đọc code bên dưới):
  A. SCRFD (det_10g.onnx) có 3 stride (8/16/32) x 3 nhánh (cls/bbox/kps) = 9 output.
  B. ArcFace (w600k_r50.onnx) là IResNet-50 với stem Conv 3x3 stride 1 (KHÁC ResNet gốc
     dùng 7x7 stride 2), và output KHÔNG L2-normalize sẵn trong graph.
Nếu thực tế khác giả thuyết, script phải in ĐÚNG sự thật đo được, không được "sửa" số
liệu cho khớp giả thuyết.
"""

import argparse
import io
import sys
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
import onnx
import onnxruntime as ort


def resolve_models_dir(cli_value: str | None) -> Path:
    if cli_value:
        return Path(cli_value)
    return Path.home() / ".insightface" / "models" / "buffalo_l"


def shape_of(value_info) -> list:
    """Đọc shape khai báo trong graph (ONNX cho phép chiều động: dim_param như 'None'/'batch',
    hoặc dim_value cụ thể). Trả về list các chiều dạng int hoặc chuỗi tên chiều động."""
    dims = []
    for d in value_info.type.tensor_type.shape.dim:
        if d.HasField("dim_value"):
            dims.append(d.dim_value)
        elif d.HasField("dim_param") and d.dim_param:
            dims.append(d.dim_param)
        else:
            dims.append("?")
    return dims


def fmt_shape(dims: list) -> str:
    return "(" + ", ".join(str(d) for d in dims) + ")"


# ---------------------------------------------------------------------------
# A. SCRFD detector
# ---------------------------------------------------------------------------

def analyze_scrfd(path: Path) -> None:
    print(f"\n{'=' * 70}\nA. SCRFD DETECTOR — {path.name}\n{'=' * 70}")
    model = onnx.load(str(path))
    graph = model.graph

    print(f"\n-- Input ({len(graph.input)}) --")
    for inp in graph.input:
        print(f"  {inp.name}: {fmt_shape(shape_of(inp))}")

    print(f"\n-- Output khai báo trong graph ({len(graph.output)}) --")
    out_shapes = {}
    for out in graph.output:
        dims = shape_of(out)
        out_shapes[out.name] = dims
        print(f"  {out.name}: {fmt_shape(dims)}")

    n_outputs = len(graph.output)
    print(f"\n-- Xác minh giả thuyết 3 stride x 3 nhánh = 9 output --")
    print(f"  Số output thực tế trong graph: {n_outputs}")
    hypothesis_9_ok = (n_outputs == 9)
    if hypothesis_9_ok:
        print("  => KHỚP với giả thuyết 9 output (3 stride x 3 nhánh).")
    else:
        print(f"  => SAI giả thuyết: graph có {n_outputs} output, không phải 9.")

    # Chạy inference thật để lấy shape thực tế (chiều động 'None' trong graph không
    # cho biết H,W thực tế theo input cụ thể).
    print("\n-- Chạy inference thật với input ngẫu nhiên (1, 3, 640, 640), CPUExecutionProvider --")
    sess = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    input_name = sess.get_inputs()[0].name
    rng = np.random.default_rng(42)
    dummy = rng.uniform(-1, 1, size=(1, 3, 640, 640)).astype(np.float32)
    outputs = sess.run(None, {input_name: dummy})
    output_names = [o.name for o in sess.get_outputs()]

    print(f"  Input feed: {input_name} shape={dummy.shape}")
    print(f"  Số output trả về thực tế: {len(outputs)}")

    # Suy luận stride + loại nhánh từ shape thực tế.
    # Với input 640x640: stride 8 -> feature map 80x80 = 6400 vị trí/anchor
    #                     stride 16 -> 40x40 = 1600 vị trí/anchor
    #                     stride 32 -> 20x20 = 400 vị trí/anchor
    # Lưu ý: SCRFD có thể dùng >1 anchor/vị trí (dòng đầu ra = num_position * num_anchor),
    # nên không so trực tiếp n_rows với số vị trí mà nhóm các output có CÙNG n_rows lại
    # (3 nhánh cls/bbox/kps của cùng 1 stride luôn có cùng n_rows), rồi sắp xếp 3 nhóm theo
    # n_rows giảm dần -> nhóm lớn nhất = stride nhỏ nhất (8), nhóm nhỏ nhất = stride lớn nhất (32).
    stride_base_positions = {8: 80 * 80, 16: 40 * 40, 32: 20 * 20}  # số vị trí (không nhân anchor)

    distinct_n_rows = sorted({arr.shape[0] for arr in outputs}, reverse=True)
    strides_sorted = sorted(stride_base_positions.keys())  # [8, 16, 32]
    n_rows_to_stride = {}
    if len(distinct_n_rows) == 3:
        # nhóm n_rows lớn nhất ứng stride nhỏ nhất (nhiều vị trí nhất)
        for n_rows, stride in zip(distinct_n_rows, strides_sorted):
            n_rows_to_stride[n_rows] = stride

    rows = []
    for name, arr in zip(output_names, outputs):
        n_rows = arr.shape[0] if arr.ndim >= 1 else 0  # SCRFD output dạng (N, C)
        n_cols = arr.shape[-1] if arr.ndim >= 1 else 0
        stride = n_rows_to_stride.get(n_rows, "?")
        if stride != "?":
            n_anchor_f = n_rows / stride_base_positions[stride]
            n_anchor = str(int(n_anchor_f)) if n_anchor_f == int(n_anchor_f) else f"{n_anchor_f:.2f}"
        else:
            n_anchor = "?"
        if n_cols == 1:
            branch, note = "cls score", "1 kênh/anchor (điểm tin cậy khuôn mặt)"
        elif n_cols == 4:
            branch, note = "bbox regression", "4 kênh/anchor (dx1,dy1,dx2,dy2 theo tâm điểm)"
        elif n_cols == 10:
            branch, note = "kps landmark", "10 kênh/anchor = 5 điểm x 2 toạ độ (x,y)"
        else:
            branch, note = "?", "không khớp mẫu cls(1)/bbox(4)/kps(10)"
        rows.append((name, tuple(arr.shape), stride, branch, n_anchor, note))

    print("\n  Bảng ánh xạ output -> (stride, loại nhánh, số anchor/vị trí, ghi chú):")
    print(f"  {'output':<12} {'shape thực tế':<16} {'stride':<8} {'#anchor':<9} {'nhánh':<16} {'ghi chú'}")
    for name, shp, stride, branch, n_anchor, note in rows:
        print(f"  {name:<12} {str(shp):<16} {str(stride):<8} {n_anchor:<9} {branch:<16} {note}")

    strides_found = sorted({r[2] for r in rows if r[2] != "?"})
    branches_found = sorted({r[3] for r in rows if r[3] != "?"})
    print(f"\n  Stride tìm được: {strides_found}")
    print(f"  Nhánh tìm được: {branches_found}")

    hypothesis_full_ok = (
        set(strides_found) == {8, 16, 32}
        and set(branches_found) == {"cls score", "bbox regression", "kps landmark"}
        and len(rows) == 9
    )
    print("\n  KẾT LUẬN giả thuyết '3 stride x 3 nhánh = 9 output':")
    if hypothesis_full_ok:
        print("  ĐÚNG — xác minh được đầy đủ 3 stride {8,16,32} x 3 nhánh {cls,bbox,kps}.")
    else:
        print("  SAI hoặc KHÔNG xác minh được đầy đủ — xem bảng trên để biết chỗ lệch.")

    # Bằng chứng: kps có mặt -> SCRFD dự đoán landmark ngay trong detector.
    has_kps = "kps landmark" in branches_found
    print(f"\n-- Bằng chứng SCRFD dự đoán landmark trong detector: {'CÓ' if has_kps else 'KHÔNG'} nhánh kps (10 kênh/anchor) --")
    if has_kps:
        print(
            "  => SCRFD tự dự đoán 5 điểm landmark (mắt trái/phải, mũi, khoé miệng trái/phải)\n"
            "     ngay trong 1 lần forward của detector, không cần model landmark riêng.\n"
            "     Đây là lý do align bằng SCRFD chính xác hơn pipeline kiểu YOLO-face (chỉ có\n"
            "     bbox, phải chạy thêm 1 model landmark riêng hoặc dùng bbox thô để crop/align,\n"
            "     dẫn tới lỗi tích luỹ qua 2 model và align kém chính xác hơn so với 5 điểm\n"
            "     landmark được học end-to-end cùng lúc với detect)."
        )

    globals()["_scrfd_output_arrays"] = list(zip(output_names, outputs))
    globals()["_scrfd_file_size"] = path.stat().st_size
    globals()["_scrfd_input_shape"] = dummy.shape
    globals()["_scrfd_output_shapes"] = [(n, a.shape) for n, a in zip(output_names, outputs)]


# ---------------------------------------------------------------------------
# B. ArcFace embedder
# ---------------------------------------------------------------------------

def count_params_and_size(model: "onnx.ModelProto") -> tuple[int, int]:
    """Đếm tổng số tham số (phần tử) và dung lượng (byte) từ TẤT CẢ initializer trong graph.
    Initializer = trọng số đã học (weight/bias của Conv, BN, FC...), không tính hoạt động
    trung gian. Đây là cách đếm tham số chuẩn cho model ONNX (không cần load bằng framework
    gốc nào khác)."""
    n_params = 0
    n_bytes = 0
    for init in model.graph.initializer:
        dims = list(init.dims)
        n_elem = 1
        for d in dims:
            n_elem *= d
        n_params += n_elem
        # onnx.numpy_helper để lấy đúng số byte theo dtype thực tế thay vì đoán.
        arr = onnx.numpy_helper.to_array(init)
        n_bytes += arr.nbytes
    return n_params, n_bytes


def analyze_arcface(path: Path) -> None:
    print(f"\n{'=' * 70}\nB. ARCFACE EMBEDDER (IResNet-50) — {path.name}\n{'=' * 70}")
    model = onnx.load(str(path))
    graph = model.graph

    print(f"\n-- Input ({len(graph.input)}) --")
    for inp in graph.input:
        print(f"  {inp.name}: {fmt_shape(shape_of(inp))} (kỳ vọng 1x3x112x112)")

    print(f"\n-- Output ({len(graph.output)}) --")
    for out in graph.output:
        print(f"  {out.name}: {fmt_shape(shape_of(out))} (kỳ vọng 1x512)")

    # Đếm node theo loại op.
    op_counts: dict[str, int] = {}
    conv_nodes = []
    for node in graph.node:
        op_counts[node.op_type] = op_counts.get(node.op_type, 0) + 1
        if node.op_type == "Conv":
            conv_nodes.append(node)

    print(f"\n-- Thống kê node theo loại op ({len(graph.node)} node tổng) --")
    for op, cnt in sorted(op_counts.items(), key=lambda kv: -kv[1]):
        print(f"  {op:<20} x{cnt}")

    print(f"\n-- Xác minh cấu trúc IResNet-50: tổng số Conv = {op_counts.get('Conv', 0)} --")

    # Xây map tên initializer -> ndarray để tra kernel shape.
    init_by_name = {init.name: init for init in graph.initializer}

    def conv_attr(node, attr_name, default=None):
        for a in node.attribute:
            if a.name == attr_name:
                if a.ints:
                    return list(a.ints)
                return a.i
        return default

    # Conv đầu tiên = stem. Lấy theo thứ tự xuất hiện trong graph.node (đúng thứ tự topo
    # trong file onnx xuất từ insightface).
    stem_node = conv_nodes[0]
    weight_name = stem_node.input[1]
    weight_init = init_by_name.get(weight_name)
    kernel_shape = conv_attr(stem_node, "kernel_shape")
    strides = conv_attr(stem_node, "strides")
    pads = conv_attr(stem_node, "pads")
    w_shape = list(weight_init.dims) if weight_init is not None else None

    print(f"\n-- Conv đầu tiên (stem) — node '{stem_node.name or stem_node.output[0]}' --")
    print(f"  Weight tensor shape: {w_shape}  (Cout, Cin, kH, kW)")
    print(f"  kernel_shape attr: {kernel_shape}")
    print(f"  strides attr: {strides}")
    print(f"  pads attr: {pads}")

    is_3x3_stride1 = (kernel_shape == [3, 3] and strides == [1, 1])
    is_7x7_stride2 = (kernel_shape == [7, 7] and strides == [2, 2])
    print("\n  KẾT LUẬN stem:")
    if is_3x3_stride1:
        print(
            "  ĐÚNG giả thuyết — stem là Conv 3x3 stride 1 (KHÁC ResNet gốc dùng Conv 7x7\n"
            "  stride 2 + maxpool). Đây là điểm sửa đặc trưng của kiến trúc face recognition\n"
            "  (IResNet trong ArcFace paper): ảnh input đã nhỏ (112x112) nên không downsample\n"
            "  mạnh ngay từ đầu để tránh mất chi tiết cần cho nhận dạng (mắt/mũi/miệng)."
        )
    elif is_7x7_stride2:
        print("  SAI giả thuyết — stem thực tế là Conv 7x7 stride 2, giống ResNet gốc.")
    else:
        print(f"  KHÔNG khớp giả thuyết lẫn ResNet gốc — kernel={kernel_shape}, stride={strides}. Ghi nhận thực tế này.")

    n_params, n_bytes = count_params_and_size(model)
    mb = n_bytes / (1024 * 1024)
    print(f"\n-- Số tham số (cộng size mọi initializer) --")
    print(f"  Tổng tham số: {n_params:,} (~{n_params / 1e6:.2f} triệu)")
    print(f"  Dung lượng trọng số (theo dtype gốc trong graph): {mb:.1f} MB")

    # Inference thật để kiểm tra norm output.
    print("\n-- Chạy inference thật với input ngẫu nhiên (1, 3, 112, 112), CPUExecutionProvider --")
    sess = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    input_name = sess.get_inputs()[0].name
    rng = np.random.default_rng(7)
    dummy = rng.uniform(-1, 1, size=(1, 3, 112, 112)).astype(np.float32)
    out = sess.run(None, {input_name: dummy})[0]
    print(f"  Output shape thực tế: {out.shape}")

    norm = float(np.linalg.norm(out[0]))
    print(f"\n-- Xác minh output KHÔNG L2-normalize sẵn trong graph --")
    print(f"  Norm của vector output (1 lần inference random input): {norm:.4f}")
    if abs(norm - 1.0) < 1e-3:
        print("  => Norm ~= 1.0: output CÓ VẺ đã được normalize sẵn trong graph (khác giả thuyết).")
    else:
        print(
            "  => Norm != 1.0: xác nhận giả thuyết — output KHÔNG L2-normalize sẵn trong graph.\n"
            "     Việc L2-normalize (v / ||v||) do code hậu xử lý của insightface làm sau khi\n"
            "     lấy output thô. QUAN TRỌNG cho phần cải tiến B1: norm embedding thô (trước khi\n"
            "     normalize) là tín hiệu chất lượng ảnh/độ khó của mẫu (insight theo hướng\n"
            "     MagFace/AdaFace — norm nhỏ thường ứng với ảnh mờ/nghiêng/che khuất, norm lớn\n"
            "     ứng với ảnh rõ/chính diện), nên có thể tận dụng norm thô làm feature phụ."
        )

    globals()["_arcface_conv_count"] = op_counts.get("Conv", 0)
    globals()["_arcface_n_params"] = n_params
    globals()["_arcface_mb"] = mb
    globals()["_arcface_input_shape"] = dummy.shape
    globals()["_arcface_output_shape"] = out.shape
    globals()["_arcface_file_size"] = path.stat().st_size
    globals()["_arcface_op_counts"] = op_counts


# ---------------------------------------------------------------------------
# C. Ước lượng FLOPs (chỉ Conv/Gemm — bỏ qua BN/activation/pool)
# ---------------------------------------------------------------------------

def estimate_flops(path: Path, model: "onnx.ModelProto", fixed_input_shape: tuple) -> int:
    """Ước lượng FLOPs chỉ tính node Conv và Gemm (2 loại node chiếm gần như toàn bộ FLOPs
    của CNN), bỏ qua BatchNorm/ReLU/PReLU/Pool vì chi phí không đáng kể so với Conv/Gemm.
    Công thức Conv: FLOPs ~= 2 * kH * kW * Cin/groups * Cout * Hout * Wout.
    Cần chạy shape inference để biết Hout/Wout thực tế của từng node Conv (không có sẵn
    trong graph gốc vì onnx thường chỉ khai báo shape input/output ngoài cùng). Trước khi
    suy luận, ép cứng shape input (batch=1, H/W cụ thể) vì graph gốc khai báo input với
    chiều động (None) -> shape inference không suy ra được Hout/Wout nếu Hin/Win cũng động."""
    model = onnx.shape_inference.infer_shapes(model)  # phòng khi caller truyền model chưa suy luận
    fixed_model = onnx.ModelProto()
    fixed_model.CopyFrom(model)
    inp = fixed_model.graph.input[0]
    dims = inp.type.tensor_type.shape.dim
    n, c, h, w = fixed_input_shape
    for dim, val in zip(dims, (n, c, h, w)):
        dim.Clear()
        dim.dim_value = val
    # Xoá value_info cũ (có thể mang shape động từ lần suy luận trước) để suy luận lại sạch.
    del fixed_model.graph.value_info[:]
    inferred = onnx.shape_inference.infer_shapes(fixed_model)
    value_shapes: dict[str, list] = {}
    for vi in list(inferred.graph.value_info) + list(inferred.graph.output) + list(inferred.graph.input):
        value_shapes[vi.name] = shape_of(vi)

    init_by_name = {init.name: list(init.dims) for init in inferred.graph.initializer}

    def attr(node, name, default=None):
        for a in node.attribute:
            if a.name == name:
                return list(a.ints) if a.ints else a.i
        return default

    total_flops = 0
    n_counted = 0
    n_skipped = 0
    for node in inferred.graph.node:
        if node.op_type == "Conv":
            weight_name = node.input[1]
            w_dims = init_by_name.get(weight_name)
            out_name = node.output[0]
            out_shape = value_shapes.get(out_name)
            # Chỉ cần H,W (index 2,3) là số nguyên cụ thể; N (batch) đã ép =1 ở trên nhưng
            # C có thể suy ra được từ weight nên không cần kiểm tra lại trong out_shape.
            if not w_dims or not out_shape or len(out_shape) != 4 or any(
                not isinstance(d, int) for d in out_shape[2:4]
            ):
                n_skipped += 1
                continue
            cout, cin_per_group, kh, kw = w_dims
            groups = attr(node, "group", 1)
            # out_shape: (N, C, H, W)
            _, _, h_out, w_out = out_shape
            flops = 2 * kh * kw * cin_per_group * cout * h_out * w_out
            total_flops += flops
            n_counted += 1
        elif node.op_type == "Gemm":
            weight_name = node.input[1]
            w_dims = init_by_name.get(weight_name)
            if not w_dims or len(w_dims) != 2:
                n_skipped += 1
                continue
            out_features, in_features = w_dims  # onnx Gemm B thường (out, in) khi transB=1
            flops = 2 * in_features * out_features
            total_flops += flops
            n_counted += 1
        elif node.op_type == "MatMul":
            # w600k_r50 dùng Flatten + Gemm/MatMul cho fc cuối tuỳ phiên bản export.
            b_name = node.input[1] if len(node.input) > 1 else None
            w_dims = init_by_name.get(b_name) if b_name else None
            if not w_dims or len(w_dims) != 2:
                n_skipped += 1
                continue
            in_features, out_features = w_dims
            flops = 2 * in_features * out_features
            total_flops += flops
            n_counted += 1

    print(f"  Node Conv/Gemm/MatMul tính được FLOPs: {n_counted}, bỏ qua (thiếu shape suy luận được): {n_skipped}")
    return total_flops


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models-dir", type=str, default=None, help="Thư mục chứa det_10g.onnx và w600k_r50.onnx")
    parser.add_argument("--out", type=str, default="data/logs/model_anatomy.txt", help="File ghi lại toàn bộ output")
    args = parser.parse_args()

    models_dir = resolve_models_dir(args.models_dir)
    scrfd_path = models_dir / "det_10g.onnx"
    arcface_path = models_dir / "w600k_r50.onnx"

    for p in (scrfd_path, arcface_path):
        if not p.exists():
            print(f"[!] Không tìm thấy {p}. Kiểm tra --models-dir hoặc đảm bảo buffalo_l đã tải.")
            sys.exit(1)

    buf = io.StringIO()
    with redirect_stdout(buf):
        print("MỔ KIẾN TRÚC MODEL — SCRFD (det_10g.onnx) & ArcFace IResNet-50 (w600k_r50.onnx)")
        print(f"Thư mục model: {models_dir}")

        analyze_scrfd(scrfd_path)
        analyze_arcface(arcface_path)

        print(f"\n{'=' * 70}\nC. ƯỚC LƯỢNG FLOPs (chỉ tính Conv/Gemm/MatMul, bỏ qua BN/activation/pool)\n{'=' * 70}")
        scrfd_model = onnx.load(str(scrfd_path))
        arcface_model = onnx.load(str(arcface_path))

        print("\n-- SCRFD (input 1x3x640x640) --")
        try:
            scrfd_flops = estimate_flops(scrfd_path, scrfd_model, (1, 3, 640, 640))
            print(f"  FLOPs ước lượng: {scrfd_flops:,} (~{scrfd_flops / 1e9:.2f} GFLOPs)")
        except Exception as e:
            scrfd_flops = None
            print(f"  [!] Không tính được FLOPs cho SCRFD: {e}")

        print("\n-- ArcFace (input 1x3x112x112) --")
        try:
            arcface_flops = estimate_flops(arcface_path, arcface_model, (1, 3, 112, 112))
            print(f"  FLOPs ước lượng: {arcface_flops:,} (~{arcface_flops / 1e9:.2f} GFLOPs)")
        except Exception as e:
            arcface_flops = None
            print(f"  [!] Không tính được FLOPs cho ArcFace: {e}")

        print(
            "\n  Lưu ý: đây là ƯỚC LƯỢNG chỉ tính FLOPs của node Conv/Gemm/MatMul (2*k_h*k_w*Cin*Cout*Hout*Wout\n"
            "  cho Conv, 2*in*out cho Gemm/MatMul), BỎ QUA BatchNorm/PReLU/ReLU/Pool/Add — các phép này\n"
            "  chiếm FLOPs không đáng kể so với Conv/Gemm nên không làm sai lệch bậc độ lớn kết quả,\n"
            "  nhưng số tuyệt đối KHÔNG phải FLOPs đầy đủ 100% của toàn bộ graph."
        )

        print(f"\n{'=' * 70}\nD. BẢNG TÓM TẮT (copy vào báo cáo)\n{'=' * 70}\n")
        scrfd_mb = scrfd_path.stat().st_size / (1024 * 1024)
        arcface_mb = arcface_path.stat().st_size / (1024 * 1024)
        scrfd_flops_str = f"~{scrfd_flops / 1e9:.2f} GFLOPs" if scrfd_flops else "N/A"
        arcface_flops_str = f"~{arcface_flops / 1e9:.2f} GFLOPs" if arcface_flops else "N/A"

        header = f"| {'Model':<22} | {'Input':<16} | {'Output':<20} | {'#Params':<14} | {'FLOPs (ước lượng)':<20} | {'Kích thước file':<16} |"
        sep = "|" + "-" * (len(header) - 2) + "|"
        print(header)
        print(sep)
        print(
            f"| {'SCRFD (det_10g)':<22} | {'1x3x640x640':<16} | {'9 tensor (3str.x3nh.)':<20} "
            f"| {'(xem chi tiết trên)':<14} | {scrfd_flops_str:<20} | {f'{scrfd_mb:.1f} MB':<16} |"
        )
        arcface_out_shape = globals().get("_arcface_output_shape")
        arcface_n_params = globals().get("_arcface_n_params", 0)
        print(
            f"| {'ArcFace (w600k_r50)':<22} | {'1x3x112x112':<16} | {str(arcface_out_shape):<20} "
            f"| {f'{arcface_n_params / 1e6:.2f}M':<14} | {arcface_flops_str:<20} | {f'{arcface_mb:.1f} MB':<16} |"
        )

    text = buf.getvalue()
    print(text)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding="utf-8")
    print(f"\n[i] Đã ghi log đầy đủ: {out_path}")


if __name__ == "__main__":
    main()
