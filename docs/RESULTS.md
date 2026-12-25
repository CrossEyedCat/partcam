# Results

Measured on 2026-12-25 on real photos of printed parts from ThingiPrint. Values are percent; the 95 % intervals are a bootstrap over objects. All photos show one white part held in a hand in front of a blue background.

## What the site and the app do

The sample set has 80 parts. The photos went through the site's own code in Chrome and through the release APK on an Android 14 emulator: both gave the same answer for every photo. The PyTorch network gives the same answer as the pack with its smaller numbers for 98.8 % of the test photos.

**Main photos (80 objects, 562 test photos)**

<!-- table:shipped-test -->

| Photos | Top-1, % | Top-5, % | Sure: right, % | Sure: share, % |
|---|---|---|---|---|
| 1 | 82.7 [76.5, 88.2] | 92.9 [88.6, 96.3] | 96.1 [88.9, 100.0] | 36.5 [29.1, 44.3] |
| 2 | 87.7 [81.3, 93.1] | 95.4 [91.3, 98.5] | 97.0 [91.1, 100.0] | 37.4 [29.3, 45.9] |
| 3 | 88.9 [82.4, 94.4] | 96.3 [92.4, 99.1] | 97.9 [93.1, 100.0] | 39.0 [30.4, 47.9] |
| 4 | 89.8 [83.2, 95.3] | 96.9 [93.4, 99.4] | 98.2 [93.6, 100.0] | 39.8 [30.8, 49.0] |
| 6 | 90.0 [83.1, 95.8] | 98.2 [95.2, 100.0] | 98.6 [95.0, 100.0] | 38.5 [29.1, 48.1] |

<!-- /table -->

**Second printer (14 objects, 141 photos)**

<!-- table:shipped-aux -->

