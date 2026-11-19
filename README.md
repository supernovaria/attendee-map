# Venue map (EAGxBerlin 2026, Urania Berlin)

A phone-friendly page attendees open from a QR code. It shows the floor plans; tapping a category (Toilets, Food & snacks, Meeting points, …) dims everything else, and search jumps to a room or meeting point.

Static files only: no server, no database, no login. Brief: [`venues/eagxberlin-2026/brief.md`](venues/eagxberlin-2026/brief.md). How it's built and why (for whoever works on it next): [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md).

**Where things are (since 16 Nov 2026):** everything that belongs to this one map (the Canva PDF, its settings, the hand corrections, the import's report) is in its own folder, [`venues/eagxberlin-2026/`](venues/eagxberlin-2026/). The page itself (`index.html`, `app.js`, `style.css`) and the scripts are shared. The commands below work as they are while there is one map; with more than one, add the folder name: `python3 scripts/import.py eagxberlin-2026`.

**Status (3 Nov 2026):** first working version, reviewed once; Share tested on a phone. Decisions so far are recorded in `venues/eagxberlin-2026/overrides.json` (`_decisions`). Hosting: GitHub Pages (repo public for now).

---

## Using it

- **Floors**: tabs at the top. A dot on a tab means the selected category exists on that floor (including the one you're on).
- **Categories**: chips at the bottom, in this order: Meeting points, Toilets, Food & snacks, Stairs & lifts, Fairs & booths, Extras, Rest & care. Tap = highlight, tap again = clear. A category that is only on one floor jumps to it automatically.
  - A chip for several things shows their icons stacked, the first in front, always as wide as two icons: Stairs & lifts (stairs in front of lifts), Fairs & booths and Extras (the icons of their list, in list order).
  - **Extras** (star icon on its card) works like Fairs & booths: one category, a card with a line per item: Charging station (ground floor), Silent Working & Charging (3rd floor), AI Safety & Society Museum (ground floor), Spontaneous Conversation Area (2nd floor), each with its own icon and printed colour (item `icon` / `color` / `order` in the overrides). 
  - **Rest & care** works the same way: Nap Rooms, Prayer and Meditation Room, Parents' Room (all ground floor), Childcare · Austen (2nd floor).
  - Rooms moved into Extras or Rest & care keep their `room-…` id and are still listed with the rooms in the search.
  - **Stairs & lifts** is one chip for two categories: both are highlighted, each in its own colour, and the card has a line for each ("Stairs: 4 / Lifts: 2") with its own round icon, so the stairs and the lifts can be shown and outlined separately. Set with `chipWith` / `chipLabel` on the categories (overrides). Search, *How to get here* and `?cat=elevating` still treat lifts as their own category.
  - **Fairs & booths** is one category: the Org fair boxes, the Project fair pin and the Effektiv Spenden & GWWC box. Its card lists Organisations Fair, Project Fair, Effektiv Spenden & GWWC Booths (item `order`), each with its own icon and printed colour (item `icon` / `color`: pink booth, dark-blue flask, orange 🔶) a link icon (share that fair) and a pill for its floor (`cardList: true` on the category). Tap a name to go to its floor and outline it (like the round icons: zooms out or pans only if it isn't on screen); the card stays.
  - The category card always shows a pill for every floor that has the category; the floor you're on has the same thin outline as its floor tab.
- **Room list**: open search without typing: all rooms, grouped by floor (coloured bar per floor), opened at the floor you're on.
- **Search**: magnifier, top right. Finds names, codes (`C3`, `MP C3`), descriptions (`speaker` → Darwin) and everyday words (`WC`, `elevator`, `coat`, `lunch`, `kids`; set as `aliases` on items and categories in the overrides). Accents and case don't matter. "All floors" (on by default) lists/searches the whole building, grouped by floor and opened at the floor you are on (it follows when you switch floors); untick it for this floor only. Typed results list this floor first. With a category selected (e.g. Meeting points), search opens showing just that category, grouped by floor; untick "Only Meeting points" to search everything. Enter opens the first result.
- **Card** at the bottom floats over the map (opening/closing it never moves the map).
  - Selecting a room (search, link, or tapping it) briefly draws its outline. The map zooms in only as far as the whole room still fits, so a big room like the Arnheim-Foyer looks big.
  - Tap its round icon to bring everything selected on this floor into view (zooms out only as far as needed), or to jump back to the selected item. An outline is drawn around each of them (a circle for things that are only a pin), stays a moment, then fades.
  - Until the round icon has been tapped once on a phone, it shows a few soft rings each time something is selected, as a hint (remembered in the browser: `venueMap.dotSeen`).
  - A selected room gets a marker standing on top of its printed name (never over it); the ripple only plays for things that have no highlighted shape.
  - A selected meeting point gets no marker: its printed pin already shows the exact spot, so the ripple plays round that pin instead.
  - On an item: the **link icon** (two chain links; share sheet on phones, copies the link on desktop) sends a link that opens the map on that spot, e.g. "meet me at C3". "All …" highlights the whole category. Some items have extra buttons that open a web page (`links`), e.g. **Directions** on the Main entrance.
  - Catering shows its meal times (the item's `description`).
  - **Stairs and lifts** say where they go ("Goes to the 2nd and 3rd floors"), written from `connects`; the same line is in the link preview. Every staircase on the map also has a small yellow badge, always shown at full strength, with the floor numbers it goes to, `↓` down and `↑` up ("↓0 ↑3"; 0 = ground floor, as on the lift buttons). Stairs with no other floor (the steps between the cafeteria and the 1st-floor foyer) have no badge, just a `description`. Lifts get no badge: their floor numbers are printed on the plan.
  - **How to get here from the … floor** (button removed from the item card on 8 Nov, owner request; the code is still there): was shown when you jumped to the item from another floor (search, a link) or when a "You are here" dot is on another floor. It shows the floor you come from with the lifts and stairs that go to the item's floor highlighted (with a "You are here" dot: only the nearest lift and the nearest stairs), says "Take the lift or the stairs up to the 2nd floor", and has a button to go there. If the stairs only go part of the way, it says where to change. Which floors a lift/staircase reaches is `connects` in the data (read from the "To floor …" notes and lift numbers in the PDF; 2nd-floor stairs set in the overrides).
  - Nothing of that category on this floor: the card says so in red, and the floors that have it are buttons.
- Selecting a category while zoomed into a part of the floor where none of them are moves the map so they're in view.
- **Tap a printed label** (e.g. *Nap Rooms*) to select that thing; tapping the *Organisations Fair* title selects the Org fair.
- **Floor tabs**: the current floor has a thin outline in that floor's colour; tapping it again shows the whole floor. Switching floor automatically (from search or a category) shows a short "Switched to …" message.
- **Tap anything on the map** to see what it is.
- **Colours** on the plan are muted. While something is selected, everything else turns grey (labels, pins, coloured areas) and only the selection keeps its colour; the plan's walls and outlines stay as they are. A selected room is marked like with a highlighter (pale blue in light mode, blue-grey in dark mode); its walls, doors and text keep full contrast. Add `&outline=1` to the URL to also draw an outline around selected areas (for comparison).
- **Fairs**: the printed fair boxes (pink Org fair, orange Effektiv Spenden + GWWC) always show, like the catering and museum boxes (owner, 8 Nov). `boxesOnlyWhenSelected` in the config can still hide a category's boxes until it is selected. The Org fair's hours ("Saturday, 14:30–16:30") are written under its label on the map: `mapNote` on the item in the overrides (also its `description`, shown on its card). `hiddenArrows` in `venues/eagxberlin-2026/config.json` can still leave an arrow out of the label layer (none since the 8 Nov PDF).
- **Labels**: drawn as vectors, so they stay sharp however far you zoom in. With something selected, only its labels keep their colour and the rest turn grey and fade. The **Aa** button (top right of the map) shows every label exactly as printed in the PDF; the choice is remembered on that phone.
- **Colours**: the round button under **Aa** switches between *automatic* (half circle: light or dark like the phone), *light* (sun) and *dark* (moon). In dark the map itself is dark too: white paper turns dark grey, black walls and text turn light, the coloured areas keep their colours. Remembered on that phone.
- **Zoom**: pinch, double-tap, mouse wheel; the corner button resets.
- **Links for printed QR codes** (open a pre-filtered view):
  - `…/?floor=1&cat=full` (floor 1, toilets highlighted). The word after `cat=` is a little joke about a cat: `hungry` (food), `full` (toilets), `wandering` (Extras; the old `charging`, `museum` and `inspecting` links open it too), `hunting` (fairs & booths; the old `curious`, `org-fair` and `project-fair` links open it too, via `oldLinks`), `climbing` (stairs & lifts), `elevating` (lifts only), `lonely` (meeting points), `room` (rooms, no joke). `napping` (Rest & care). Tapping a category puts that word in the address bar, so shared links use it. Old links with the plain name (`cat=toilets`) still work. The words are set as `link` on each category in `venues/eagxberlin-2026/config.json`; **don't change a word once it is printed.**
  - `…/p/mp-c3/` (jumps to meeting point C3). Every room, meeting point etc. has a link like this, and it is what the **Share** button hands out. Pasted into Slack, WhatsApp and similar, it shows the item's name, its floor and a picture of that floor instead of just "Venue Map". The older `…/?item=mp-c3` still works but shows the plain "Venue Map" preview. Can be combined: `…/p/mp-c3/?here=mp-a1`.
  - `…/?here=mp-c3` (**You are here**: for a QR code on a sign at that spot. Opens that floor zoomed in around a blue dot with a "You are here" tag; the tag disappears after 8 seconds so it doesn't hide printed labels, the dot stays while browsing. Selecting a category keeps the dot in view if it has to move the map. Any item id works; can be combined, e.g. `?here=mp-c3&cat=toilets`.)
  - The bare URL stays the main QR target.
  - Item ids are listed in `data/overlay.json` and in the review pictures (`venues/eagxberlin-2026/import/review/*.jpg`). **Never rename an id that has been printed.**

## Updating the map

Two kinds of change.

### A. The floor plans changed in Canva

1. In Canva: **File → Download → PDF Print**, with **"Flatten PDF" unticked**. **Do not change the Canva page size** (all positions are measured on the page; a different size moves every highlight).
2. Replace `venues/eagxberlin-2026/source/attendee-map.pdf` with the new file (same name).
3. Run the import (needs Python 3 once: `pip install -r scripts/requirements.txt`):

   ```bash
   python3 scripts/import.py
   ```

4. Read `venues/eagxberlin-2026/import/import-report.md` and look at `venues/eagxberlin-2026/import/review/*.jpg`. Fix anything wrong via step B.
5. Commit and push. The URL stays the same. (The import also re-makes the link-preview pages in `p/`; see "Link previews" below.)

Easiest if you're not at a terminal: ask Claude Code to "re-run the attendee map import with the new PDF, show me the report, and push".

### B. Correct something the import got wrong

Never edit `data/overlay.json` by hand; the next import overwrites it. Corrections go in **`venues/eagxberlin-2026/overrides.json`**, which the import never touches:

```json
{
  "items": {
    "room-outside-area-1-1s": { "name": "Outside Area", "description": "1:1s" },
    "stairs-1-3": null,
    "mp-c3": { "aliases": ["Cafeteria meeting point"] }
  },
  "add": [
    { "id": "first-aid-0", "floor": "0", "category": "first-aid", "name": "First aid", "pin": [300, 700] }
  ],
  "categories": { "lifts": { "enabled": true } },
  "categoryOrder": ["toilets", "food", "meeting-points"],
  "floors": { "0": { "shortName": "EG" } }
}
```

- `"some-id": { … }` changes only the fields given; `"field": null` removes that field.
- `"some-id": null` removes the item.
- `add` adds items the import can't see (positions are in PDF points: the page is 843 × 1191, top-left is 0,0; the review pictures help to estimate).
- `categories` changes or adds categories; `"enabled": false` hides a category and all its items.
- Then run `python3 scripts/import.py` again (it merges and validates).

### C. Check that nothing changed by accident

After a change to the scripts that should not change the map:

```bash
python3 scripts/snapshot.py
```

`OK` means every published file is exactly as it was when the reference was last saved. Otherwise it lists what changed. If the change is what you wanted (new PDF, a correction), save the new state as the reference:

```bash
python3 scripts/snapshot.py --save
```

## How the import works

`scripts/import.py`, settings in `venues/eagxberlin-2026/config.json`.

| Thing on the map | Where it comes from | Reliability |
|---|---|---|
| Room names, descriptions | Visible text in the PDF | High. Hidden text behind the plan picture is ignored and reported. |
| Meeting points | The orange pins + the nearest "Point …" label | High (17/17). Long arrows are flagged. |
| Catering, Org fair, Effektiv Spenden + GWWC, museum | **Boxes drawn in Canva, by colour** (`areaBoxes` in the config: red catering, pink/orange fairs, blue museum) + the nearest label of that category (`labelCategories`: item id, name, search words). Several boxes of one label = one item (the museum has three) | High |
| Project fair | Dark-blue pin + nearest label | High |
| Charging station | End of the arrow from its label | Check on site |
| Toilets, stairs, lifts, stages | **Colour in the floor-plan picture**, using the legend colours (+ the cream spiral staircases) | Good, but check: the plan is one picture in the PDF, not shapes |
| Room outlines | Traced from the plan around each label: walls are followed with square corners, doorways are cut along the wall line, door swings count as part of the room. Open areas with no wall between two rooms are split by *dividers* in `venues/eagxberlin-2026/config.json` (`roomShapes.dividers`, e.g. the 3rd-floor Foyer/Voltaire pillar row). Labels outside the building (e.g. *Nap Rooms*) follow their thin lines to the room(s) they point at | Good. A few outlines are still hand-drawn in the overrides (Kleist Hall, Registration, Main entrance, Spontaneous Conversation Area) |

Areas painted over by a box in Canva (e.g. a lift hidden with a grey box) are left out and reported.

Files it writes:

- `maps/<floor>.webp`: the plan picture with colours muted (walls untouched). Loaded first. (The grey copy used while something is selected is made by the browser from this file; nothing extra to download.)
- `maps/<floor>-labels.svg`: everything you drew in Canva (text, pins, arrows, boxes) as vectors, taken straight from the PDF in Canva's drawing order, without the plan picture. Text is kept as letter shapes (exactly Canva's look, no fonts needed). Each part is tagged with the item(s) it belongs to, so the page can grey out or hide parts. One file for light and dark: dark mode recolours it. Loaded first.
- `maps/<floor>-full.webp`: the plan picture in full colour; only fetched when something on that floor is highlighted, and only shown inside the highlighted shapes.
- `maps/<floor>-dark.webp`, `maps/<floor>-full-dark.webp`: the same two plan pictures for dark mode (only downloaded by phones in dark mode). How dark: `"dark"` in `venues/eagxberlin-2026/config.json` (`floor` should match `--map-bg` in `style.css`); the label layer's dark colours are worked out the same way. In dark mode the printed meeting-point pins get a thin white outline (`pinOutline`, `pinOutlinePt`), so their pale needle shows on the dark floor.
- Solid grey/white boxes drawn in Canva over the plan (e.g. hiding closed areas) are painted into the plan layers (only the part that actually shows on the page), so they are muted and dimmed with the plan and fading labels never reveals what they cover. Boxes that don't actually show in the PDF are ignored.
- `venues/eagxberlin-2026/source/raster/<floor>.png` + `venues/eagxberlin-2026/source/raster/rasters.json`: high-res copies with pixel sizes, kept for the layout planner (not loaded by the page).
- `venues/eagxberlin-2026/import/overlay.generated.json`: raw import result.
- `data/overlay.json`: generated + overrides. **This is what the page reads.**
- `venues/eagxberlin-2026/import/import-report.md`, `venues/eagxberlin-2026/import/review/*.jpg`: for review.

## Data contract

For any other tool that wants to produce this map (the layout planner, a future editor):

1. The page reads **only** `data/overlay.json` plus the background files it names. Nothing in `venues/` or `scripts/`.
2. Format: [`schema/overlay.schema.json`](schema/overlay.schema.json), `schemaVersion: 1`. Unknown fields are ignored, so producers may add extras (`"source": "planner"`, `"pxPerMeter"`, …).
3. Coordinates are in each floor's own box (`width` × `height`); the background is stretched to fill it. PDF points, raster pixels, anything works, and floors may differ.
4. Backgrounds can be `.svg`, `.png`, `.webp` (or `.jpg`), per floor.
5. Floors, categories, labels, colours, icons and order all come from the data. Nothing venue-specific is in the code. A category whose items are all on one floor (or that sets `"floor"`) switches to that floor when selected.
6. Ids are opaque, stable strings (they end up in printed QR codes).
7. Shapes: `polygon` or `rect` only. Every item has a `pin` (the producer computes one if needed).
8. Optional extras the viewer understands: `floor.shortName` (tab label), `floor.color` (bar in the room list), `item.shapes` (several areas for one item, e.g. four nap rooms), `floor.view` (`[x, y, w, h]` start view), `category.link` (the word used after `?cat=` in links, e.g. `hungry`; the id works too), `category.chip: false` (searchable, no chip), `category.chipWith` (show this category on another one's chip, e.g. lifts on stairs) and `category.chipLabel` (that chip's text, e.g. `Stairs & lifts`), `category.cardList` (the card lists each item with its floor instead of a count), `item.icon` / `item.color` (an item's own icon and colour instead of its category's: marker, highlight, card), `item.order` (position in a `cardList` card), `category.oldLinks` (ids/words of categories merged into this one, so old `?cat=` links still work), `category.marker: false` (no extra marker on a selected item, because the plan prints its own pin; meeting points), `item.description`, `category.aliases` (extra search words for every item of the category, e.g. `WC`), `item.links` (`[{"label": "Directions", "url": "https://…"}]`: buttons on the item's card; https only), `item.connects` (stairs/lifts: ids of the other floors they go to; the card's "Goes to …" line, the stairs badges and *How to get here*; `[]` = no other floor).
   Layers (all optional; without them the page dims the whole background instead):
   - `floor.backgroundHighlight`: full-colour image, shown only inside highlighted shapes (so `background` can be muted);
   - `floor.labels`: the printed labels drawn on top. Best as an **SVG** (what the import writes), drawn into the map itself: inside its top-level `<g>`, each group is one of
     - `<g data-i="id1 id2">`: the printed label/pin/arrow of those items (full colour while one of them is selected, grey and faded while something else is),
     - `<g data-sel="id">`: printed only while that item (or its category) is selected, e.g. the Org fair boxes,
     - `<g class="chrome">`: title and legend, always faint unless *All labels* is on,
     - `<g>`: anything else (grey and faded while something is selected).
     Colours are classes, and the file's own `<style>` says what they become in grey (`.off …`) and in dark mode (`.dark …`); ids in the file must be unique across floors (the import prefixes them with the floor id). A picture (png/webp) also works: it then fades as a whole while something is selected;
   - `item.labelBoxes`: `[x, y, w, h]` boxes where an item's printed label/pin sits (tapping there selects the item; the import uses them to tag the SVG);
   - `floor.dark`: `{background, backgroundHighlight, labels}` dark-mode versions of those pictures (same size); each missing one falls back to the light picture. (`labels` only for a picture: an SVG recolours itself.)
9. **Any tool may regenerate `data/overlay.json` and `maps/` as long as `python3 scripts/validate.py` passes** (then run `python3 scripts/pages.py` for the link-preview pages).

Icon names available: `toilet food pin stairs bolt booth flask door lift stage info coat firstaid quiet registration` (anything else shows a dot).

## Hosting

Any static host works; the site is the repository root (`index.html`, plus an empty `.nojekyll`).

Current plan: **GitHub Pages**, repo public. Settings → Pages → *Deploy from a branch* → `main`, folder `/ (root)`. URL: `https://supernovaria.github.io/attendee-map/`.

### Link previews

`p/<item id>/index.html` (one per item) and `maps/<floor>-preview.jpg` are made by `python3 scripts/pages.py` (the import runs it). Each page is a copy of `index.html` with the item's own title, description and floor picture, which is what chat apps show for a pasted link. Settings, including the site's address, are `linkPreview` in `venues/eagxberlin-2026/config.json`. **If the site moves, change `siteUrl` there and run the script**, or the preview pictures point at the old address. **After editing `index.html`, run the script too**; `validate.py` fails until you do. Chat apps keep a preview for a while, so a changed title can take hours to show for a link that was already pasted.

If the repo goes private later, Cloudflare Pages can deploy from a private repo (the site itself stays public). **Moving host changes the URL and breaks printed QR codes**, so either settle the host before printing, or put the QR codes on a domain you control (e.g. a subdomain pointed at whichever host) so the host can change underneath.

## Known gaps

- Every room has an outline except *Outside Area 1:1s* (highlights as a pin). Outlines can be added or corrected with a `rect`/`polygon` via overrides; where two rooms share an open area, a divider line in `venues/eagxberlin-2026/config.json` (`roomShapes.dividers`) is usually the better fix, because the import then traces both rooms itself.
- No offline mode (deliberately: a stale cached map is worse than a slow one).
- English UI only (decided).
- Stages are extracted but switched off (`categories` in the overrides to turn on).
- Toilets inside the Nap Rooms wing (ground floor) are not coloured on the plan, so they're not in the Toilets category.
