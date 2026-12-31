# Changelog

## 0.13.2

Checked against Save Garage 1.70.0. On a copy of a story save it writes a slider reset, a bank edit, a health edit, a chain on Jason, the Niko look and one character's outfit byte for byte as 1.69.1 does. The other looks and the outfit preset differ on purpose: 1.70.0 writes more of the drawing data the game needs, a look's own hair colour among it. Nothing new here has been loaded on a console by this project.

- **`looks eyes` now needs Save Garage 1.70.0.** Older versions put the new eyes into the look but left the outfit the character wears on the old ones, and the game could then show no eyeballs. On those versions the command stops with `save_garage_too_old` and a fix. If a save has this already, pick the colour again.
- With Save Garage 1.70.0 `looks list` shows more people and hairstyles, and far more looks accept `--own-skin`.

## 0.13.1

- **Read commands answer from the save you name.** `salon`, `money`, `world`, `weapons`, `garage`, `completion` and `raw browse` took `--save` and then read the newest save. They now read the named one, refuse a name that does not exist, and say in `save` which one answered.
- `world set --time` refuses a time that is not one (`noon`, `25:99`), and any value nobody checked gives a named error in the JSON answer instead of a Python traceback.

## 0.13.0

Checked against Save Garage 1.69.1. On a copy of a story save it writes a look swap (Andrea), body sliders, a slider reset, an outfit preset, a bank edit and a health edit byte for byte as 1.68.0 does. The Vicki look differs on purpose: since 1.69.0 Save Garage writes her tattoos after her skin. Nothing new here has been loaded on a console by this project.

- **105 whole people for Lucia, body included.** Save Garage 1.69.0 keeps them beside its other looks, where `looks list` did not see them and `looks apply` refused their ids. Both know them now: `looks list --query hostess` shows them, `wholeBody` marks them in the JSON output.
- **`looks dress --preset <look> --as-outfit`** puts on the clothes made for a character, over any look or over Lucia's or Jason's own (Save Garage 1.69.0). Their own garments come off where the outfit has one for that part of the body; pieces the game has no drawing data for are left out and named. A second outfit takes the first one off, and `looks restore` brings back the clothes worn before the first.
- `looks closet` lists the clothes of the new people too.
- The look "Alien" is gone from the list, as in Save Garage: there was nothing in it to write.

## 0.12.0

Checked against Save Garage 1.68.0. On a copy of a story save the 1.68.0 engine writes a look swap, a head swap that keeps the character's own skin, a slider reset, an outfit preset, a bank edit and a health edit byte for byte as 1.64.0 does. `looks eyes` and `looks npc-wear` were written by the real engine to save copies and read back; neither has been loaded on a console by this project.

- **`looks eyes` and `looks npc-wear` now need Save Garage 1.68.0.** 1.66.0 and 1.67.0 list both, but drop the edit before it reaches the save and answer `no_change`. On those versions the commands stop with `save_garage_too_old` and a fix.
- **`looks npc-wear` handles the full list.** 1.68.0 offers over 2000 pieces for each character instead of eleven in total. The list shows 20 rows, Save Garage's hand-picked pieces first; `--query "bikini vicki"` searches it, `--limit` and `--full` show more. A piece's whole name wins over longer names that contain it and an unclear name lists ten matches at most.
- **A look part the save can't take stops the command.** Since 1.68.0 Save Garage saves the other edits of a patch without that part and only notes it in its log. The forge now stops with `part_not_applied` and the reason, and writes and sends nothing. Other picks Save Garage leaves out are shown under the result.
- **Fixed: `world set --health full` always failed** with `save_bad_request`. It now writes 250, the value Save Garage's own Fill button uses.
- **Fixed: `world set --armour <number>` was dropped without a word.** Save Garage can only fill armour, so a number now stops with `bad_args`; use `--armour full`.

## 0.11.0

Checked against Save Garage 1.67.0 and synced with what 1.66.0 and 1.67.0 added. The new options are experimental and none has been loaded on a console by this project; each says so in its dry run.

