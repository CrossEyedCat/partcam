# Results

Measured on 2026-12-25 with `docs/PROTOCOL.md`. Values are percent with a 95 % interval (bootstrap over objects). ThingiPrint without the 13 NC objects: 87 objects. Settings were chosen on 261 development photos; the test photos were scored once. "Sure" uses the threshold chosen for 98 % precision on development photos.

**Summary.** The network trained on renders names the part from one photo in 83 % of cases, search with a ready-made DINOv2 ViT-S/14 in 65 to 70 %. On the same renders the network is 12.6 points better [7.3, 18.0]. It must be retrained for every new set of parts; search does not.

### Main photos (87 objects, 610 test photos)

| Method | Photos | Top-1, % | Top-5, % | Sure: right, % | Sure: share, % |
|---|---|---|---|---|---|
| Trained ResNet18 | 1 | 83.0 [77.1, 88.1] | 92.8 [89.0, 96.1] | 96.3 [90.9, 100.0] | 49.3 [41.3, 57.3] |
| Trained ResNet18 | 2 | 87.5 [81.5, 92.7] | 95.5 [91.8, 98.5] | 97.2 [92.1, 100.0] | 51.4 [42.8, 60.0] |
| Trained ResNet18 | 3 | 89.5 [83.5, 94.6] | 96.4 [92.8, 99.2] | 96.9 [92.5, 99.6] | 70.4 [62.6, 78.0] |
| Trained ResNet18 | 4 | 90.4 [84.4, 95.5] | 96.6 [93.0, 99.4] | 97.5 [93.2, 100.0] | 67.1 [58.7, 75.2] |
| Trained ResNet18 | 6 | 91.9 [86.1, 97.5] | 95.9 [91.3, 99.3] | 98.0 [93.6, 100.0] | 62.9 [53.4, 72.3] |
| DINOv2 ViT-S/14 search, 768 own renders | 1 | 70.3 [62.9, 77.5] | 88.4 [83.0, 93.2] | 98.9 [97.1, 100.0] | 30.5 [23.0, 38.6] |
| DINOv2 ViT-S/14 search, 768 own renders | 2 | 75.2 [67.5, 82.4] | 91.1 [85.9, 95.7] | 98.9 [97.6, 99.8] | 47.2 [38.8, 55.9] |
| DINOv2 ViT-S/14 search, 768 own renders | 3 | 77.3 [69.2, 84.8] | 91.9 [86.4, 96.6] | 99.5 [98.6, 100.0] | 43.5 [34.7, 52.7] |
| DINOv2 ViT-S/14 search, 768 own renders | 4 | 78.8 [70.7, 86.3] | 92.0 [86.4, 96.7] | 99.8 [99.2, 100.0] | 44.1 [34.9, 53.7] |
| DINOv2 ViT-S/14 search, 768 own renders | 6 | 79.6 [71.1, 87.4] | 91.0 [84.5, 96.6] | 100.0 [100.0, 100.0] | 44.0 [34.3, 54.2] |
| DINOv2 ViT-S/14 search, 24 shipped renders | 1 | 65.1 [57.2, 72.7] | 89.7 [84.8, 94.0] | 98.2 [96.0, 99.6] | 35.7 [27.8, 44.0] |
| DINOv2 ViT-S/14 search, 24 shipped renders | 2 | 72.5 [64.7, 80.0] | 93.3 [89.1, 97.0] | 98.0 [95.5, 99.7] | 43.0 [34.4, 51.8] |
| DINOv2 ViT-S/14 search, 24 shipped renders | 3 | 74.9 [67.0, 82.6] | 94.6 [90.3, 98.2] | 95.6 [91.4, 98.8] | 53.5 [44.7, 62.5] |
| DINOv2 ViT-S/14 search, 24 shipped renders | 4 | 75.9 [67.9, 83.7] | 95.2 [90.9, 98.7] | 95.4 [90.3, 99.1] | 54.6 [45.3, 63.9] |
| DINOv2 ViT-S/14 search, 24 shipped renders | 6 | 77.9 [69.4, 86.2] | 95.3 [90.7, 98.9] | 95.1 [89.1, 99.3] | 55.4 [45.8, 65.2] |

### Second printer (15 objects, 151 photos)

