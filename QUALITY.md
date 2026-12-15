# Quality assessment

How good the current version really is, scored from evidence. "Done" means the
tasks are finished; this file says whether the result is good. Re-assess after
every release or any change that touches what is scored here.

Version: 0.9.0
Commit: 45a2bb5a8b39b0113a16eea1d439ceba87794d64
Date: 2026-12-15
Assessor: claude-opus-5-5, the build pass for 0.9.0 and its verification fix; scores come from the commands run in that pass and the owner's console results in STATE.md
Verdict: usable-with-gaps
Bar: Save Garage's own desktop app (manual per-tab editing with its checks and backups), and an agent CLI that a fresh model can drive from one small listing

| Dimension | Score | Evidence |
|---|---|---|
| Works as asked (every requested feature, end to end) | 4 | run: `looks apply --preset andrea --dry-run` against Save Garage 1.63.0 gives "would patch"; `--preset nosuchlook` exits 2 `unknown_look`; `plan "make lucia thicc"` routes to `looks`. user: console tests 1 and 2 pass, test 3 partly (STATE.md Open limits) |
| Output quality (look, feel, sound, craft against the bar) | 4 | run: `guide` 4.5 KB piped (was 35.5 KB); listings 4.0-7.3 KB with 20 rows; usage errors are one JSON envelope with `next`, stderr empty |
| Robustness (errors, edge cases, bad input, other mods/apps) | 3 | cmd: `python tests/run_tests.py` covers bad args, unknown looks, no Save Garage and a fake engine for the no-prompt paths; cloud sends, previews and `doctor --live` were not run in this pass |
| Code and data health (structure, no dead or copied leftovers) | 3 | file: `cli.py` and `saveops.py` are large single modules; help text still quotes Save Garage 1.60 counts (PLAN P1) |
| Install, docs and packaging (a stranger can use it) | 4 | run: `Install.ps1 -SkipTests -NoPath` exit 0 and `doctor` shows both installed skills matching the source by hash; `build_release.py` zip 127 KB (was 3.0 MB) carries every file the shipped docs name (a release test checks it) and its own `tests/run_tests.py` passes when run from the unpacked zip |
| Evidence (what was really run or seen, not assumed) | 3 | cmd: the suite and the builder ran on this tree; user: console findings in docs/FINDINGS.md; the live engine, preview and cloud tiers rest on earlier runs |

Scores: 1 broken, 2 works in part, 3 works with clear gaps, 4 good with small
gaps, 5 matches the bar. A 4 or 5 needs evidence from running, seeing or
comparing the result, not from reading the code. The verdict can be no better
than the lowest score allows.

## Weakest points
- Cloud writes, previews and `doctor --live` have no automated check; a Save Garage API change shows up only on a real run.
- Help text, `capabilities` and the README quote 1.60-era counts (1,306 looks; Save Garage 1.63.0 has 1,422).

## Not checked
- `doctor --live`, `preview` and every `--cloud` write: they need the Save Garage engine with the Xbox account or a browser render, and this pass was read-only.
- CI and CodeQL on GitHub: the 0.9.0 commits are local until the release stage pushes them.
- The human terminal view of `guide <command>` (tests read the JSON form).

## Next to raise the score
- A fake-engine test of the cloud install path (download, patch, verify) so Robustness and Evidence can move to 4.
