# Developer notes

For whoever works on this next: a person, or a future Claude session. It explains how the pieces fit together, why things are the way they are, and the traps already found. The user-facing guide (how to use it, how to update the map, the data contract) is [`README.md`](../README.md); the original brief is [`venues/eagxberlin-2026/brief.md`](../venues/eagxberlin-2026/brief.md). Don't repeat README content here; update both when behaviour changes.

Status as of 3 Nov 2026 (evening): first version live on GitHub Pages (`https://supernovaria.github.io/attendee-map/`), deployed from `main`, root folder. Built for EAGxBerlin 2026 at Urania Berlin. Production lead and owner: the repo owner (supernovaria).

---

## 1. The shape of the project

```
venues/<map>/source/attendee-map.pdf ──► scripts/import.py ──► data/overlay.json ──► index.html + app.js + style.css
   (Canva export)                        (+ venues/<map>/         + maps/*.webp        (static viewer, no build step)
                                           config.json,
                                           overrides.json)
```

- **One folder per map** (16 Nov 2026, stage 1 of the clean-up for future venues): everything that belongs to one event at one venue is in `venues/<map>/`: `config.json`, `overrides.json`, `source/` (the PDF), `import/` (report, review pictures), `brief.md`. So far there is one, `eagxberlin-2026`. The scripts take the folder name as their first argument (`python3 scripts/import.py eagxberlin-2026`); with a single folder it can be left out. `scripts/venue.py` finds the folder. `publishTo` in the config is where the finished site goes, from the repo root; Berlin's is `"."`, so its address and every printed link are unchanged. Not done yet: the viewer still lives at the root, so a second map cannot be published beside Berlin until a later stage.
- **Safety net** (`scripts/snapshot.py`, reference in `tests/reference/<map>.json`): a fingerprint of every published file and of what the import found. See "Working on it".

- **Two layers, one contract.** The viewer reads only `data/overlay.json` and the images it names. Anything that can write that file (the import, a future layout planner, a hand-made file) can drive the map. Schema: `schema/overlay.schema.json`; extra checks: `scripts/validate.py`.
- **No framework, no build, no external requests.** Plain ES2020 in one IIFE (`app.js`), one stylesheet, one HTML file. Keep it that way unless there is a strong reason: the site must load fast on a phone on venue Wi-Fi from a QR code. Initial load is about 130 KB (JSON + muted plan + labels SVG for one floor, gzipped as GitHub Pages serves them; it was about 200 KB with the old labels picture).
- **Venue-agnostic code.** Floors, categories, colours, icons and order all come from the data. Venue-specific knowledge lives in `venues/eagxberlin-2026/config.json` (how to read *this* PDF) and `venues/eagxberlin-2026/overrides.json` (hand corrections).

### Files

| Path | What | Edited by hand? |
|---|---|---|
| `index.html`, `app.js`, `style.css` | The viewer | yes |
| `data/overlay.json` | What the viewer reads | **no**, generated (generated + overrides) |
| `maps/<floor>.webp` | Plan picture, colours muted | no, generated |
| `maps/<floor>-full.webp` | Plan picture, full colour (shown only inside selected shapes) | no, generated |
| `maps/<floor>-labels.svg` | Everything drawn in Canva, as tagged vectors (light and dark) | no, generated |
| `scripts/import.py` | PDF → data + images | yes |
| `venues/eagxberlin-2026/config.json` | How to read this particular PDF (colours, label rules, ignore lists, hidden arrows …) | yes |
| `venues/eagxberlin-2026/overrides.json` | Hand corrections merged over the import; also `_decisions` (what the owner decided and when) | yes |
| `venues/eagxberlin-2026/import/overlay.generated.json` | Raw import result (for diffing) | no |
| `venues/eagxberlin-2026/import/import-report.md`, `venues/eagxberlin-2026/import/review/*.jpg` | What the import found, what to check | no |
| `venues/eagxberlin-2026/source/raster/*` | High-res PNGs + `rasters.json` for a future layout planner (not loaded by the site) | no |
| `venues/eagxberlin-2026/source/*.pptx` | Older source of the floor plan (reference only, not used by the import) | – |
| `schema/overlay.schema.json`, `scripts/validate.py` | Data contract | yes, keep in sync with the viewer |
| `scripts/pages.py` | Link-preview pages and pictures (run by the import) | yes |
| `scripts/venue.py` | Finds the map's folder and settings for the other scripts | yes |
| `scripts/snapshot.py`, `tests/reference/<map>.json` | Safety net: is the published map exactly as before? | script yes; reference only with `--save` |
| `p/<item id>/index.html`, `maps/<floor>-preview.jpg` | A copy of `index.html` per item with its own title/picture for chat-app previews | no, generated |

---

## 2. The import (`scripts/import.py`)

Run: `pip install -r scripts/requirements.txt` once, then `python3 scripts/import.py` from the repo root. It ends by running the validator. It is deterministic: unchanged PDF ⇒ unchanged images and JSON (except the `updated` timestamp).

### What the PDF looks like (important)

The Canva file was exported through Firefox's PDF viewer. Each page is:

