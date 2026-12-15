# PLAN: GTA 6 Save Forge

Pending and active rows only. Finished work lives in `CHANGELOG.md` and git.

| Id | Status | Row |
|---|---|---|
| P0 | active | Install.ps1 line 33 passes `"_base_executable"` inside a single-quoted `python -c` argument; Windows PowerShell 5.1 strips the inner double quotes, so Python raises `NameError` and the script stops (v0.9.0, documented `powershell` command). Use Python single quotes (`''_base_executable''` in the PowerShell string) and add a test that the `-c` text has no double quotes. Release as 0.9.1. |
| P1 | pending | Catalogue counts: help strings, `capabilities`, README and SKILL quote Save Garage 1.60 counts (1,306 looks). Save Garage 1.63.0 lists 1,422. Take the counts from the live catalogue (or drop the exact numbers) and test that no fixed count is left in the help text. |
| P2 | idea | `gta6forge saves` took about 32 s once (Xbox cloud listing). Measure a few runs; if it holds, add a short-TTL cache in `workspace/cache` with `--refresh`. |
