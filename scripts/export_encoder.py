"""The DINOv2 encoder as ONNX for phones: size, time on the CPU and accuracy after making it smaller. Search with 24 renders per part.

    python scripts/export_encoder.py <weights> <out folder>
"""
import io
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, ".")
import numpy as np
import onnxruntime as ort
import torch

from partcam import data, encoder, images, pack
from partcam.evaluate import retrieval_scores

SIZE = 224


def export(weights) -> bytes:
    from timm.layers import resample_abs_pos_embed, set_fused_attn

    set_fused_attn(False)
    import timm

    full = encoder.build(weights)
    m = timm.create_model("vit_small_patch14_dinov2.lvd142m", pretrained=False, num_classes=0, img_size=SIZE)
    sd = full.state_dict()
    sd["pos_embed"] = resample_abs_pos_embed(sd["pos_embed"], [SIZE // 14] * 2, num_prefix_tokens=m.num_prefix_tokens)
    m.load_state_dict(sd)

    class Net(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.m = m.eval()

        def forward(self, x):
            c = self.m.forward_features(x)[:, 0]
            return c / c.pow(2).sum(1, keepdim=True).sqrt()

    b = io.BytesIO()
    torch.onnx.export(Net().eval(), (torch.zeros(1, 3, SIZE, SIZE),), b, input_names=["image"], output_names=["embedding"], dynamic_axes={"image": {0: "n"}, "embedding": {0: "n"}}, opset_version=17, dynamo=False)
    return b.getvalue()


def session(model, threads):
    o = ort.SessionOptions()
    o.intra_op_num_threads = threads
    return ort.InferenceSession(model, o, providers=["CPUExecutionProvider"])


if __name__ == "__main__":
    weights, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    fp32 = export(weights)
    (out / "fp32.onnx").write_bytes(fp32)
    (out / "int8.onnx").write_bytes(pack.shrink(fp32, "int8"))
    from onnxruntime.quantization import QuantType, quantize_dynamic

    quantize_dynamic(out / "fp32.onnx", out / "dynamic.onnx", weight_type=QuantType.QInt8, per_channel=True, op_types_to_quantize=["MatMul", "Gemm"])
    X = {}
    with ThreadPoolExecutor(8) as ex:
        for part in ("render", "dev", "test", "aux"):
            paths, y = data.items(part)
            X[part] = np.stack(list(ex.map(lambda p: images.square(images.load(p), SIZE, None, fill=128), paths))), np.array(y)
    res = {}
    for kind in ("fp32", "int8", "dynamic"):
        f = out / f"{kind}.onnx"
        r = res[kind] = dict(mb=f.stat().st_size / 1e6)
        for th in (1, 4):
            s, x = session(str(f), th), encoder.to_tensor(X["dev"][0][:1]).numpy()
            t = []
            for _ in range(25):
                t0 = time.perf_counter()
                s.run(None, {"image": x})
                t.append(time.perf_counter() - t0)
            r[f"ms_{th}"] = 1000 * float(np.median(t[5:]))
        s = session(str(f), 12)
        D = {k: np.concatenate([s.run(None, {"image": encoder.to_tensor(v[i : i + 16]).numpy()})[0] for i in range(0, len(v), 16)]) for k, (v, _) in X.items()}
        for part in ("dev", "test", "aux"):
            r[part] = float((retrieval_scores(D[part], D["render"], X["render"][1], "mean").argmax(1) == X[part][1]).mean())
        print(kind, json.dumps(r), flush=True)
    (Path("runs") / "result_encoder_onnx.json").write_text(json.dumps(res, indent=1))
