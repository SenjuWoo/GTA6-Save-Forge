# STATE: GTA 6 Save Forge

Version: 0.2.0 (src/gta6forge/__init__.py owns it; CHANGELOG, STATE and uabs-companion.json are checked by tests).

## Map

- `src/gta6forge/cli.py`: argparse, categorized menu, doctor, categorized guide, plan, capabilities, JSON/human dispatch.
- `src/gta6forge/commands.py`: outfits & wardrobe (Lucia & Jason `install` / `restore` / `capture` / `share` / `file` / `preview` / `make` / `catalog` / `outfits-builtin` / `show` / `presets`).
- `src/gta6forge/looks.py`: 1,306 NPC playermodel swaps (`charLooks`), 35 body sliders, auto look-backups, `npcDress`, `mmChar` raw glitches & `PlayerPed` swaps, `salon` (`barber`, `storyHair`, `tattoos`, `nails`).
- `src/gta6forge/saveops.py`: 7-category `capabilities` map, `What You Get / What to Expect` patch envelope, `inspect`, `money`, `weapons`, `items`, `garage`, `world`, `teleport`, `completion`, `raw`, atomic `patch`, `api` passthrough.
- `src/gta6forge/sg.py`: Save Garage 1.60.0 engine client (private port + token), jobs, Xbox cloud flow, local save open, `body_sliders`, `teleport_spots`, `inspect_save`, generic `request`.
- `src/gta6forge/preview.py`: headless Edge/Chrome over DevTools, Save Garage 3D viewer (Lucia & Jason outfits, single garments, vehicles, weapons), contact sheet.
- `src/gta6forge/maker.py`: words/ids to outfit (Lucia + Jason, variants); `catalog.py`: 5,440 garments + built-in/modded outfits + dual-character wardrobe cache.
- `src/gta6forge/presets/lucia-curated.json`: default Lucia preset. `knowledge/known-limits.json` (v2), `knowledge/labels.json`: domain facts.
- `workspace/` (gitignored): presets, look-backups, previews, share, logs, cache.

## Done (evidence)

- `python tests/run_tests.py`: 42/42 tests pass (dual-character presets/share codes, Jason nudist/maker, NSFW search, looks/35 sliders/backups/mmChar/salon, saveops dry-run envelope, categorized guide/capabilities/plan, release & privacy checks).
- `gta6forge doctor --live --json`: all checks green against Save Garage 1.60.0 (35 body sliders, 114 teleport spots, 5,440 garments, 7,045 items, 3D models grant URL).
- `gta6forge capabilities --live`: 7 categories with live counts (`bodySliders=35`, `teleportSpots=114`, `charLooks=1306`, `garments=5440`, `builtinOutfits=52`, `items=7045`, `moddedLooks=44`).
- Live read-only / `--dry-run` checks passed: `looks list`, `looks sliders`, `catalog --who jason`, `catalog --who lucia --nsfw`, `outfits-builtin --who jason`, `make "nudist" --who jason --no-preview`, `inspect`, `looks apply --who lucia --preset mandy --slider chest-volume=0.6 --dry-run`.
- `gta6forge preview --only 1`: rendered HD front+back sheet on RTX 4080 SUPER in 34s (`problems: []`) after fixing grant-aware `assets3d/g/<grant>/manifest.json` boot detection.
- `Install.ps1`: refreshed PATH launcher and installed updated `gta6-save-forge` skill to `.claude` and `.agents`.

## Gaps

- Unconfirmed `charLooks` presets, `mmChar` `PlayerPed` swaps, and `make` outfits have not been loaded on Xbox console yet (surfaced via `whatYouGet.evidence`).
- Ready to tag/push/release `v0.2.0` on request.

## NEXT ACTION

None open (v0.2.0 committed locally; push and publish GitHub release when requested).
