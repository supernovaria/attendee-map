"""Which map the scripts work on.

Every map has its own folder, venues/<name>/:

    config.json       how to read its PDF, floors, categories, where it is published
    overrides.json    hand corrections
    source/           the Canva PDF (and source/raster/, made by the import)
    import/           what the import found: report, review pictures (made by the import)

The scripts take the folder's name as their first argument:

    python3 scripts/import.py eagxberlin-2026

With only one folder in venues/ the name can be left out.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENUES = ROOT / "venues"


def names():
    return sorted(d.name for d in VENUES.iterdir() if (d / "config.json").exists()) if VENUES.exists() else []


def pick(name=None):
    """(name, folder, config, site folder) of the map called `name`, or of the only one."""
    have = names()
    if name is None:
        if len(have) != 1:
            sys.exit("Which map? Give its folder name, one of: " + (", ".join(have) or "(venues/ is empty)"))
        name = have[0]
    if name not in have:
        sys.exit(f"No map called '{name}' in venues/. There: " + (", ".join(have) or "(none)"))
    folder = VENUES / name
    cfg = json.loads((folder / "config.json").read_text(encoding="utf-8"))
    # publishTo: the folder the finished site is written to, from the repository root
    # ("." = the root itself, which is what GitHub Pages serves)
    site = (ROOT / cfg.get("publishTo", ".")).resolve()
    return name, folder, cfg, site


def rel(path):
    """A path as written in messages and reports: from the repository root, with /."""
    return Path(path).resolve().relative_to(ROOT).as_posix()
