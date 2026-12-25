"""Write docs/ATTRIBUTION.md for the ThingiPrint objects that are used."""
import csv
import json
from pathlib import Path

D = Path("data/thingiprint")
ok = set(json.loads((D / "allowed_objects.json").read_text()))
rows = [r for r in csv.DictReader(open(D / "ThingiPrint_CAD/object_metadata.csv", encoding="utf-8-sig")) if r["thingi10k_file_id"] in ok]
rows.sort(key=lambda r: int(r["thingi10k_file_id"]))
esc = lambda s: " ".join(s.split()).replace("|", "\\|").replace("[", "(").replace("]", ")")
out = [
    "# Attribution for the evaluation data", "",
    "The data itself is not part of this repository; `scripts/download_thingiprint.py` fetches it.", "",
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
