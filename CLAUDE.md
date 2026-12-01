# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Notes for Claude (project context)

This repo (`eucviewer`) is the canonical, authoritative source for the EUC Planet Trip Viewer
and also serves it via GitHub Pages from `main` / root. It's fully client-side: HTML, CSS, JS,
no build step.

(Historical note: a sibling `darknessbot-trip-viewer` repo used to host these assets under
`web/` while a FastAPI server fronted them. That setup is retired; if you ever see references
to mirroring into that repo, ignore them.)

## Architecture at a glance

- `app.js` boots Leaflet, loads cached tracks (IndexedDB → localStorage fallback), renders the
  trip tree. Paths are relative (`static/...`) so it works both at `/` and in a subfolder
  (`/<repo-name>/`) under GitHub Pages.
- `parser-worker.js` is a Web Worker (uses `importScripts` for JSZip). Parses `.dbb`/`.csv`/`.gpx`/`.xlsx`
  off-thread and streams `progress` / `track` / `done` / `error` messages. SheetJS is lazy-loaded
  via `importScripts` only when the first `.xlsx` (direct or inside a `.dbb`) is encountered.
- `source-hints.js` + `euc-world-export.js` power the modal "Export your trips from euc.world".
  The modal hosts a draggable `javascript:` bookmarklet; clicking it inside a logged-in euc.world
  tab loads `euc-world-export.js`, which paginates `POST /webapi/userTours` and fetches
  `/xlsx/{key}` per tour, then triggers a `.dbb` download (store-mode ZIP, no external libs).
- `source-hints.js` + `dropbox-source.js` power the "Open trips from Dropbox" modal. The viewer
  is a Dropbox **Scoped App (App Folder)** — read access is limited to `Apps/EUC Planet/`.
  OAuth uses **PKCE** (no client secret), token in localStorage, redirect back to the same
  page URL with `?code=...`. Once connected, `list_folder` enumerates the `/trips` subfolder,
  the user clicks "Load N trips" and the modal downloads every file, bundles them via JSZip
  (STORE mode) into a single synthetic `.dbb`, and hands it to `window.eucViewerLoadFile` so
  it flows through the normal `handleFile` parse + recents pipeline. The Dropbox app needs
  these redirect URIs registered in the App Console: `https://eucviewer.ried.no/` and any
  local-dev origins (e.g. `http://localhost:8000/`).
- `wheel-identity.js` is the one place a wheel is named, keyed and folded, loaded by
  `index.html` and `analytics.html` before their own script. `labelOfWheel` (brand inside the
  model is not doubled; falls back to BLE name, then `Wheel <mac>`), `groupKey` (what the
  viewer puts in `?wheel=` and Forensics matches, so it must never differ between pages),
  `bucketKey` (the whole identity, which is what makes folding possible) and
  `foldWheelIdentities`. The fold exists because EUC Planet writes the identity as fully as
  it knows it at the time: most trips carry brand + model + MAC, some carry only the BLE name
  ("Adventure-E0000298"). Identities sharing a serial or MAC are one wheel; one carrying
  neither joins the wheel of that name only when exactly one wheel answers to it, and the
  fullest identity names the merged group. Before this, one wheel listed as three.
- `units.js` is the one place units are decided and converted, loaded by `index.html`,
  `inspector.html`, `analytics.html` and `video.html` before their own script; they read
  `window.EucUnits.UNITS`. Three switches in the cogwheel, the same three eucstats.ried.no has,
  each independent: distance (`km` / `mi`, also speed), temperature (`°C` / `°F`) and altitude
  (`m` / `ft`). Every quantity has its own flag (`miles`, `fahrenheit`, `feet`) and nothing may
  branch on one "imperial" boolean or derive one flag from another. A choice is written
  `<distance>-<temperature>-<altitude>` (`km-c-m`, `mi-c-m`, `mi-f-ft`); the two-part form
  (`mi-f`, altitude went with °F) and the names `metric` / `imperial` / `road` are still read.
  Timezone defaults: US, its territories and Liberia `mi-f-ft`; UK, Crown Dependencies and
  Myanmar `mi-c-m`; everything else `km-c-m`. Resolution
  order: `?units=`, the `euc_units` cookie, the `eucviewer-units` localStorage key, then the
  timezone (never the browser language). The cookie is set on `ried.no` so a choice made here
  follows the rider to eucstats and back; its name and values must match eucstats
  `web/public.py`. Climb rate is `m/km` unless both halves are imperial (`ft/mi`); use
  `UNITS.climb` / `UNITS.climbUnit`, never a hand-rolled factor.
