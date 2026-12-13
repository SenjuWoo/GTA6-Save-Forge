# STATE: GTA 6 Save Forge

Version: 0.8.0 (src/gta6forge/__init__.py owns it; CHANGELOG, STATE and uabs-companion.json are checked by tests).

## Map

- `src/gta6forge/cli.py`: argparse, categorized menu, doctor, categorized guide, plan, capabilities, JSON/human dispatch.
- `src/gta6forge/commands.py`: outfits & wardrobe (Lucia & Jason `install` / `restore` / `capture` / `share` / `file` / `preview` / `make` / `catalog` / `outfits-builtin` / `show` / `presets`).
- `src/gta6forge/looks.py`: 1,306 NPC playermodel swaps (`charLooks`), 35 body sliders, auto look-backups, `npcDress`, `mmChar` raw glitches & `PlayerPed` swaps, `salon` (`barber`, `storyHair`, `tattoos`, `nails`).
- `src/gta6forge/saveops.py`: 7-category `capabilities` map, `What You Get / What to Expect` patch envelope, `inspect`, `money`, `weapons`, `items`, `garage`, `world`, `teleport`, `completion`, `raw`, atomic `patch`, `api` passthrough.
- `src/gta6forge/sg.py`: Save Garage 1.60.0 engine client (private port + token), jobs, Xbox cloud flow, local save open, `body_sliders`, `teleport_spots`, `inspect_save`, generic `request`, `resolve_saves` (slot or in-game save name).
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

## Releases

- **v0.2.0** — tag `a65daa6` (2026-12-13T01:17Z), https://github.com/SenjuWoo/GTA6-Save-Forge/releases/tag/v0.2.0 (published 01:19:04Z). CI and release workflow green. `.github/workflows/release.yml` builds the assets on a clean windows-latest checkout and uploads them with `--clobber`, so published files differ from local `dist/` only by CRLF in the four launcher scripts. Published SHA256SUMS: zip `8ad147d1…a0a2`, whl `8f01f169…ae24`, tar.gz `c5b9a3a8…767b`.
- **v0.2.1** — tag `2d344e6` (2026-12-13T01:33Z), https://github.com/SenjuWoo/GTA6-Save-Forge/releases/tag/v0.2.1. Count corrections (35 sliders, 52 built-in game outfits + 44 modded/costume looks, README anchor) built and published by the same tag workflow. Published SHA256SUMS: zip `bd9f9c58…e1fd`, whl `4fc301b5…912d`, tar.gz `ad927931…2877`; `sha256sum -c` verified against the downloaded assets. v0.2.0 release notes were also corrected to the same numbers.
- **v0.2.2** — tag `18fc117`, https://github.com/SenjuWoo/GTA6-Save-Forge/releases/tag/v0.2.2. `gta6forge saves` lists cloud saves by in-game name; `--saves`/`--save` accept the name or a unique fragment (manual save beats its autosave); results show the name. 47/47 tests, CI + release workflow green, published zip verified.
- **v0.2.3** — tag `a650a26`, https://github.com/SenjuWoo/GTA6-Save-Forge/releases/tag/v0.2.3. `looks apply` writes face/hair/body by default (the look's own outfit can hang the wardrobe; console-verified), explicit reload note, `known-limits.json` records both. 47/47 tests, CI + release workflow green, published zip verified.
- **v0.2.4** — tag `28ef76e`, https://github.com/SenjuWoo/GTA6-Save-Forge/releases/tag/v0.2.4. `looks apply --clean` resets to the character's own look first; generated looks warn that a saved outfit in game can put the character's own head back. 48/48 tests, CI + release workflow green, published zip verified.
- **v0.2.5** — tag `809c58b`, https://github.com/SenjuWoo/GTA6-Save-Forge/releases/tag/v0.2.5. `looks apply --body thicc|thicc-belly|slim|max` expands named body shapes into the game's own slider kits (1.0 is the ceiling; higher values snap). 49/49 tests, CI + release workflow green, published zip verified.
- **v0.2.6** — tag `524650b`, https://github.com/SenjuWoo/GTA6-Save-Forge/releases/tag/v0.2.6. `--body-scale 0.1..1.0` dials a named shape down until the game's clothes stop stretching (console-verified at full `thicc`: shorts sit under a maxed butt). 49/49 tests, CI + release workflow green, published zip verified.
- **v0.2.7** — tag `89b1fc9`, https://github.com/SenjuWoo/GTA6-Save-Forge/releases/tag/v0.2.7. A `--slider` that overrides a `--body` preset is listed once; the later value still wins. 49/49 tests, CI + release workflow green, published zip verified.
- **v0.2.8** — tag `1983bdc`, https://github.com/SenjuWoo/GTA6-Save-Forge/releases/tag/v0.2.8. `thicc` and `thicc-belly` retuned from console feedback: chest 0.7/0.7/0.6, butt weight 0.3 with shape 0.7, thighs 0.6/0.7, hips own, belly 1.0 in the belly variant. `max` keeps the extreme. 49/49 tests, CI + release workflow green, published zip verified.
- **v0.2.9** — tag `fc73c66`, https://github.com/SenjuWoo/GTA6-Save-Forge/releases/tag/v0.2.9. Slider values exactly between two of the game's steps now take the higher step (`muscle-butt=0.5` -> 0.6 instead of 0.4). 50/50 tests, CI + release workflow green, published zip verified.
- **v0.3.0** — tag `v0.3.0` on `faadc8a`: `thicc` locked to the console-tuned shape (chest 0.9/0.4/1.0/−0.2, butt 0.3/0.4/0.6, thighs 0.3/0.3/0.8).
- **v0.3.1** — `a306ad3`: upper thighs narrowed (width/weight 0.2, muscle 0.8) for the pelvic gap; chest eased to 0.8/0.3/−0.1.
- **v0.3.2** — `90742e2`: chest lift 0.3 (1.0 read artificial).
- **v0.3.3** — `56a95eb`: preset records the real lift/height steps (0.2 / 0.0).
- **v0.4.0** — folded into v0.5.0 (same tree, no separate tag): finished `thicc` (chest 1.0/0.5/0.6/−0.2, butt 0.3/0.4/0.6, hips 0.2, thighs 0.1/0.0/0.2, calves 0.2/0.2).
- **v0.5.0** — `f7924a8`: `--fat 0..3` shifts the four mass sliders by 0.2 per level away from the tuned level 2, so a lean character still gets the big chest/butt.
- **v0.6.0** — `1da2d74`: `looks closet --preset <id>` lists a look's own pieces; `looks dress --preset <id>` wears them; Jason accepts female looks with the same presets. All releases above: 50/50 tests, CI + release green, published zip verified.

