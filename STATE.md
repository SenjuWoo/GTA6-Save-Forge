# STATE: GTA 6 Save Forge

Version: 0.9.0 (src/gta6forge/__init__.py owns it; tests check this line and the CHANGELOG section).

Map, contract and release steps: `AGENTS.md`. History: `CHANGELOG.md` and `gh release list`.

## Last known good

- 0.9.0 tree (committed locally, not yet pushed): `python tests/run_tests.py` green (see its output);
  `gta6forge doctor --json` exit 0 against Save Garage 1.63.0 with both installed skill copies matching the source;
  `python scripts/build_release.py` builds the zip, wheel and sdist, and SHA256SUMS lists only 0.9.0 files.
- Published: v0.8.0 (CI and release workflow green).

## NEXT ACTION

Release 0.9.0 by the `AGENTS.md` Release steps. After the push, confirm the first CodeQL analysis landed
(code-scanning alerts no longer 404) and that Dependabot opened no failing PR.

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
- `doctor --live`, previews and cloud writes need Save Garage, a browser and the Xbox account; the test suite covers none of them.

## Dead ends

- `mmChar` PlayerPed swap (the game loads the player's own model) and wearing NPC-only garments (`save_npc_only`):
  both proven on console, details in `docs/FINDINGS.md`.

## Commands

- Gate: `python tests/run_tests.py`
- Health: `gta6forge doctor` (`--live` starts the Save Garage engine)
- Build: `python scripts/build_release.py` (outputs in `dist/`)
- Install or refresh the skill: `powershell -NoProfile -ExecutionPolicy Bypass -File Install.ps1 -SkipTests -NoPath`