- `i18n.js` is the one place the language is decided and a string looked up, loaded after
  `units.js`. The English text is the key: `i18n("Open trips")`, `i18n("{n} trips", { n })`,
  with `const i18n = window.EucI18n.t;` at the top of each script (`t` is taken by loop
  variables). The first argument must be one plain double-quoted literal, or
  `tools/i18n_extract.py` cannot see it. Static markup is marked instead: `data-i18n` (text),
  `data-i18n-html` (markup), `data-i18n-attrs="title aria-label"`. The 31 languages are the
  ones the EUC Planet app ships plus `en-GB`, the same list eucstats has; the source strings
  are American English and `en-GB.js` only respells them; each has `static/i18n/<code>.js` and only the one in use is
  fetched (a parser-blocking `document.write`, so it is in before `app.js` runs). Resolution
  order: `?lang=`, the `euc_lang` cookie shared with eucstats, the `eucviewer-lang`
  localStorage key, then `navigator.languages`. All four pages are translated (map, inspector,
  Forensics, video studio); the map page and the inspector have the picker. Names stay English everywhere:
  EUC Planet, Trip Viewer, Trips Explorer, Forensics, Overlay Studio. Unit symbols stay Latin
  in every dictionary, because Forensics converts units inside its already translated static
  copy by finding `km/h`, `°C`, `Wh/km` and the like (the checker enforces it). After adding or changing a
  string: run `python tools/i18n_extract.py` (rewrites `static/i18n/keys.json` and checks
  every dictionary for missing keys, placeholders and tags), add the key to all dictionaries,
  and bump `DICT_VERSION` in `i18n.js` along with its `?v=`. Menu names of other apps (DarknessBot, euc.world) stay English
  inside `<strong>` in every dictionary: we cannot know their translations. EUC Planet labels
  use the app's own string for that language. Dates follow the language picked: every `Intl.DateTimeFormat` takes
  `EucI18n.dateLocale`, never `undefined`. `node tools/parity_check.js` holds the languages,
  their names, the browser-tag mapping, unit codes, timezone defaults and cookies to
  `tools/parity_rules.json`, a copy of eucstats `tests/parity_rules.json`; change it only
  together with eucstats and the app. Counts: ru, uk, pl, cs, sk and ro may add `"<key>|one"`, `"<key>|few"` or `"<key>|many"` entries
  next to a key with `{n}`; `pluralForm()` in i18n.js picks one by the eucstats rule, call sites
  stay `n === 1 ? singular : plural`, and the checker allows the forms only in those six. Strings that are compared or
  parsed (Dropbox error text matched by regex, names written into exports) stay raw.
