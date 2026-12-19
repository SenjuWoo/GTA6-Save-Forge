# PLAN: GTA 6 Save Forge

Pending and active rows only. Finished work lives in `CHANGELOG.md` and git.

| Id | Status | Row |
|---|---|---|
| P2 | idea | `gta6forge saves` took about 32 s once (Xbox cloud listing). Measure a few runs; if it holds, add a short-TTL cache in `workspace/cache` with `--refresh`. |
| P3 | idea | Save Garage 1.65.0 tells per look which parts (face, hair, body) render in game (`coverage`: full/partial/none from the render cache). Surface it in `looks list` and the `looks apply` dry run, with a test on the catalogue shape. |
