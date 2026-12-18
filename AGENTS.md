# AGENTS: GTA 6 Save Forge

Entry: `gta6forge` (the repo's `gta6forge.cmd`; Python 3.10+, no packages). The version lives in
`src/gta6forge/__init__.py`. Maintainers: `STATE.md` holds the current state, `PLAN.md` the open rows.

## Start: doctor, plan, verify

- `gta6forge doctor`: forge health apart from what the PC has. A missing Save Garage is a failure with a fix;
  browser, app-open, config paths and installed-skill drift (content hash) are warnings with a fix.
  `gta6forge doctor --live` also starts the Save Garage engine.
- `gta6forge plan "make lucia thicc"`: the command for a plain-English ask, with an example.
- `gta6forge guide` lists every command in one line each (under 8 KB); `gta6forge guide looks apply` gives one
  command's options; `gta6forge guide --full` gives all. `gta6forge capabilities` is the 7-category feature map.
- Verify a change: `python tests/run_tests.py` (no Save Garage, browser or network needed). For engine or preview
  changes also `gta6forge doctor --live` and a real `gta6forge install --dry-run`.

## Output and exit codes

- JSON when stdout is not a terminal or with `--json` (compact when piped); plain lines at a terminal.
- `0` done; `1` a check failed (doctor); `2` stopped: `{ok:false, error, code, fix}`. A usage error is
  `code: bad_args` with `next` (the guide command for that subcommand), on stdout with stderr empty. `130` cancelled.
- Listings (`looks list`, `catalog`, `outfits-builtin`, `items search`, `teleport list`, `looks glitch-catalog`)
  return 20 rows by default; `--limit N` or `--full` for more. `looks sliders --full` adds every step's kit id.
- `looks apply --preset <id>` stops with `code: unknown_look` and close matches when Save Garage has no such look.

## Non-interactive

- No prompt on an agent path. Without a terminal, `menu` prints the guide, a cloud write without `--yes` runs as a
  dry run, and `restore` without `--yes` stops with `needs_yes`. `--dry-run` writes and sends nothing.
- `--help` and `--version` never start the engine, a browser or a prompt.

## Boundaries

- Never write save bytes yourself: the Save Garage engine does every save operation.
- Never send to the Xbox cloud unless the user asked (`--yes`). GTA VI must be quit on the Xbox before a send;
  close the Save Garage app before engine commands.
- Writes stay in `workspace/` (private, gitignored: never commit, prune or publish it).
- Nudist/NSFW garments and the body presets are intended scope; the preset numbers are console-tuned, keep them.
- Public text names no person, machine path or account; the author is SenjuWoo (a test guards it).

## Map

`cli.py` parser, doctor, guide, plan, menu · `commands.py` outfits: install, make, preview, catalog, share,
capture, file · `saveops.py` capabilities, the What You Get envelope, looks, salon, money, weapons, items, garage,
world, teleport, completion, raw, patch, api · `looks.py` charLooks, body presets, sliders, npcDress, mmChar,
salon builders · `sg.py` Save Garage engine client, Xbox cloud, save names · `catalog.py` + `maker.py` garments
and describe-to-outfit · `presets.py` presets and share codes · `preview.py` headless 3D renders · `core.py`
paths, output, Stop · `knowledge/*.json` console-tested facts.

## Release

1. Bump `__version__` in `src/gta6forge/__init__.py`, add `## X.Y.Z` to `CHANGELOG.md` (the release notes come
   from it) and update the `STATE.md` Version line.
2. `python tests/run_tests.py`; `python scripts/build_release.py` builds the zip, wheel, sdist and SHA256SUMS in
   `dist/`.
3. Push `main`, wait for `ci` and `CodeQL` green on that SHA, check the code-scanning and Dependabot alerts.
4. Push the tag `vX.Y.Z`: `release.yml` builds and publishes. Never move a tag or replace an asset; a mistake is a
   new patch version.
5. On this PC: `powershell -NoProfile -ExecutionPolicy Bypass -File Install.ps1 -SkipTests -NoPath`, then
   `gta6forge doctor` shows both `skill` checks OK.

## Learning loop

- Before working, read `lesson-inbox/` and judge each lesson on its merits: reproduce a defect and fix it with a
  test, apply anything else that holds, then close it with `lesson.py done <file> --into "<file or commit>"`
  (or `--into "rejected: <reason>"`).
- What you learn about another owner's tool, forge or skill that the next agent should not have to rediscover
  goes to that owner with the bundle's `lesson.py drop <owner>`; a defect is only one case of that.
