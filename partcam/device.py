"""Pick the device and a batch size that fits, and refuse to squeeze in next to another GPU job."""
import torch


def pick(name: str, need_gb: float, per_image_mb: float, most: int = 256) -> tuple[torch.device, int]:
    """need_gb: least free memory to start. Returns (device, batch size)."""
    if name == "cpu":
        return torch.device("cpu"), 8
    if not torch.cuda.is_available():
        raise SystemExit("no CUDA device; use --device cpu for a code check")
    free = torch.cuda.mem_get_info()[0] / 2**30
    if free < need_gb:
        raise SystemExit(f"only {free:.1f} GB of GPU memory is free, {need_gb} GB needed. Another program is probably using the GPU.")
    total = torch.cuda.mem_get_info()[1] / 2**30
    torch.cuda.set_per_process_memory_fraction(min(1.0, LIMIT_GB / total))
    b = int((min(free, 7.0) - 1.5) * 1024 / per_image_mb)
    return torch.device("cuda"), max(16, min(most, b // 16 * 16))


LIMIT_GB = 7.0  # keeps the tool usable on 8 GB cards


def others_need_gpu(limit_gb: float = 3.0) -> bool:
    """True when other programs hold more than `limit_gb`; long jobs then save and stop."""
    if not torch.cuda.is_available():
        return False
    free, total = torch.cuda.mem_get_info()
    return (total - free - torch.cuda.memory_reserved()) / 2**30 > limit_gb


class Batches:
    """Renders stay on disk or in RAM; only the current batch is on the GPU."""

    def __init__(self, prefix, device):
        import numpy as np

        self.x, self.y, self.d = np.load(f"{prefix}_x.npy", mmap_mode="r"), np.load(f"{prefix}_y.npy"), device

    def __len__(self):
        return len(self.y)

    def get(self, ix):
        x = torch.from_numpy(self.x[ix])
        y = torch.from_numpy(self.y[ix]).long()
        if self.d.type == "cuda":
            return x.pin_memory().to(self.d, non_blocking=True), y.to(self.d)
        return x, y

    def epoch(self, batch, rng):
        """Batches in random order, loaded one step ahead in a thread."""
        from concurrent.futures import ThreadPoolExecutor
        import numpy as np

        o = rng.permutation(len(self))
        chunks = [np.sort(o[i : i + batch]) for i in range(0, len(o) - batch + 1, batch)]
        with ThreadPoolExecutor(1) as ex:
            nxt = ex.submit(self.get, chunks[0]) if chunks else None
            for c in chunks[1:]:
                cur, nxt = nxt.result(), ex.submit(self.get, c)
                yield cur
            if nxt:
                yield nxt.result()
