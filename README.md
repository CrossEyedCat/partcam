# partcam

**Point the camera at a printed part and see which one it is.** partcam learns the parts from their 3D models (STL, OBJ, 3MF, PLY). Nobody has to photograph or label anything. Recognition runs on your own device: the app has no internet permission, and the site sends nothing anywhere.

<p>
<img src="docs/screenshots/app-start.jpg" width="190" alt="Start screen of the app">
<img src="docs/screenshots/app-scan-sure.jpg" width="190" alt="The app is sure: 37304">
<img src="docs/screenshots/app-scan-likely.jpg" width="190" alt="A likely answer with a mirrored twin">
<img src="docs/screenshots/app-length.jpg" width="190" alt="Two sizes of one shape: the app asks for the length">
</p>

## Get it

- **Android 8 or newer:** [download partcam-0.1.0.apk](https://github.com/CrossEyedCat/partcam/releases/download/v0.1.0/partcam-0.1.0.apk) (all versions and the SHA-256 are under [Releases](https://github.com/CrossEyedCat/partcam/releases)). Open the file on the phone, allow "Install unknown apps" for your browser when Android asks, and tap Install. The app is not in a store.
- **Any device with a browser:** <https://crosseyedcat.github.io/partcam/>. The first visit loads about 25 MB, after that it works offline.

Both come with a sample set of 80 openly licensed parts and a few photos to try.

## How well it works

Measured on real photos of printed parts that were never used for training or tuning. The site and the app gave the same answer for every photo.

| Photos of the part | Right part first | Among the first five | When it says "Sure", it is right | It says "Sure" |
|---|---|---|---|---|
| 1 | 82.7 % | 92.9 % | 96.1 % | 36.5 % of the time |
| 3 | 88.9 % | 96.3 % | 97.9 % | 39.0 % |
| 6 | 90.0 % | 98.2 % | 98.6 % | 38.5 % |

80 parts, 562 photos (ThingiPrint). The 95 % interval of the first number is 76.5 to 88.2 %. **The goal for "Sure" was 98 %; one and three photos miss it.** On 141 photos of 14 parts from a second printer the first column is 81.6, 90.4 and 91.5 %. Everything else is in [docs/RESULTS.md](docs/RESULTS.md).

### Limits

- **Not tested with a live camera on a real part, and not on a physical phone.** The app was tested on an Android 14 emulator, the site in Chrome on a PC.
- The test photos show one white part in a hand in front of a plain blue background. Cluttered tables, other lighting and coloured parts were not measured.
- A picture without any part of the set should give "Not sure yet", but about one everyday photo in five still got a wrong "Likely" or "Sure" (16 of 72).
- Mirrored twins and variants of one design are the usual mistakes. Two sizes of one shape cannot be told apart in a photo; partcam asks for the length instead.
- "Sure" was tuned on the sample set. For your own parts, check the first answers.

## Make a set of your own parts

You need a PC with Python 3.11 or newer and an NVIDIA card. Training on 87 parts took 21 minutes and 2.3 GB of memory on an RTX 4070.

    git clone https://github.com/CrossEyedCat/partcam
    cd partcam
    python -m venv .venv
    .venv\Scripts\activate                 # Linux: source .venv/bin/activate
    pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
    pip install -r requirements.txt
    python -m partcam make path/to/models my-parts.partcam --name "My parts"

One file per part; the file name becomes the part name. The first run downloads ResNet18 weights (45 MB). Then open `my-parts.partcam` under Sets, on the site or in the app. The file format is described in [docs/PACK.md](docs/PACK.md).

## How it works

Every model is rendered some hundreds of times in random poses, lights and backgrounds. A small network (ResNet18) learns the parts from these pictures. On the phone it looks at four crops of the camera picture, adds up the evidence from different sides, and says "Sure" only when the gap to the next part is large.

A mode without training is measured but not built yet: a tuned encoder compares the photo with 24 renders per part and is right for 77.5 % of single photos, see [docs/PLAN_0.2.md](docs/PLAN_0.2.md).

## Development

| Folder | Content |
|---|---|
| `partcam/` | import, renderer, training, pack, evaluation (Python) |
| `web/` | the site: plain JavaScript, no build step |
| `android/` | the app: Kotlin, Jetpack Compose, CameraX, ONNX Runtime |
| `scripts/`, `docs/` | downloads, measurements, results |

    python -m pytest -q tests                                    # library
    npm ci && npm test && npm run test:browser                   # site; needs Google Chrome
    python scripts/stamp_web.py                                  # after every change in web/
    cd android && ./gradlew testDebugUnitTest assembleDebug      # app; needs JDK 17 and the Android SDK

To repeat the measurements: `python scripts/download_thingiprint.py` and `python scripts/download_weights.py`, then [docs/PROTOCOL.md](docs/PROTOCOL.md) and [docs/GPU_PLAN.md](docs/GPU_PLAN.md).

## Licences

- **Code:** MIT, see [LICENSE](LICENSE).
- **The sample set is not under MIT.** Its part pictures are renders of models under CC BY-SA, CC BY and public domain, each with its author in the set and in [docs/ATTRIBUTION.md](docs/ATTRIBUTION.md). The photos are from ThingiPrint (Mathioulakis et al.), CC BY 4.0. See [web/sample/LICENSE.md](web/sample/LICENSE.md).
- **Network of the sample set:** started from the torchvision ResNet18 weights (BSD-3-Clause code; trained on ImageNet, whose pictures have their own terms) and trained on renders of 87 ThingiPrint models, 7 of them under the GPL. Those 7 parts are not in the set.
- **Parts of others in the site and the app:** ONNX Runtime (MIT), the Onest font (OFL 1.1), AndroidX and Kotlin (Apache 2.0). The texts are in the app under Sets and next to the files in `web/`.
