"""Keep long CPU jobs out of the way of other programs on the machine."""
import os


def be_nice(max_share: float = 0.5) -> int:
    """Lowest scheduling priority, at most `max_share` of the logical CPUs, no GPU. Call before importing torch."""
    n = max(1, int((os.cpu_count() or 2) * max_share) - 1)
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = str(n)
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    try:
        import psutil

        p = psutil.Process()
        p.nice(psutil.IDLE_PRIORITY_CLASS if os.name == "nt" else 19)
        if hasattr(p, "cpu_affinity"):
            p.cpu_affinity(p.cpu_affinity()[-(n + 1):])
    except Exception as e:  # priority is a courtesy, not a requirement
        print("could not lower priority:", e)
    return n
