#!/usr/bin/env python3
"""Safety net: has the map that gets published changed?

    python3 scripts/snapshot.py [map]           # compare with the saved reference
    python3 scripts/snapshot.py [map] --save    # save what is there now as the reference

Use it when changing the scripts without meaning to change the map (tidying,
moving files, updating a library): run the import, then this. "OK" means every
published file and everything the import found is exactly as before. The time
of the import ("updated") is left out of the comparison.

When the map is *meant* to change (new PDF, new override, new feature), look at
the list it prints, and if that is what you expected, run it with --save.

The reference is tests/reference/<map>.json: a fingerprint per file, not the files.
The import report is not compared (it is text for people and names file paths).
"""
import hashlib
import json
import re
import sys
from pathlib import Path

from venue import ROOT, pick, rel

TEXT = {".json", ".svg", ".html", ".md"}
UPDATED = re.compile(r'^\s*"updated": "[^"]*",?\n', re.M)


def fingerprint(path):
    data = path.read_bytes()
    if path.suffix in TEXT:
        text = data.decode("utf-8").replace("\r\n", "\n")
        if path.suffix == ".json":
            text = UPDATED.sub("", text, count=1)
        data = text.encode("utf-8")
    return hashlib.sha256(data).hexdigest()[:16]


def files(folder, site):
    """{name in the reference: file}. 'site/…' = published, 'venue/…' = the import's own results."""
    out = {}
    for p in [site / "index.html", site / "data/overlay.json", *sorted((site / "maps").glob("*")),
              *sorted((site / "p").glob("*/index.html"))]:
        if p.is_file():
            out["site/" + p.relative_to(site).as_posix()] = p
    for p in [folder / "import/overlay.generated.json", *sorted((folder / "import/review").glob("*")),
              *sorted((folder / "source/raster").glob("*"))]:
        if p.is_file():
            out["venue/" + p.relative_to(folder).as_posix()] = p
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    name, folder, _cfg, site = pick(args[0] if args else None)
    ref_path = ROOT / "tests/reference" / f"{name}.json"
    now = {k: fingerprint(p) for k, p in files(folder, site).items()}

    if "--save" in sys.argv:
        ref_path.parent.mkdir(parents=True, exist_ok=True)
        ref_path.write_text(json.dumps(now, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        print(f"Saved the reference for '{name}': {len(now)} files -> {rel(ref_path)}")
        return 0
    if not ref_path.exists():
        print(f"No reference yet for '{name}'. Save one with: python3 scripts/snapshot.py {name} --save")
        return 1
    ref = json.loads(ref_path.read_text(encoding="utf-8"))
    changed = sorted(k for k in now if k in ref and now[k] != ref[k])
    gone = sorted(k for k in ref if k not in now)
    new = sorted(k for k in now if k not in ref)
    for what, ks in (("changed", changed), ("missing", gone), ("new", new)):
        for k in ks:
            print(f"{what}: {k}")
    if changed or gone or new:
        print(f"DIFFERENT: '{name}' is not as in the reference "
              f"({len(changed)} changed, {len(gone)} missing, {len(new)} new of {len(ref)} files).")
        print(f"If that is what you meant to change: python3 scripts/snapshot.py {name} --save")
        return 1
    print(f"OK: '{name}' is exactly as in the reference ({len(ref)} files).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
