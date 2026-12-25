# Plan for 0.2: add parts on the phone, without a PC

Not built. This is what the measurements allow so far.

**Idea.** The tuned encoder turns a picture into 384 numbers. Adding a part means rendering its STL from 24 sides, describing the renders and keeping their mean. A photo is compared with these means. No training, no PC.

**What is known** ([RESULTS.md](RESULTS.md), 87 objects, 24 renders per part)

| | Tuned encoder | Trained network (0.1) |
|---|---|---|
| Right for one photo | 77.5 % | 83.0 % |
| Right for three photos | 82.5 % | 89.5 % |
| Among the first five, one photo | 94.3 % | 92.8 % |
| Added to the app | 23 MB, once | 11 MB per set |
| New part | 24 renders | training on a PC |

So it fits as a second, quicker mode with a list of candidates, not as a replacement.

**Steps**
1. Render STL files on the phone (OpenGL ES) in the look of the 24 shipped renders. Check on the development photos that accuracy stays the same; the numbers above use the renders of the dataset.
2. Put the encoder into the app as int8, only if the size and the time on a real phone are acceptable. On a desktop CPU one picture takes 35 ms with 4 threads. A phone was not measured.
3. Sets made on the phone get their own thresholds for "Sure" and their own rule for empty scenes. Neither exists yet for this encoder.
4. Test with new parts and new photos. The ThingiPrint test photos are used up for this method.

**Open question.** The encoder was tuned on renders of 1,680 models, most of them CC BY-SA. Whether the weights inherit a duty is a legal question; the list of models and authors is in [finetune_models.csv](finetune_models.csv) and would go with the weights.
