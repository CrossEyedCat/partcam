# Runs that need a GPU

Run A was done on 2026-12-25, see `docs/RESULTS.md`; its table below shows the estimates made before. Run B has not been started; its code was tested on CPU with 3 tiny shapes only. Every CUDA run checks the free memory first and stops if another program holds it. Batch sizes follow the free memory, with a cap that fits 8 GB cards. Renders stay on disk or in RAM, not on the GPU.

## A. Classifier trained on renders of the target parts
Import, render, train, score with the protocol. 87 ThingiPrint objects.

    python -m partrec.parts data/thingiprint/ThingiPrint_CAD/meshes runs/tp
    python -m partrec.render runs/tp 66816 11 runs/tp_r gl
    python -m partrec.train runs/tp runs/tp_r runs/tp_resnet.pt
    python -m partrec.classify runs/tp_resnet.pt resnet dev      # then: choose trained:resnet
    python -m partrec.classify runs/tp_resnet.pt resnet test     # and aux, once

The mesh folder holds only objects with an open licence.

| | Estimate | Basis |
|---|---|---|
| Render 66,816 images | 4 min, 8.3 GB of disk | 257 to 278 images/s, measured with the original renderer on an RTX 4070 |
| Train 5,481 steps of 256 | 12 to 20 min | 0.13 s per step in the original run, which kept all images on the GPU |
| GPU memory | 5 to 7 GB | estimate, not measured |

## B. One-time contrastive fine-tuning of DINOv2 ViT-S/14
Learns on unrelated models once; new parts then need only renders, no training. The ThingiPrint paper (arXiv:2603.07465) reports 61.8 % top-1 for DINOv2 ViT-B/14 as is and 76.5 % after this kind of fine-tuning, on all 100 objects with mean vectors. We use the smaller ViT-S/14, so expect other numbers. Positive pairs here are different poses of one object, as in the paper's rotation-invariant variant.

    python -m partrec.parts <unrelated models> runs/ft
    python -m partrec.render runs/ft 48000 21 runs/ft_r gl
    python -m partrec.finetune runs/ft runs/ft_r runs/dino_ft.pt --exclude data/thingiprint/allowed_objects.json
    python scripts/embed.py dev asis 224 runs/dino_ft.pt ft      # and the other settings, then: choose retrieval:ft

| | Estimate | Basis |
|---|---|---|
| Render 48,000 images of 2,000 models | 3 to 6 min, 6 GB of disk | as above; bigger meshes are slower |
| 4,000 steps of up to 128 pairs, last 4 blocks | 20 to 60 min | a guess; a 2-minute probe will replace it |
| GPU memory | 5 to 7 GB | estimate, not measured |

### Model sources (none downloaded)

| Source | Licence | Usable here | Size |
|---|---|---|---|
| **Thingi10K** (Hugging Face, single STL files) | per model | 6,849 of 10,000 after dropping NC, ND, unknown and everything that shares a file or a Thingiverse thing with ThingiPrint | 28.2 GB for all of these. 5,404 between 20 kB and 5 MB: 4.4 GB. 2,000 of them: about 1.6 GB |
| Google Scanned Objects | CC BY 4.0 | 1,030 household items, no mechanical parts | about 13 GB |
| Objaverse 1.0 | ODC-By; CC licence per object | about 800,000 mixed objects, needs filtering | terabytes in total; a subset can be picked |
| Mechanical Components Benchmark | repository says MIT; origin of the models not checked | mechanical parts | not found |
| ABC | no licence named, points to Onshape terms | unclear, not recommended | 6.6 to 6.9 GB per 10,000 STL models |
| Fusion 360 Gallery | non-commercial research only | no | not checked |

**Recommendation:** 2,000 Thingi10K models, at most a few per thing, about 1.6 GB. Same kind of 3D-printed objects as the target use, and the licence of each file is known. `scripts/list_finetune_candidates.py` repeats the count. Whether weights trained on CC BY-SA or GPL models inherit any duty is a legal question that this file does not answer; keep the list of models and authors with the weights.
