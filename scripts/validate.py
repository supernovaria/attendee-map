#!/usr/bin/env python3
"""Check an overlay file before publishing.

    python3 scripts/validate.py [map]        # checks the map's published data/overlay.json
    python3 scripts/validate.py other.json   # checks any overlay file

[map] = the map's folder name in venues/ (can be left out while there is only one).

Checks the JSON Schema (schema/overlay.schema.json) plus things a schema
cannot: references between floors/categories/items, unique ids, coordinates
inside the floor, that background files exist, and (for a map's own data/overlay.json)
that the link-preview pages from scripts/pages.py are up to date.
Exit code 0 = OK, 1 = problems found.
"""
import json
import re
import sys
from pathlib import Path

from venue import ROOT, pick


def main() -> int:
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    name = None
    if arg and arg.lower().endswith(".json"):
        path = Path(arg)
    else:
        name, _folder, _cfg, site = pick(arg)
        path = site / "data/overlay.json"
    errors, warnings = [], []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"FAIL: cannot read {path}: {e}")
        return 1

    try:
        import jsonschema
        schema = json.loads((ROOT / "schema/overlay.schema.json").read_text(encoding="utf-8"))
        v = jsonschema.Draft202012Validator(schema)
        for e in sorted(v.iter_errors(data), key=lambda e: list(e.path)):
            errors.append(f"schema: {'/'.join(map(str, e.path)) or '(root)'}: {e.message}")
    except ImportError:
        warnings.append("jsonschema not installed (pip install jsonschema) - schema check skipped, reference checks still run")

    if errors:  # structure is broken; reference checks would only add noise
        return report(path, errors, warnings)

    def dupes(xs):
        seen, d = set(), set()
        for x in xs:
            (d if x in seen else seen).add(x)
        return d

    floors = {f["id"]: f for f in data["floors"]}
    cats = {c["id"] for c in data["categories"]}
    for kind, xs in (("floor", data["floors"]), ("category", data["categories"]), ("item", data["items"])):
        for d in dupes(x["id"] for x in xs):
            errors.append(f"duplicate {kind} id '{d}'")

    site_root = path.resolve().parent.parent if path.resolve().parent.name == "data" else ROOT
    for f in data["floors"]:
        for key in ("background", "backgroundHighlight", "labels"):
            if key in f and not (site_root / f[key]).exists():
                errors.append(f"floor '{f['id']}': {key} file '{f[key]}' not found")
            dk = f.get("dark", {})
            if key in dk and not (site_root / dk[key]).exists():
                errors.append(f"floor '{f['id']}': dark.{key} file '{dk[key]}' not found")
    words = [w for c in data["categories"] for w in ([c["link"]] if "link" in c else []) + c.get("oldLinks", [])]
    for d in dupes(words):
        errors.append(f"category link word '{d}' is used twice")
    for c in data["categories"]:
        if c.get("link") in cats and c["link"] != c["id"]:
            errors.append(f"category '{c['id']}': link word '{c['link']}' is another category's id")
        for w in c.get("oldLinks", []):
            if w in cats:
                errors.append(f"category '{c['id']}': old link '{w}' is a category's id")
        if "chipWith" in c and (c["chipWith"] not in cats or c["chipWith"] == c["id"]
                                or any("chipWith" in x for x in data["categories"] if x["id"] == c["chipWith"])):
            errors.append(f"category '{c['id']}': chipWith '{c['chipWith']}' must be another category without chipWith")
        if "floor" in c and c["floor"] not in floors:
            errors.append(f"category '{c['id']}': floor '{c['floor']}' does not exist")

    used = set()
    for it in data["items"]:
        iid = it["id"]
        used.add(it["category"])
        if it["floor"] not in floors:
            errors.append(f"item '{iid}': floor '{it['floor']}' does not exist")
            continue
        if it["category"] not in cats:
            errors.append(f"item '{iid}': category '{it['category']}' does not exist")
        f = floors[it["floor"]]
        pts = [it["pin"]]
        for sh in ([it["shape"]] if it.get("shape") else []) + it.get("shapes", []):
            if sh["type"] == "polygon":
                pts += sh["points"]
            elif sh["type"] == "rect":
                pts += [[sh["x"], sh["y"]], [sh["x"] + sh["width"], sh["y"] + sh["height"]]]
        for x, y in pts:
            if not (0 <= x <= f["width"] and 0 <= y <= f["height"]):
                errors.append(f"item '{iid}': point ({x}, {y}) is outside floor '{f['id']}' ({f['width']} x {f['height']})")
                break
    for c in data["categories"]:
        if c["id"] not in used:
            warnings.append(f"category '{c['id']}' has no items (its chip will show 'not on any floor')")
    # vector labels: things printed only for a selection must belong to an item that exists
    ids = {it["id"] for it in data["items"]}
    for f in data["floors"]:
        lab = site_root / f.get("labels", "")
        if f.get("labels", "").endswith(".svg") and lab.exists():
            for iid in sorted(set(re.findall(r'data-sel="([^"]+)"', lab.read_text(encoding="utf-8"))) - ids):
                warnings.append(f"floor '{f['id']}': {f['labels']} has a box shown only when '{iid}' is selected, but there is no such item (never shown)")
    # link-preview pages (p/<item id>/) match the items and the current index.html
    if name:
        import pages
        for p in pages.build(write=False, name=name):
            errors.append(f"link previews: {p} (run: python3 scripts/pages.py {name})")
    return report(path, errors, warnings)


def report(path, errors, warnings) -> int:
    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    print(("FAIL" if errors else "OK") + f": {path} ({len(errors)} error(s), {len(warnings)} warning(s))")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