- `inspector.html` + `inspector.js` is a standalone page. It reads the `?i=<index>` query param,
  fetches tracks from IndexedDB (store `eucplanet-trip-viewer/currentSession` key `"tracks"`),
  falls back to `localStorage["dbb_tracks"]`, then drives a MapLibre terrain map + 5 canvas
  charts + SVG dashboard + playback loop. `?compare=1` (the trip menu's "Compare with…") opens
  the compare picker on load and leaves the ride paused.
- `analytics.html` + `analytics.js` is the whole-history analysis page ("Analyze history" in the
  trip-panel footer). Loads tracks the same way the inspector does, computes per-trip metrics
  (estimated range from battery delta, Wh/km, avg speed/current, internal-resistance proxy from
  the V~I sag slope, temp rise), groups them into bins (calendar month/quarter/year or cumulative
  km/hours), and renders hand-drawn canvas trend/scatter charts. Optional ambient temperature
  comes from the Open-Meteo archive API (free, no key, CORS) — one request per 0.1°-rounded
  location cluster at daily resolution, cached in the `weatherCache` IDB store. Range can be
  temperature-normalized to 20 °C via a Theil–Sen fit of range vs ambient.

- First visit: the start screen shows a "Try it" card (`#demo-files`) that loads
  `static/demo/demo.dbb`, 35 made-up Barcelona rides made by `tools/demo/simulate.py`. It shows
  only while localStorage is empty (apart from the demo's own flag) and no `euc_units`/`euc_lang`
  cookie exists, so any setting, upload, Dropbox link or opening the cogwheel (`eucviewer-seen`)
  retires it for good. It fades in 6 s after load, and not while the file picker or a source
  dialog is open; cancelling either is not using the viewer, so it comes once they close. The demo never goes into recents; `eucviewer-demo`
  marks a demo session so its cached tracks do not count as use. `start-bg.js` draws the faint
  moving dot grid behind the start screen, 2.5 s after load, paused while hidden.

## Storage keys (must match between app.js and inspector.js)

- IndexedDB database: `eucplanet-trip-viewer` (version 3)
  - object store `recentFiles` (keyPath `id`) — up to 5 recent uploads with full `tracks` array
  - object store `currentSession` (no keyPath; key `"tracks"`) — the most recently displayed
    `allTracks` array. **This is what the inspector reads.**
  - object store `weatherCache` (no keyPath; key `"{lat}|{lon}"` rounded to 0.1°) — value
    `{ days: { "YYYY-MM-DD": { mean, max } }, fetchedAt }`, daily temps from Open-Meteo.
    The v3 upgrade block exists in **both** `app.js openRecentDb()` and `analytics.js openDb()`
    (whichever page opens first creates the store) — keep them identical.
- localStorage `dbb_tracks` — same data, but silently dropped when it exceeds the browser quota
  for large multi-file datasets. IndexedDB is the reliable path.

## Why the inspector needs IndexedDB

For users with many trips, `JSON.stringify(allTracks)` exceeds the ~5 MB localStorage limit
and `setItem` throws. `app.js` catches silently. If the inspector only reads `localStorage`, it
shows **"Trip not found"**. Always read IndexedDB first in the inspector.

## Track schema (stable)

```
{
  name, date, dateStart, dateEnd,
  points:     [[lat, lon, speed, alt, volt, temp, battery, pwm, current, power, gpsSpeed,
                torque, phaseCurrent], ...],
  timeseries: [[sec, speed, voltage, temp, battery, altitude, lat, lon, mileageKm,
                pwm, current, power, gpsSpeed, gForce, gForceX, gForceY,
                torque, phaseCurrent], ...],  // downsampled to <= 500
  stats:      { points, rows, distanceKm, maxSpeed, avgSpeed, maxAlt, minAlt, maxVoltage, minVoltage, maxTemp }
}
```

Columns are **append-only** — legacy cached tracks lack the trailing fields, so
every reader guards for `undefined`. `gpsSpeed` (timeseries 12 / points 10) and
the three `gForce*` columns (timeseries 13-15) come from newer EUC Planet
exports; a value of `0` for `gForce` means "no IMU sample for that row".
`torque` (Nm, signed) and `phaseCurrent` (A, signed) at timeseries 16-17 come
from EUC Planet 0.19+ (resolved by CSV header name, never fixed index). A wheel
that doesn't report one logs a constant `0`, so an **all-zero column is treated
as absent** (shown nothing, not a flat 0). The inspector's derived "…avg" spare
columns therefore live at 18-21, not 16-19. Both are also appended to `points`
(11-12) so the viewer + inspector map traces can colour by them (palette-aware,
bipolar like Current); the `_pointFromRow` split/combine mapper carries them,
and the trace-colour option is disabled when the column is absent. `trackToCSV`
now writes a **full** telemetry row
(PWM/Current/Power/mileage/GPS speed/G-Force/Torque/Phase current all included),
so a `.csv` export or Dropbox re-sync round-trips losslessly; columns resolve by
header name, and legacy 16-col tracks emit "" for the trailing ones.

Index `i` in `inspector.html?i=<i>` is the position in `allTracks` *after* sorting (newest
first, by `dateStart` / `date`). The inspector trusts this order — any change to sort logic in
`app.js` must be mirrored in how tracks are saved.

## Local development

It's all static — any HTTP server works. A `serve.cmd` is checked in for convenience:

```
serve.cmd                 # launches: python -m http.server 8000  → http://localhost:8000/
```

Worker + IndexedDB require `http(s)://`, not `file://`.

## CDN libraries (pinned versions)

- Leaflet 1.9.4 (main map)
- MapLibre GL 4.7.1 (inspector 3D map + terrain)
- JSZip 3.10.1 (loaded inside `parser-worker.js` via `importScripts`)
- SheetJS (xlsx) 0.18.5 (lazy-loaded in `parser-worker.js` only on first `.xlsx` parse)
- AWS terrarium DEM tiles for elevation: `s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png`

## Deploy

Just commit & push. GitHub Pages serves from `main` / root.
There is no build step. Bump the `?v=` query on linked JS/CSS in the HTML files when making
cache-visible changes. The footer version badge is driven by `document.lastModified`, so the
displayed date updates automatically on each deploy — no manual version bump needed for it.

## Things that tripped me before

- The inspector used to reference the FastAPI route `/trip?i=...`. In static mode it must be
  `inspector.html?i=...` (relative), and the button is in `app.js` → `buildTripItem()`.
- Web Worker `new Worker("static/js/parser-worker.js")` needs http(s), not `file://`.
- MapLibre terrain: DEM source uses `encoding: "terrarium"` and `maxzoom: 15`.
- The wheel and the custom name ride out in the CSV/XLSX **Extra** column, one `key=value` per
  row, which assumed every trip has more rows than it has metadata. Very short trips do not, so
  `packExtraPairs()` joins the leftovers into the last cell with `" | "` and the worker's
  `extraEvents()` splits them back, only when every piece matches `^(wheel|trip)\.[a-z]+\s*=`,
  so a recorder's value containing a pipe is left alone. `clean()` strips `|` from what we write.
- The EUC Planet app keeps its own copy of every trip it recorded and re-uploads it on its next
  sync, which undoes an archive. A file in `/trips` with a twin in `/trips/archive` is therefore
  tagged `returned` ("Back from the app"): kept out of Load all, given its own Archive button,
  included in Synchronize. A copy identical to its twin (`content_hash`) is **deleted**, not
  moved, or autorename would leave a `(1)` behind on every sweep. This is a mop, not a cure:
  only deleting the trip in the app stops it coming back.

## Don't forget

- The user prefers local testing for non-trivial features before any deploy.
