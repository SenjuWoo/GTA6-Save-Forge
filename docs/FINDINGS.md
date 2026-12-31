# Findings: what was proven on a console

Everything here was observed on a retail Xbox with GTA VI story saves edited through Save Garage, December 2026.
Nothing in this file is inferred from the file format alone — each line says what was seen. Re-test after a game
update, and keep the limits in `src/gta6forge/knowledge/known-limits.json` as the machine-readable copy.

## Body sliders (35)

**The values are absolute positions, not offsets.** Every slider picks a kit that replaces the character's own
position on that axis. Lucia's own `weight-thigh` is 0.4, so `weight-thigh=0.1` is thinner than her default — it is
not "her default plus 0.1". The only thing that stacks on top is the game's fat scale (below).

**Steps.** Most sliders move in 0.1 steps over −1.0…1.0. `chest-lift`, `chest-height`, `hip-height` and the muscle
sliders move in **0.2** steps; a value between two steps snaps **up** (0.5 → 0.6, 0.3 → 0.2 on a 6-step slider).
Requests outside a slider's own range are refused rather than clamped, so `thigh-upper-width` has no negative side —
its floor is 0.0.

**What each axis actually does (chest):**

| Slider | Effect seen |
|---|---|
| `chest-volume` | size along the length/projection axis — the main "bigger" control |
| `weight-chest` | sag and mass — higher reads heavier and lower |
| `chest-lift` | angle only; at 1.0 the breasts read glued-on/artificial, 0.6 is perky without it |
| `chest-height` | where the chest sits on the torso; −0.2 sits lower |

A high volume with low weight and moderate lift is the firm-and-long read. Raising weight to fix "not long enough"
makes them saggier instead — that inversion was tested both ways.

**Legs:** `thigh-upper-width` is the direct gap control (0.0 is the narrowest the game offers), `weight-thigh` adds
mass, and `muscle-thigh` grows the **lower** thigh — at 0.8 the upper thighs close up again, which is why the tuned
shape keeps muscle low and width at the floor.

**Fit ceilings seen in game:** chest volume 0.6–0.7 stays inside most tops (0.8 slipped), butt `weight` 0.4 is the
practical top (0.5 clips skirts), and the game's own fat scale stacks on top of all of it.

Sliders do **not** break geometry at maximum — 1.0 on chest, butt and hips rendered without corruption, it simply
looked extreme.

## The fat scale

The game stores a weight level 0–3 (stats page "Body Shape") inside `$0x98a91935 = 4 × strength + weight` in
`ScriptCharacterPhysique`; the matching attribute slot 14 is 40/60/80/100 for weights 0–3. A character at weight 2 is
two thirds of the way up that scale and reads visibly heavier than the same sliders on a lean character.

`--fat 0..3` compensates: the four mass sliders (`weight-chest`, `weight-butt`, `weight-thigh`, `weight-calf`) shift by
`(2 − fat) × 0.2`, so a lean character still gets the big chest and butt the shape promises. The presets are tuned at
fat level 2 and are used exactly as written at that level.

## Looks (`charLooks`)

A look is four separate sets of kits:

| Part | Carries |
|---|---|
| `face` | head model, eyes, teeth, **the head's skin tone** |
| `hair` | hairstyle |
| `body` | **the body's skin tone** (and its overlays) |
| `outfit` | clothes |

Consequences proven in game:

- **`face,hair` alone leaves the character's own body skin.** With Vicki's head that produced a light head on the
  darker body — the "mismatched skin" report. Including `body` fixed it. `looks headswap` (0.10.0) is that fix as one
  command: face, hair and the look's body skin.
- **`faceOnly` looks** (Andrea and a handful of others) have the player's own skin in the game's data, so their head
  sits on the body with no seam and no tone change.
- Generated `ped_*` looks carry **no body kits at all** and their outfit pieces are NPC-only, so they only ever swap a
  head and hair.
- **Choosing a saved outfit in game puts the character's own head back.** Single clothing pieces keep the look; saved
  outfits reset it. `looks dress` exists for wearing clothes over a look without that reset.
- The look's own outfit can hang the wardrobe, which is why `looks apply` defaults to `face, hair, body`.
- Reload required: use **Load Game**; Continue/auto-resume can keep the previous appearance.

### Not yet console-tested (Save Garage 1.63.0–1.64.0)

Written by the real Save Garage 1.64.0 engine to a copy of a story save and read back (look and slider kits as
expected); nothing below has been loaded in game yet.

