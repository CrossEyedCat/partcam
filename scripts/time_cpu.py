"""CPU time for one photo at a time with the primary retrieval setting: median over 100 development photos."""
import json
import sys
import time

sys.path.insert(0, ".")
from partrec.cpu import be_nice

threads = be_nice()
import numpy as np
import torch

from partrec import data, encoder, images
from partrec.evaluate import embedding, retrieval_scores

torch.set_num_threads(threads)
ch = json.load(open("runs/choice_retrieval.json"))
c = ch["families"][ch["primary"]]["config"]
lib, y = embedding("render", c["how"], c["size"], c["desc"])
m, T = encoder.build(), []
for p in data.items("dev")[0][:105]:
    t = [time.perf_counter()]
    im = images.load(p)
    t.append(time.perf_counter())
    k = None if c["how"] == "asis" else images.cutout(im)
    x = encoder.to_tensor([images.square(im, c["size"], k, fill=0 if c["how"] == "black" else 128)])
    t.append(time.perf_counter())
    q = encoder.describe(m, x)[c["desc"]]
    t.append(time.perf_counter())
    retrieval_scores(q, lib, y, c["rule"])
    t.append(time.perf_counter())
    T.append(np.diff(t) * 1000)
T = np.array(T[5:])
print(c, threads, "threads; median ms: decode %.0f, prepare %.0f, network %.0f, match %.0f, total %.0f" % (*np.median(T, 0), np.median(T.sum(1))))