- **`looks eyes`:** change a character's eye colour. Without `--colour` it lists the colours the installed Save Garage offers; the "own eyes" rows put the original back.
- **`looks npc-wear`:** wear NPC-only chains, pants and badges that a forced garment could not show, because the drawing data the game needs is written with them. Without `--piece` it lists the pieces.
- **`looks apply --preset mandy --no-hand-mark`** (also on `looks headswap`): Mandy without the make-up decal that shows as a mark on the right hand.
- **Fixed: `money set --kind stash` could cost you money.** Save Garage up to 1.65.0 could write a bed-stash edit over cash waiting in the mailboxes. The command now needs 1.66.0, which edits only the stash, and stops with a fix on an older one.
- `looks list` and the `looks apply` dry run tell which parts of a look the game has no drawing data for, so you know before a transfer when hair or its colour will load as the character's own.
- `plan` sends eye-colour and NPC-clothes asks to the new commands.

## 0.10.2

Checked against Save Garage 1.65.0. Its API reference changes only in the version, and on a copy of a story save the 1.65.0 engine writes `looks apply --preset andrea`, `looks headswap` (both skins) and `looks reset-sliders` byte for byte as 1.64.0 does. The new built-in looks (the redneck as a full look, Alien, Mangrove, Bella and the PG tattoo artist) come through the live look catalogue.

- **Fixed: `looks glitch-catalog` stopped with `no_slot`.** Save Garage serves the mmChar kit catalogue only for an open save, so the command now opens the newest local save copy read-only, reads the catalogue and closes it again. Without a local copy it stops with `no_save_file` and a fix.

## 0.10.1

- Agent docs: `AGENTS.md` has a learning-loop rule. An agent reads the local `lesson-inbox/` before working and closes each lesson on its merits, and hands anything another tool's owner should not have to rediscover to that owner with the AI bundle's `lesson.py drop`, not only defects. The release-zip test allows those two names, which never ship.

## 0.10.0

Synced with Save Garage 1.63.0-1.64.0. Every new option was written by the real 1.64.0 engine to a copy of a story save and read back; none has been loaded on a console yet, and each says so in its dry run.

