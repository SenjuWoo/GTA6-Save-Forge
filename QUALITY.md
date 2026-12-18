# Quality assessment

How good the current version really is, scored from evidence. "Done" means the
tasks are finished; this file says whether the result is good. Re-assess after
every release or any change that touches what is scored here.

Version: 0.9.1
Commit: 79791721acfbe8bee9ff92199e7e82b9a851fbb8
Date: 2026-12-17
Assessor: claude-opus-5-5, the 0.9.1 patch pass (assessed on local main, then released as v0.9.1 on that commit); scores come from the commands run in this pass and the 0.9.0 passes, and the owner's console results in STATE.md; re-checked 2026-12-17 against Save Garage 1.64.0 (its checksum-verified Windows zip through `SAVEGARAGE_HOME`) with no forge change
Verdict: usable-with-gaps
Bar: Save Garage's own desktop app (manual per-tab editing with its checks and backups), and an agent CLI that a fresh model can drive from one small listing

| Dimension | Score | Evidence |
|---|---|---|
| Works as asked (every requested feature, end to end) | 4 | run: `looks apply --preset andrea --dry-run` against Save Garage 1.63.0 and 1.64.0 gives "would patch"; `doctor --live` on 1.64.0 all OK; `--preset nosuchlook` exits 2 `unknown_look`; `plan "make lucia thicc"` routes to `looks`. user: console tests 1 and 2 pass, test 3 partly (STATE.md Open limits) |
| Output quality (look, feel, sound, craft against the bar) | 4 | run: `guide` 4.5 KB piped (was 35.5 KB); listings 4.0-7.3 KB with 20 rows; usage errors are one JSON envelope with `next`, stderr empty |
| Robustness (errors, edge cases, bad input, other mods/apps) | 3 | cmd: `python tests/run_tests.py` covers bad args, unknown looks, no Save Garage and a fake engine for the no-prompt paths; cloud sends, previews and `doctor --live` were not run in this pass |
| Code and data health (structure, no dead or copied leftovers) | 3 | file: `cli.py` and `saveops.py` are large single modules; run: help, `capabilities`, README, skill and package description quote no fixed catalogue count (a test guards it) |
| Install, docs and packaging (a stranger can use it) | 4 | run: the documented `powershell -NoProfile -ExecutionPolicy Bypass -File Install.ps1 -SkipTests -NoPath` under Windows PowerShell 5.1 (`PSModulePath` cleared) exits 0 in 22 s, then `gta6forge doctor --json` exits 0 with both installed skills matching the source by hash; `Install.ps1 -DryRun` under 5.1 runs the interpreter probe (a test and the Windows CI legs run it); `build_release.py` zip 129 KB carries every file the shipped docs name, and from the unpacked zip `tests/run_tests.py` passes and the 5.1 dry run exits 0. The published v0.9.1 assets match their SHA256SUMS |
| Evidence (what was really run or seen, not assumed) | 3 | cmd: the suite, the builder and the 5.1 installer ran on this tree; `ci` (6 legs, Windows legs run `Install.ps1 -DryRun` under 5.1) and `CodeQL` green on `85f0239`, alerts empty; user: console findings in docs/FINDINGS.md; the live engine, preview and cloud tiers rest on earlier runs |

Scores: 1 broken, 2 works in part, 3 works with clear gaps, 4 good with small
gaps, 5 matches the bar. A 4 or 5 needs evidence from running, seeing or
comparing the result, not from reading the code. The verdict can be no better
than the lowest score allows.

## Weakest points
- The v0.9.0 release stays published with an installer that fails under Windows PowerShell 5.1; v0.9.1 fixes it.
- Cloud writes, previews and `doctor --live` have no automated check; a Save Garage API change shows up only on a real run.

## Not checked
- `doctor --live`, `preview` and every `--cloud` write: they need the Save Garage engine with the Xbox account or a browser render, and this pass was read-only.
- The human terminal view of `guide <command>` (tests read the JSON form).

## Next to raise the score
- A fake-engine test of the cloud install path (download, patch, verify) so Robustness and Evidence can move to 4.