## Now (2026-12-13)

- Console saves under test: the game loads the **newest manual save** — it moved from `SARC0000` to `SARC0001` when a new save was made, and writes to the old slot never showed. Always read `gta6forge saves` first and target the newest slot plus its autosave.
- Lucia is parked on the **Andrea** look (`face,hair,body`) with the `thicc` sliders at fat 2 — the preferred resting state, written to `SARC0001` and `SARC0015`.
- Look ranking after testing with salon hair/make-up: **1 Andrea, 2 Mandy, 3 Vicky** — recorded in `docs/FINDINGS.md`.
- Lucia's own 11 saved-outfit slots were restored byte-identically after an install overwrote two of them (`e251a9c6`, `fd375f91`) — use `outfitEditor` with `allowUnwritten` + `acknowledgeUnverified` for that kind of restore; `restore --yes` only undoes the *last* send.
- `mmChar` PlayerPed swaps are written correctly but ignored by the game on load (test 5 fail). NPC-only garments are refused (`save_npc_only`) — `looks closet` can list them, not wear them.
- Open: the user is picking a hairstyle (96 barber styles, `salon barber --style <id> --colour <id>`), returning with one.

## Gaps

- Console-verified so far: `make` outfit + `install` (test 1, pass), charLooks face/hair/body with wardrobe use (test 2, pass), generated nudist look face/hair (test 3, pass-partly: outfit excluded so not nude; saved outfits revert the head, single pieces do not).
- Still unconfirmed on console: body sliders, and `mmChar` `PlayerPed` swaps (surfaced via `whatYouGet.evidence`).

## NEXT ACTION

None open. Next release: bump `src/gta6forge/__init__.py`, add a CHANGELOG section, run `python tests/run_tests.py`, push `main`, then push the `v*` tag and let `.github/workflows/release.yml` publish.
