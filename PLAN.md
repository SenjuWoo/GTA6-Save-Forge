# PLAN: GTA 6 Save Forge

No open tasks. Completed work for 0.2.0 and 0.2.1 lives in `CHANGELOG.md`, `STATE.md`, and git history.

## Decisions
- Organize all commands, `capabilities`, `guide`, `menu`, `README.md`, and `SKILL.md` into 7 clear categories so users and AI agents immediately see what exists and what to expect.
- Support both `charLooks` (console-confirmed NPC look swap) and `mmChar` (`PlayerPed` model swap / raw kit glitches), with auto-backups to `workspace/look-backups/` before `charLooks` writes.
- Every mutating operation defaults to clear `--dry-run` / `--file` / `--cloud` safety: never upload to Xbox cloud without `--yes` (or interactive prompt).

## Assumptions
- Save Garage 1.60.0 remains installed and closed when running `gta6forge` engine commands.
- Headless Edge/Chrome remains available for 3D previews.

## Risks
- `mmChar` direct `PlayerPed` swap and unconfirmed generated NPC looks are marked `experimental-untested` by Save Garage; surfaced clearly in `whatYouGet.evidence` and `expect`.
