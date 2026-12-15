# PLAN: GTA 6 Save Forge

Pending and active rows only. Finished work lives in `CHANGELOG.md` and git.

| Id | Status | Row |
|---|---|---|
| P1 | pending | Catalogue counts: help strings, `capabilities`, README and SKILL quote Save Garage 1.60 counts (1,306 looks). Save Garage 1.63.0 lists 1,422. Take the counts from the live catalogue (or drop the exact numbers) and test that no fixed count is left in the help text. |
| P2 | idea | `gta6forge saves` took about 32 s once (Xbox cloud listing). Measure a few runs; if it holds, add a short-TTL cache in `workspace/cache` with `--refresh`. |
