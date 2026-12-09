# Workspace ownership

- Project root: `.` (one owner: this repository).
- Active source: `src/gta6forge` (version in `src/gta6forge/__init__.py`).
- Versioning: one Git tree, a tag per release; no version-copy folders.
- Repository: https://github.com/SenjuWoo/GTA6-Save-Forge (public, MIT).
- Read-only inputs: the installed Save Garage, the user's save files and Xbox cloud saves (changed only through Save Garage, on request).
- Writes: `workspace/` (gitignored) for presets the user makes, previews, share files, logs and caches.
- Replaces earlier private outfit-installer scripts (folded in at 0.1.0).
- Recovery: read STATE.md and `git log` before continuing.
