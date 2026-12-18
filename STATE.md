# STATE: GTA 6 Save Forge

Version: 0.9.1 (src/gta6forge/__init__.py owns it; tests check this line and the CHANGELOG section).

Map, contract and release steps: `AGENTS.md`. History: `CHANGELOG.md` and `gh release list`.

## Last known good

- Published: v0.9.1 on `85f0239` (2026-12-15). `ci` (6 legs; the Windows legs run `Install.ps1 -DryRun` under
  `powershell.exe` 5.1) and `CodeQL` green on that SHA (CodeQL 0 results); Dependabot, code-scanning and
  secret-scanning alerts empty. The release workflow published the zip, wheel, sdist and SHA256SUMS; the downloaded
  assets match SHA256SUMS. On this PC the documented installer (Windows PowerShell 5.1, `PSModulePath` cleared)
  exits 0 and `gta6forge doctor` is all OK with both skill copies matching the source. v0.9.0 stays published as it is.
- Save Garage 1.64.0 (2026-12-17) checked without a forge change: with `SAVEGARAGE_HOME` on its checksum-verified
  Windows zip, `doctor --live` is all OK (5445 garments, 52 outfits, 7045 items, 35 sliders), `looks apply --preset
  andrea --dry-run` gives "would patch" and the listings run. Its API.md differs from 1.63.0 only in the version.
  The installed app (1.63.0) updates itself on its next start. Pin: `upstreams.json`.

## NEXT ACTION

None pending for the release. Open ideas are `PLAN.md` rows.

## Now (2026-12-13)

- Console saves under test: the game loads the **newest manual save** — it moved from `SARC0000` to `SARC0001` when a new save was made, and writes to the old slot never showed. Always read `gta6forge saves` first and target the newest slot plus its autosave.
- Lucia is parked on the **Andrea** look (`face,hair,body`) with the `thicc` sliders at fat 2 — the preferred resting state, written to `SARC0001` and `SARC0015`.
- Look ranking after testing with salon hair/make-up: **1 Andrea, 2 Mandy, 3 Vicky** — recorded in `docs/FINDINGS.md`.
- Lucia's own 11 saved-outfit slots were restored byte-identically after an install overwrote two of them (`e251a9c6`, `fd375f91`) — use `outfitEditor` with `allowUnwritten` + `acknowledgeUnverified` for that kind of restore; `restore --yes` only undoes the *last* send.
- `mmChar` PlayerPed swaps are written correctly but ignored by the game on load (test 5 fail). NPC-only garments are refused (`save_npc_only`) — `looks closet` can list them, not wear them.
- Open: the user is picking a hairstyle (96 barber styles, `salon barber --style <id> --colour <id>`), returning with one.

## Open limits

- Console-verified so far: `make` outfit + `install` (test 1, pass), charLooks face/hair/body with wardrobe use (test 2, pass), generated nudist look face/hair (test 3, pass-partly: outfit excluded so not nude; saved outfits revert the head, single pieces do not).
- Still unconfirmed on console: body sliders beyond the tuned presets, and `mmChar` `PlayerPed` swaps (surfaced via `whatYouGet.evidence`).
- The published v0.9.0 installer fails under Windows PowerShell 5.1 (`NameError` before changing anything); use
  v0.9.1, or run v0.9.0's `Install.ps1` with `pwsh`.
- `doctor --live`, previews and cloud writes need Save Garage, a browser and the Xbox account; the test suite covers none of them.

## Dead ends

- `mmChar` PlayerPed swap (the game loads the player's own model) and wearing NPC-only garments (`save_npc_only`):
  both proven on console, details in `docs/FINDINGS.md`.

## Commands

- Gate: `python tests/run_tests.py`
- Health: `gta6forge doctor` (`--live` starts the Save Garage engine)
- Build: `python scripts/build_release.py` (outputs in `dist/`)
- Install or refresh the skill: `powershell -NoProfile -ExecutionPolicy Bypass -File Install.ps1 -SkipTests -NoPath`
