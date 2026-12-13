# PLAN: GTA 6 Save Forge 0.2.0

| ID | Task | Status | Depends on | Verify | Evidence |
|---|---|---|---|---|---|
| P1 | Verify Save Garage 1.60.0 contracts | complete | - | `cmd:python -c "import sys; sys.path.insert(0, 'src'); from gta6forge import sg; print(sg.version(sg.find_home()))"` | Save Garage 1.60.0 verified live (`/api/state`, `/api/slot`, `/api/world`, `/api/items`, `/api/charlooks/now`, `/api/garage`, `/api/completion`, `/api/trophies`, `/api/mymods/char`, `/api/story-hair`) |
| P2 | Bump version to 0.2.0 & update known-limits.json v2 | complete | P1 | `file:src/gta6forge/knowledge/known-limits.json` | `__version__ = '0.2.0'`, Lucia & Jason base layers, Jason slots, NSFW hashes, playermodel/physique notes |
| P3 | Extend `sg.py` engine client | complete | P1 | `file:src/gta6forge/sg.py` | Added `Engine.request`, `character_outfits`, `body_sliders` (35), `teleport_spots` (114), `inspect_save` |
| P4 | Dual-character `presets.py`, `catalog.py`, `maker.py` | complete | P2, P3 | `cmd:python tests/run_tests.py` | 42/42 tests pass (`Jason` presets/share codes, `nsfw`, `outfits-builtin`, `make --variants`) |
| P5 | Create `looks.py` (playermodels, 35 sliders, `npcDress`, `mmChar`, `salon`) | complete | P3 | `cmd:.\gta6forge.cmd looks list --who lucia --category confirmed` | 1,306 looks + 35 sliders + `looks apply --dry-run` verified live |
| P6 | Create `saveops.py` (7 categories, `What You Get` envelope, all subsystems) | complete | P3, P5 | `cmd:.\gta6forge.cmd capabilities --live` | 7 categories + live counts (`garments=5440`, `items=7045`, `charLooks=1306`, `bodySliders=35`, `teleportSpots=114`) verified |
| P7 | Extend `preview.py` for Jason outfits, garments, vehicles, weapons | complete | P3 | `cmd:.\gta6forge.cmd preview --only 1` | Rendered HD front+back sheet on RTX 4080 SUPER in 34s (Save Garage 1.60.0 grant manifest fix) |
| P8 | Update `commands.py` and `cli.py` (categorized menu, guide, plan, doctor) | complete | P4, P5, P6, P7 | `cmd:.\gta6forge.cmd doctor --live --json` | All checks OK (Save Garage 1.60.0, 3D assets, 5,440 garments, 7,045 items, 35 sliders, 114 spots) |
| P9 | Update `SKILL.md`, `README.md`, docs, and `tests/test_forge.py` | complete | P8 | `cmd:python tests/run_tests.py` | 42/42 tests pass including `test_no_private_details_tracked` and `test_version_mirrors` |
| P10 | Run live checks, `Install.ps1`, and commit | complete | P9 | `cmd:powershell -ExecutionPolicy Bypass -File .\Install.ps1` | 42/42 tests pass, PATH launcher & agent skills installed to `.claude` and `.agents` |

## Decisions
- Organize all commands, `capabilities`, `guide`, `menu`, `README.md`, and `SKILL.md` into 7 clear categories so users and AI agents immediately see what exists and what to expect.
- Support both `charLooks` (console-confirmed NPC look swap) and `mmChar` (`PlayerPed` model swap / raw kit glitches), with auto-backups to `workspace/look-backups/` before `charLooks` writes.
- Every mutating operation defaults to clear `--dry-run` / `--file` / `--cloud` safety: never upload to Xbox cloud without `--yes` (or interactive prompt).

## Assumptions
- Save Garage 1.60.0 remains installed and closed when running `gta6forge` engine commands.
- Headless Edge/Chrome remains available for 3D previews.

## Risks
- `mmChar` direct `PlayerPed` swap and unconfirmed generated NPC looks are marked `experimental-untested` by Save Garage; surfaced clearly in `whatYouGet.evidence` and `expect`.