| Method | Photos | Top-1, % | Top-5, % | Sure: right, % | Sure: share, % |
|---|---|---|---|---|---|
| Trained ResNet18 | 1 | 82.8 [67.8, 94.1] | 97.4 [94.0, 100.0] | 94.5 [80.6, 100.0] | 48.3 [34.7, 62.3] |
| Trained ResNet18 | 2 | 88.6 [73.9, 98.0] | 99.8 [99.4, 100.0] | 97.3 [90.1, 100.0] | 50.3 [33.0, 67.5] |
| Trained ResNet18 | 3 | 90.9 [76.4, 99.4] | 100.0 [100.0, 100.0] | 90.6 [70.8, 100.0] | 73.0 [56.8, 87.8] |
| Trained ResNet18 | 4 | 90.7 [75.5, 100.0] | 100.0 [100.0, 100.0] | 90.1 [69.2, 100.0] | 69.5 [51.2, 86.2] |
| Trained ResNet18 | 6 | 92.0 [77.3, 100.0] | 100.0 [100.0, 100.0] | 89.7 [67.4, 100.0] | 65.0 [44.0, 84.4] |
| DINOv2 ViT-S/14 search, 768 own renders | 1 | 68.9 [55.0, 81.7] | 98.7 [96.7, 100.0] | 100.0 [100.0, 100.0] | 24.5 [8.1, 43.6] |
| DINOv2 ViT-S/14 search, 768 own renders | 2 | 82.8 [67.7, 94.2] | 100.0 [100.0, 100.0] | 96.0 [84.8, 100.0] | 41.6 [23.1, 61.2] |
| DINOv2 ViT-S/14 search, 768 own renders | 3 | 86.7 [71.2, 97.6] | 100.0 [100.0, 100.0] | 99.6 [98.0, 100.0] | 38.5 [18.3, 60.6] |
| DINOv2 ViT-S/14 search, 768 own renders | 4 | 87.7 [72.1, 98.4] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 39.8 [17.8, 63.7] |
| DINOv2 ViT-S/14 search, 768 own renders | 6 | 89.6 [73.5, 99.9] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 39.7 [13.7, 65.9] |
| DINOv2 ViT-S/14 search, 24 shipped renders | 1 | 74.2 [57.0, 88.1] | 96.0 [91.5, 99.3] | 100.0 [100.0, 100.0] | 23.2 [6.7, 43.0] |
| DINOv2 ViT-S/14 search, 24 shipped renders | 2 | 81.8 [64.2, 96.0] | 99.5 [98.7, 100.0] | 98.7 [94.1, 100.0] | 36.1 [17.3, 56.1] |
| DINOv2 ViT-S/14 search, 24 shipped renders | 3 | 83.2 [64.9, 97.8] | 99.8 [99.5, 100.0] | 93.2 [75.8, 100.0] | 54.6 [34.9, 73.7] |
| DINOv2 ViT-S/14 search, 24 shipped renders | 4 | 84.3 [65.5, 98.5] | 99.9 [99.8, 100.0] | 94.0 [78.1, 100.0] | 56.9 [35.7, 77.4] |
| DINOv2 ViT-S/14 search, 24 shipped renders | 6 | 85.3 [65.9, 99.3] | 100.0 [100.0, 100.0] | 93.8 [77.3, 100.0] | 59.1 [36.7, 80.5] |

### Every variant, one photo, top-1 in %

| Method | Variant | Setting chosen on development photos | Development | Test | Second printer |
|---|---|---|---|---|---|
| Trained ResNet18 | asis | asis | 77.8 | 80.3 [74.1, 86.0] | 82.8 [70.2, 93.3] |
| Trained ResNet18 | zoom (primary) | zoom | 80.5 | 83.0 [77.1, 88.1] | 82.8 [67.8, 94.1] |
| Trained ResNet18 | cut | grey | 76.6 | 74.8 [67.8, 81.4] | 65.6 [52.7, 76.5] |
| DINOv2 ViT-S/14 search, 768 own renders | mean, asis | asis, 336, cls | 62.8 | 63.0 [54.6, 71.3] | 64.2 [43.4, 83.3] |
| DINOv2 ViT-S/14 search, 768 own renders | best, asis (primary) | asis, 224, cls | 70.5 | 70.3 [62.9, 77.5] | 68.9 [55.0, 81.7] |
| DINOv2 ViT-S/14 search, 768 own renders | mean, cut | black, 224, cls | 59.0 | 57.4 [49.7, 65.1] | 53.0 [38.9, 67.1] |
| DINOv2 ViT-S/14 search, 768 own renders | best, cut | black, 224, cls | 67.8 | 66.7 [59.5, 73.7] | 60.3 [44.0, 74.8] |
| DINOv2 ViT-S/14 search, 24 shipped renders | mean, asis | asis, 336, cls | 64.8 | 63.9 [55.7, 72.0] | 71.5 [54.7, 86.2] |
| DINOv2 ViT-S/14 search, 24 shipped renders | best, asis (primary) | asis, 336, cls | 67.0 | 65.1 [57.2, 72.7] | 74.2 [57.0, 88.1] |
| DINOv2 ViT-S/14 search, 24 shipped renders | mean, cut | black, 336, cls | 62.8 | 61.8 [54.1, 69.4] | 58.9 [44.3, 72.8] |
| DINOv2 ViT-S/14 search, 24 shipped renders | best, cut | grey, 224, cls | 65.5 | 63.8 [57.0, 70.5] | 55.0 [39.5, 69.3] |

## Cost

| | Trained ResNet18 | DINOv2 search |
|---|---|---|
| Preparation for 87 parts, RTX 4070 | 66,816 renders in about 4 min, training 21 min while search descriptors were computed on the same GPU; the 200-step probe alone suggests about 13 min | 24 shipped renders: 5 to 12 s; 768 own renders per part: 4 min of rendering and 4 to 8 min of descriptors |
| Peak GPU memory (PyTorch) | 2.3 GB at batch 256 | not measured |
| Model file | 45 MB (float32), about 11 MB as int8 in the original app | 88 MB (float32) |
| CPU time per photo, 9 threads | 45 ms (4 crops) | 122 ms at 336 px, shipped renders |

## Observations
- **Objects 39109 and 39159 look swapped in the dataset.** Every method gives the photos of one to the mesh of the other (13 of 14 test photos for the network), and by eye the flare of the cup in the photos of 39159 matches the mesh of 39109. The numbers above keep the published labels. If the labels are wrong, this costs each method about 2 points.
- Other mix-ups are between variants of one design, such as 37744 and 37745, or 37966 and 37969, which are mirror images.
- Cutting out the part did not help any method, although it looks right by eye.
- The 98 % target does not hold exactly on new photos: 96.3 % for the network with one photo. The interval includes 98 %.

## Not tested
- Phone video, cluttered tables, other lighting, coloured parts. All photos show a white part held in a hand in front of a blue background.
- The original 125 parts, and photos of parts that are not in the set.
- Phone speed. An int8 export of the new network.
- Contrastive fine-tuning of DINOv2, and larger DINOv2 models.
- Spread between training runs: one run, one seed.
- The second-printer set has only 15 objects, so its intervals are wide.