1. one **embedded raster image** of the architect's floor plan (with toilets, stairs, lifts, stages coloured *in the pixels*; no vector shapes), plus
2. **Canva vector drawings and text on top**: room names, meeting-point pins, arrows, org-fair boxes, grey/white boxes hiding closed areas, title, legend,
3. some **stale text and drawings hidden behind the image** (drawn before it). These must be ignored.

Coordinates everywhere are **PDF points of the page** (843 × 1191). That is why the README says *never change the Canva page size*.

### Pipeline per floor (numbered like the comments in `main()`)

1. **Backgrounds.** `plan_canvas` warps the embedded image onto the page grid; this is the "plan only" picture used for colour detection and room outlines.
2. **Vector data.**
   - Hidden-vs-visible is decided by draw order: a text span or drawing whose `seqno` is lower than a covering image's and lies inside it is hidden (`covering_images`, `is_hidden`, `visible_lines`). Zero-width characters are stripped.
   - `group_blocks`: label = leading lines at the largest font size; the rest is the description.
   - 2a. Meeting points: orange pins (`find_pins`) greedily matched to the nearest "Point …" label; a label with a dark arrow (`label_arrow`) is matched from the arrow's tip (C6's arrow points at a pin nearer to the C4 label).
   - Category labels: `labelCategories` in the config (regex → category, plus the item's id start, name, aliases). The id start keeps item ids stable across PDFs (`food-1`, `org-fair-area-0`), because ids are printed in QR codes.
   - 2b. Area boxes (`find_area_boxes`): a coloured unfilled outline, or a see-through coloured fill (Canva writes a box with a thick border as a see-through fill plus an opaque ring; the fill is the box). The colour picks the category (`areaBoxes`); the box goes to the nearest label of that category; all boxes of one label become one item (`shape` + `shapes`). For categories listed in `boxesOnlyWhenSelected` the box's own drawing operations (its outline, and its see-through fill, which Canva writes as a masked picture of the same size) are noted in `sel` (draw number → item id), so the label layer tags them `data-sel` and the viewer shows them only while selected. A box with a thick border is a see-through fill plus a separate outline path around it; that outline is noted too (a `stroke-path` that contains the box, within 25 pt: for a tilted box PyMuPDF's box of the outline is ~18 pt bigger). Nothing else is affected, so whatever touches the box stays as it is.
   - 2c. Navy pins → the nearest category label that has no box (Project fair).
   - 2d. Charging and leftover category labels → pin at the label (or the end of its arrow).
