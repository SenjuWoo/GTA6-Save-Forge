---
name: gta6-save-forge
description: Use for GTA VI (GTA 6) save editing through Save Garage - Lucia & Jason outfits, nudist/NSFW garments, NPC playermodel swaps (Mandy, Vicki, Sexyy Red, Valentina, Niko Bellic, Nudist NPCs), body sliders, salon (barber, story hair, tattoos, nails), money, items & weapons, garage/vehicles, world/physique/teleport, completion/trophies, 3D previews, Xbox cloud & local PS5 saves. CLI gta6forge, JSON output.
---

# GTA 6 Save Forge

Start with the CLI, not this page: `gta6forge guide` (every command, one line each; `gta6forge guide looks apply` for one command's options), `gta6forge capabilities` (7 categories + the live catalogue counts), `gta6forge plan "<request>"` (which command), `gta6forge doctor` (setup). The output, exit-code and non-interactive contract lives in the forge's `AGENTS.md`. Below: the recipes and console findings the CLI cannot tell you. Catalogue sizes depend on the installed Save Garage, so this page quotes none; `capabilities` reports them.

## Target & Safety Rules

- Every mutating command outputs a **What You Get / What to Expect** block (`whatYouGet`: `category`, `target`, `changes`, `evidence`, `expect`, `backup`, `edit`).
- Targets: `--file <SARC000N>` (writes `<file>-edited` or `--out`), `--cloud [--saves ...]` (requires `--yes` to upload), or `--dry-run` (previews without writing).
- `--saves` and `--save` take the slot (`SARC0003`) or the in-game name (`"Child's Play"`, case and punctuation tolerant, unique fragment allowed); a manual save beats its own autosave. `gta6forge saves` lists cloud saves with their in-game names.
- **Always resolve the slot first.** The game loads the newest manual save, and a new save made in game changes which slot that is — writes to the previous slot look like they did nothing. Run `gta6forge saves`, take the newest manual slot plus its autosave, and pass both.
- **To check a write landed, re-run the real apply:** a save that already holds the look answers `no_change`. `--dry-run` always says "would patch" (it previews against the base data) and cannot confirm a finished write.
- Quit GTA VI fully on Xbox and close the Save Garage desktop app before engine commands.
- Never parse/write save bytes manually; Save Garage handles decryption, checks, backups, and cloud verification.

## Category 1: Outfits & Wardrobe (`--who lucia|jason`)

- Search garments:
  `gta6forge catalog [words] --who lucia|jason|all [--cat tops|bottoms|shoes|underwear|jewellery|piercings|hats|glasses|costume] [--colour ...] [--owned] [--nsfw] [--costume]`
- Search the game outfits + modded/tryhard/costume looks:
  `gta6forge outfits-builtin [words] [--who lucia|jason] [--group game|modded|costume]`
- Build & preview outfit:
  `gta6forge make "<words>" --who lucia|jason [--ids id1,id2,...] [--under base|keep] [--variants N] [--name "..."] [--save]`
  - Lucia base layer (`c0c41438` top, `de83cfed` bottom) replaces default underwear automatically unless underwear is requested or `--under keep`.
  - Jason nudist layer (`5de8bb60`) is added when nudist/naked/base-layer/commando is requested or `--under base`.
  - Verified NSFW/nudist/costume hashes live in `src/gta6forge/knowledge/known-limits.json` (`nsfw_and_notable_hashes`). Never auto-pick `dropped_from_saved_outfits`.
- 3D Preview: `gta6forge preview [--preset <id>] [--who lucia|jason] [--kind outfit|garment|vehicle|weapon] [--key <id>]`
- Install / Share / Capture: `install --preset <id> [--who ...] --dry-run` then `--yes`; `file <SARC000N>`; `capture --who ...`; `share --preset <id>` (`SG1-L-...` / `SG1-J-...`); `restore --yes` (undoes the **last send only**).
  - `install` fills the first empty outfit slot in the save's order and can land in a slot the user cares about: read/capture the slots first when their outfits matter.
  - Two pieces on one spot: `make --layer` keeps both (marks the outfit layered) and `install --layer` sends Save Garage 1.64.0's `allowSlotClash` (top-level in `outfitEditor`); without it the engine refuses `slot_clash`. Fishnet tights under one pair of briefs/bikini bottoms/thong pass without it. `install --allow-untested` sets the character's `allowUntested`.
  - To put an exact slot back: `patch --data '{"outfitEditor":{"lucia":{"acknowledgeUnverified":true,"slots":{"<slot>":{"kits":[[g,state],...],"label":"<hex>","flag":0,"allowUnwritten":true}}}}}'` — costume/base-layer pieces need `allowUnwritten`, or the write fails with `save_unknown_state`.

## Category 2: Playermodels, NPC Swaps & Body Sliders (`looks`)

- Browse the NPC looks: `gta6forge looks list [--who lucia|jason] [--category confirmed|nudist|club_beach|story|own|ambient] [--query "..."]`
  - `confirmed` (console-tested): `mandy`, `vicki`, `tal_sr` (Sexyy Red), `valentina`, `nicole`, `andrea` (Lucia); `hitman` (Niko Bellic), `drequan` (Jason).
  - Ids `cm_...` (Save Garage 1.69.0, Lucia, `wholeBody: true` in `--json`): whole people with their own body and skin. Of the other looks, `faceOnly: true` marks those that bring a face and hair only.
  - `nudist` includes female nudist NPCs (`ped_5238feaf`, `ped_90e5d421`, etc.).
- List every body slider: `gta6forge looks sliders [--cat chest|butt_hips|thighs|muscle|weight|other]`
- Swap playermodel and/or apply body sliders (the own look is kept in `workspace/look-backups/` before the first swap):
  `gta6forge looks apply --who lucia --preset mandy [--parts face,hair,body,outfit] [--own-skin] [--redraw] [--add-pieces] [--clean] [--body thicc|thicc-belly|slim|max] [--body-scale 0.1..1.0] [--fat 0..3] [--slider chest-volume=0.6 --slider butt-shape=0.9] [--file ... | --cloud | --dry-run]`
  - `--redraw` (Save Garage 1.64.0, Vicki only, experimental): also writes her hair colour and body into empty render slots. `--add-pieces` (1.62.0): Niko Bellic's other recipe pieces on Jason. A look that can't take an opt-in stops with `bad_args` before anything starts; an older Save Garage stops with `save_garage_too_old`.
- Head swap with matching skin: `gta6forge looks headswap --who lucia --preset vicki [--skin look|own]` — `look` (default) = face,hair,body (proven on an Xbox: no seam); `own` = face,hair + `ownSkin` (the character's own skin under the look's head, Save Garage 1.63.0+, not console-tested).
- Reset the body sliders to the plain build: `gta6forge looks reset-sliders --who lucia` (Save Garage 1.64.0 `resetShape`, sent alone).
  - Console tip: load playermodel-swapped saves manually from **Load Game** in GTA VI (not Continue).
  - `--parts face,hair` leaves the character's own body skin (head/body tone mismatch); include `body` for a matching skin. `faceOnly` looks (Andrea + a few) already use the player's skin.
  - `--fat 0..3` compensates for the game's fat scale (weight level 0..3, `$0x98a91935 = 4 x strength + weight`): the mass sliders shift by `(2 - fat) x 0.2`. Presets are tuned at level 2.
  - Sliders are absolute positions, not offsets; 0.1 steps (muscle/lift/height are 0.2, between-step values snap up).
- List a look's own clothes (NPC-only pieces included) and wear them:
  `gta6forge looks closet --preset vicki [--part outfit|body|face|hair]` / `gta6forge looks dress --who lucia --preset vicki [--ids id:state,...] [--file ... | --cloud]`
  - NPC-only garments are refused by default (`save_npc_only`). `dress --force` (1.63.1) writes them into the worn record anyway and `--wear` (1.64.0, implies `--force`) also marks owned ones worn so they load on; look pieces (an NPC's head, hair, skin) are declined and named in the log. Not console-tested: the game may not draw them.
  - `dress --preset <look> --as-outfit` (Save Garage 1.69.0, experimental): the clothes made for that character over any look or the character's own; needs no `--force`, leaves out and names what the game cannot draw. A second one takes the first off. Use it for a whole outfit, `npc-wear` for single pieces.
- Eye colour: `gta6forge looks eyes --who lucia|jason [--colour <id|name>]`; other characters' clothes, chains and badges with their drawing data: `gta6forge looks npc-wear --who lucia|jason [--query "<words>"] [--piece "<id|name>,..."]`. Eyes need Save Garage 1.70.0 (before it the worn outfit kept the old eyes and the game could show none), pieces 1.68.0. Without a value they list what the installed Save Garage offers (over 2000 pieces each, 20 shown, `curated: true` = Save Garage's hand-picked set, not a console proof). Prefer `npc-wear` over `dress --force` for a piece it lists: `--force` adds no drawing data. `npc-wear` goes on the active outfit only. `save_no_cache_room`: the character's render slots are full (a look swap fills them), so nothing can be added to that save. Not console-tested here; blue eyes were seen on a PS5 by players.
- `looks apply --preset mandy --no-hand-mark` (1.67.0): Mandy without the make-up decal that shows on the right hand.
- `looks list --json` carries `coverage` per look (face/hair/body: `full|partial|none`). `hair: partial` is nearly always only the hair colour falling back to the character's own: set the colour with `salon barber`. Save Garage 1.70.0 brings Andrea's own hair colour, so she is `full` there. `hair: none` means the hairstyle's pieces have no drawing data.
- Restore original look: `gta6forge looks restore --who lucia|jason [--anyway] [--file ... | --cloud]` — the kept copy goes back byte for byte; after `restore_mismatch` (the game rewrote the look since), `--anyway` writes its face, hair and body over the records as they are now.
- Dress an active NPC look directly: `gta6forge looks dress --who lucia --ids <id1,id2:state> [--file ... | --cloud]`
- Raw look-kit glitches & experimental `PlayerPed` swap (`mmChar`):
  `gta6forge looks glitch-catalog [--kind tattoo|hair|colour|piercing|clothing] [--query "..."]`
  `gta6forge looks glitch --who lucia [--add id1,id2] [--drop id3] [--model cs_vicki|player_lucia|<8-hex>] [--file ... | --cloud]`

## Category 3: Salon & Style (`salon`)

- `gta6forge salon inspect [--file ...]`
- `gta6forge salon barber --who lucia|jason [--style hex] [--colour hex] [--brows hex] [--lashes hex] [--beard hex] [--beard-colour hex] [--beard-reset]`
- `gta6forge salon story-hair [--style hex] [--colour story|keep] [--repair]` (Lucia)
- `gta6forge salon tattoos --who lucia|jason [--add hex,...] [--remove hex,...]`
- `gta6forge salon nails --who lucia [--manicure hex|none] [--pedicure hex|none]`

## Category 4: Money, Weapons & Items (`money`, `weapons`, `items`)

- `gta6forge money inspect` / `gta6forge money set --who lucia|jason --kind cash|bank|savings|stash|pending --value <int|max> [--stacks] [--repair]` (`stash` needs Save Garage 1.66.0: older engines moved cash waiting in the mailboxes)
- `gta6forge weapons inspect` / `gta6forge weapons add --who lucia|jason [--guns all|ids] [--fix-variants] [--max-ammo] [--missing-ammo all] [--consumables all]` / `weapons gear --data '{...}'`
- `gta6forge items search [words] [--kind ...] [--who ...]` / `items code <code>` / `items add` / `items remove-clothing` / `items remove-cosmetics` / `items equip` / `items repair`

## Category 5: Garage & Vehicles (`garage`)

- `gta6forge garage inspect` / `mods` / `partswap [--model ...]` / `presets`
- `gta6forge garage share --keys k1,k2` / `garage import --code "..."` / `garage edit --data '{...}'`

## Category 6: World, Physique & Teleport (`world`, `teleport`)

- `gta6forge world inspect` / `gta6forge world set [--time HH:MM] [--health full|<n>] [--armour full] [--who lucia|jason] [--strength 0-4] [--cardio 0-3] [--focus 0-3] [--weight 0-3] [--repair-body N] [--skills 99] [--meter-full] [--vest] [--relationship N] [--fog all|<region>] [--radio music|all] [--read-news] [--data '{...}']`
- `gta6forge teleport list [--area ...] [--query ...]` / `teleport ground --x X --y Y` / `teleport go --spot <id> | --x X --y Y [--z Z]`

## Category 7: Completion, Trophies & Power Tools (`completion`, `inspect`, `raw`, `patch`, `api`)

- `gta6forge inspect [--sections state,world,items,outfits,charlooks,glitches,storyhair,garage,completion,trophies]`
- `gta6forge completion inspect` / `export --format json|csv` / `apply [--cheats all] [--awards all] [--data '{...}']`
- `gta6forge raw browse [--section <sec> --path '[]']` / `raw patch --data '[...]'`
- `gta6forge patch --data '{...}'` — atomic multi-domain `/api/patch` combining any keys (`world`, `money`, `charLooks`, `npcDress`, `mmChar`, `outfitEditor`, `garage`, `completion`, etc.) in one write.
- `gta6forge api GET|POST /api/... [--file <save>] [--data '{...}']` — direct passthrough for any Save Garage endpoint.
