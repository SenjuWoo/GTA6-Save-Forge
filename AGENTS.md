# AGENTS: GTA 6 Save Forge

Read STATE.md first. Version lives in `src/gta6forge/__init__.py`.

- Logic: `commands.py` (what each command does), `sg.py` (Save Garage engine API), `maker.py` + `catalog.py` (describe-to-outfit), `preview.py` (headless 3D renders). Facts: `knowledge/*.json`.
- Loop: change, then `python tests/run_tests.py`; for engine/preview changes also `gta6forge doctor --live` and a real `gta6forge preview --only 1` or `install --dry-run`.
- Boundaries: never write save bytes yourself; never send to the Xbox cloud without the user asking (install without `--yes` asks; `--dry-run` sends nothing); writes stay in `workspace/`.
- Close the Save Garage app before engine commands. GTA VI must be quit on the Xbox before a send.
- Public text names no person, machine path or account; the author is SenjuWoo.
