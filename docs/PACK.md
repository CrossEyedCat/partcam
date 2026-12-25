# The .partcam file

One zip file holds everything the site and the Android app need to recognise a set of parts. The same file works in both.
`partcam/pack.py` writes and reads it.

| Entry | Content |
|---|---|
| `pack.json` | format version, set name, network input, thresholds, parts |
| `model.onnx` | one network for this set |
| `pictures/0000.webp` | one picture per part, clear background |

Readers must accept stored and deflated entries and must refuse a `format` they do not know.

## pack.json

| Field | Meaning |
|---|---|
| `format` | `1` |
| `name`, `note` | set name and a free text line |
| `model.file` | name of the ONNX entry |
| `model.input` | side of the square input in pixels |
| `model.mean`, `model.std` | input = (rgb / 255 - mean) / std, order NCHW, RGB |
| `model.none` | index of the class "nothing in frame", always after the last part |
| `sure` | `1`, `2`, `3`: smallest gap for "Sure" with 1, 2 and 3 or more views; `none`: most "nothing in frame" that "Likely" and "Sure" allow, 0.02 if missing. See below |
| `parts[]` | in the order of the network outputs |

Every part:

| Field | Meaning |
|---|---|
| `name` | file name of the model without its ending, shown as it is |
| `size` | box around the part in mm, longest side first |
| `copies` | loose copies found in the file |
| `same`, `mirror`, `shape` | indices of parts that are identical, mirrored, or the same shape in another size |
| `check` | remarks of the import, for example `open mesh` |
| `picture`, `picture_mm` | picture and the width in mm that it shows, so that two parts can be drawn to one scale |
| `about` | optional: `title`, `author`, `license`, `license_url`, `source` |

## model.onnx

Input `image`: float32 `[n, 3, input, input]`. Outputs: `logits` `[n, parts + 1]` and `embedding` `[n, 512]` of unit length.
Weights are stored as int8 with one scale per output channel, and the graph turns them back into float32 when it loads. The
arithmetic stays float32. On the 240 development photos of the sample set this cost nothing:

| Weights | Size | Top-1, development photos | Same answer as fp32 |
|---|---|---|---|
| fp32 | 44.9 MB | 79.6 % | |
| fp16 | 22.4 MB | 79.6 % | 100 % |
| int8 | 11.3 MB | 79.6 % | 98.3 % |

## From picture to answer

1. Four square crops from the middle of the picture: 1, 0.72, 0.5 and 0.34 of the short side (`partcam/crop.py`). The crop with the most certain part counts. If "nothing in frame" is above 0.5 in all of them, no part was seen.
2. Every view adds the logarithm of its part probabilities, never below log 0.0003. Views whose embeddings have a cosine above 0.9 show the same side and are averaged instead of added (`partcam/evidence.py`).
3. A measured length adds a penalty for parts of another length. The app asks for it when the best part has a relative of the same shape in another size, or when the second part is still above 0.1 and clearly longer or shorter. Confirmed views of earlier parts add up to 4.
4. **Sure**: the gap between the best part and the next one, divided by the number of views, reaches `sure`. Identical parts count as one. Confirmed views do not count here, and after "Not this" the answer is never sure. **Likely**: probability above 0.55. Everything else is **not sure yet**.
5. **No part of the set**: "nothing in frame" of the chosen crop, as a geometric mean over the views, must not be above `sure.none`. Otherwise the answer is never more than "not sure yet".

`tests/evidence_cases.json` holds recorded cases. The Python, JavaScript and Kotlin versions must all reproduce them.
