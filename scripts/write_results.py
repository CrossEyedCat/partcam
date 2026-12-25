"""Fill the tables of docs/RESULTS.md from runs/result_*.json and runs/choice_*.json. The text around the tables is written by hand.

A table stands between <!-- table:name --> and <!-- /table -->.
"""
import json
import re
from pathlib import Path

NAMES = {"trained_resnet": "Trained ResNet18", "retrieval_own_ft4": "Tuned DINOv2, 768 own renders", "retrieval_ft4": "Tuned DINOv2, 24 shipped renders", "retrieval_own": "Plain DINOv2, 768 own renders", "retrieval": "Plain DINOv2, 24 shipped renders"}
p = lambda x: "{:.1f} [{:.1f}, {:.1f}]".format(*(100 * a for a in x))
load = lambda n: json.load(open(f"runs/{n}.json"))
R, C = {k: load(f"result_{k}") for k in NAMES}, {k: load(f"choice_{k}") for k in NAMES}
S = {q: load(f"result_shipped_{q}") for q in ("test", "aux")}


def methods(part):
    t = ["| Method | Photos | Top-1, % | Top-5, % | Sure: right, % | Sure: share, % |", "|---|---|---|---|---|---|"]
    for k, n in NAMES.items():
        for r in R[k]["results"][R[k]["primary"]][part]:
            t.append(f"| {n} | {r['photos']} | {p(r['top1'])} | {p(r['top5'])} | {p(r['precision'])} | {p(r['coverage'])} |")
    return t


def variants():
    t = ["| Method | Variant | Setting chosen on development photos | Development | Test | Second printer |", "|---|---|---|---|---|---|"]
    for k, n in NAMES.items():
        for f, v in C[k]["families"].items():
            g, s = R[k]["results"][f], ", ".join(str(x) for a, x in v["config"].items() if a != "rule")
            t.append(f"| {n} | {f.replace('|', ', ')}{' (primary)' if f == C[k]['primary'] else ''} | {s} | {100 * v['top1']:.1f} | {p(g['test'][0]['top1'])} | {p(g['aux'][0]['top1'])} |")
    return t


def shipped(part):
    t = ["| Photos | Top-1, % | Top-5, % | Sure: right, % | Sure: share, % |", "|---|---|---|---|---|"]
    return t + [f"| {r['photos']} | {p(r['top1'])} | {p(r['top5'])} | {p(r['sure_right'])} | {p(r['sure_share'])} |" for r in S[part]["rows"] if r["by"] == "site"]


def limit():
    """The first scoring had no limit: its "Likely" is today's "Likely" plus the answers that the limit holds back."""
    t = ["| Photos | Likely: share, first scoring | now | Likely: right, first scoring | now | Held back although right, % of all |", "|---|---|---|---|---|---|"]
    for r in S["test"]["rows"]:
        if r["by"] == "site":
            n, a, b = r["groups"], r["likely_share"][0], r["likely_right"][0]
            had = a * n + r["refused"]
            t.append(f"| {r['photos']} | {100 * had / n:.1f} | {100 * a:.1f} | {100 * (a * n * b + r['refused_right']) / had:.1f} | {100 * b:.1f} | {100 * r['refused_right'] / n:.1f} |")
    return t


def strangers():
    t = ["| Photos | Number | Limit | Sure | Likely | Not sure yet | No part seen |", "|---|---|---|---|---|---|---|"]
    q = lambda r, k: f"{r[k]} ({100 * r[k] / r['count']:.0f} %)"
    return t + [f"| {r['photos']} | {r['count']} | {'off' if r['limit'] == 1 else r['limit']} | {q(r, 'sure')} | {q(r, 'likely')} | {q(r, 'unsure')} | {q(r, 'none')} |" for r in load("result_strangers")]


def onnx():
    t = ["| Weights | Size, MB | One picture, 1 thread, ms | 4 threads, ms | Development | Test | Second printer |", "|---|---|---|---|---|---|---|"]
    n = dict(fp32="fp32", int8="int8 storage, fp32 arithmetic", dynamic="int8 arithmetic (dynamic)")
    return t + [f"| {n[k]} | {r['mb']:.1f} | {r['ms_1']:.0f} | {r['ms_4']:.0f} | {100 * r['dev']:.1f} | {100 * r['test']:.1f} | {100 * r['aux']:.1f} |" for k, r in load("result_encoder_onnx").items()]


T = {"shipped-test": lambda: shipped("test"), "shipped-aux": lambda: shipped("aux"), "limit": limit, "strangers": strangers, "test": lambda: methods("test"), "aux": lambda: methods("aux"), "variants": variants, "onnx": onnx}
f = Path("docs/RESULTS.md")
f.write_text(re.sub(r"(<!-- table:([\w-]+) -->\n).*?(<!-- /table -->)", lambda m: m[1] + "\n" + "\n".join(T[m[2]]()) + "\n\n" + m[3], f.read_text(encoding="utf-8"), flags=re.S), encoding="utf-8", newline="\n")
