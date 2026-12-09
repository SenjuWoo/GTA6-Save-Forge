<div align="center">

<img src="docs/presentation/hero.jpg" alt="GTA 6 Save Forge: four of Lucia's outfits rendered in Save Garage's 3D viewer next to the forge's title" width="100%">

# GTA 6 Save Forge

**Outfits for Lucia in GTA VI story saves. Pick from a curated set, or describe a look in plain words and get it
with a 3D preview. Then install it into your Xbox cloud saves in one go.**

[![CI](https://github.com/SenjuWoo/GTA6-Save-Forge/actions/workflows/ci.yml/badge.svg)](https://github.com/SenjuWoo/GTA6-Save-Forge/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/SenjuWoo/GTA6-Save-Forge?color=ff4f9a)](https://github.com/SenjuWoo/GTA6-Save-Forge/releases/latest)
![Game](https://img.shields.io/badge/game-GTA%20VI-ffb03b)
![Platform](https://img.shields.io/badge/Windows-10%20%7C%2011-0078d4)
[![Needs Save Garage](https://img.shields.io/badge/needs-Save%20Garage-7a3cff)](https://savegarage.dev/download)
![Python](https://img.shields.io/badge/python-3.10%2B-3776ab)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[Start](#start-in-3-steps) · [Curated picks](#the-curated-picks-the-default-preset) · [Make an outfit](#make-an-outfit-from-words) · [Install](#install-the-curated-outfits) · [For AI agents](#for-ai-agents) · [Commands](#commands)

</div>

Built on [Save Garage](https://savegarage.dev/download). Save Garage reads, checks, backs up, writes and sends every
save; this forge decides which outfit goes where and shows you each one first.

> [!TIP]
> **Best paired with [Veyra-Xbox-NVIDIA](https://github.com/SenjuWoo/Veyra-Xbox-NVIDIA)**: stream GTA VI from your
> Xbox to your PC at 1440p with NVIDIA frame generation and AI video enhancement, with a real-time GPU face swap.

## What it does

- **Ten curated looks, installed by default.** One click fills Lucia's Saved Outfits list in every story save.
- **Describe a look, get it.** Plain words go in; matching garments, a game outfit name and a front/back 3D preview come out.
- **Xbox cloud install that doesn't fight the game.** It waits while GTA VI is running, redoes the work if the game saves mid-run, and verifies the cloud copy.
- **One-step undo.** Save Garage backs up every save before a send; menu 6 puts them back.
- **Any platform.** Share codes and outfit files for PS5 and friends, or write straight into a decrypted save.
- **Agent-ready.** JSON on every command, a plan router and a ready-made agent skill.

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

The menu does the rest: install, preview, make, list, presets, undo, capture, share and health check, each one
number away.

The first time, the Xbox app on your PC signs you in. Save Garage backs up your cloud saves before anything is sent,
and **6** puts them back.

## The curated picks (the default preset)

Ten looks, each checked in game. They fill the **Saved Outfits** list in this order, top first, under the game's own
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

Menu **3**, or:

```powershell
gta6forge make "black bandeau, black sarong, gold hoops, heels"
```

The forge picks the best match for each piece from Save Garage's catalogue (2,700+ garments for Lucia). It prefers
pieces Lucia already owns and pieces the game is known to keep. Then it renders a front and back preview and asks
whether to add the outfit to your preset (`my-outfits` unless you name one).

![gta6forge make turning "red bikini top, denim shorts, aviators, gold hoops, white sneakers" into five garments, with the rendered front and back](docs/presentation/make-demo.jpg)

- **Base layer by default:** the outfit gets the base layer in place of the game's default underwear, unless you
  ask for underwear or say `with underwear` (`--under keep`).
- Colours and materials count: `white pleated mini`, `denim shorts`, `leopard`.
- `--name "Afternoon Delight"` picks one of the game's outfit names. Without it, the forge picks one you haven't used.
- Put words you never want picked automatically (say `denim, leather`) in `workspace/settings.json` under `"avoid"`.
  Naming one of those words in a request still wins.
- Pieces the game strips from saved outfits are never picked; see [Known game behaviour](#known-game-behaviour).
- Want exact pieces? Find them with `gta6forge catalog bandeau --colour black`, then run
  `gta6forge make --ids 28d00594,b348c562,fa01d66f`.

Install your own set with menu **1** after choosing it as the default in **5**, or with
`gta6forge install --preset my-outfits`.

## Install the curated outfits

Menu **1**, or:

```powershell
gta6forge install --dry-run
gta6forge install
```

For each story save in your Xbox cloud, the forge:

- downloads it (Save Garage keeps a backup);
- puts the outfits into Lucia's saved-outfit slots in list order;
- has Save Garage check every piece;
- sends the save back and checks the cloud copy.

**Before you run it, quit GTA VI on the Xbox:** Xbox button > highlight GTA VI > Menu > Quit. If the game is still
running, the forge waits up to 15 minutes and sends as soon as the cloud unlocks. If the game saves while the forge
runs, it downloads again and redoes the work by itself.

- `--only 1,3,7` installs just those outfits.
- `--saves SARC0002` changes just that save.
- The outfit Lucia is wearing when the game saved stays as it is. Change into another outfit in game, then run the
  install again to fill that slot.
- Run it again any time the game resets her wardrobe.

### PS5 and other platforms

- `gta6forge share` writes a Save Garage outfit file and share codes. In Save Garage, use **Outfit editor > Import a
  shared outfit**. Works on any platform Save Garage supports.
- `gta6forge file C:\path\SARC0001` writes the preset into a decrypted save file on your PC, saved next to it.

## Preview limits

Previews come from Save Garage's own 3D viewer, rendered off-screen on your GPU in a hidden Edge or Chrome. Each
preview takes about 15 seconds. The viewer shows a few things differently from the game:

- The base layer shows as a skin-tone layer. The game draws it differently.
- Some tops show small red marks. The game draws them normally.
- Some models have no textures in the viewer, so they draw plain white or tan (several blazers, leopard prints).
  The line under each preview names the real colour.
- Body chains show as dots.
- The black sarong looks solid. In game it is sheer.

## Known game behaviour

From in-game tests; the data lives in [`known-limits.json`](src/gta6forge/knowledge/known-limits.json).

- **Dropped from saved outfits:** the game removes these when the save loads.
  - Bathrobe
  - Tie Front Shrug
  - Long Buttoned Beach Shirt (you can still wear it from the wardrobe)
  - Sport Motorcycle Helmet
  - Lab coat
  - Nightgown
  - Demon strap top
- **Helmet:** the costume Motorcycle helmet stays only when the ponytail hair piece is in the same outfit. The forge
  adds the ponytail for you.
- **Trousers coming back:** putting on glasses, hats and other accessories from the gameplay menu can bring trousers
  back. Pick the saved outfit again. Nothing in a save can stop this.
- **Helmets and masks coming off:** they can come off when you change from the wardrobe. Put the outfit in a car
  trunk and change from the trunk instead.

## For AI agents

Every command speaks JSON when piped, or with `--json`. Exit codes:

| Code | Meaning |
|---|---|
| 0 | Done |
| 1 | A check failed |
| 2 | Stopped; the reply carries `error`, `code` and `fix` |
| 130 | Cancelled |

`gta6forge doctor` checks the setup. `gta6forge guide` lists the commands this version has. `gta6forge plan "<request>"`
routes a request to the right command.

![gta6forge doctor with every check green, and a catalogue search for black bandeaus](docs/presentation/install-check.png)

The agent is the "AI" in describe-to-outfit:

1. Read the catalogue with `catalog`.
2. Choose garment ids.
3. Call `make --ids ... --save`.

The forge works out each piece's state, applies the known limits and renders the preview. Install the skill for
Claude Code and other agents with `Install.ps1`; see [skills/gta6-save-forge/SKILL.md](skills/gta6-save-forge/SKILL.md).

## Commands

| Command | What it does |
|---|---|
| `gta6forge` | The menu |
| `install [--preset] [--only] [--saves] [--dry-run] [--yes]` | Put a preset into your Xbox cloud saves and send them |
| `restore` | Put back the cloud saves from before the last send |
| `preview [--preset] [--only] [--views front,side,back]` | 3D preview sheet of a preset |
| `make "<words>" [--ids] [--name] [--under keep] [--add-to] [--save]` | New outfit from a description |
| `catalog [words] [--cat] [--colour] [--owned]` | Search Lucia's garments |
| `show [--preset]` / `presets [--default id]` | Your presets |
| `capture [--save SARC0002] [--name]` | Your in-game saved outfits into a new preset |
| `share [--preset]` | Save Garage outfit file and share codes |
| `file <decrypted save> [--preset]` | Write a preset into a save file on this PC |
| `doctor [--live]` / `guide` / `plan "<request>"` | Health check, command list, request routing |

`Install.ps1` is optional. It adds a venv, puts `gta6forge` on your PATH and installs the agent skill.
`START-HERE.bat` works without it.

## Where things go

The forge writes only to its own `workspace/` folder:

- `presets/`: the presets you make or capture
- `previews/`: preview pictures
- `share/`: share files
- `logs/`: run logs
- `cache/`: a cached copy of Save Garage's catalogue, plus a small private wardrobe file describing your save

Set `GTA6FORGE_HOME` to keep `workspace/` somewhere else. Nothing in `workspace/` is uploaded anywhere.

## Troubleshooting

- **Something's off:** run menu **9** (`gta6forge doctor --live`). Each failed check says how to fix it.
- **"GTA VI is still running on the Xbox":** quit the game fully. Quick Resume counts as running.
- **"The Save Garage app is open":** close it. The forge starts Save Garage's engine itself.
- **A piece didn't stay on:** add it to [an issue](https://github.com/SenjuWoo/GTA6-Save-Forge/issues) with its
  garment id, so the known-drops list can learn it.

## Credits

[Save Garage](https://savegarage.dev) does the save work: decryption, checks, backups and the 3D models. The forge
doesn't bundle any of it. Garment names come from Save Garage's catalogue. MIT licence, by SenjuWoo.
