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
  - To put an exact slot back: `patch --data '{"outfitEditor":{"lucia":{"acknowledgeUnverified":true,"slots":{"<slot>":{"kits":[[g,state],...],"label":"<hex>","flag":0,"allowUnwritten":true}}}}}'` — costume/base-layer pieces need `allowUnwritten`, or the write fails with `save_unknown_state`.

## Category 2: Playermodels, NPC Swaps & Body Sliders (`looks`)

- Browse the NPC looks: `gta6forge looks list [--who lucia|jason] [--category confirmed|nudist|club_beach|story|own|ambient] [--query "..."]`
  - `confirmed` (console-tested): `mandy`, `vicki`, `tal_sr` (Sexyy Red), `valentina`, `nicole`, `andrea` (Lucia); `hitman` (Niko Bellic), `drequan` (Jason).
  - `nudist` includes female nudist NPCs (`ped_5238feaf`, `ped_90e5d421`, etc.).
- List every body slider: `gta6forge looks sliders [--cat chest|butt_hips|thighs|muscle|weight|other]`
- Swap playermodel and/or apply body sliders (auto-saves restore backup to `workspace/look-backups/`):
  `gta6forge looks apply --who lucia --preset mandy [--parts face,hair,body,outfit] [--own-skin] [--clean] [--body thicc|thicc-belly|slim|max] [--body-scale 0.1..1.0] [--fat 0..3] [--slider chest-volume=0.6 --slider butt-shape=0.9] [--file ... | --cloud | --dry-run]`
  - Console tip: load playermodel-swapped saves manually from **Load Game** in GTA VI (not Continue).
  - `--parts face,hair` leaves the character's own body skin (head/body tone mismatch); include `body` for a matching skin. `faceOnly` looks (Andrea + a few) already use the player's skin.
  - `--fat 0..3` compensates for the game's fat scale (weight level 0..3, `$0x98a91935 = 4 x strength + weight`): the mass sliders shift by `(2 - fat) x 0.2`. Presets are tuned at level 2.
  - Sliders are absolute positions, not offsets; 0.1 steps (muscle/lift/height are 0.2, between-step values snap up).
- List a look's own clothes (NPC-only pieces included) and wear them:
  `gta6forge looks closet --preset vicki [--part outfit|body|face|hair]` / `gta6forge looks dress --who lucia --preset vicki [--ids id:state,...] [--file ... | --cloud]`
  - NPC-only garments are refused by the engine (`save_npc_only`): `closet` can list them, `dress` cannot write them. Only garments that also exist as player items can be worn.
- Restore original look: `gta6forge looks restore --who lucia|jason [--file ... | --cloud]`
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

- `gta6forge money inspect` / `gta6forge money set --who lucia|jason --kind cash|bank|savings|stash|pending --value <int|max> [--stacks] [--repair]`
- `gta6forge weapons inspect` / `gta6forge weapons add --who lucia|jason [--guns all|ids] [--fix-variants] [--max-ammo] [--missing-ammo all] [--consumables all]` / `weapons gear --data '{...}'`
- `gta6forge items search [words] [--kind ...] [--who ...]` / `items code <code>` / `items add` / `items remove-clothing` / `items remove-cosmetics` / `items equip` / `items repair`

## Category 5: Garage & Vehicles (`garage`)

- `gta6forge garage inspect` / `mods` / `partswap [--model ...]` / `presets`
- `gta6forge garage share --keys k1,k2` / `garage import --code "..."` / `garage edit --data '{...}'`

## Category 6: World, Physique & Teleport (`world`, `teleport`)

- `gta6forge world inspect` / `gta6forge world set [--time HH:MM] [--health full|<n>] [--armour full|<n>] [--who lucia|jason] [--strength 0-4] [--cardio 0-3] [--focus 0-3] [--weight 0-3] [--repair-body N] [--skills 99] [--meter-full] [--vest] [--relationship N] [--fog all|<region>] [--radio music|all] [--read-news] [--data '{...}']`
- `gta6forge teleport list [--area ...] [--query ...]` / `teleport ground --x X --y Y` / `teleport go --spot <id> | --x X --y Y [--z Z]`

## Category 7: Completion, Trophies & Power Tools (`completion`, `inspect`, `raw`, `patch`, `api`)

- `gta6forge inspect [--sections state,world,items,outfits,charlooks,glitches,storyhair,garage,completion,trophies]`
- `gta6forge completion inspect` / `export --format json|csv` / `apply [--cheats all] [--awards all] [--data '{...}']`
- `gta6forge raw browse [--section <sec> --path '[]']` / `raw patch --data '[...]'`
- `gta6forge patch --data '{...}'` — atomic multi-domain `/api/patch` combining any keys (`world`, `money`, `charLooks`, `npcDress`, `mmChar`, `outfitEditor`, `garage`, `completion`, etc.) in one write.
- `gta6forge api GET|POST /api/... [--file <save>] [--data '{...}']` — direct passthrough for any Save Garage endpoint.
