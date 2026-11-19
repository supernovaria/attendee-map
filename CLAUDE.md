# Notes for Claude sessions

Venue map for EAGxBerlin 2026 (Urania Berlin): static mobile-first site + an import script that turns the Canva PDF into `data/overlay.json` and `maps/*.webp`.

- Read `docs/DEVELOPMENT.md` first (architecture, import pipeline, viewer layers, decisions, known gaps), then `README.md` (user guide + data contract).
- Never hand-edit `data/overlay.json` or `maps/`: change `venues/eagxberlin-2026/overrides.json` (data fixes) or `venues/eagxberlin-2026/config.json` (how the PDF is read) and re-run `python3 scripts/import.py`.
- One folder per map: `venues/<map>/` holds its PDF, `config.json`, `overrides.json`, import report and brief (so far only `eagxberlin-2026`, published at the repo root). Scripts take the folder name as first argument; it can be left out while there is one.
- After changing scripts without meaning to change the map: run the import, then `python3 scripts/snapshot.py` must say OK. Use `--save` only when the change in the output is intended.
- `p/` and `maps/*-preview.jpg` are generated too: after editing `index.html` run `python3 scripts/pages.py`.
- Before committing: `node --check app.js` and `python3 scripts/validate.py`; check UI changes at phone size (390×780) in Playwright, light and dark.
- Keep README, `docs/DEVELOPMENT.md` (incl. "Decisions") and the schema in sync with behaviour changes.
- Never rename item ids (they end up in printed QR codes). `main` is live on GitHub Pages; work on a branch and fast-forward `main` when the owner asks.
- The owner isn't a software engineer: plain language, numbered points, copy-pasteable commands.
