<div align="center">

<img src="docs/presentation/hero.jpg" alt="GTA 6 Save Forge: four of Lucia's outfits rendered in Save Garage's 3D viewer next to the forge's title" width="100%">

# GTA 6 Save Forge

**Full AI-ready & human-friendly GTA VI save forge via Save Garage — Lucia & Jason outfits, NPC playermodel swaps, body sliders, salon, money, weapons, garage, world, teleport, completion, and 3D previews.**

[![CI](https://github.com/SenjuWoo/GTA6-Save-Forge/actions/workflows/ci.yml/badge.svg)](https://github.com/SenjuWoo/GTA6-Save-Forge/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/SenjuWoo/GTA6-Save-Forge?color=ff4f9a)](https://github.com/SenjuWoo/GTA6-Save-Forge/releases/latest)
[![Game](https://img.shields.io/badge/game-GTA%20VI-ffb03b)]()
![Platform](https://img.shields.io/badge/Windows-10%20%7C%2011-0078d4)
[![Needs Save Garage](https://img.shields.io/badge/needs-Save%20Garage-7a3cff)](https://savegarage.dev/download)
![Python](https://img.shields.io/badge/python-3.10%2B-3776ab)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[Start](#start-in-3-steps) · [7 Categories](#what-it-offers-7-categories) · [Playermodels & Sliders](#playermodels-npc-swaps--body-sliders) · [Outfits](#make-an-outfit-from-words) · [For AI agents](#for-ai-agents) · [Commands](#commands)

</div>

Built on [Save Garage](https://savegarage.dev/download). Save Garage reads, checks, backs up, writes and sends every
save; this forge organizes everything into **7 clear categories**, shows **What You Will Get & What to Expect** before
any write, and lets both people and AI agents drive every feature in one command.

> [!TIP]
> **Best paired with [Veyra-Xbox-NVIDIA](https://github.com/SenjuWoo/Veyra-Xbox-NVIDIA)**: stream GTA VI from your
> Xbox to your PC at 1440p with NVIDIA frame generation and AI video enhancement, with a real-time GPU face swap.

## What it offers (7 categories)

Run `gta6forge capabilities` at any time to see the live categorized map. The catalogue sizes come from the Save Garage
you have installed, so they are not quoted here: `capabilities` reports the live counts (`--live` adds garments and items).

| # | Category | What you get | What to expect |
|---|---|---|---|
| 1 | **Outfits & Wardrobe** | Lucia & Jason garments, built-in game outfits + modded/tryhard/costume looks, nudist/NSFW base layers, describe-to-outfit `make --variants N`, 3D previews, cloud/local install, `SG1-L`/`SG1-J` codes | Lucia curated & cloud install tested in game; Jason & try-on costumes clearly flagged before write |
| 2 | **Playermodels & Body Sliders** | NPC swaps (`charLooks`), body sliders (`chest-volume`, `butt-shape`, `muscle-*`, `weight-*`), `npcDress`, raw `mmChar` glitches & `PlayerPed` swaps | Console-confirmed NPCs (`mandy`, `vicki`, `tal_sr`, `valentina`, `hitman`, `nicole`, `andrea`, `drequan`) vs experimental flagged upfront; auto-backups before every swap; load via **Load Game** on console |
| 3 | **Salon & Style** | Barber hair/colour/brows/lashes/beard (+ beard reset), Lucia story hairstyles & repair, parlour tattoos, manicure/pedicure nails | Uses Save Garage's clean single-row rules so hair/makeup/tattoo shops stay usable |
| 4 | **Money, Weapons & Items** | Cash, bank (with BuckMe repair & stacks), stash, savings, pending, every catalogue item, guns, variants, ammo, consumables, gun gear, equip-by-hash, wardrobe cleanup | Values clamp cleanly to Save Garage caps; duplicates skipped |
| 5 | **Garage & Vehicles** | Inspect parked vehicles & properties, mods, cross-car part swaps, build presets, plates, police sirens/kits, vehicle share codes & imports | Validated through Save Garage's Garage engine |
| 6 | **World, Physique & Teleport** | Clock, health, armour, protagonist meter/skills/vest/relationship, strength/cardio/focus/weight & body repair, map fog reveal, radio, contacts, news, named/coordinate teleport | Top strength pins weight to 0 automatically so gym progression does not lock |
| 7 | **Completion, Trophies & Power Tools** | Every completion module and trophy, JSON/CSV progress export, raw `/api/savedata` browser/patch, atomic multi-domain `patch`, direct `api` passthrough | Every write supports `--dry-run` first, shows **What You Will Get / What to Expect**, and keeps Xbox cloud upload gated behind `--yes` |

<table align="center"><tr>
<td align="center" width="32%"><img src="docs/presentation/turntable.gif" alt="Turntable of the street biker look: racer jacket, helmet, black sarong, gloves and thigh-high boots" width="100%"><br><sub>The street biker pick turning in the 3D preview</sub></td>
<td align="center" width="68%"><img src="docs/presentation/menu-install.png" alt="START-HERE.bat menu with install picked: both story saves written, sent and verified in the Xbox cloud" width="100%"><br><sub>START-HERE.bat installing the set into two story saves</sub></td>
</tr></table>

## Start in 3 steps

1. Install **[Save Garage](https://savegarage.dev/download)** and open it once. It brings its own Python, so you need
   nothing else.
2. Get this forge: download **GTA6-Save-Forge-win64.zip** from [Releases](https://github.com/SenjuWoo/GTA6-Save-Forge/releases/latest) and unzip it, or `git clone https://github.com/SenjuWoo/GTA6-Save-Forge`.
3. Close GTA VI on the Xbox (fully quit it, not just Quick Resume), close the Save Garage app, then double-click
   **`START-HERE.bat`**.

The first time, the Xbox app on your PC signs you in. Save Garage backs up your cloud saves before anything is sent,
and **Undo (`restore`)** puts them back.

## Playermodels, NPC swaps & body sliders

Save Garage supports two ways to change how Lucia or Jason looks:

1. **Character Looks (`charLooks` — console-confirmed method):** Keeps `PlayerPed` intact and writes the target NPC's face, hair, body, and/or outfit into the character's look records and worn cache.
   - Browse every look in Save Garage's live catalogue by category: `gta6forge looks list --who lucia --category confirmed` (Mandy, Vicki, Sexyy Red, Valentina, Nicole, Andrea) or `--category nudist` / `club_beach` / `story` / `ambient`, or `--who jason --query niko`. Save Garage 1.69.0 adds 105 whole people for Lucia, body and skin included (ids `cm_...`, `wholeBody` in `--json`).
   - Combine with any of the **body sliders** (`gta6forge looks sliders`):
     ```powershell
     gta6forge looks apply --who lucia --preset mandy --slider chest-volume=0.6 --slider butt-shape=0.9 --dry-run
     gta6forge looks apply --who lucia --body thicc --cloud --saves "Child's Play" --yes
     ```
   - **Head swap with matching skin:** `gta6forge looks headswap --who lucia --preset vicki` puts the look's face and hair on the character and brings the look's body skin too, so head and body match (the fix proven on an Xbox for the mismatched-skin head). `--skin own` instead keeps the character's own skin under the look's head (Save Garage's "Keep the character's own skin", offered on confirmed looks since 1.63.0; not console-tested yet).
   - **Reset the body sliders** to the plain build: `gta6forge looks reset-sliders --who lucia` (Save Garage 1.64.0; skin and look stay).
   - **Save Garage opt-ins:** `looks apply --redraw` (1.64.0, Vicki only: also writes her hair colour and body into empty render slots, experimental), `--add-pieces` (1.62.0, Niko Bellic's other recipe pieces on Jason).
   - Before the first swap the character's own look is kept in `workspace/look-backups/` (Save Garage only hands it out while the character wears their own look), so `gta6forge looks restore --who lucia` puts it back byte for byte. If the game rewrote the look since (`restore_mismatch`), `looks restore --anyway` writes the kept face, hair and body over the records as they are now.
   - **Eye colour:** `gta6forge looks eyes --who lucia` lists the colours, `--colour blue --dry-run` previews one (Save Garage 1.70.0, experimental; the "own eyes" rows put the original back). Older versions left the worn outfit on the old eyes, and the game could then show none.
   - **Other characters' clothes, chains and badges that can draw in game:** `gta6forge looks npc-wear --who lucia|jason` lists them (over 2000 each; Save Garage's hand-picked ones come first), `--query "bikini vicki"` searches, `--piece "roxy gold"` puts them on the outfit the character has on, together with the drawing data the game needs (Save Garage 1.68.0, experimental). A save has at most ten free render slots per character; a look swap can fill them, and Save Garage then answers `no_cache_room`.
   - **Mandy without the mark on her right hand:** `looks apply --preset mandy --no-hand-mark` (Save Garage 1.67.0, experimental).
   - Dress an active NPC look directly without stripping its look pieces: `gta6forge looks dress --who lucia --ids <id1,id2>`. NPC-only pieces: add `--force` (Save Garage 1.63.1) and `--wear` to have them load on (1.64.0); both experimental, the game may not draw them on the player body.
   - The clothes made for a character, over any look or your own: `gta6forge looks dress --who lucia --preset vicki --as-outfit --dry-run` (Save Garage 1.69.0, experimental). Pieces the game cannot draw are left out and named.
   - **Resolve the slot first.** The game loads the newest manual save, so a new save made in game moves the target and later writes to the old slot look like nothing happened. `gta6forge saves` lists them; pass the newest slot plus its autosave. An autosave that already matches answers `no_change` and stops the batch — send the remaining slot on its own.
   - Tested order on Lucia, with salon hair and make-up: **Andrea > Mandy > Vicki**. Andrea is `faceOnly` (no skin seam), Mandy is a full face/hair/body swap, and Vicki needs `body` in the parts or the head/body tones disagree. Full write-up: [`docs/FINDINGS.md`](docs/FINDINGS.md).
2. **Character Glitches (`mmChar` — experimental):** Add or drop any raw look-kit hash (`looks glitch-catalog`) or swap the `PlayerPed` hash directly (`looks glitch --model cs_vicki`). Marked `experimental-untested` in every preview.

## The curated picks (the default preset)

Ten looks, each checked in game. They fill Lucia's **Saved Outfits** list in this order, top first, under the game's own
outfit names.

![Two curated picks rendered front and back: the black bandeau with short sarong, and the white twist halter with white pleated mini](docs/presentation/curated-picks.jpg)

| # | In-game name | The look |
|---|---|---|
| 1 | Meet the Heders | Black bandeau, short black sarong, gold hoops, ankle-strap stilettos |
| 2 | Afternoon Delight | Bigness bra top, black pleated mini, stilettos |
| 3 | Delivery Method | Black sequin single-breasted blazer, stilettos |
| 4 | Dealer's Choice | Stage outfit: corset, choker, fishnet sleeves, thigh-high boots |
| 5 | Day Release | Pullover hoodie with the hood up, white high-tops |
| 6 | Breakfast Run | Korean street: white twist halter, white pleated mini, socks, sneakers |
| 7 | The End of the Road | Street biker: racer jacket, full helmet, black sarong, gloves, thigh-high boots |
| 8 | The AudaCity | Beach: glitter bikini top, body chains, zipped hoodie, visor, aviators |
| 9 | Bird in the Hand | Fishnet tights set |
| 10 | Prologue | Base layer |

## Make an outfit from words

```powershell
gta6forge make "black bandeau, black sarong, gold hoops, heels"
gta6forge make "nudist" --who jason
```

The forge picks the best match for each piece from Save Garage's live garment catalogue for that character. It prefers
owned pieces and pieces the game keeps, renders a front and back 3D preview, and optionally saves to your preset.

![gta6forge make turning "red bikini top, denim shorts, aviators, gold hoops, white sneakers" into five garments, with the rendered front and back](docs/presentation/make-demo.jpg)

- **Base layers:** Lucia gets her base layer (`c0c41438` + `de83cfed`) automatically unless underwear is requested or `--under keep`. Jason gets his nudist base layer (`5de8bb60`) when nudist/naked/commando/base-layer is requested or `--under base`.
- **NSFW & costume search:** `gta6forge catalog --who lucia --nsfw` or `gta6forge outfits-builtin --group modded`.
- **Variants:** `--variants 3` generates up to 3 distinct outfit variations on one preview sheet.
- **Exact IDs:** `gta6forge make --ids 28d00594,b348c562,fa01d66f --save`.
- **Two pieces on one spot:** `--layer` keeps both (a skirt over a sarong, a second pair of socks) instead of the first only; the outfit is marked layered and `install` sends Save Garage 1.64.0's experimental slot-clash relax with it (`install --layer` does it for any preset). Fishnet tights under one pair of briefs, bikini bottoms or a thong already go through without it. The game may hide a layered outfit on a console.
- **Untested ways of wearing:** `install --allow-untested` lets a piece no save shows worn go on in Save Garage's best guess (experimental).

## Install the curated outfits

```powershell
gta6forge install --dry-run
gta6forge install
```

- `--who lucia|jason` targets either character (defaults to the preset's character).
- `--only 1,3,7` installs just those outfits; `--saves SARC0002` changes just that save.
- **Quit GTA VI fully on the Xbox** before running. If the game saves mid-run, the forge downloads again and redoes it.
- **PS5 / local saves:** `gta6forge share` writes `.sgoutfit.json` + `SG1-L`/`SG1-J` codes; `gta6forge file <SARC000N>` writes directly to a decrypted save.

## Preview limits

Previews come from Save Garage's own 3D viewer, rendered off-screen on your GPU in a hidden Edge or Chrome (`--kind outfit|garment|vehicle|weapon`). The viewer draws a few things differently from the game:

- The base layer shows as a skin-tone layer.
- Some tops show small red marks; some untextured models draw white or tan (the piece list names the real colour).
- Body chains show as dots; the black sarong looks solid in the viewer (sheer in game).

## Known game behaviour

From in-game tests; the data lives in [`known-limits.json`](src/gta6forge/knowledge/known-limits.json) and the full
write-up in [`docs/FINDINGS.md`](docs/FINDINGS.md).

- **Dropped from saved outfits:** Bathrobe, Tie Front Shrug, Long Buttoned Beach Shirt, Sport Motorcycle Helmet, Lab coat, Nightgown, Demon strap top.
- **Helmet:** the costume Motorcycle helmet (`71f2afc0`) stays only with ponytail (`c3705dc9`), added automatically.
- **Masks & helmets:** may come off from the wardrobe — put the outfit in a car trunk and equip from the trunk.
- **Playermodels on console:** load the edited save manually from **Load Game** (not Continue).
- **`mmChar` PlayerPed swaps are ignored by the game.** The hash is written (and stays in the cloud save) but the game loads the player's own model; use a `charLooks` look instead.
- **NPC-only garments in saved outfits are refused** (`save_npc_only`). Over an active NPC look, `looks dress --force` (Save Garage 1.63.1+) writes them into the worn record and `--wear` (1.64.0) marks owned ones worn; not console-tested, and the game may not draw a piece made for another body.
- **Face and body skin are separate kits:** `--parts face,hair` leaves the character's own body tone (mismatched head); include `body` for a matching skin, which `looks headswap` does. `faceOnly` looks (Andrea and a few others) use the player's own skin, so their head swaps cleanly. Complexion and fine skin overlays live in the game model, not the save, so a small tone difference can remain on some looks.
- **Auto-continue after a look swap** can draw limbs see-through until the render cache rebuilds: load the slot from **Load Game**.
- **Photo mode / camera locks are not in the save:** a locked and an unlocked save had byte-identical `Camera`, `Photos`, `PhotosBitset` and `photoIds` sections.
- **Body sliders are absolute, not additive**, and the game's fat scale (weight level 0–3) stacks on top: `--fat 0..3` shifts the four mass sliders by 0.2 per level away from the tuned level 2.

## For AI agents

Every command speaks JSON when piped, or with `--json`. The agent contract (output, exit codes, non-interactive rules, release) is [AGENTS.md](AGENTS.md).

1. Run `gta6forge guide` (every command in one line; `gta6forge guide <command>` for its options), `gta6forge capabilities` (all 7 categories + the live catalogue counts) and `gta6forge inspect` (reads current save state).
2. Use `catalog`, `outfits-builtin`, `looks list`, `looks sliders`, `items search`, `teleport list` to pick exact hashes/sliders.
3. Preview any mutation with `--dry-run` (reads `whatYouGet`: changes, evidence tier, expectations, backup info, exact `edit` JSON), then write with `--file <SARC000N>` or `--cloud --yes`.
4. Combine multiple subsystems in a single save write with `gta6forge patch --data '{...}'`, or hit any Save Garage endpoint with `gta6forge api GET|POST /api/...`.

Install the skill for Claude Code and other agents with `Install.ps1`; see [skills/gta6-save-forge/SKILL.md](skills/gta6-save-forge/SKILL.md).

## Commands

| Category | Commands |
|---|---|
| **Outfits & Wardrobe** | `catalog`, `outfits-builtin`, `make`, `preview`, `presets`, `show`, `install`, `capture`, `share`, `file` |
| **Playermodels & Sliders** | `looks list\|sliders\|apply\|headswap\|reset-sliders\|restore\|closet\|dress\|eyes\|npc-wear\|glitch\|glitch-catalog` |
| **Salon & Style** | `salon inspect\|barber\|story-hair\|tattoos\|nails` |
| **Money, Weapons & Items** | `money inspect\|set`, `weapons inspect\|add\|gear`, `items search\|code\|add\|remove-clothing\|remove-cosmetics\|equip\|repair` |
| **Garage & Vehicles** | `garage inspect\|mods\|partswap\|presets\|share\|import\|edit` |
| **World, Physique & Teleport** | `world inspect\|set`, `teleport list\|ground\|go` |
| **Completion & Power Tools** | `capabilities`, `saves`, `inspect`, `completion inspect\|export\|apply`, `raw browse\|patch`, `patch`, `api`, `restore`, `doctor`, `guide`, `plan` |

## Where things go

The forge writes only to its own `workspace/` folder (`presets/`, `look-backups/`, `previews/`, `share/`, `logs/`, `cache/`). Set `GTA6FORGE_HOME` to keep `workspace/` somewhere else. Nothing in `workspace/` is uploaded anywhere.

## Credits

[Save Garage](https://savegarage.dev) does the save work: decryption, checks, backups and the 3D models. The forge doesn't bundle any of it. MIT licence, by SenjuWoo.
