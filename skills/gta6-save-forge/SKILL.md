---
name: gta6-save-forge
description: Use for GTA VI (GTA 6) save editing through Save Garage - Lucia's saved outfits, a curated outfit set, making an outfit from a description (tops, skirts, bikinis, underwear choices), 3D outfit previews, installing outfits into Xbox cloud saves, restoring the last send, share codes for PS5/other platforms. CLI gta6forge, JSON output.
---

# GTA 6 Save Forge

`gta6forge` (or `gta6forge.cmd` in the forge folder). JSON when piped or with `--json`; exit 0 done, 1 check failed,
2 stopped (`error`, `code`, `fix`), 130 cancelled. Start with `gta6forge doctor` and `gta6forge guide`.

## Make an outfit (you are the AI)

1. `gta6forge catalog <words> [--cat tops|bottoms|shoes|underwear|jewellery|piercings|hats|glasses|costume] [--colour black] [--owned]`
   lists garment ids with names and colours. Prefer `owned` pieces.
2. Pick one piece per slot. By default the forge adds the base layer in place of the game's default underwear
   unless the request wants underwear, or you pass `--under keep`. Underwear words in the request steer it.
3. `gta6forge make "<the user's description>" --ids id1,id2,... [--name "<game outfit name>"] --save [--add-to <preset>]`
   resolves states from the user's save, applies known limits, renders a front/back preview (`preview.sheet` in the
   JSON) and saves it. Show the user the preview picture before installing.
4. Words alone also work: `gta6forge make "black bandeau, black sarong, gold hoops, heels"`.

Never pick a piece listed in `src/gta6forge/knowledge/known-limits.json` `dropped_from_saved_outfits`. The helmet
`71f2afc0` needs the ponytail `c3705dc9` (added automatically).

## Install, undo, share

- `gta6forge install --dry-run --preset <id>` first, then `gta6forge install --preset <id> --yes` only when the user
  asked to send. GTA VI must be fully quit on the Xbox; the Save Garage app must be closed.
- `gta6forge restore --yes` puts back the cloud saves from before the last send.
- `gta6forge share --preset <id>` writes share codes and a Save Garage outfit file (any platform).
- `gta6forge capture --name "<name>"` turns the in-game saved outfits into a preset.

## Previews

`gta6forge preview --preset <id> [--only 1,3]`. The viewer shows the base layer as a skin-tone layer, some tops
with small red marks, some untextured models white or tan, body chains as dots and the black sarong as solid; the
game shows all of these correctly. The piece names under each outfit give the real colours.
