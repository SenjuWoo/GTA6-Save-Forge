# STATE: GTA 6 Save Forge

Version: 0.10.2 (src/gta6forge/__init__.py owns it; tests check this line and the CHANGELOG section).

Map, contract and release steps: `AGENTS.md`. History: `CHANGELOG.md` and `gh release list`.

## Last known good

- Published: v0.10.2 on `bd8c2d4` (2026-12-18): Save Garage 1.65.0 checked (pin `tested` 1.65.0) and the
  `looks glitch-catalog` no_slot fix. `ci` (run 50414938969) and `CodeQL` (run 50414938975) green on that SHA;
  Dependabot, code-scanning and secret-scanning alerts 0. Release run 50415127394 published the zip, wheel, sdist and
  SHA256SUMS; the downloaded assets match SHA256SUMS. On this PC `Install.ps1 -SkipTests -NoPath` finished and
  `gta6forge doctor` is all OK on 0.10.2 (both skill copies match the source). `tests/run_tests.py` 77 OK.
- Published: v0.10.1 on `e4515f8` (2026-12-18): AGENTS.md learning-loop rule, no code change. `ci` (run
  50405713593) and `CodeQL` (run 50405713395) green on that SHA; Dependabot, code-scanning and secret-scanning
  alerts 0. Release run 50407378617 published the zip, wheel, sdist and SHA256SUMS; the downloaded assets match
  SHA256SUMS. On this PC `Install.ps1 -SkipTests -NoPath` exit 0 and `gta6forge doctor` is all OK (both skill
  copies match the source). `tests/run_tests.py` 76 OK.
- Published: v0.10.0 on `513381e` (2026-12-18). `ci` and `CodeQL` green on that SHA; Dependabot, code-scanning and
  secret-scanning alerts 0. The release workflow published the zip, wheel, sdist and SHA256SUMS; the downloaded assets
  match SHA256SUMS. On this PC `Install.ps1 -SkipTests -NoPath` installed it and `gta6forge doctor` is all OK (both
  skill copies current). Tested against Save Garage 1.64.0 (installed).
- Published: v0.9.1 on `85f0239` (2026-12-15). `ci` (6 legs; the Windows legs run `Install.ps1 -DryRun` under
  `powershell.exe` 5.1) and `CodeQL` green on that SHA (CodeQL 0 results); Dependabot, code-scanning and
  secret-scanning alerts empty. The release workflow published the zip, wheel, sdist and SHA256SUMS; the downloaded
  assets match SHA256SUMS. On this PC the documented installer (Windows PowerShell 5.1, `PSModulePath` cleared)
  exits 0 and `gta6forge doctor` is all OK with both skill copies matching the source. v0.9.0 stays published as it is.
- Save Garage 1.65.0 (2026-12-18) checked for 0.10.2: with `SAVEGARAGE_HOME` on its checksum-verified Windows zip
  (sha256 f26b1d59..., matches the release digest and SHA256SUMS.txt), `doctor --live` is all OK (5445 garments, 52
  outfits, 7045 items, 35 sliders); `looks apply --preset andrea --dry-run` gives "would patch"; `looks list`,
  `catalog`, `outfits-builtin`, `items search`, `teleport list`, `looks sliders` run; its API.md differs from 1.64.0
  only in the version; `outfiteditor.py`, `npcdress.py` and `mmchar.py` are unchanged. On a copy of `SARC0015` the
  1.65.0 engine wrote `looks apply --preset andrea`, `looks headswap --preset vicki` (both skins) and
  `looks reset-sliders` byte-identical (sha256) to 1.64.0's output; read back `now: vicki`, `andrea`, `redneck17b`,
  0 shape kits after reset. `looks glitch-catalog` stopped `no_slot` on both 1.64.0 and 1.65.0 (the engine needs an
  open save); fixed in 0.10.2, then 8080 kits on both. New looks come through the live catalogue (redneck17b now a
  full look, alien_npc15, mangrove_npc15, bella_npc15, pg_tattoo_artist). The installed app (1.64.0) updates itself
  on its next start. Pin: `upstreams.json` tested 1.65.0.
- Save Garage 1.64.0 (2026-12-17) checked without a forge change: with `SAVEGARAGE_HOME` on its checksum-verified
  Windows zip, `doctor --live` is all OK (5445 garments, 52 outfits, 7045 items, 35 sliders), `looks apply --preset
  andrea --dry-run` gives "would patch" and the listings run. Its API.md differs from 1.63.0 only in the version.
  The installed app (1.63.0) updates itself on its next start. Pin: `upstreams.json`.

## NEXT ACTION

0.10.0 (Save Garage 1.63.0-1.64.0 sync) needs only console tests from the user, in this order (newest slot plus its
autosave, `gta6forge saves` first, Load Game after each send):
1. `looks headswap --who lucia --preset vicki` (face,hair,body): expect no head/body seam.
2. `looks headswap --who lucia --preset vicki --skin own`: Vicki's head on Lucia's own skin; note any tone step.
3. `looks reset-sliders --who lucia`, then `looks apply --body thicc --fat 2` back.
4. `make "<skirt>, <sarong>" --layer --save`, `install --preset my-outfits --layer`: does the game show the outfit?
5. `looks dress --preset vicki --wear` over the Vicki look: do NPC-only pieces draw?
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
