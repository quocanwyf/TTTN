"""Export an official Silent-Face-Anti-Spoofing checkpoint to ONNX."""

import argparse
import hashlib
import importlib.util
from collections import OrderedDict
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch

def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--architecture", required=True, type=Path)
    parser.add_argument("--checkpoint", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--expected-sha256")
    args = parser.parse_args()

    checkpoint_hash = sha256(args.checkpoint)
    if args.expected_sha256 and checkpoint_hash != args.expected_sha256.lower():
        raise RuntimeError(f"Unexpected upstream checkpoint SHA-256: {checkpoint_hash}")

    spec = importlib.util.spec_from_file_location("upstream_minifasnet", args.architecture)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load upstream MiniFASNet architecture")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    checkpoint_name = args.checkpoint.name
    try:
        input_size = checkpoint_name.split("_")[-2]
        height, width = (int(value) for value in input_size.split("x"))
        model_type = checkpoint_name.rsplit("_", 1)[-1].removesuffix(".pth")
        model_factory = getattr(module, model_type)
    except (AttributeError, ValueError) as exc:
        raise RuntimeError(f"Unsupported upstream checkpoint name: {checkpoint_name}") from exc
    kernel = ((height + 15) // 16, (width + 15) // 16)
    model = model_factory(conv6_kernel=kernel, num_classes=3)

    state = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
    if next(iter(state)).startswith("module."):
        state = OrderedDict((key[7:], value) for key, value in state.items())
    model.load_state_dict(state)
    model.eval()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    sample = torch.rand(1, 3, height, width, dtype=torch.float32)
    with torch.no_grad():
        torch_output = model(sample).cpu().numpy()
    torch.onnx.export(
        model,
        sample,
        args.output,
        input_names=["input"],
        output_names=["logits"],
        dynamic_axes={"input": {0: "batch"}, "logits": {0: "batch"}},
        opset_version=11,
        do_constant_folding=True,
    )

    session = ort.InferenceSession(str(args.output), providers=["CPUExecutionProvider"])
    onnx_output = session.run(None, {session.get_inputs()[0].name: sample.numpy()})[0]
    max_abs_error = float(np.max(np.abs(torch_output - onnx_output)))
    if max_abs_error > 1e-4:
        raise RuntimeError(f"ONNX parity failed: max_abs_error={max_abs_error}")

    print(f"checkpoint_sha256={checkpoint_hash}")
    print(f"onnx_sha256={sha256(args.output)}")
    print(f"max_abs_error={max_abs_error}")
    print(f"output={args.output.resolve()}")


if __name__ == "__main__":
    main()
