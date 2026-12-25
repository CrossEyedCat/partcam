"""List every file of the site with a version for the offline copy -> web/files.js. Run it after any change in web/.

    python scripts/stamp_web.py [--check]
"""
import hashlib
import json
import sys
from pathlib import Path

W = Path(__file__).parent.parent / "web"
SKIP = {"files.js", "sw.js"}


def content(p):
    """Git may check text files out with CRLF on Windows; the version must not depend on that."""
    b = p.read_bytes()
    return b if b"\0" in b else b.replace(b"\r\n", b"\n")


def stamp() -> str:
    files = sorted((p for p in W.rglob("*") if p.is_file() and p.relative_to(W).as_posix() not in SKIP and p.name not in ("LICENSE", "LICENSE.md", "OFL.txt")), key=lambda p: p.relative_to(W).as_posix())
    h = hashlib.sha256()
    for p in files + [W / "sw.js"]:
        h.update(p.relative_to(W).as_posix().encode() + content(p))
    big = {p.relative_to(W).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()[:12] for p in files if p.stat().st_size > 2e6}
    names = ["./"] + [n for n in (p.relative_to(W).as_posix() for p in files) if n not in big]
    return f"const VERSION = '{h.hexdigest()[:12]}';\nconst BIG = {json.dumps(big, indent=1)};\nconst FILES = {json.dumps(names, indent=1)};\n"


if __name__ == "__main__":
    s, f = stamp(), W / "files.js"
    if "--check" in sys.argv:
        raise SystemExit(0 if f.exists() and f.read_text() == s else "web/files.js is out of date: run python scripts/stamp_web.py")
    f.write_text(s, newline="\n")
    print(s.splitlines()[0])
