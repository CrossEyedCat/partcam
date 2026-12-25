"""Contact sheet of development photos next to their cut-outs. Test photos are never shown."""
import sys

sys.path.insert(0, ".")
from partcam.cpu import be_nice

be_nice()
import numpy as np
from PIL import Image

from partcam import data, images

paths, y = data.items("dev")
off, step = int(sys.argv[2]), int(sys.argv[3])
S, rows = 150, []
for p in paths[off::step][:40]:
    im = images.load(p)
    m = images.cutout(im)
    rows.append(np.hstack([images.square(im, S), images.square(im, S, m) if m.any() else np.zeros((S, S, 3), np.uint8)]))
rows = rows[: len(rows) // 5 * 5]
Image.fromarray(np.vstack([np.hstack(rows[i : i + 5]) for i in range(0, len(rows), 5)])).save(sys.argv[1])
print(len(paths), "dev photos; first size", images.load(paths[0]).shape)
