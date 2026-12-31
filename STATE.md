# STATE: GTA 6 Save Forge

Latest change, 0.13.2 (2026-12-31): see the top of `CHANGELOG.md`; evidence in `QUALITY.md`. The open rows of the audit of that day are in the bundle's `PLAN.md` (T01).

Version: 0.13.2 (src/gta6forge/__init__.py owns it; tests check this line and the CHANGELOG section).

Map, contract and release steps: `AGENTS.md`. History: `CHANGELOG.md` and `gh release list`.

## Last known good

- Published: v0.13.2 on `d6ea84b` (`ci` run 52897920725, `CodeQL` 52897920753 and release run 52898156517 green, alerts 0, win64
  zip sha256 `1a1e6b6c2847e1a96589a5dc08e7cce83159a6ae77d883bb724b980c9f1b3b1c` matches SHA256SUMS, installed here, `doctor`
  all OK). Rollback: v0.13.1.
- Before it: v0.13.1 on `7266f4e` (`ci` run 52627495848 and `CodeQL` 52627495785 green, release run 52627967276, alerts
  0, assets match the release digests, win64 zip sha256 `5a2f42f69adea44c64311bcfaa58d81832b81d87d12d3eaa9e32ffadc99c5d43`,
  installed here, `doctor` all OK). Rollback: v0.13.0 on `fb3701f`.
- Save Garage 1.70.0 checked on its checksum-verified Windows zip (sha256 30f34322...): `doctor --live` all OK (5445
  garments, 52 outfits, 7045 items, 35 sliders), 708 looks for Lucia and 904 for Jason. On a copy of `SARC0015` its output
  equals 1.69.1's for `reset-sliders`, `money set --kind bank`, `world set --health full`, `npc-wear` (Jason, gold chain),
  `apply --preset hitman`, `apply --preset mandy --no-hand-mark`, `dress --preset annabelle --as-outfit` and, from her
  own look, `--body thicc`. It differs, only in look records and render cache,
  for the Andrea, Vicki, `cm_k13` and `ped_5238feaf` looks, `headswap --skin own`, `looks eyes`, `file` and an outfit put
  on over another. The looks read back under their own names; from Lucia's own look, three outfits and `looks restore` gave
  every look record back. Its new Velocity service stands behind GarlicSaves; the engine's Xbox cloud code never names it.
- Save Garage 1.69.1 checked on its checksum-verified Windows zip (sha256 3f631c61...): `doctor --live` all OK (5445
  garments, 52 outfits, 7045 items, 35 sliders), 1535 looks (105 of them the players' library). On a copy of `SARC0015` its output
  equals 1.68.0's for `looks apply --preset andrea`, `--body thicc`, `reset-sliders`, `file`, `money set --kind bank` and
  `world set --health full`; both Vicki edits differ (her skin and tattoo order, 1.69.0 release notes). `cm_k13` was
  applied and read back, dressed with `--as-outfit` and restored: the worn records equal the ones before. Three outfits
  one after another (`annabelle`, `cm_k13`, `hotel_widow`): each replaced the one before, and `looks restore` then gave
  every look record of the start back.
- What `--as-outfit` puts on is remembered per save in `look-backups/<who>-put-on.json`: Save Garage can't tell such
  pieces from the character's own clothes, so without it a second outfit would stack on the first and the dressed
  state would replace the kept own look. 666 of the 1055 outfits hold pieces without a slot, which Save Garage's own
  'hashes' list would leave on; hence the mmChar 'drop' in the same edit.
- **Comparing two versions: put `{"autoUpdate": false}` in `config.json` of each `SAVEGARAGE_DATA` first** and read
  `VERSION` in `engine/app.py` before and after. Any command that starts the engine lets it update its own folder, and
  the "old" copy then writes as the new version.
- Save Garage 1.68.0 was checked with `SAVEGARAGE_HOME` on its checksum-verified Windows zip (sha256 863a24c9...) and a
  separate `SAVEGARAGE_DATA`: `doctor --live` all OK (5445 garments, 52 outfits, 7045 items, 35 sliders). On a copy of
  `SARC0015` its output is byte-identical to 1.64.0's for `looks apply --preset andrea`, `headswap vicki --skin own`,
  `reset-sliders`, `file` (default preset), `money set --kind bank` and `world set --health full`. `looks eyes` and
  `looks npc-wear` were written to copies and read back. A mixed patch on a save without free render slots stops
  `part_not_applied` and writes nothing. The garage, story hair and salon writes were not compared.
- The installed app is 1.64.0 and updates itself on its next start; until then the newer options and stash edits stop
  with `save_garage_too_old`.

## NEXT ACTION

Console tests from the user, in this order (newest slot plus its
autosave, `gta6forge saves` first, Load Game after each send):
1. `looks headswap --who lucia --preset vicki` (face,hair,body): expect no head/body seam.
2. `looks headswap --who lucia --preset vicki --skin own`: Vicki's head on Lucia's own skin; note any tone step.
3. `looks reset-sliders --who lucia`, then `looks apply --body thicc --fat 2` back.
4. `make "<skirt>, <sarong>" --layer --save`, `install --preset my-outfits --layer`: does the game show the outfit?
5. `looks dress --preset vicki --wear` over the Vicki look: do NPC-only pieces draw?
6. `looks apply --who lucia --preset cm_k13`, then `looks dress --who lucia --preset cm_k13 --as-outfit` (Save Garage
   1.69.0): does her body change with the look, and do the clothes show?
7. `looks eyes --colour blue` and `looks npc-wear --piece "roxy gold"` (eyes: Save Garage 1.70.0; both need a free render
   slot: put Lucia back on her own look first, or test `--who jason --piece "gold chain"`): do they show?
Record pass/fail in `docs/FINDINGS.md` (move lines out of "Not yet console-tested") and `known-limits.json`.

## 0.10.0 evidence (2026-12-18, Save Garage 1.64.0 installed)

- Every new edit shape passed the engine's own validators in-process (`charlooks._choice`, `npcdress._norm`,
  `outfiteditor._norm`).