| Photos | Top-1, % | Top-5, % | Sure: right, % | Sure: share, % |
|---|---|---|---|---|
| 1 | 81.6 [67.6, 92.9] | 97.2 [93.6, 100.0] | 95.9 [84.0, 100.0] | 34.8 [20.3, 51.0] |
| 2 | 88.2 [73.2, 98.0] | 99.8 [99.4, 100.0] | 98.3 [92.8, 100.0] | 37.5 [20.6, 55.6] |
| 3 | 90.4 [75.2, 99.5] | 100.0 [100.0, 100.0] | 99.7 [98.5, 100.0] | 41.0 [22.0, 60.9] |
| 4 | 90.1 [74.2, 99.8] | 100.0 [100.0, 100.0] | 99.8 [99.2, 100.0] | 41.9 [21.7, 63.2] |
| 6 | 91.5 [75.9, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 41.9 [19.8, 65.3] |

<!-- /table -->

- **The goal "98 % of the Sure answers are right" is missed for one, two and three photos** (96.1, 97.0 and 97.9 %) and reached for four and six (98.2 and 98.6 %). The intervals include 98 %.
- All 8 wrong "Sure" answers for one photo belong to the objects 39109 and 39159, see Observations. The table keeps the published labels.
- "Sure" needs a gap of 5.5 for one and two views and 5.0 for three or more. These numbers were chosen on the 240 development photos of these 80 objects.
- Time for one photo, median and 90 %: 150 and 216 ms on the site (Chrome, 4 threads, another job running), 68 and 81 ms in the app on the emulator (6 cores of a desktop PC). No phone was measured.

### Pictures without a part of the set

The first version called most scenes without a part "Likely". Now "nothing in frame" of the chosen crop, as a geometric mean over the views, must be at most 0.02 for "Likely" and "Sure"; otherwise the answer is "Not sure yet". The limit was chosen on the development photos and on half of 144 everyday photos (Open Images, CC BY, used locally only), split at random before the first look. The other half was scored once.

<!-- table:strangers -->

| Photos | Number | Limit | Sure | Likely | Not sure yet | No part seen |
|---|---|---|---|---|---|---|
| scenes, choosing half | 72 | off | 0 (0 %) | 52 (72 %) | 19 (26 %) | 1 (1 %) |
| scenes, choosing half | 72 | 0.02 | 0 (0 %) | 19 (26 %) | 52 (72 %) | 1 (1 %) |
| scenes, testing half | 72 | off | 2 (3 %) | 52 (72 %) | 16 (22 %) | 2 (3 %) |
| scenes, testing half | 72 | 0.02 | 2 (3 %) | 14 (19 %) | 54 (75 %) | 2 (3 %) |
| parts of another set (GPL) | 69 | off | 0 (0 %) | 18 (26 %) | 51 (74 %) | 0 (0 %) |
| parts of another set (GPL) | 69 | 0.02 | 0 (0 %) | 9 (13 %) | 60 (87 %) | 0 (0 %) |

<!-- /table -->

**So a scene without a part still gets a wrong "Likely" or "Sure" in about one of five cases.** Everyday photos are harder than an empty table, but the number of photos is small. The GPL parts are not in the set and have no answer in it, but the network saw their renders in training, so parts that it never saw may do worse or better.

**The test photos were scored a second time because of this limit.** The network, its outputs and the numbers for "Sure" did not change: top-1, top-5 and the "Sure" columns above are the same in both scorings. Only "Likely" changed:

<!-- table:limit -->

| Photos | Likely: share, first scoring | now | Likely: right, first scoring | now | Held back although right, % of all |
|---|---|---|---|---|---|
| 1 | 52.3 | 44.7 | 83.3 | 86.5 | 5.0 |
| 2 | 57.7 | 49.5 | 85.8 | 89.0 | 5.4 |
| 3 | 57.5 | 49.4 | 85.8 | 88.7 | 5.5 |
| 4 | 58.1 | 49.8 | 86.4 | 90.0 | 5.4 |
| 6 | 57.4 | 50.2 | 90.6 | 93.2 | 5.2 |

<!-- /table -->

An even earlier version of the thresholds had been scored once on the test photos of all 87 objects; that is the comparison below.

## Comparison of methods

Measured with `docs/PROTOCOL.md` on ThingiPrint without the 13 non-commercial objects: 87 objects. Settings were chosen on 261 development photos; the test photos were scored once per method. "Sure" uses the threshold chosen for 98 % precision on development photos.

- **Trained ResNet18**: trained on renders of the target parts. This is what the site and the app use. It must be trained again for every new set.
- **Plain DINOv2**: ViT-S/14 as published; a photo is compared with renders of every part. No training.
- **Tuned DINOv2**: the same encoder after one training run on renders of 1,680 unrelated Thingi10K models (`docs/finetune_models.csv`; no ThingiPrint object, nothing from the same Thingiverse things, no geometric copies). New parts need only renders.

**Summary.** For one photo the trained network is right in 83.0 % of cases, the tuned encoder in 77.5 % with 24 renders per part and 79.8 % with 768, the plain encoder in 65.1 and 70.3 %. With 24 renders tuning adds 12.5 points [6.2, 18.7], and the trained network stays 5.4 points [1.2, 9.8] ahead.

### Main photos (87 objects, 610 test photos)

<!-- table:test -->

| Method | Photos | Top-1, % | Top-5, % | Sure: right, % | Sure: share, % |
|---|---|---|---|---|---|
| Trained ResNet18 | 1 | 83.0 [77.1, 88.1] | 92.8 [89.0, 96.1] | 96.3 [90.9, 100.0] | 49.3 [41.3, 57.3] |
| Trained ResNet18 | 2 | 87.5 [81.5, 92.7] | 95.5 [91.8, 98.5] | 97.2 [92.1, 100.0] | 51.4 [42.8, 60.0] |
| Trained ResNet18 | 3 | 89.5 [83.5, 94.6] | 96.4 [92.8, 99.2] | 96.9 [92.5, 99.6] | 70.4 [62.6, 78.0] |
| Trained ResNet18 | 4 | 90.4 [84.4, 95.5] | 96.6 [93.0, 99.4] | 97.5 [93.2, 100.0] | 67.1 [58.7, 75.2] |
| Trained ResNet18 | 6 | 91.9 [86.1, 97.5] | 95.9 [91.3, 99.3] | 98.0 [93.6, 100.0] | 62.9 [53.4, 72.3] |
| Tuned DINOv2, 768 own renders | 1 | 79.8 [72.9, 86.2] | 93.4 [88.9, 97.1] | 95.2 [91.1, 98.4] | 58.0 [50.2, 65.9] |
| Tuned DINOv2, 768 own renders | 2 | 82.5 [75.1, 89.2] | 94.2 [89.4, 98.1] | 94.3 [89.3, 98.1] | 69.1 [61.3, 76.8] |
| Tuned DINOv2, 768 own renders | 3 | 83.4 [75.9, 90.2] | 94.7 [89.9, 98.6] | 93.7 [88.4, 98.0] | 72.3 [64.4, 79.9] |
| Tuned DINOv2, 768 own renders | 4 | 83.7 [76.1, 90.6] | 94.8 [89.9, 98.6] | 93.9 [88.5, 98.2] | 73.2 [65.1, 81.0] |
| Tuned DINOv2, 768 own renders | 6 | 84.2 [76.4, 91.3] | 95.4 [90.8, 98.9] | 94.8 [89.0, 99.3] | 74.3 [65.3, 82.8] |
| Tuned DINOv2, 24 shipped renders | 1 | 77.5 [70.4, 84.0] | 94.3 [90.3, 97.6] | 98.1 [96.2, 99.4] | 50.8 [42.5, 59.0] |
| Tuned DINOv2, 24 shipped renders | 2 | 81.8 [74.3, 88.5] | 95.8 [91.9, 98.9] | 95.0 [90.7, 98.2] | 66.4 [58.3, 74.4] |
| Tuned DINOv2, 24 shipped renders | 3 | 82.5 [74.9, 89.3] | 95.8 [91.8, 98.9] | 97.9 [95.2, 99.7] | 63.5 [54.3, 72.5] |
| Tuned DINOv2, 24 shipped renders | 4 | 83.3 [75.7, 90.2] | 96.3 [92.4, 99.2] | 98.5 [96.0, 100.0] | 63.9 [54.4, 73.2] |
| Tuned DINOv2, 24 shipped renders | 6 | 84.9 [77.1, 91.8] | 97.2 [93.5, 99.8] | 99.0 [96.6, 100.0] | 64.2 [54.2, 73.8] |
| Plain DINOv2, 768 own renders | 1 | 70.3 [62.9, 77.5] | 88.4 [83.0, 93.2] | 98.9 [97.1, 100.0] | 30.5 [23.0, 38.6] |
| Plain DINOv2, 768 own renders | 2 | 75.2 [67.5, 82.4] | 91.1 [85.9, 95.7] | 98.9 [97.6, 99.8] | 47.2 [38.8, 55.9] |
| Plain DINOv2, 768 own renders | 3 | 77.3 [69.2, 84.8] | 91.9 [86.4, 96.6] | 99.5 [98.6, 100.0] | 43.5 [34.7, 52.7] |
| Plain DINOv2, 768 own renders | 4 | 78.8 [70.7, 86.3] | 92.0 [86.4, 96.7] | 99.8 [99.2, 100.0] | 44.1 [34.9, 53.7] |
| Plain DINOv2, 768 own renders | 6 | 79.6 [71.1, 87.4] | 91.0 [84.5, 96.6] | 100.0 [100.0, 100.0] | 44.0 [34.3, 54.2] |
| Plain DINOv2, 24 shipped renders | 1 | 65.1 [57.2, 72.7] | 89.7 [84.8, 94.0] | 98.2 [96.0, 99.6] | 35.7 [27.8, 44.0] |
| Plain DINOv2, 24 shipped renders | 2 | 72.5 [64.7, 80.0] | 93.3 [89.1, 97.0] | 98.0 [95.5, 99.7] | 43.0 [34.4, 51.8] |
| Plain DINOv2, 24 shipped renders | 3 | 74.9 [67.0, 82.6] | 94.6 [90.3, 98.2] | 95.6 [91.4, 98.8] | 53.5 [44.7, 62.5] |
| Plain DINOv2, 24 shipped renders | 4 | 75.9 [67.9, 83.7] | 95.2 [90.9, 98.7] | 95.4 [90.3, 99.1] | 54.6 [45.3, 63.9] |
| Plain DINOv2, 24 shipped renders | 6 | 77.9 [69.4, 86.2] | 95.3 [90.7, 98.9] | 95.1 [89.1, 99.3] | 55.4 [45.8, 65.2] |

<!-- /table -->

### Second printer (15 objects, 151 photos)

With 15 objects the differences between the methods are inside the noise.

<!-- table:aux -->

| Method | Photos | Top-1, % | Top-5, % | Sure: right, % | Sure: share, % |
|---|---|---|---|---|---|
| Trained ResNet18 | 1 | 82.8 [67.8, 94.1] | 97.4 [94.0, 100.0] | 94.5 [80.6, 100.0] | 48.3 [34.7, 62.3] |
| Trained ResNet18 | 2 | 88.6 [73.9, 98.0] | 99.8 [99.4, 100.0] | 97.3 [90.1, 100.0] | 50.3 [33.0, 67.5] |
| Trained ResNet18 | 3 | 90.9 [76.4, 99.4] | 100.0 [100.0, 100.0] | 90.6 [70.8, 100.0] | 73.0 [56.8, 87.8] |
| Trained ResNet18 | 4 | 90.7 [75.5, 100.0] | 100.0 [100.0, 100.0] | 90.1 [69.2, 100.0] | 69.5 [51.2, 86.2] |
| Trained ResNet18 | 6 | 92.0 [77.3, 100.0] | 100.0 [100.0, 100.0] | 89.7 [67.4, 100.0] | 65.0 [44.0, 84.4] |
| Tuned DINOv2, 768 own renders | 1 | 83.4 [68.2, 94.8] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 56.3 [34.6, 76.8] |
| Tuned DINOv2, 768 own renders | 2 | 88.8 [73.9, 98.3] | 100.0 [100.0, 100.0] | 99.0 [96.0, 100.0] | 66.2 [44.6, 86.2] |
| Tuned DINOv2, 768 own renders | 3 | 90.3 [75.7, 99.4] | 100.0 [100.0, 100.0] | 99.3 [97.3, 100.0] | 66.1 [44.0, 86.5] |
| Tuned DINOv2, 768 own renders | 4 | 92.0 [77.7, 100.0] | 100.0 [100.0, 100.0] | 99.5 [98.1, 100.0] | 66.2 [42.9, 86.8] |
| Tuned DINOv2, 768 own renders | 6 | 92.8 [78.9, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 66.2 [41.1, 86.7] |
| Tuned DINOv2, 24 shipped renders | 1 | 80.1 [63.3, 93.5] | 100.0 [100.0, 100.0] | 98.4 [93.2, 100.0] | 41.1 [24.7, 58.4] |
| Tuned DINOv2, 24 shipped renders | 2 | 82.2 [62.7, 98.6] | 100.0 [100.0, 100.0] | 98.7 [95.8, 100.0] | 64.4 [45.1, 81.5] |
| Tuned DINOv2, 24 shipped renders | 3 | 82.8 [62.8, 99.7] | 100.0 [100.0, 100.0] | 99.7 [98.8, 100.0] | 60.1 [39.2, 79.7] |
| Tuned DINOv2, 24 shipped renders | 4 | 82.7 [62.7, 99.9] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 60.6 [39.0, 80.7] |
| Tuned DINOv2, 24 shipped renders | 6 | 82.0 [62.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 61.9 [39.3, 83.4] |
| Plain DINOv2, 768 own renders | 1 | 68.9 [55.0, 81.7] | 98.7 [96.7, 100.0] | 100.0 [100.0, 100.0] | 24.5 [8.1, 43.6] |
| Plain DINOv2, 768 own renders | 2 | 82.8 [67.7, 94.2] | 100.0 [100.0, 100.0] | 96.0 [84.8, 100.0] | 41.6 [23.1, 61.2] |
| Plain DINOv2, 768 own renders | 3 | 86.7 [71.2, 97.6] | 100.0 [100.0, 100.0] | 99.6 [98.0, 100.0] | 38.5 [18.3, 60.6] |
| Plain DINOv2, 768 own renders | 4 | 87.7 [72.1, 98.4] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 39.8 [17.8, 63.7] |
| Plain DINOv2, 768 own renders | 6 | 89.6 [73.5, 99.9] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 39.7 [13.7, 65.9] |
| Plain DINOv2, 24 shipped renders | 1 | 74.2 [57.0, 88.1] | 96.0 [91.5, 99.3] | 100.0 [100.0, 100.0] | 23.2 [6.7, 43.0] |
| Plain DINOv2, 24 shipped renders | 2 | 81.8 [64.2, 96.0] | 99.5 [98.7, 100.0] | 98.7 [94.1, 100.0] | 36.1 [17.3, 56.1] |
| Plain DINOv2, 24 shipped renders | 3 | 83.2 [64.9, 97.8] | 99.8 [99.5, 100.0] | 93.2 [75.8, 100.0] | 54.6 [34.9, 73.7] |
| Plain DINOv2, 24 shipped renders | 4 | 84.3 [65.5, 98.5] | 99.9 [99.8, 100.0] | 94.0 [78.1, 100.0] | 56.9 [35.7, 77.4] |
| Plain DINOv2, 24 shipped renders | 6 | 85.3 [65.9, 99.3] | 100.0 [100.0, 100.0] | 93.8 [77.3, 100.0] | 59.1 [36.7, 80.5] |

<!-- /table -->

### Every variant, one photo, top-1 in %

<!-- table:variants -->

| Method | Variant | Setting chosen on development photos | Development | Test | Second printer |
|---|---|---|---|---|---|
| Trained ResNet18 | asis | asis | 77.8 | 80.3 [74.1, 86.0] | 82.8 [70.2, 93.3] |
| Trained ResNet18 | zoom (primary) | zoom | 80.5 | 83.0 [77.1, 88.1] | 82.8 [67.8, 94.1] |
| Trained ResNet18 | cut | grey | 76.6 | 74.8 [67.8, 81.4] | 65.6 [52.7, 76.5] |
| Tuned DINOv2, 768 own renders | mean, asis | asis, 336, cls | 75.9 | 76.7 [69.6, 83.3] | 86.1 [72.8, 96.0] |
| Tuned DINOv2, 768 own renders | best, asis (primary) | asis, 336, cls | 79.3 | 79.8 [72.9, 86.2] | 83.4 [68.2, 94.8] |
| Tuned DINOv2, 768 own renders | mean, cut | black, 224, cls | 61.3 | 60.3 [52.6, 67.8] | 55.6 [40.3, 69.7] |
| Tuned DINOv2, 768 own renders | best, cut | black, 224, cls+mean | 66.3 | 64.3 [56.5, 71.8] | 64.2 [51.3, 76.2] |
| Tuned DINOv2, 24 shipped renders | mean, asis (primary) | asis, 224, cls | 77.8 | 77.5 [70.4, 84.0] | 80.1 [63.3, 93.5] |
| Tuned DINOv2, 24 shipped renders | best, asis | asis, 336, cls | 76.2 | 78.0 [71.2, 84.3] | 84.1 [70.3, 94.7] |
| Tuned DINOv2, 24 shipped renders | mean, cut | black, 224, cls+mean | 64.0 | 62.8 [54.9, 70.6] | 57.6 [44.4, 70.0] |
| Tuned DINOv2, 24 shipped renders | best, cut | grey, 224, cls | 65.5 | 61.8 [53.8, 69.4] | 57.6 [46.0, 68.7] |
| Plain DINOv2, 768 own renders | mean, asis | asis, 336, cls | 62.8 | 63.0 [54.6, 71.3] | 64.2 [43.4, 83.3] |
| Plain DINOv2, 768 own renders | best, asis (primary) | asis, 224, cls | 70.5 | 70.3 [62.9, 77.5] | 68.9 [55.0, 81.7] |
| Plain DINOv2, 768 own renders | mean, cut | black, 224, cls | 59.0 | 57.4 [49.7, 65.1] | 53.0 [38.9, 67.1] |
| Plain DINOv2, 768 own renders | best, cut | black, 224, cls | 67.8 | 66.7 [59.5, 73.7] | 60.3 [44.0, 74.8] |
| Plain DINOv2, 24 shipped renders | mean, asis | asis, 336, cls | 64.8 | 63.9 [55.7, 72.0] | 71.5 [54.7, 86.2] |
| Plain DINOv2, 24 shipped renders | best, asis (primary) | asis, 336, cls | 67.0 | 65.1 [57.2, 72.7] | 74.2 [57.0, 88.1] |
| Plain DINOv2, 24 shipped renders | mean, cut | black, 336, cls | 62.8 | 61.8 [54.1, 69.4] | 58.9 [44.3, 72.8] |
| Plain DINOv2, 24 shipped renders | best, cut | grey, 224, cls | 65.5 | 63.8 [57.0, 70.5] | 55.0 [39.5, 69.3] |

<!-- /table -->

### The tuned encoder on a CPU

Search with 24 renders per part, mean vector, 224 px, one photo, top-1 in %. Desktop CPU, one picture at a time.

<!-- table:onnx -->

| Weights | Size, MB | One picture, 1 thread, ms | 4 threads, ms | Development | Test | Second printer |
|---|---|---|---|---|---|---|
| fp32 | 86.6 | 163 | 67 | 77.8 | 77.5 | 80.1 |
| int8 storage, fp32 arithmetic | 22.4 | 169 | 62 | 78.5 | 77.4 | 79.5 |
| int8 arithmetic (dynamic) | 23.2 | 79 | 35 | 77.4 | 77.9 | 83.4 |

<!-- /table -->

## Cost

| | Trained ResNet18 | DINOv2 search |
|---|---|---|
| Preparation for 87 parts, RTX 4070 | 66,816 renders in about 4 min, training 21 min while search descriptors were computed on the same GPU; the 200-step probe alone suggests about 13 min | 24 shipped renders: 5 to 12 s; 768 own renders per part: 4 min of rendering and 4 to 8 min of descriptors |
| Peak GPU memory (PyTorch) | 2.3 GB at batch 256 | not measured |
| Model file | 45 MB (float32), about 11 MB as int8 in the original app | 88 MB (float32) |
| CPU time per photo, 9 threads | 45 ms (4 crops) | 122 ms at 336 px, shipped renders |

The one tuning run of the encoder took 20 min and 4.7 GB on the same card (4,000 steps, 128 pairs, last 4 blocks); describing 768 renders for each of the 87 parts took 3 to 6 min per setting.

## Observations
- **Objects 39109 and 39159 look swapped in the dataset.** Every method gives the photos of one to the mesh of the other (13 of 14 test photos for the network), and by eye the flare of the cup in the photos of 39159 matches the mesh of 39109. This is an observation, not a correction: all numbers keep the published labels.
- Other mix-ups are between variants of one design, such as 37744 and 37745, or 37966 and 37969, which are mirror images.
- Cutting out the part did not help any method, although it looks right by eye.

## Not tested
- **A live camera on a real part, and any physical phone.** The camera path ran with a recorded picture in Chrome and with the emulator's virtual room.
- Android versions other than 14.
- Cluttered tables, other lighting, coloured parts.
- Thresholds for other sets: "Sure" and the limit for empty scenes were chosen on this one.
