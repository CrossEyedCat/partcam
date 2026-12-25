# Part Recognizer

Names a physical part from a photo, given only the 3D models of the parts. No labelled photos are needed.

**Status: early.** Two recognition methods are measured on real photos (87 objects): a network trained on renders names the part from one photo in 83 % of cases, search with a ready-made encoder in 65 to 70 %. There is no app yet.

## Layout
- `docs/PROTOCOL.md` how every method is measured; fixed before the first result
- `docs/RESULTS.md` measured numbers and what was not tested
- `docs/GPU_PLAN.md` runs that need a GPU: commands, estimates, model sources
- `docs/ATTRIBUTION.md` authors and licences of the evaluation data
- `partrec/` library: import of mesh folders, renderer, training, fine-tuning, retrieval, evaluation

## Setup
Python 3.11 or newer.

    python -m venv .venv
    .venv/Scripts/pip install -r requirements.txt      # Linux: .venv/bin/pip
    python scripts/download_thingiprint.py             # about 153 MB, openly licensed objects only
    python scripts/download_weights.py                 # DINOv2 ViT-S/14, 88 MB, Apache 2.0
    python -m pytest -q tests

## Reproduce the search baseline

    python scripts/embed.py <dev|render|test|aux> <asis|grey|black> <224|336>
    python -m partrec.evaluate choose retrieval
    python -m partrec.evaluate test retrieval

`scripts/quiet.py` runs any module at the lowest priority on at most half of the CPU, without the GPU.

## Licence
Code: MIT. The evaluation data and the weights are not part of this repository and keep their own licences.