- On a copy of `SARC0015` (workspace/engine-check, gitignored) the real engine wrote and read back: `headswap vicki`
  -> `now: vicki` (16 shape kits), `--skin own` -> `vicki` (13), `--redraw` -> `vicki` (render cache grew),
  `reset-sliders` -> 0 shape kits, `dress --preset vicki --wear` -> still `andrea`, no error.
- Own-look copy: `looks restore` on its own look, then `headswap`, kept `lucia-latest.json`; `looks restore` from it
  gave a file byte-identical (sha256) to the pre-swap one. Test copies were removed from `workspace/look-backups`.
- `install --dry-run --saves SARC0001` (read-only cloud download): a skirt+sarong outfit without `--layer` is refused
  `slot_clash` by `/api/outfit-editor/check`; with the layered flag it passes. Fishnets + thong pass either way (the
  engine's own 1.57.0 exception).
- Online (2026-12-18): 1.64.0 is the latest Save Garage; no console confirmation of any 1.63-1.64 look option found.
  Save Garage GitHub #552 (complexion overlays live in the model; auto-continue draws limbs see-through until Load
  Game), #563 (one PS5: Vicki redraw showed no change), #533 (Xbox Nicole swap did nothing on 1.37.0, open).

## Now (2026-12-13)

- Console saves under test: the game loads the **newest manual save** — it moved from `SARC0000` to `SARC0001` when a new save was made, and writes to the old slot never showed. Always read `gta6forge saves` first and target the newest slot plus its autosave.
- Lucia is parked on the **Andrea** look (`face,hair,body`) with the `thicc` sliders at fat 2 — the preferred resting state, written to `SARC0001` and `SARC0015`.
- Look ranking after testing with salon hair/make-up: **1 Andrea, 2 Mandy, 3 Vicky** — recorded in `docs/FINDINGS.md`.
- Lucia's own 11 saved-outfit slots were restored byte-identically after an install overwrote two of them (`e251a9c6`, `fd375f91`) — use `outfitEditor` with `allowUnwritten` + `acknowledgeUnverified` for that kind of restore; `restore --yes` only undoes the *last* send.
- `mmChar` PlayerPed swaps are written correctly but ignored by the game on load (test 5 fail). NPC-only garments are refused (`save_npc_only`) by default; 0.10.0 adds `looks dress --force/--wear` (Save Garage 1.63.1/1.64.0), not console-tested.
- Open: the user is picking a hairstyle (96 barber styles, `salon barber --style <id> --colour <id>`), returning with one.

## Open limits

- Console-verified so far: `make` outfit + `install` (test 1, pass), charLooks face/hair/body with wardrobe use (test 2, pass), generated nudist look face/hair (test 3, pass-partly: outfit excluded so not nude; saved outfits revert the head, single pieces do not).
- Still unconfirmed on console: body sliders beyond the tuned presets, and `mmChar` `PlayerPed` swaps (surfaced via `whatYouGet.evidence`).
- The published v0.9.0 installer fails under Windows PowerShell 5.1 (`NameError` before changing anything); use
  v0.9.1, or run v0.9.0's `Install.ps1` with `pwsh`.
- `doctor --live`, previews and cloud writes need Save Garage, a browser and the Xbox account; the test suite covers none of them.

## Dead ends

- `mmChar` PlayerPed swap (the game loads the player's own model): proven on console, details in `docs/FINDINGS.md`.
- Wearing NPC-only garments without force (`save_npc_only`): proven on console. The forced route is untested.
- Running `gta6forge.cmd` from git-bash with a quoted argument (`make "a, b"`) fails in cmd.exe (the path
  with spaces is split at the quote); from bash use `PYTHONPATH=src python -m gta6forge ...`. PowerShell and cmd are fine.

## Commands

- Gate: `python tests/run_tests.py`
- Health: `gta6forge doctor` (`--live` starts the Save Garage engine)
- Build: `python scripts/build_release.py` (outputs in `dist/`)
- Install or refresh the skill: `powershell -NoProfile -ExecutionPolicy Bypass -File Install.ps1 -SkipTests -NoPath`