- **`looks headswap --preset <look>`:** a head swap with matching skin in one command. The default writes the look's face, hair and body skin, the fix for the light-head-on-darker-body seam that was proven on an Xbox. `--skin own` keeps the character's own skin under the look's head instead (Save Garage's `ownSkin`, offered on confirmed looks since 1.63.0). A look that brings no other skin (Andrea) never sends `ownSkin`.
- **`looks reset-sliders`:** every body slider back to the plain build (1.64.0 `resetShape`); skin and look stay.
- **`looks apply --redraw`** (1.64.0, Vicki only): also writes her hair colour and body into empty render slots. **`--add-pieces`** (1.62.0): Niko Bellic's other recipe pieces on Jason. A look that can't take an opt-in stops with `bad_args` before anything starts.
- **`looks restore --anyway`** (1.61.0): after `restore_mismatch`, writes the kept copy's face, hair and body over the records as they are now.
- **`looks dress --force` / `--wear`** (1.63.1 / 1.64.0): NPC-only and other-body pieces go into the worn record; `--wear` also marks owned ones worn so they load on. Look pieces are declined by Save Garage and named in its log.
- **Two pieces on one spot:** `make --layer` keeps both pieces at one wardrobe slot (a skirt over a sarong) and marks the outfit layered; `install` then sends 1.64.0's `allowSlotClash`, and `install --layer` does it for any preset. Without it Save Garage refuses `slot_clash`, which now says to add `--layer`. `install --allow-untested` sets Save Garage's `allowUntested`.
- **Fixed: the look backup before a swap was never written.** The pre-write hook read `/api/charlooks/now`, which has no copy of the own look, and skipped silently. It now reads `own` from `/api/items` (Save Garage hands it out only while the character wears their own look, so the first swap keeps it). On a save copy, `looks restore` from it gave back the pre-swap file byte for byte.
- **Fixed: `inspect` always said `playermodels: own`.** It now reports the look each character wears (`lucia=vicki`).
- An option an older Save Garage lacks stops with `code: save_garage_too_old` and a fix, before the engine starts.
- The look catalogue cache records what Save Garage allows per look (`ownSkin`, `redraw`, `addPieces`) and is read again from Save Garage once (`charlooks-v2-<version>.json`). The new looks in 1.64.0 (Raina Koleva, Nate Bozer, Kordell, Francisco Delgado, the redneck and SWAT peds) and the SWAT and Vicki outfits come through the live catalogue.
- `plan` sends "head swap", "face swap" and "skin mismatch" asks to `looks headswap`, and "reset body sliders" to `looks reset-sliders`.
- Known limits: complexion and fine skin overlays live in the game model, so a small tone difference can remain on some looks; auto-continue after a swap can draw limbs see-through until a manual Load Game (Save Garage GitHub #552).

## 0.9.1

- **The documented installer runs under Windows PowerShell 5.1 again.** In 0.9.0, `powershell -NoProfile -ExecutionPolicy Bypass -File Install.ps1` stopped with a Python `NameError` before changing anything: its base-interpreter probe passed `"_base_executable"` inside a single-quoted `python -c` argument, and Windows PowerShell 5.1 strips inner double quotes from native arguments. The probe is now written outer double, inner single, a failed probe falls back to the `python` on PATH with a message instead of stopping, and a failed `venv` step stops with its own error. `Install.ps1 -DryRun` now runs the probe too and prints the interpreter it would build from.
- **The installer is checked under 5.1:** a test runs `Install.ps1 -DryRun` under `powershell.exe` (with `PSModulePath` cleared) on Windows, another fails on any `python -c` in a `.ps1` written the other way round, and the Windows CI legs run the same dry run.
- **No fixed catalogue counts:** help text, `capabilities`, the README, the skill and the package description no longer quote Save Garage 1.60 catalogue sizes (1,306 looks and the like; 1.63.0 lists more). The sizes come from the installed Save Garage: `gta6forge capabilities` reports the live counts (`--live` adds garments and items). A test fails on any exact count in those texts.

## 0.9.0

- **`plan` sends look and body asks to `looks`:** "make lucia thicc", "look like andrea", "curvy body shape" and "closet" now route to `looks apply` (example: `looks apply --who lucia --preset andrea --body thicc --fat 2 --dry-run`) instead of the outfit maker. "Fat" routes to `world` (the game's own weight level). Garment asks such as "black bikini" or "slim fit black dress" still go to `make`.
- **A wrong look id stops the dry run:** `looks apply --preset nosuchlook --dry-run` exits 2 with `code: unknown_look`, up to five close matches and a `next` command. When the look catalogue cannot be read, the dry run still runs and says the id was not checked.
- **`guide` is small by default:** one line per command (about 4 KB instead of 35 KB). `guide <command>` lists its actions, `guide <command> <action>` its options, `guide --full` everything.
- **Bounded listings:** `looks list`, `catalog`, `outfits-builtin`, `items search`, `teleport list` and `looks glitch-catalog` return 20 rows by default; `--full` returns every match. `looks sliders` leaves out the per-step kit ids unless `--full`.
- **Usage errors under `--json`** (or piped) are one JSON envelope on stdout, `code: bad_args` with `fix` and `next` (the guide command for that subcommand), exit 2, stderr empty. JSON is compact when piped.
- **`doctor` reports installed-skill drift** by content hash (the copies in `~/.claude/skills` and `~/.agents/skills`) and configured paths that no longer exist, as warnings with a fix.
- **Smaller download:** the portable zip ships the Markdown docs, `AGENTS.md` and `CLAUDE.md`, and no longer carries the 2.9 MB of README art from `docs/presentation/`. A local `build_release.py` clears earlier builds first, so `SHA256SUMS.txt` lists only this version.
- **The download carries every file its docs name:** `STATE.md`, `PLAN.md`, `DECISIONS.md`, `scripts/build_release.py` and `tests/` now ship in the zip, so `Install.ps1` run from the download no longer stops with "tests failed" (its test step had no `tests/run_tests.py` to run), and the `python tests/run_tests.py` verify step in `AGENTS.md` works there. A release test reads every backtick-quoted file name in the shipped docs and fails when the zip lacks one that is not on its short repo-or-runtime-only list.
- `AGENTS.md` is the one home of the agent contract (with the release steps, ending with `Install.ps1`); `CLAUDE.md` loads it. CI adds Python 3.14; CodeQL and Dependabot (GitHub Actions) are configured. The release workflow no longer replaces published assets.

## 0.8.0

- **Console findings completed.** `docs/FINDINGS.md` now carries the tested look ranking (Andrea > Mandy > Vicki on Lucia, with the reason each one behaves differently), and the slot discipline that decides whether a send is visible at all: the game loads the newest manual save, a new save in game moves that target, and an already-current autosave answers `no_change` and stops the batch.
- `STATE.md` records the same rules so a resumed session does not repeat the wasted sends.

## 0.7.1

- **The portable zip now ships `docs/`**, so `docs/FINDINGS.md` (the console findings) travels with the download instead of living only in the repo. A release test builds the zip and asserts the file is inside.

## 0.7.0

- **`docs/FINDINGS.md`:** everything proven on a console in one place — slider semantics and steps, the fat-scale maths, look parts and skin, what the game ignores (`mmChar` PlayerPed), what it refuses (NPC-only garments), saved-outfit behaviour and the slot-restore technique, and the photo-mode/camera finding.
- `known-limits.json` `physique_notes` now carries the slider semantics, the step behaviour, the fit ceilings and the fat-scale formula, so an agent reading the knowledge file alone does not have to rediscover them.
- README and the shipped `gta6-save-forge` skill updated with the same conclusions.

## 0.6.0

- **`looks closet --preset vicki`:** lists a look's own pieces (outfit, body, face, hair) as kit ids, so the clothes a swapped NPC wears can be read out of her record even when they never appear in the wardrobe or the stores.
- **`looks dress --preset vicki`:** wears all of a look's own outfit pieces on the character (npcDress), no ids needed. `--ids` still works for a subset.
- NPC-only garments have no wardrobe name — `looks closet` says so instead of pretending; the ids are what the engine takes.
- **Jason works with female looks and the same body presets:** `looks apply --who jason --preset vicki --parts face,hair,body --body thicc --fat 2` writes Jason's look records with the sliders, same as Lucia.
- Face and body skin are separate kits: `--parts face,hair` gives an NPC head on the character's own body skin (mismatched body); include `body` to carry the look's skin.

## 0.5.0

- **`--fat 0..3`:** the game's fat scale stacks on top of the sliders, so a shape tuned on a heavy character reads thin on a lean one. `--fat` shifts the four mass sliders (`weight-chest`, `weight-butt`, `weight-thigh`, `weight-calf`) by 0.2 per level away from the level the presets were tuned at (2), so `gta6forge looks apply --body thicc --fat 0` still gives a big chest and butt on a lean character.
- Lucia's fat level is the stats Body Shape weight (0 Lean … 3), stored as `$0x98a91935 = 4 × strength + weight`; weight 2 = `$0x98a91935` 6–7 with strength 1.
- Presets unchanged at fat 2; `muscle-calf` corrected to 0.2 (0.3 is not a step the slider has).

## 0.4.0

- **`thicc` is now the finished console shape:** chest volume 1.0, weight 0.5, lift 0.6, height −0.2; butt weight 0.3, shape 0.4, muscle 0.6; hips 0.2; thighs weight 0.1, upper width 0.0, muscle 0.2; calves weight 0.2, muscle 0.3. `thicc-belly` adds belly 1.0/0.4 on top.
- The preset now covers 13 sliders (15 with the belly), including the two calf controls that were previously left at her own values.
- Slider values are absolute positions, not offsets — her own weight-thigh is 0.4, so 0.1 is thinner than default. Only the game's fat scale stacks on top.

## 0.3.3

- **Preset records the steps the game actually has:** chest lift 0.2 and height 0.0. Both controls move in 0.2 steps, so the requested 0.3 and −0.1 snapped to those values on the console; the preset now says what lands.

## 0.3.2

- **Chest lift 0.3 instead of 1.0:** at the top of the lift range the breasts read as artificial. Lift is the angle control (it tilts the tissue up without adding size), so it now sits near her own value while volume carries the size.

## 0.3.1

- **Thighs narrowed for the pelvic gap:** `thigh-upper-width` and `weight-thigh` drop to 0.2 while `muscle-thigh` stays 0.8, so the upper thighs separate while the lower thigh keeps its mass. Chest eased to volume 0.8, weight 0.3, height −0.1 (lift still 1.0).

## 0.3.0

- **`thicc` locked to the console-tuned shape:** chest volume 0.9, weight 0.4, lift 1.0, height −0.2; butt weight 0.3, shape 0.4, muscle 0.6; hips at her own 0.2; thighs width 0.3, weight 0.3, muscle 0.8. Tuned against a character at 3/4 of the game's fat scale and the game's own clothes.
- **`thicc-belly`** is the same shape plus belly weight 1.0 and muscle 0.4.
- What the console passes showed: chest *volume* gives length and *weight* gives sag, so the firm version is volume high / weight low / lift maxed; butt weight above 0.4 clips skirts; lower-thigh mass comes from `muscle-thigh`, not width.

## 0.2.9

- **Slider ties snap up:** a value exactly between two of the game's steps (0.5 on a 0.2-step muscle slider, for instance) now takes the higher step instead of the lower one, so `--slider muscle-butt=0.5` gives 0.6 rather than 0.4.

## 0.2.8

- **`thicc` and `thicc-belly` retuned on console:** chest volume/weight 0.7 with lift 0.6, butt weight 0.3 with shape 0.7 and muscle 0.5, hips at her own 0.2, thighs weight 0.6 / width 0.7. Above that the chest slips on some tops and a heavier butt reads as a round "apple" instead of shape. `max` still sets every slider to its own ceiling for the extreme look.

## 0.2.7

- **One line per slider when `--slider` overrides a `--body` preset:** a later `--slider` still wins, but the plan and the JSON no longer list the same control twice.

## 0.2.6

- **`--body-scale 0.1..1.0`:** dials a named body shape down without hand-listing sliders. `--body thicc --body-scale 0.7` gives the same shape at 70%, which is where the game's own clothes stop stretching: at full `thicc` the shorts' waistband sits under a maxed butt and the denim pulls.
- `known-limits.json` records the clothing stretch at the top of the slider ranges.

## 0.2.5

- **`looks apply --body thicc|thicc-belly|slim|max`:** named body shapes expanded to the game's own slider kits. `thicc` maxes chest volume/weight/lift, butt weight/shape/muscle, hips and thighs (11 sliders); `thicc-belly` adds belly weight and muscle; `slim` is the inverse; `max` sets all 35 sliders to their own ceiling.
- Slider values are the game's own steps: every slider tops out at 1.0, and higher numbers snap to it, so nothing can go past what the game offers.

## 0.2.4

- **`looks apply --clean`:** resets the character to their own look first, then writes the look, so no face/hair/body piece of a previous look stays in the save. Useful when switching looks, or to get an NPC look bare before dressing it piece by piece.
- **Generated looks warn about saved outfits:** choosing a saved outfit in game can put the character's own head back on a look that has no render cache; single clothing pieces and `looks dress` keep it.
- `known-limits.json` records the wardrobe behaviour seen on Xbox: saved outfits reset the head, single pieces do not, and clothes a look wrote into the worn record stay after switching looks.

## 0.2.3

- **`looks apply` keeps the character's clothes by default:** it writes face, hair and body only. `--parts all` (or `--parts face,hair,body,outfit`) still writes the look's own outfit, and the What-You-Get block warns that it can leave saved-outfit slots unwearable. Console-verified on Xbox: with the outfit part the wardrobe soft-locked; with face/hair/body the wardrobe stayed usable and every Lucia garment could be worn on the look.
- **Reload note is explicit:** a look only shows after the save is loaded again — auto-continue keeps the previous appearance. The expectation block says so and `known-limits.json` records it.

## 0.2.2

- **Saves are selectable by their in-game name.** New `gta6forge saves` lists your Xbox cloud saves the way the game shows them (in-game name, slot, progress, save time). `--saves` / `--save` accept the name (`"Child's Play"`, case and punctuation tolerant, unique fragment allowed) or the slot, and a manual save wins over its own autosave.
- **Results show the in-game name next to the slot** (`SARC0003 (Child's Play): patched`).

## 0.2.1

- **Corrected the outfit and slider counts everywhere they are shown:** 35 body sliders (Save Garage `bodysliders.json`) and 52 built-in game outfits (32 Lucia, 20 Jason) plus 44 modded/tryhard/costume looks. The 0.2.0 notes said 34 sliders and 443 outfits.
- **README:** the Playermodels table-of-contents link now points at the real section anchor.

## 0.2.0

- **7 categorized capability areas** (`gta6forge capabilities` and categorized `gta6forge guide` / menu): Outfits & Wardrobe, Playermodels & Body Sliders, Salon & Style, Money/Weapons/Items, Garage & Vehicles, World/Physique/Teleport, Completion/Trophies/Power Tools.
- **"What You Get / What to Expect" envelope** on every mutating command: clear summary of changes, evidence tier (`tested`, `experimental-confirmed`, `experimental-untested`), console/game expectations, backup/undo notes, and safe `--dry-run` / `--file` / `--cloud` targeting.
- **Playermodels, NPC Swaps & 35 Body Sliders (`looks`):**
  - 1,306 Save Garage `charLooks` presets (`confirmed` Mandy, Vicki, Sexyy Red, Valentina, Niko Bellic, Nicole, Andrea, Dre'Quan; `nudist`, `club_beach`, `story`, `ambient`) with automatic restore-snapshot backups in `workspace/look-backups/`.
  - All 35 `bodysliders.json` sliders (`chest-volume`, `chest-height`, `chest-lift`, `butt-shape`, `hip-height`, `thigh-upper-width`, 14 muscle sliders, 12 weight sliders, 3 extra controls) usable standalone or stacked with an NPC look.
  - `looks dress` (`npcDress`), `looks glitch` & `looks glitch-catalog` (`mmChar` raw look-kit glitches and `PlayerPed` model swaps).
- **Dual-character Outfits & NSFW/Nudist Support (Lucia + Jason):**
  - Full 5,440-garment catalog (`--who lucia|jason|all`, `--nsfw`, `--costume`), 52 built-in game outfits + 44 modded/tryhard/costume looks (`outfits-builtin`), Jason presets & `SG1-J-...` share codes, Jason nudist base layer (`5de8bb60`), and `make --variants N`.
- **Full Save Garage 1.60.0 Coverage:**
  - `salon` (`inspect`, `barber`, `story-hair`, `tattoos`, `nails`), `money` (`inspect`, `set`), `weapons` (`inspect`, `add`, `gear`), `items` (`search` 7,045 items, `code`, `add`, `remove-clothing`, `remove-cosmetics`, `equip`, `repair`), `garage` (`inspect`, `mods`, `partswap`, `presets`, `share`, `import`, `edit`), `world` (`inspect`, `set`), `teleport` (`list`, `ground`, `go`), `completion` (`inspect`, `export`, `apply`), `inspect`, `raw` (`browse`, `patch`), atomic `patch`, and `api` passthrough.
- **3D Previews (`preview`):** extended headless GPU viewer to Jason outfits, single garments, vehicles, and weapons (`--kind`, `--who`, `--key`).

## 0.1.2

- `SHA256SUMS.txt` now uses LF line endings, so `sha256sum -c` works unmodified on Linux and macOS (0.1.1 shipped CRLF sums from the Windows build).

## 0.1.1

- Proper release assets: portable Windows ZIP (unzip, double-click `START-HERE.bat`), Python wheel and sdist. The 0.1.0 release shipped with no assets attached.
- README now points at the release ZIP instead of GitHub's source ZIP.

## 0.1.0

- First release.
- Curated Lucia preset (ten in-game-tested looks) as the default.
- One-command Xbox cloud install through Save Garage: wardrobe order, Save Garage's checks, pre-send backup, automatic redo when the cloud changes mid-run, wait for the game to be quit.
- Restore, capture, share codes and a Save Garage outfit file, and writing a preset into a decrypted save file (PS5 and other local saves).
- Describe-to-outfit (`make`): plain words or garment ids become an outfit with resolved states, base layer by default (in place of the default underwear unless underwear is asked for), avoid-list, known game drops never auto-picked, helmet/ponytail pairing.
- 3D previews (`preview`, `make`): Save Garage's own viewer rendered headless on the GPU in Edge or Chrome, front and back, one contact sheet, piece names under each outfit.
- Menu (`START-HERE.bat`), `doctor`, `guide`, `plan`, JSON output and stable exit codes for agents, agent skill.
- Known game behaviour as data: pieces the game strips from saved outfits, viewer artifacts, Lucia's wardrobe order.
