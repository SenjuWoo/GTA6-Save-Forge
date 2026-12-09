# STATE: GTA 6 Save Forge

Version: 0.1.0 (src/gta6forge/__init__.py owns it; CHANGELOG, STATE and uabs-companion.json are checked by tests).

## Map

- `src/gta6forge/cli.py`: argparse, menu, doctor, guide, plan, dispatch, JSON/human output.
- `src/gta6forge/commands.py`: install / restore / capture / share / file / preview / make / catalog / show / presets.
- `src/gta6forge/sg.py`: Save Garage engine (private port + token), jobs, Xbox cloud flow, local save open.
- `src/gta6forge/preview.py`: headless Edge/Chrome over DevTools (built-in WebSocket client), Save Garage 3D viewer, contact sheet.
- `src/gta6forge/maker.py`: words/ids to outfit; `catalog.py`: garment catalogue + private wardrobe cache, state resolution.
- `src/gta6forge/presets/lucia-curated.json`: default preset. `knowledge/known-limits.json`, `knowledge/labels.json`: domain facts.
- `workspace/` (gitignored): user presets, previews, share, logs, cache (catalogue per Save Garage version, wardrobe.json private).

- Presentation: README hero, badges, turntable GIF, curated/make/menu/doctor shots in docs/presentation (real Save Garage 3D renders and real CLI text); presentation_check --kind tool PASS; live page checked in browser. Social preview image (docs/presentation/social-preview.png) must be uploaded in repo Settings > Social preview (no API).

## Done (evidence)

- Live Xbox cloud dry run through the forge: 4 story saves, all "already has this set" (the set installed by the predecessor tool); nothing sent.
- Headless preview: 10-outfit sheet in 125 s at High quality on the RTX GPU (ANGLE D3D11), front + back (kept locally in workspace/previews, not in the repo).
- `make` exercised against the real catalogue (2,704 Lucia garments) and wardrobe (259 owned): bandeau/sarong, Korean set, sequin blazer, hood-up hoodie, helmet+ponytail pairing.
- doctor --live green (Save Garage 1.56.0, engine, 3D models list).
- Unit suite: tests/run_tests.py (no Save Garage/browser/network needed).

## Gaps

- An outfit made by `make` and installed has not been loaded in game yet (states from the save's evidence; check-only proof).
- The machine lock for GPU runs (bundle TOOLS/machine_lock.py) is not taken; the browser is headless and never takes focus.
- Jason is not supported (Lucia only).
- Sequin blazer (#3), bandeau + sarong (#1) and the sarong on #7 were installed 9 Dec 2026; in-game confirmation came from the user that day ("all is good").

## NEXT ACTION

None open. Next ideas live in PLAN.md.
