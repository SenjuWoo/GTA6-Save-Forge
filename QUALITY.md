# Quality assessment

How good the current version really is, scored from evidence. "Done" means the
tasks are finished; this file says whether the result is good. Re-assess after
every release or any change that touches what is scored here.

Version: 0.10.2
Commit: bd8c2d4fbc9a
Date: 2026-12-18
Assessor: claude-opus-5-5; 0.10.2 checks Save Garage 1.65.0 (doctor --live, listings, real engine writes byte-identical to 1.64.0 on a save copy) and fixes `looks glitch-catalog` (no_slot on both engines, 8080 kits after the fix); other scores carry from the 0.10.0 Save Garage 1.63-1.64 sync pass; an independent verifier pass (claude-sonnet-5-5) returned PASS with three nits, all fixed; console results remain the owner's (STATE.md)
Verdict: usable-with-gaps
Bar: Save Garage's own desktop app (manual per-tab editing with its checks and backups), and an agent CLI that a fresh model can drive from one small listing

| Dimension | Score | Evidence |
|---|---|---|
| Works as asked (every requested feature, end to end) | 4 | run: every 1.63-1.64 option (`headswap` both skins, `--redraw`, `reset-sliders`, `dress --force --wear`) written by the real 1.64.0 engine to a save copy and read back (`now: vicki`, 0 shape kits after reset); `install --dry-run` against the cloud: skirt+sarong refused `slot_clash` without `--layer`, accepted with it. Not loaded on a console yet (owner tests queued in STATE.md NEXT ACTION) |
| Output quality (look, feel, sound, craft against the bar) | 4 | run: `guide --json` 4474 bytes; each new option states its Save Garage version and console status in the dry run; refusals carry `fix` (slot_clash now names `--layer`) |
| Robustness (errors, edge cases, bad input, other mods/apps) | 4 | run: an opt-in a look can't take stops `bad_args` before the engine starts; an older Save Garage stops `save_garage_too_old`; no Save Garage never blocks a dry run; verifier probed unknown ids, offline catalogue, `--wear` alone, Jason layer plans |
| Code and data health (structure, no dead or copied leftovers) | 3 | file: `cli.py` and `saveops.py` are still large single modules; the look catalogue cache is versioned (`charlooks-v2-<ver>.json`) so new fields are read again |
| Install, docs and packaging (a stranger can use it) | 4 | run: `build_release.py` builds zip 141 KB, wheel and sdist for 0.10.0; README, skill, FINDINGS and known-limits document every new flag with its Save Garage version; verifier found no machine paths or fixed counts |
| Evidence (what was really run or seen, not assumed) | 4 | cmd: 77 tests; 1.65.0 vs 1.64.0 engine output byte-identical (sha256) for apply, headswap both skins and reset-sliders on a save copy; in-process engine validators accept every edit shape; real engine writes + read-back on a save copy; byte-identical restore from the kept own look (sha256); read-only cloud check of the layer relax |

Scores: 1 broken, 2 works in part, 3 works with clear gaps, 4 good with small
gaps, 5 matches the bar. A 4 or 5 needs evidence from running, seeing or
comparing the result, not from reading the code. The verdict can be no better
than the lowest score allows.

## Weakest points
- None of the 1.63-1.64 options has been loaded on a console; their worth in game (seam, redraw, forced NPC pieces, layered outfits) is unknown until the owner's tests.
- Before 0.10.0 no pre-swap look copy was ever kept (the hook read the wrong endpoint), so swaps made with 0.9.x can only go back to the look the game gives, or `--anyway` with a copy kept from now on.

## Not checked
- 1.65.0's new UI-only features (Other Clothing Items catalogue, any-item-code 3D preview, add-a-character) are not driven by the forge; the per-look render coverage is a PLAN idea (P3).
- Cloud sends of the new options (only local save copies and a read-only cloud dry run).
- `preview` renders and `doctor --live` in this pass.

## Next to raise the score
- Owner console results for the five queued tests, folded into FINDINGS.md and known-limits.json.
- A fake-engine test of the cloud install path (download, patch, verify).
