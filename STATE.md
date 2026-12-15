# STATE: GTA 6 Save Forge

Version: 0.9.0 (src/gta6forge/__init__.py owns it; tests check this line and the CHANGELOG section).

Map, contract and release steps: `AGENTS.md`. History: `CHANGELOG.md` and `gh release list`.

## Last known good

- Published: v0.9.0 on `18bd959` (2026-12-15). `ci` (6 legs) and `CodeQL` green on that SHA; the first CodeQL
  analysis landed with 0 results; Dependabot, code-scanning and secret-scanning alerts empty; no open PRs.
  The release workflow published the zip, wheel, sdist and SHA256SUMS; the downloaded assets match SHA256SUMS.
- On this PC: `Install.ps1 -SkipTests -NoPath` run under PowerShell 7 exit 0, `gta6forge doctor --json` exit 0
  (Save Garage 1.63.0, both installed skill copies match the source).

## NEXT ACTION

Fix PLAN P0 (Install.ps1 under Windows PowerShell 5.1) and release it as 0.9.1 by the `AGENTS.md` Release steps.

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
- Help text and docs quote the Save Garage 1.60 counts (1,306 looks); Save Garage 1.63.0 lists 1,422. See PLAN.
- The documented install command (`powershell ... Install.ps1`, Windows PowerShell 5.1) fails in v0.9.0 before
  changing anything; PowerShell 7 (`pwsh`) runs the same script fine. See PLAN P0.
- `doctor --live`, previews and cloud writes need Save Garage, a browser and the Xbox account; the test suite covers none of them.

## Dead ends

- `mmChar` PlayerPed swap (the game loads the player's own model) and wearing NPC-only garments (`save_npc_only`):
  both proven on console, details in `docs/FINDINGS.md`.

## Commands

- Gate: `python tests/run_tests.py`
- Health: `gta6forge doctor` (`--live` starts the Save Garage engine)
- Build: `python scripts/build_release.py` (outputs in `dist/`)
- Install or refresh the skill: `powershell -NoProfile -ExecutionPolicy Bypass -File Install.ps1 -SkipTests -NoPath`