- `looks headswap --skin own`: face and hair with `ownSkin`, the character's own skin under the look's head.
- `looks apply --redraw` (Vicki): fills empty render slots with her hair colour and body; a PS5 player saw no change.
- `looks reset-sliders`: every slider kit out.
- `looks eyes` and `looks npc-wear` (Save Garage 1.68.0): written by the real 1.68.0 engine to save copies and read back
  (Lucia's eye kit `13d3d1c8` -> `56fa904d`; `10591fb9` on Lucia, `63bdda43` and `52bb9635` on Jason), one render slot
  used each. A save where Lucia wears a swapped look had 0 of 10 slots free and was refused `save_no_cache_room`.
  1.66.0 and 1.67.0 dropped both edits on the way to the save (`no_change`). Players report the eye-kit method worked on
  a PS5 for blue (Save Garage's release notes).
- `looks eyes` before Save Garage 1.70.0: on a save copy the 1.69.1 engine put the blue kit into the look records and left
  `13d3d1c8` in the worn outfit; 1.70.0 writes both. Players had no eyeballs in the game that way (its release notes), so
  the forge asks for 1.70.0.
- Save Garage 1.70.0 also writes the hair colour a look brings (Andrea, `cm_k13`): read back from save copies, not seen in
  the game yet.
- `looks apply --preset mandy --no-hand-mark` (1.67.0): written to a save copy by the 1.69.1 and 1.70.0 engines, byte for byte the same.
- `looks dress --force --wear`: NPC-only pieces forced into the worn record.
- The 105 whole looks of Save Garage 1.69.0 (`cm_*`, body included) and `looks dress --as-outfit`: written by the real
  1.69.1 engine to save copies, read back and restored. The players who collected the looks report them working.
  `dress --force` with all clothes of `cm_k13` at once ends in `save_verify_failed` and writes nothing, though each piece
  alone goes on; `--as-outfit` puts on the six pieces the game can draw.
- Vicki since 1.69.0: her tattoos are written after her skin (reports of a bare or sunburnt Vicki before).
- `install --layer`: two pieces at one wardrobe slot; without it Save Garage refuses `slot_clash`.

## Community looks that work

Console-confirmed on the player rig, with full wardrobe access: **Mandy, Vicki, Andrea, Valentina, Sexyy Red, Nicole**
(Lucia) and **Niko Bellic, Dre'Quan** (Jason). All are `charLooks` swaps — PlayerPed stays the player's.

After side-by-side testing with hair and make-up changed at the salon, the preferred order on Lucia was:

1. **Andrea** — `faceOnly`, so her head sits on the player's own skin with no seam, and the face reads best on the
   thick preset.
2. **Mandy** — full face/hair/body swap, also clean with the preset; slightly stronger "another person" read.
3. **Vicki** — needs `body` in the parts, otherwise the light head lands on the darker body and the seam shows.

## Slot discipline (this one wastes the most time)

The game loads the **newest manual save**. Making a new save in game silently moves that target, and every later write
to the previous slot looks like it did nothing — the character stays exactly as she was, which reads as "the look
system is broken". Before any console send:

1. `gta6forge saves` and take the newest non-autosave slot.
2. Pass that slot **and** its autosave.
3. If the autosave already holds the target state, the engine answers `no_change` and the whole batch stops — send to
   the remaining slot on its own rather than assuming the first one was written.
4. **`--dry-run` is not a post-write verifier.** It previews the change against the save's base data, so it keeps
   saying "would patch" even when the save already holds that exact look. Re-running the real apply is the check: a
   save that already matches answers `no_change`, which means the write is in place.

## What does not work

- **`mmChar` PlayerPed swaps are ignored.** `cs_vicki` was written correctly (`0x13ee48c8` in both the local and the
  cloud save) and the game still loaded Lucia; the cloud copy kept the hash, so the game neither applies nor rewrites
  it. Use a `charLooks` look instead.
- **NPC-only garments cannot be worn.** All four of Vicki's pieces are refused with `save_npc_only`, alone and
  together, with her look active. `looks closet` can list them; the worn record will not take them.
- **Some wardrobe garments are dropped from saved outfits on load** (bathrobe, tie front shrug, long buttoned beach
  shirt, sport motorcycle helmet, lab coat). They can still be worn by hand from the wardrobe.
- **Photo mode and camera locks are not in the save.** A save with the camera locked (nudist outfit) and one with it
  free had byte-identical `Camera`, `Photos`, `PhotosBitset` and `photoIds` sections. The restriction is evaluated at
  runtime from the outfit and the scene; no save edit can lift it, and a console has no injection route.

## Saved outfits

- Each character has 11 outfit slots; the game lists 10 and hides `a1205245`. The limit is 10 filled.
- `install` fills the first empty slot in the save's order, so an install can land in a slot the user already cares
  about. Capture or read the slots before writing if the user's outfits matter.
- `restore --yes` only undoes the **last send** (Save Garage keeps one pre-send backup). For anything older, rebuild
  the slots from a decrypted copy and write them with `outfitEditor`, naming the slot explicitly. Costume/base-layer
  pieces need `allowUnwritten: true` plus `acknowledgeUnverified: true`, otherwise the write fails with
  `save_unknown_state`.

## Hair

96 barber styles and 52 colours for Lucia, 130 styles and 62 colours for Jason, all writable from the save:
`salon barber --style <id> --colour <id>`. No barber visit needed. A look writes its own hair, so change the hair
after the look is in place.

## Console test matrix

| # | Test | Verdict |
|---|---|---|
| 1 | `make` outfit + `install` (slot 1) | pass |
| 2 | `looks apply --preset mandy` | pass |
| 3 | `looks apply --preset ped_5238feaf` (nudist) | pass-partly — face/hair only, not nude |
| 4 | body slider (`chest-volume=0.8`) | pass |
| 5 | `mmChar` model swap (`cs_vicki`) | **fail** — written, ignored by the game |
| 6 | `--body thicc` at max | pass, with fit caveats |
| 7 | `looks apply --preset vicki` / `andrea` | pass (with `body` in the parts) |
