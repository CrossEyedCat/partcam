"""DINOv2 ViT-S/14 descriptors."""
import numpy as np
import torch

WEIGHTS = "weights/dinov2_vits14.safetensors"
SOURCE = "https://huggingface.co/timm/vit_small_patch14_dinov2.lvd142m/resolve/4610ca143709d58a633b6397a74412c2c3842454/model.safetensors"
SHA256 = "04d27f3400d059fc0cfd7d17dd1909a75bf3ea8fb3eeb48b97cb99e57ee20081"
MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


def build(weights=WEIGHTS):
    import timm
    from safetensors.torch import load_file

    m = timm.create_model("vit_small_patch14_dinov2.lvd142m", pretrained=False, num_classes=0, dynamic_img_size=True)
    sd = load_file(weights) if str(weights).endswith(".safetensors") else torch.load(weights, weights_only=True)
    m.load_state_dict({k: v for k, v in sd.items() if not k.startswith("head")}, strict=True)
    return m.eval()


def to_tensor(images) -> torch.Tensor:
    x = torch.from_numpy(np.stack(images)).permute(0, 3, 1, 2).float() / 255
    return (x - torch.tensor(MEAN).view(1, 3, 1, 1)) / torch.tensor(STD).view(1, 3, 1, 1)


@torch.inference_mode()
def describe(model, x: torch.Tensor) -> dict[str, np.ndarray]:
    """'cls' = class token; 'cls+mean' = class token joined with the mean patch token, each of unit length."""
    t = model.forward_features(x)
    n = torch.nn.functional.normalize
    c, p = n(t[:, 0], dim=1), n(t[:, model.num_prefix_tokens :].mean(1), dim=1)
    return {"cls": c.cpu().numpy(), "cls+mean": n(torch.cat([c, p], 1), dim=1).cpu().numpy()}
