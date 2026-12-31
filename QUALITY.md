# Quality assessment

How good the current version really is, scored from evidence. "Done" means the
tasks are finished; this file says whether the result is good. Re-assess after
every release or any change that touches what is scored here.

Version: 0.13.2
Commit: e5ef59e321dc
Date: 2026-12-30
Assessor: claude-opus-5-6; 0.13.2 checks Save Garage 1.70.0 (doctor --live, listings, the same edits written by 1.69.1 and 1.70.0 on copies of one save and compared), no independent review; 0.13.0 checks Save Garage 1.69.1 (doctor --live, listings, the same edits written by 1.68.0 and 1.69.1 on copies of one save and compared byte for byte) and was reviewed independently, its four findings fixed; 0.12.0 checked Save Garage 1.68.0 (doctor --live, listings, real engine writes on save copies compared with 1.64.0 byte for byte); the independent verifier pass carries from 0.10.x; console results remain the owner's (STATE.md)
Verdict: usable-with-gaps
Bar: Save Garage's own desktop app (manual per-tab editing with its checks and backups), and an agent CLI that a fresh model can drive from one small listing

| Dimension | Score | Evidence |
|---|---|---|
| Save Garage 1.70.0 (0.13.2) | 4 | compare: 9 edits byte-identical to 1.69.1, the others differ only in look records and render cache; the old eye defect seen in 1.69.1 output (worn outfit kept the old eye kit) and refused now. Not checked: anything in the game. |
| Read commands honour `--save` (0.13.1) | 4 | cmd: `python tests/run_tests.py` 85 tests; eight readers went through one picker, and a test fails when a reader picks the newest save by itself. Not checked: the cloud with a signed-in Save Garage. |
| Works as asked (every requested feature, end to end) | 4 | run: every 1.63-1.64 option (`headswap` both skins, `--redraw`, `reset-sliders`, `dress --force --wear`) written by the real 1.64.0 engine to a save copy and read back (`now: vicki`, 0 shape kits after reset); `install --dry-run` against the cloud: skirt+sarong refused `slot_clash` without `--layer`, accepted with it. Not loaded on a console yet (owner tests queued in STATE.md NEXT ACTION) |
| Output quality (look, feel, sound, craft against the bar) | 4 | run: `guide --json` 4474 bytes; each new option states its Save Garage version and console status in the dry run; refusals carry `fix` (slot_clash now names `--layer`) |
| Robustness (errors, edge cases, bad input, other mods/apps) | 4 | run: an opt-in a look can't take stops `bad_args` before the engine starts; an older Save Garage stops `save_garage_too_old`; a look part the save can't take stops `part_not_applied` with nothing written (real 1.68.0 engine, mixed patch on a save copy); no Save Garage never blocks a dry run; verifier probed unknown ids, offline catalogue, `--wear` alone, Jason layer plans; run (0.13.0): three outfits with `--as-outfit` one after another on a save copy, each takes the one before off, the kept own look stays the first one, `looks restore` gives every look record back |
| Code and data health (structure, no dead or copied leftovers) | 3 | file: `cli.py` and `saveops.py` are still large single modules; the look catalogue cache is versioned (`charlooks-v2-<ver>.json`) so new fields are read again |
| Install, docs and packaging (a stranger can use it) | 4 | run: `build_release.py` builds zip 141 KB, wheel and sdist for 0.10.0; README, skill, FINDINGS and known-limits document every new flag with its Save Garage version; verifier found no machine paths or fixed counts |
| Evidence (what was really run or seen, not assumed) | 4 | cmd: 80 tests on CI (Windows and Linux, Python 3.10 and 3.14); 1.68.0 vs 1.64.0 engine output byte-identical for apply, headswap with own skin, reset-sliders, an outfit preset, a bank edit and full health on a save copy; `looks eyes` and `looks npc-wear` written by the 1.68.0 engine and read back; in-process engine validators accept every edit shape; real engine writes + read-back on a save copy; byte-identical restore from the kept own look (sha256); read-only cloud check of the layer relax; cmd (0.13.0): 82 tests; NOT RUN: a `cm_...` look or `--as-outfit` on a console |

Scores: 1 broken, 2 works in part, 3 works with clear gaps, 4 good with small
gaps, 5 matches the bar. A 4 or 5 needs evidence from running, seeing or
comparing the result, not from reading the code. The verdict can be no better
than the lowest score allows.

## Weakest points
- None of the 1.63-1.68 options has been loaded on a console; their worth in game (seam, redraw, forced NPC pieces, layered outfits) is unknown until the owner's tests.
- Before 0.10.0 no pre-swap look copy was ever kept (the hook read the wrong endpoint), so swaps made with 0.9.x can only go back to the look the game gives, or `--anyway` with a copy kept from now on.

## Not checked
- `--no-hand-mark` and the 1.66.0 stash edit written to a save: only the engine's validators and dry runs were used.
- Garage, story hair, salon and completion writes on 1.68.0: their output was not compared with 1.64.0.
- Save Garage's custom character builder, plate clear and Key Lento safehouse edits are not driven by a forge command (`patch` can send them).
- Cloud sends of the new options (only local save copies and a read-only cloud dry run).
- `preview` renders in this pass.

## Next to raise the score
- Owner console results for the five queued tests, folded into FINDINGS.md and known-limits.json.
- A fake-engine test of the cloud install path (download, patch, verify).
