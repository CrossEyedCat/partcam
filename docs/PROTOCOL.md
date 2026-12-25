# Evaluation protocol

Written and committed before any accuracy was computed. Every method is measured with this protocol and nothing else.

## Data
- ThingiPrint at the revision pinned in `scripts/download_thingiprint.py`, openly licensed objects only. Objects with a non-commercial (NC) licence are excluded completely: mesh, renders and photos. They are also not in the library, so accuracy is not comparable one to one with the paper, which uses 100 objects.
- **Library**: what a method may know about an object. For retrieval, the 24 renders shipped with the dataset. For trained methods, the mesh (any number of own renders). Never a photo.
- **Development split**: 3 photos per object from the main set, drawn with a fixed seed (`partrec/protocol.py`). All choices are made here: descriptor, input size, matching rule, cut-out, confidence signal, confidence threshold.
- **Test split**: all other photos of the main set. Scored once, after the choices are fixed.
- **Second printer**: the auxiliary photos (white PLA, Prusa MK4) of the objects that pass the licence filter. Scored once, reported separately, never used for choices. The library still holds all objects.

## Methods compared for retrieval
Two matching rules (best single view, one mean vector per object) times two inputs (photo as is, part cut out). For each of the four the descriptor and input size are chosen on the development split. The combination with the best development top-1 is the *primary* one; the other three are reported for comparison.

Choices open on the development split, fixed before the first accuracy was computed: descriptor (class token; class token joined with the mean patch token), input size (224; 336) and, for cut-outs, the fill behind the part in photos and renders (grey 128; black). Photo as is uses the renders as shipped, on white. The cut-out method itself (`partrec/images.py`) was tuned by eye on development photos: it needs no network, assumes a plain background and a white or light part, and removes the fingers that hold it.

Ties on the development split are broken in this order: smaller input, simpler descriptor, mean vector before best view, photo as is before cut-out.

### Added before the first accuracy was computed: the trained classifier and a second library
- **Trained classifier** (the partcam recipe): ResNet18 trained on 768 own renders per object, never on photos, no extra renders for classes that go wrong. Inputs compared: whole photo; cut-out (fill grey or black); *zoom*, which looks at four centre crops (1, 0.72, 0.5, 0.34 of the frame) and keeps the surest one, as the partcam page does. Scores are log-probabilities over the objects, not lower than log 0.0003, as on that page. The training length was fixed beforehand; one run, one seed.
- **Retrieval with own renders**: the same matching rules, inputs and choices as above, but the library is the same 768 renders per object that the classifier is trained on, drawn as a plain light part on white (photo as is) or on the fill (cut-out). This separates the effect of training from the effect of a larger library.
- The two libraries differ in number (24 or 768), poses (two rings or random) and look (dark grey or light), so retrieval with the shipped renders is reported as its own method.

## Numbers
- Top-1 and top-5 for one photo, over all test photos.
- Top-1 and top-5 for 2, 3, 4 and 6 different photos of the same object. Scores are averaged over the photos. For each object 200 random subsets are drawn with a fixed seed; objects with too few test photos for a given count are left out of that count, and the number of objects is reported.
- 95 % confidence intervals: percentile bootstrap over objects, 10,000 resamples. All photos of an object stay together.
- **Confidence**: two signals are considered, the best score and the gap between the first and second object. The signal and the threshold are chosen on the development split: the lowest threshold with at least 98 % precision among accepted answers, and the signal with the larger coverage. For several photos the threshold is chosen on development subsets of the same count where that is possible (2 and 3 photos); for 4 and 6 photos the threshold for 3 is used. Reported on test: precision and coverage (share of queries accepted).
- CPU time per image: decoding, preparation, network and matching, one image at a time, median over 100 images, with the number of threads stated. The machine is shared with another job, so this is an upper estimate.

## Known limits
- Development and test photos show the same objects, so the threshold is tuned for these objects. A threshold for new parts may behave differently.
- All parts are white. Other colours are not covered.
- One photo of one part on a plain background is not the same as a phone video over a workshop table.
