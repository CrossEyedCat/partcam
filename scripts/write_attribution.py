"""Write docs/ATTRIBUTION.md for the ThingiPrint objects that are used."""
import csv
import json
from pathlib import Path

D = Path("data/thingiprint")
ok = set(json.loads((D / "allowed_objects.json").read_text()))
rows = [r for r in csv.DictReader(open(D / "ThingiPrint_CAD/object_metadata.csv", encoding="utf-8-sig")) if r["thingi10k_file_id"] in ok]
rows.sort(key=lambda r: int(r["thingi10k_file_id"]))
gpl = sum("GNU" in r["license"] for r in rows)
esc = lambda s: " ".join(s.split()).replace("|", "\\|").replace("[", "(").replace("]", ")")
out = [
    "# Attribution for the sample set and the evaluation data", "",
    "**In this repository and in the app** (`web/sample/`), not under the MIT licence of the code:", "",
    f"- `thingiprint-80.partcam` holds one small picture (our own render), the name and the size of each of the {len(rows) - gpl} objects below that are not under the GPL, and a network trained on renders of the {len(rows)} objects. Each picture keeps the licence of its model.",
    "- `photos/` holds 15 ThingiPrint photos of five objects, CC BY 4.0, encoded again as JPEG.", "",
    "**Only for the experiment with a tuned encoder** (docs/RESULTS.md): 1,680 Thingi10K models, listed with author, licence and source in `docs/finetune_models.csv`. Neither the models nor the tuned weights are published.", "",
    "**Only for evaluation**, not in this repository; `scripts/download_thingiprint.py` fetches it:", "",
    f"- **ThingiPrint**, revision `{(D / 'REVISION').read_text().strip()}`, https://huggingface.co/datasets/fanismathioulakis/thingiprint. "
    "Mathioulakis et al., *Classifying Novel 3D-Printed Objects without Retraining*, arXiv:2603.07465. Photos: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).",
    "- **Meshes and renders**: each keeps the licence of its Thingiverse original, listed below. The meshes come through Thingi10K (Qingnan Zhou and Alec Jacobson, https://github.com/Thingi10K/Thingi10K).",
    f"- Objects with a non-commercial licence are not used at all. {len(rows)} objects remain.",
    "- Changes: none to the files. Photos are cropped and scaled in memory during evaluation.", "",
    "| ID | Title | Creator | Licence | Source |", "|---|---|---|---|---|",
]
for r in rows:
    lic = f"[{esc(r['license'])}]({r['license_url']})" if r["license_url"] else esc(r["license"])
    out.append(f"| {r['thingi10k_file_id']} | {esc(r['title'])} | {esc(r['creator'])} | {lic} | {r['thingiverse_url']} |")
Path("docs/ATTRIBUTION.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(len(rows), "objects")