3. **Colour areas.** `colour_regions` on the plan-only picture, colours from `rasterKey` in the config (toilets, stairs, lifts, stages, cream spiral stairs). `ignoreRaster` lists known false positives. Areas under Canva grey boxes (`canva_covers`) are excluded and reported as closed.
4. **Rooms.**
   - Outline of the room around each label (`room_shape` → `room_mask`; settings in `roomShapes` in the config). `floor_masks` sorts the plan's pixels once per floor: **walls** = grey areas thicker than `thinLinePt`, plus long thin lines darker than `thinWallDarkerThan` (the Nap Rooms wing has 1 pt dark walls); light thin lines (door leaves and swings, window frames) are *door lines*; stage colour (`floorColours`) and its outline/tiles count as floor; **outside** = white connected to the page edge. Then, per room:
     1. Squares of side 2×`doorPt` are fitted into the floor with door lines still closed. Each connected group of them is a room, so doorways narrower than the square keep rooms apart (this replaces the old erode/dilate with a disc, which rounded every corner and stepped around door swings).
     2. Each room then claims the floor nearest to it with door lines ignored (`grow_labels`), so door swings and seat rows belong to the room.
     3. Bits narrower than 2×`openingPt` sticking out (doorways) are cut along the wall line; slots narrower than 2×`slotPt` (wall stubs, pillars) are filled.
     The squares are turned to the walls around the room (`wall_angles`: straight wall edges, weighted by length; the ground floor's wings are at about 21°). A room between walls at two angles (the cafeteria) gets both results combined. Rooms bigger than `maxPageShare` of the page are taken as open areas (pin only).
   - `roomShapes.perRoom` (by printed name) sets a smaller square for open foyers whose narrow corridors belong to them (3rd-floor Foyer, Arnheim-Foyer).
   - `roomShapes.dividers` are lines drawn in as walls before tracing, for open areas the plan has no wall between: Humboldt Hall/Cafeteria, Edison/2nd-floor foyer, 3rd-floor Foyer/Voltaire.
   - Labels **outside the building** (Nap Rooms, Prayer Room, Parents Room) follow their thin leader lines. The lines are found by Hough on the pixels the page render C has darker than the plan alone B (`leader_targets`; Canva draws lines as clipped rectangles, so the vector data isn't easier to use). From the line's end, `behind_wall` steps through the wall and `room_near` takes the room found there (same tracer, with the smaller `smallDoorPt`/`smallOpeningPt`); failing that, it takes the nearest indoor room to the line's end. One item can therefore have several `shapes`.
5. "To floor …" notes and lift digits become `labelBoxes` of the nearest stairs or lift.
6. **Plan pictures.** C = page render, B = plan-only render (`plan_only_render`): the embedded picture, cut to the rectangle the page clips it to (`clip_of`), plus the Canva cover boxes (`canva_covers`) painted in **only where they show on the page** (pixels of C in the box's colour, gaps under text closed, soft edge copied from C; Canva clips some boxes, e.g. the grey one by Registration). Above `titleMaxY` B keeps only what shows on the page (the plan's own logo there is covered by Canva). `mute(B)` desaturates/lightens saturated pixels only (walls stay black) → `<floor>.webp`. B itself → `-full.webp`. `darken()` makes the two `-dark` copies (`floor.dark`): grey pixels get their lightness flipped between `dark.floor` and `dark.wall` (with `greyGamma` so light-grey rooms stay dark), coloured pixels keep their colour (dark ones lifted to `minColourLightness`; for the muted plan they recede instead).
7. **Label layer** (after the overrides are merged, so `labelBoxes` added there count): `label_layer` writes `maps/<floor>-labels.svg`.
   - `svg_ops`: PyMuPDF's `page.get_svg_image(text_as_path=1)` has one element (`<path>`, `<image>`) per entry of `page.get_bboxlog()`, in the same order, except text: one log entry per text operation but one `<use>` per letter. The 3 Nov PDF wrote one letter per operation, the 8 Nov one a whole line (some letters, often spaces, have no `<use>`), so the letters of each operation (`get_texttrace`) are matched to the `<use>`s by their `data-text` (the import checks this and stops with a message if a PyMuPDF update breaks it). So each element gets a **draw number** (= `seqno` in `get_drawings` / `get_texttrace`) and a box.
   - Left out: the plan picture, anything drawn before it and inside it (`is_hidden`), page-sized white paper under it, the cover boxes (they're in B), and the `hiddenArrows` (arrow *tips* per floor in the config; `find_arrow` → their draw numbers; if an arrow moved in Canva the report says so and nothing is hidden). Draw order is otherwise kept, e.g. the middle Org fair arrow stays under the long box's outline.
   - Tagged, in runs of consecutive elements: `data-sel` (the `sel` boxes from 2c), `class="chrome"` (at least half inside a title/legend box), else `data-i` = every item with at least half of the element inside one of its `labelBoxes`, or a stroked line touching two of its boxes (an arrow from a label to its pin). A drawn shape (not text) that several items claim goes only to the one(s) with the tightest box: the charging arrowhead touches the Org fair box's label box and was coloured when Org fair was selected (owner, 5 Nov). Text keeps all its items.
   - Size: the `<g>` around an element is kept only if it does something (Canva nests seven clip rectangles per element; ones that contain the element are dropped), numbers have 5 significant digits, only referenced `<defs>` are written, ids get the floor as prefix.
   - Colours become classes (`f3` fill, `s3` stroke; no fill = black). The file's `<style>` gives each one: as printed, grey (`.off`, luma like the old grey copy), dark (`.dark`, the same `darken()` as the plan pictures) and dark grey. The see-through Org fair fills are pictures and keep their colour.
   - Meeting-point pins (`find_pins` → draw numbers) get a copy of their shapes right before them, class `h`, stroked `2 × dark.pinOutlinePt` wide in `dark.pinOutline`: the dark-mode hairline (shown only under `svg.dark`).

The report's *Things to check* leaves out lines matching `acknowledged` in the config (owner decisions); they are listed under *Already decided* instead.

Then: write `overlay.generated.json`, merge overrides (`merge`: `_`-prefixed keys are comments and are dropped), write `data/overlay.json`, the label layers, review pictures, report, link previews (8, `scripts/pages.py`), validate.

8. **Link previews** (`scripts/pages.py`, also runnable on its own; `--check` only reports, and `validate.py` runs that for `data/overlay.json`): `maps/<floor>-preview.jpg` = `venues/eagxberlin-2026/source/raster/<floor>.png` (the printed page) at `linkPreview.previewWidthPx`; the `<!-- link preview -->` block in `index.html` (title, description, Open Graph tags with absolute URLs from `linkPreview.siteUrl`); and per item `p/<id>/index.html` = `index.html` with that block for the item plus `<base href="../../">`, so every relative path (CSS, JS, data, pictures, `fetch`, `<image href>`) resolves to the site root. Folders in `p/` with no item are deleted (only ones the script made: `<meta name="generator">`).

### Overrides

Format is in the README. Rules of thumb:
- Fix *data* in `venues/eagxberlin-2026/overrides.json` (ids, names, shapes, enabling categories).
- Fix *how the PDF is read* in `venues/eagxberlin-2026/config.json` (new colour, new label rule, ignore something). Prefer this when the same mistake would come back on every re-import.
- Record owner decisions in `_decisions` with a date.

---

## 3. The viewer (`app.js`)

### State and flow

One state object `S` (floor, category `cat`, `item`, view `{k, x, y}`, `allLabels`, `allFloors`, `here`, …). Everything goes through `render()`, which redraws highlights, masks, the floor tabs, chips and the bottom card, and updates the URL (`history.replaceState`; `?floor=&cat=` or `p/<item>/`, both built on `SITE` = the site root, which on an item page is its `<base>`; the item is read from the path (`pathItem`) or the older `?item=`; `cat=` is written as the category's `link` word and read as either `link` or id via `S.catByLink`; `?here=` and `?outline=1` are kept). Entry points: `setFloor`, `selectCat`, `selectItem`, `tap`.

### SVG layers (bottom to top), all inside one transformed `<g>` (`vp`)

1. `bgLayer`: muted plan.
2. `greyLayer`: grey copy of the plan, faded in while anything is selected.
3. `fullLayer`: full-colour plan, `clip-path` = the selected shapes. Fetched lazily on first highlight.
4. `dimRect`: light veil with a hole (`#hole` mask) for the selection.
5. `hlLayer`: highlight tint. No outline unless `?outline=1` or the floor has no full-colour layer. Dark category colours (rooms) get a highlighter instead (`isDark` → `.lighten`): `--room-tint` with `mix-blend-mode: multiply` in light mode (floor turns pale blue, black lines stay black) and `screen` in dark mode (dark floor lifts, light lines stay light). Browsers without blend modes get the old white veil (`--lighten`), which washes lines out.
6. `labelLayer`: the Canva layer. `vectorLabels(f)` fetches `<floor>-labels.svg`, copies its content into a `<g>` here (so it is part of the zoomed map and stays sharp) and lists its tagged runs. `renderLabels` then sets classes per run: `.off` (grey colours + 55 % opacity) on everything that isn't the selection's while selecting, `.faint` (20 %) on chrome, `.hidden` on `data-sel` runs whose item isn't selected. "Aa" (`allLabels`) clears all three: exactly as printed. A floor whose `labels` is a picture just fades as a whole.
7. `traceLayer`: the outline the card's round icon draws (`traceOutlines`), and a shorter one on selecting an item (`traceOutlines(items, true)`, `.trace.quick`: 0.6 s + 0.25 s + 0.35 s = `TRACE_QUICK_MS`; only for items with a shape, pins have their ripple; tapping on the map plays it without moving the view): each shape's polygon, or a circle around a pin, with `pathLength="1"` so the CSS dash animation (`.trace`: draw 1 s, stay 0.5 s, fade 0.5 s) goes round exactly once at any zoom. **Don't add `vector-effect: non-scaling-stroke` to it**: browsers then measure the dash on screen, so the outline stopped short when zoomed in and wrapped round when zoomed out (the "wobbly, never closes" bug, fixed 5 Nov). The line width is set in map units for the zoom it's moving to instead. Removed after `TRACE_MS`, or at once when the selection changes.
8. `markerLayer`: screen-space, outside `vp`, so markers keep their size. Markers are drawn only for the searched/tapped item or things with nothing printed, and never for a category with `marker: false` (meeting points: the printed pin is the marker; the ripple centres on the pin's box instead). If the pin lies in one of the item's `labelBoxes` (rooms: the pin is the middle of the printed name), the marker's tip goes to the top middle of that box (`markerSpot`), so it never covers the name. The ripple (`.pulse`) only plays for items without a shape; a highlighted room needs none. The "You are here" dot (`?here=<item id>`, for QR codes on signs) is drawn here too, at that item's pin; its text tag shows for `HERE_TAG_MS` after load and after returning to its floor, then only the dot (the tag would cover printed labels). `withHere()` adds it to `showItems` so a category jump keeps it in view. **Stairs badges** (`placeBadges`, drawn first so markers sit on top): a yellow pill at each staircase's pin on this floor with `stairBadge(it)` ("↓0 ↑3" from `connects`); never faded, even while a room or category is selected (owner, 10 Nov); the selected staircase gets a bigger one (`.big`) just below its marker's tip (owner, 10 Nov). Tapping one hits the stairs' pin, so it opens the stairs' card.

**The plan's grey copy is made in the browser** (`greyed()`: canvas → desaturate → blob URL) once per floor, during idle time, so there is nothing extra to download. Images created before they've loaded are kept hidden (an earlier bug showed one floor's grey copy on another floor). The labels need no copy: their grey is CSS.

### Vector labels

- Everything the viewer does to labels is a class on a run (`.off`, `.faint`, `.hidden`; `style.css`) plus the colour rules in the SVG's own `<style>` (scoped `.vl-<floor>`, so floors don't clash). No masks: hiding one thing never cuts into another (the old masks cut stripes through the Org fair box and clipped the charging arrowhead).
- `svg.dark` (set from `mapDark`) switches the colour rules and the pin hairline; the theme button changes it without loading anything.
- One element can belong to several items (`data-i` is a list), e.g. text inside an Org fair box's label box.

### View / gestures

- Pointer events for pan and pinch, wheel zoom, double-tap zoom. `clampView` keeps at least 60 px of the floor on screen; zoom is limited to 0.6–12 × `fitK`.
- `setView` animates; `shiftView` adjusts a running animation when the map area resizes (the search panel opening). Otherwise the ResizeObserver would cancel the jump.
- The bottom **card floats over the map** (`position: absolute`). The map must not change size when it opens, or the map visibly shifts. `--sheet-h` lifts the zoom button. `freeBox()` is the part of the map not covered by the card or the Aa button. Use it for anything that must "be visible": `centreOn`, `showItems`, `countVisible`.
- `centreOn(it)` (selecting an item, its round icon): zoom to at least 2.2 × `fitK`, but never so far that the item's outline doesn't fit the free box; rooms are centred on their outline, pins on the pin. (Before 5 Nov it centred on the pin at 2.2 ×, which made the Arnheim-Foyer look like a small room.)
- First-time hint on the card's round icon (`.dot-btn.hint`): three soft rings, `HINT_MS` per selection, until it has been tapped once (`localStorage['venueMap.dotSeen']`). The card is redrawn now and then; `--hint-delay` (negative mid-hint) lets the rings carry on instead of restarting or stopping.
- `showItems(items)`: keep the zoom if they fit, otherwise zoom out just enough, then pan the least. Used by the card's round icon, and automatically when a category is selected and none of its items are on screen.

### Tap hit-testing (`tap`)

Pins within 22 px, then printed labels (`labelBoxes` up to 4000 pt²; a label shared by several items of one category selects the category, e.g. the Org fair title), then the smallest shape containing the point.

### How to get here

The item card no longer has the button for this (owner, 8 Nov); `showWay` and the rest are kept in case it comes back.

- `S.cameFrom` = the floor you were on when `selectItem` switched floors (cleared by tapping a floor tab). The "from" floor is the `?here=` dot's floor if there is one, else `cameFrom`.
- `wayFrom(from, to)`: lifts and stairs on `from` whose `connects` include `to`. No direct stairs: the stairs that get closest in the right direction, and `via` = the floor to change at. With a here-dot on `from`: only the nearest of each.
- `S.way` is a third selection mode next to `item` and `cat` (render: `item` > `way` > `cat`); it ends when you leave its floor. Not in the URL.
- `connects` comes from the import (lift digits and "To floor …" notes, step 5); 2nd-floor stairs are overrides (their labels are hidden text), matched by position with the floors above and below. Stairs without `connects` are never suggested. 10 Nov: the owner confirmed the right-hand staircase (`stairs-0-2`, `-2-2`, `-3-2`) goes ground ↔ 2nd ↔ 3rd and skips the 1st, and `stairs-1-3` is steps within the 1st floor (`connects: []`).
- `goesTo(it)` writes the card's "Goes to the … floors" from `connects` (search results too); `scripts/pages.py` (`goes_to`) writes the same line for link previews. The import no longer writes "Goes to floors 1, 2, 3" into lift descriptions.

### Colours (light / dark)

- `<html data-theme>` = `light` / `dark`, or absent for automatic. An inline line in `index.html` sets it from `localStorage['venueMap.theme']` before anything draws; the round button (`#themeBtn`, under Aa) cycles auto → light → dark.
- `pic(f, key)` picks `f.dark[key]` while the page is dark. `applyMapTheme()` (button or the phone's own setting changing) toggles `svg.dark` (vector labels), swaps the `href` of every floor picture already made and rebuilds the grey copies; `greyGen` drops copies of the old theme still being made.
- CSS: `--map-bg` = `dark.floor` (so the map edge doesn't show), `--room-tint` / `--room-blend` = room highlighter (pale blue × multiply light, blue-grey × screen dark), `--lighten` = fallback white veil without blend modes (0.45 light, 0.14 dark).

### Chip groups

- A category with `chipWith: <id>` has no chip of its own; it shows on that category's chip (lifts on stairs). `S.cat` is then the host id, and `inCat(item, S.cat)` (not `item.category === S.cat`) decides what is highlighted, tapped, listed and counted. `members(id)` = the host and its guests; the card has a line per member, each with its own round icon (`dotBtn(c, label, only)` → `data-dot`: that icon shows and outlines only that category's items); the chip shows their dots overlapping (`groupDot`). `chipOf(id)` maps a guest to its host (the item card's "All Stairs & lifts" button, tapping a shared label). Selecting a guest alone still works (`?cat=elevating`).
- `oldLinks` on a category: words and ids of categories merged into it, added to `S.catByLink`.

### Search

- `search()` normalises accents and case and matches tokens or a compact form ("mpc3") against name, item aliases, description, category label and category aliases. Ranking: name prefix > name contains > other, this floor first.
- An empty query lists rooms, or the selected category when **Only <category>** is ticked, grouped by floor with sticky headings in the floor colour.
- **All floors** is on by default; unticked it limits the list to the current floor.
- `scrollToFloor` resets `scrollTop` to 0 before measuring, because sticky headings report their *stuck* `offsetTop`. It runs on open (and again in a rAF, since some browsers restore the old scroll) and when the floor changes with the panel open.
- No auto-focus on touch devices: the keyboard would hide the list.

---

## 4. Decisions so far (and why)

- The base plan is **muted**, and the selection shows in **full colour**. Everything else turns **grey** (not darker) while selecting, with only a light veil. The owner wanted the venue layout to stay readable and the *colours* to recede.
- **No outline** around selected areas (owner preference after comparing). `?outline=1` exists for comparison.
- Org fair boxes only while Org fair is selected; only the middle arrow from the "Organisations Fair" title is ever shown.
- Lifts enabled; stages extracted but off; spiral stairs counted as stairs; grey-boxed areas are closed; hidden old text ignored; English only. Coat check, first aid etc. are searchable rooms, not categories.
- Hosting: GitHub Pages, repo public. Possibly Cloudflare Pages + private repo later. **Moving host changes the URL and breaks printed QR codes**; settle it (or use an own domain) before printing.
- "No X on this floor": red text on the card only. A centre-screen message was tried and judged too much. The "Switched to …" message for automatic floor changes stays.
- Floor colours (room list bars, tab hairline): ground red `#D7263D`, 1st grey `#8A8F98`, 2nd green `#2E9E4F`, 3rd black `#111111` (lightened in dark mode).
- 3 Nov: true dark map, made by the import (not a CSS filter, which shifts colours; not in the browser, which costs older phones time). Colours keep their hue so the map still matches the chips and the printed posters. Auto / Light / Dark button, because people may want a bright map in a sunny foyer while their phone is dark (or the other way round).
- No offline mode on purpose: a stale cached map is worse than a slow one.
- 3 Nov: everyday search words live in the overrides (`aliases` on categories and items), not in code. Meal times are the catering items' `description`. A start view zoomed to the building (`floor.view`) was considered and dropped: on a portrait phone the building already fills the width, the empty space is the title/legend above and below.
- 3 Nov: "How to get here" highlights lifts and stairs on the floor you come from rather than drawing a route: the plan has no walkable paths, and the stair/lift choice is what people actually get wrong.
- 3 Nov: the museum exhibition gets its own category chip (Canva PDF with its label to come).
- 5 Nov: room outlines re-done (owner: most were rough; door swings made them look like a workaround). Outlines follow the walls with square corners, door swings are part of the room, doorways are cut along the wall line. Hand-drawn outlines replaced by the tracer where possible (Arnheim-Foyer, Humboldt Hall, Edison, Voltaire, 3rd-floor Foyer), using dividers for the open areas. Humboldt Hall is now the hall inside its inner walls plus stage; the strip between it and the cafeteria (with the projection booth) belongs to neither.
- 5 Nov: selecting a room draws its outline briefly (shorter than the round icon's), and the view shows the whole room rather than zooming in on its marker. New users get a gentle ring on the round icon until they've tapped it once (owner request: an unobtrusive tutorial).
- 5 Nov: a selected room is shown with a highlighter (blend mode) instead of a white veil, so its walls and door lines keep their contrast.
- 5 Nov: hidden arrows are removed from the PDF drawing before rendering instead of masked in the viewer (owner: the mask cut light stripes through the Org fair box the arrows crossed). They no longer show with *All labels* either. (Since the vector labels below: simply left out of the label layer.)
- 5 Nov: the Org fair box's hiding area no longer clips things touching the box (owner: the charging-station arrowhead was cut off).
- 5 Nov: category links are an easter egg: `?cat=` reads as a sentence about a cat (`cat=hungry` food, `full` toilets, `charging`, `hunting` Org fair, `curious` Project fair, `climbing` stairs, `elevating` lifts, `lonely` meeting points, plain `room` for rooms). Owner's idea. `lazy` for lifts was dropped: unkind to wheelchair users who need the lift. Planned for upcoming categories: `napping` (nap rooms), `praying` (prayer & meditation room), `inspecting` (museum exhibition); add them as `link` when those categories are created. The words are data (`link` in the import config), ids still work in links, and `validate.py` stops a word being used twice or clashing with another category's id.
- 5 Nov: no app marker on a selected meeting point (owner: it stood beside the printed pin, two pins for one spot). A category flag (`marker: false`) rather than a check in code, so Catering / Project fair (also printed pins) can follow with one line in the config. Dark mode: printed meeting-point pins get a white hairline, made by the import, because their pale needle disappeared on the dark floor.
- 5 Nov: **the label layer is vectors** (`maps/<floor>-labels.svg`) instead of a flattened transparent picture plus masks. Why: masks hide areas, so hiding one thing cut into whatever was near it (both 5 Nov bugs above needed workarounds); the PDF already has every Canva element separately; text is sharp when zoomed in; dark mode is CSS instead of a second picture.
  - **A file per floor, not data in `overlay.json`**: the drawing (about 170–260 KB raw, 27–56 KB gzipped) would make the JSON every phone loads first several times bigger, with all floors at once; a file per floor loads only the floor you're on, is cached like the pictures, can be opened on its own to check it, and keeps the data contract readable. The viewer copies it into the map rather than using `<image>`, because an SVG shown through `<image>` can't be styled or partly hidden.
  - **Letter shapes, not `<text>`**: `<text>` needs the fonts. The PDF uses Arial / Arial Bold (30 embedded subsets) and Open Sans Bold. Arial isn't on Android phones and may not be redistributed as a web font, and a stand-in (Arimo, Roboto) would shift every label. Measured on PyMuPDF's raw SVG: with `<text>` about 11–20 KB gzipped per floor, with letter shapes about 40–52 KB, but the embedded font subsets add about 330 KB gzipped. Letter shapes are reused per page (`<use>`), so they cost little.
  - Before → after per floor (ground / 1st / 2nd / 3rd): labels picture 128 / 81 / 63 / 61 KB plus a dark copy of the same size → one SVG of 56 / 38 / 27 / 27 KB gzipped (264 / 257 / 172 / 189 KB raw). Import time 94 s → 46 s on this PC (no more un-compositing and dark label copies).
  - Side effects, all closer to the PDF: the part of the grey cover box by Registration that Canva clips away no longer shows; the bit of building in the ground-floor title strip is now in the plan picture (muted with it) instead of the label layer; lines that join two of an item's label boxes (D3's long arrow) now count as that item's.

- 5 Nov: **item links are `p/<id>/`** so a link pasted into Slack/WhatsApp shows the item's name, floor and a picture of that floor (owner request). Chat apps read the page's `<head>` without running JavaScript, and GitHub Pages serves one `index.html` for every query string, so each item needs its own file. A full copy of `index.html` per item rather than a small page that forwards to `?item=`: no extra request before the map starts, and the address bar keeps the nice link; everything heavy is shared through `<base>`. The preview picture is the printed page per floor (not per item with a marker: 4 files instead of 75, about 45–65 KB each). `?item=` keeps working for anything already printed.

- 8 Nov: **new Canva PDF**: museum (three blue boxes, one item), catering as red boxes instead of navy pins, Org fair boxes pink without arrows, Effektiv Spenden + GWWC box on the 1st floor, 2nd-floor labels visible. The ground-floor plan picture was cropped differently (+51.6 / +1.6 pt), so its two hand-drawn outlines (Registration, Main entrance) moved with it; the other floors line up with the old PDF. Owner's chip order: meeting points, toilets, food, stairs & lifts, fairs & booths, charging, AIS Museum.
  - **Fairs merged into one category** (`fairs`, link `hunting`), owner request. Item ids kept (`org-fair-area-0`, `project-fair-1`); old links via `oldLinks`. The three ground-floor Org fair boxes are now one item with three shapes.
  - **Stairs and lifts share a chip** (owner: "try merging"), but stay two categories: *How to get here* needs to tell them apart, and each keeps its printed colour. Hence `chipWith` rather than one category.
  - Category cards: every floor that has the category is a pill (the current one outlined like its floor tab) rather than only the *other* floors (owner). `cardList` categories (fairs) list each item by name with its floor pill.
  - Per-item `icon` / `color` (`look(it)` in app.js) so the merged fairs keep their printed colours: Org fair pink booth, Project Fair dark-blue flask, Effektiv Spenden & GWWC orange 🔶. Emoji icons (`ICONS.diamond = {emoji}`) sit on a white dot with a coloured ring, since the emoji has its own colours. `order` sorts the `cardList` card.
  - **Bug fix (also live): the map lost its background after opening an item link.** Item pages have `<base href="../../">`; browsers re-read a relative base against the address bar, which `replaceState` changes. From `/attendee-map/p/x/` to `/attendee-map/?cat=…` it pointed at the domain root, so floor pictures loaded afterwards 404'd. app.js now sets the base to the absolute `SITE` at startup. Locally (site at `/`) it showed when moving between item pages.
    - Second part (8 Nov, later): the main page had the same problem without any `<base>`: selecting an item makes the address `p/<id>/`, and a floor opened afterwards looked for `p/<id>/maps/1.webp` ("Could not load this floor plan" on the 1st floor). app.js now adds a `<base>` with the absolute `SITE` on every page. A floor picture that fails to download is also retried three times (0.8 / 1.6 / 2.4 s) before the message shows.
  - Item card: the *How to get here* button is gone and *Share / Copy link* is a chain-link icon (owner). The fairs card has no big round icon any more; each line is: small icon + name (tap: go to its floor, zoom to it and outline it, the card stays), link icon, floor pill.
  - The tilted Org fair box on the ground floor showed its outline with nothing selected: Canva wrote it as a see-through fill plus a separate outline, and only the fill was tagged `data-sel`. The import now tags the outline too.
  - `titleMaxY` 230 → 212: the museum's "AI Safety & Society" line starts at y 214 and was treated as page title. Category labels of one rule right above each other are joined into one label (its two lines have different fonts).
  - Later on 8 Nov: **Charging, AIS Museum and the Spontaneous Conversation Area merged into `extra`** ("Extras", link `wandering`, star icon, teal `#0F9D8A`; owner request), a `cardList` category like the fairs. Item ids unchanged (`charging-0`, `museum-0`, `room-spontaneous-conversation-area`); old `?cat=charging|museum|inspecting` via `oldLinks`. The conversation area was a room (green box, rect in the overrides); the override now sets its `category`, `icon: chat` and its printed green `#84CC3D`. The room list in search also shows items whose id starts with `room-`, so it stays there. In the import the navy-pin step skips the charging label by its rule id (it used to check the category).
  - Chips for several things show a stack of icons (`groupDot`, `.dot-stack`): a chip group's categories, or a `cardList` category's item looks (`listItems` order, duplicates dropped). First in front (z-index), always 52px wide: the overlap is `20px / (n - 1)` (CSS `--n`). Tapping a name in a list card uses `showItems` (no zoom-in) instead of `centreOn` (owner: behave like the other buttons).
  - Fair boxes always shown (`boxesOnlyWhenSelected: []`, owner). Item `mapNote`: `addMapNotes` in app.js adds a `<text>` under the item's label box (last `labelBoxes` entry), left-aligned, with the label's colour class, as its own `data-i` run, so it greys, fades and recolours like the label. The import also tags a thick box's separate outline path for `boxesOnlyWhenSelected` (unused for now).
  - Printed area boxes (fill + outline, `box_ops` in the import) are their own runs, `<g data-i=… class="box">`. The SVG's grey rules are `.off:not(.box)`, so while something else is selected a box fades (opacity) but keeps its colour, like the boxes Canva wrote as pictures (owner: the vector Org fair box went grey, the picture ones only faint).
  - New `care` category ("Rest & care", link `napping`, owner): Nap Rooms, Prayer and Meditation Room (renamed), Parents' Room, Childcare · Austen, each with its own icon (`quiet` moon, `meditate`, `stroller`, `kids`) and colour, chosen in the viewer (nothing printed). Silent Working Room (`laptop`) joins Extras after Charging, named "Silent Working & Charging" (owner). All were rooms; the overrides set `category`, ids unchanged.
  - Category colours follow the print: food red `#CC3233` (box), fairs pink `#F9317C`, museum blue `#2076EC`, charging orange `#FF812D`.
- 10 Nov: **stairs say where they go** (owner request): a "Goes to …" line on the card, from `connects` (lifts too, replacing the import's "Goes to floors 1"), and a small badge on every staircase with the floor numbers (`↓0 ↑3`). Badges always show at full strength, also while something else is selected (owner, 10 Nov: they were faded at first): people look for the right stairs while looking at something else.
- 10 Nov: the room between the toilets and the right-hand nap room is a 4th nap room (owner). The import follows only 3 of the label's 4 lines, so `room-nap-rooms.shapes` is in the overrides (its 3 traced outlines + the hand-traced 4th); re-check them if the ground-floor plan picture moves. Floor numbers rather than names because they fit and match the lift buttons. No badges on lifts: the plan already prints their floor numbers.

## 5. Known gaps / ideas not done

- Link previews show the item's floor, not the item's spot on it. A picture per item with a marker would be possible (75 small files).

- Every room has an outline except Outside Area 1:1s (no edge on the plan; the paved strip by Point D4 could be outlined if that's the area). Still hand-drawn in the overrides: Kleist Hall (its seat rows still break the tracer), Registration/Info Desk/Wardrobe, Main entrance, Spontaneous Conversation Area (a Canva box). Still to confirm on site: where Arnheim-Foyer ends near the entrance, that the registration/wardrobe room is the tan strip + grey room, that the 3rd-floor Foyer/Voltaire split is the pillar row, and whether Humboldt Hall should include the strip towards the cafeteria.
- Still to verify on site: charging station position, the long arrows to D3 and C5, the 2nd-floor lift's floor list (its `connects` 0, 1, 3 is an override).
- An arrow that doesn't touch two of its item's label boxes isn't linked to it, so it stays faded when the item is selected. Fix by adding a `labelBoxes` entry via overrides (the label layer is re-tagged on every import).
- Vector labels are more drawing work for the phone than a picture while panning (about 450 elements on the ground floor). Smooth on a desktop with the CPU slowed 4×; not yet tried on an older phone.
- Toilets in the Nap Rooms wing aren't coloured on the plan, so they aren't in Toilets.

## 6. Working on it

- **Windows:** the command is `python`, not `python3`. The scripts read/write files as UTF-8 explicitly (Windows would otherwise use cp1252 and garble `·` and `–`). Re-running the import on another machine/library version may re-encode `venues/eagxberlin-2026/source/raster/*.png` and `venues/eagxberlin-2026/import/review/*.jpg` with different bytes but the same picture; don't commit those if nothing else changed.
- **Local preview:** `python3 -m http.server 8000` in the repo root, open `http://localhost:8000/`. Hard-reload after changes (images and `app.js` are cached).
- **Check in a phone-sized browser:** Playwright (on this Windows PC: `pip install playwright`, then `chromium.launch(channel="msedge")` uses the installed Edge, no browser download) with `viewport: {width: 390, height: 780}`, `isMobile: true, hasTouch: true`. Screenshot `?floor=…&cat=…` and `?item=…` states. Also check dark mode (`colorScheme: 'dark'`).
- **Before committing:** `node --check app.js`; `python3 scripts/validate.py`; if the import changed, look at `venues/eagxberlin-2026/import/review/*.jpg` and the report.
- **PyMuPDF updates:** the label layer relies on its SVG output lining up with `get_bboxlog()`; the import stops with a clear message if it doesn't. Pin the version in `scripts/requirements.txt` if that ever happens.
- **Changing the scripts without meaning to change the map** (tidying, moving files, a library update): run the import, then `python3 scripts/snapshot.py`. `OK` = all 111 files are byte-for-byte as in the reference (the `updated` time is left out). When the map is meant to change, read the list it prints and, if it is what you expected, run `python3 scripts/snapshot.py --save` and commit the reference with the change. Checked on 16 Nov 2026: the import reproduces the committed files exactly on the owner's Windows PC (PyMuPDF 1.26, OpenCV 5.0, Pillow 13.0, NumPy 2.5).
- **Data contract changes:** update `schema/overlay.schema.json`, `scripts/validate.py` (if it needs a cross-check), the README "Data contract" section, and this file. New fields must be optional; the viewer must work without them.
- **Never rename an item id** that may be printed in a QR code (`p/<id>/`, `?item=…`).
- **After editing `index.html`**, run `python3 scripts/pages.py` (the item pages are copies of it); `validate.py` fails until then.
- **Branches:** work happens on a feature branch and is fast-forwarded into `main` when the owner says so; `main` is what's live.
- **Owner context:** not a software engineer. Explain changes in plain words, number options, give copy-pasteable commands. Mobile-first: judge every UI change on a phone-sized screen first.
