"""Tables for docs/RESULTS.md from runs/result_*.json and runs/choice_*.json."""
import json
import sys

NAMES = {"trained_resnet": "Trained ResNet18", "retrieval_own": "DINOv2 ViT-S/14 search, 768 own renders", "retrieval": "DINOv2 ViT-S/14 search, 24 shipped renders"}
p = lambda x: "{:.1f} [{:.1f}, {:.1f}]".format(*(100 * a for a in x))
R = {k: json.load(open(f"runs/result_{k}.json")) for k in NAMES}
C = {k: json.load(open(f"runs/choice_{k}.json")) for k in NAMES}
for part, t in (("test", "Main photos (87 objects, 610 test photos)"), ("aux", "Second printer (15 objects, 151 photos)")):
    print(f"\n### {t}\n\n| Method | Photos | Top-1, % | Top-5, % | Sure: right, % | Sure: share, % |\n|---|---|---|---|---|---|")
    for k, n in NAMES.items():
        for r in R[k]["results"][R[k]["primary"]][part]:
            print(f"| {n} | {r['photos']} | {p(r['top1'])} | {p(r['top5'])} | {p(r['precision'])} | {p(r['coverage'])} |")
print("\n### Every variant, one photo, top-1 in %\n\n| Method | Variant | Setting chosen on development photos | Development | Test | Second printer |\n|---|---|---|---|---|---|")
for k, n in NAMES.items():
    for f, v in C[k]["families"].items():
        g = R[k]["results"][f]
        s = ", ".join(str(x) for a, x in v["config"].items() if a != "rule")
        print(f"| {n} | {f.replace('|', ', ')}{' (primary)' if f == C[k]['primary'] else ''} | {s} | {100 * v['top1']:.1f} | {p(g['test'][0]['top1'])} | {p(g['aux'][0]['top1'])} |")
