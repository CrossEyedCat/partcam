"""Count Thingi10K models that could be used for fine-tuning. Reads tables and file sizes only, downloads no model.

Kept: open licence, and neither the file nor its Thingiverse thing occurs in ThingiPrint (all 100 objects, NC ones too).
"""
import collections
import csv
import io
import json
import re
import sys
import urllib.request

sys.path.insert(0, "scripts")
from download_thingiprint import get, licence_class

R = "2d5d3b2f3cd3711028ad75b12788c13b25559ec6"
B = f"https://huggingface.co/datasets/Thingi10K/Thingi10K/resolve/{R}/metadata/"
table = lambda n: list(csv.DictReader(io.StringIO(get(B + n)[0].decode("utf-8", "replace")), skipinitialspace=True))
S = table("input_summary.csv")
print(list(S[0]))
idc, thc, lic = (next(c for c in S[0] if re.search(p, c, re.I)) for p in (r"^\W*(file.?)?id", r"thing.?id", r"licen"))
print("licences", collections.Counter(r[lic].strip() for r in S).most_common())
TP = list(csv.DictReader(open("data/thingiprint/ThingiPrint_CAD/object_metadata.csv", encoding="utf-8-sig")))
files, things = {r["thingi10k_file_id"] for r in TP}, {r["thingiverse_thing_id"] for r in TP}
ok = {r[idc].strip(): r for r in S if licence_class(r[lic]) == "open" and r[idc].strip() not in files and r[thc].strip() not in things}
url, size = f"https://huggingface.co/api/datasets/Thingi10K/Thingi10K/tree/{R}/raw_meshes?limit=1000", {}
while url:
    b, h = get(url)
    size.update({re.split(r"[/.]", f["path"])[1]: f["size"] for f in json.loads(b)})
    l = h.get("Link") or ""
    url = l.split(";")[0].strip("<> ") if 'rel="next"' in l else None
have = sorted(size[i] for i in ok if i in size)
small = [s for s in have if 20_000 < s < 5_000_000]
print(len(S), "models;", len(have), "allowed,", round(sum(have) / 1e9, 1), "GB;", len({r[thc] for r in ok.values()}), "different things")
print("20 kB to 5 MB:", len(small), "models,", round(sum(small) / 1e9, 2), "GB; mean MB", round(sum(small) / len(small) / 1e6, 2))
