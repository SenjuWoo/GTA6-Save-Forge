"""gta6forge: the command line. Run with no command at a terminal for the menu.

Output: plain lines at a terminal, JSON when piped or with --json (agents). Exit codes: 0 done, 1 a check failed,
2 stopped with a reason or a usage error (the JSON carries error, code, fix and, for usage errors, next), 130 cancelled.
"""
import argparse
import hashlib
import json
import os
import sys
import traceback
from pathlib import Path

from . import __version__, core
from .core import Stop

# set by main() before parsing: an agent is reading (--json or stdout is not a terminal), and the guide command to
# name in a usage error's "next"
_JSON_ERRORS = False
_USAGE_NEXT = 'gta6forge guide'
LIST_LIMIT = 20          # default rows for listing commands; --full lifts it (keeps default JSON under 8 KB)


class _Parser(argparse.ArgumentParser):
    """argparse whose usage errors become one JSON envelope on stdout (exit 2, stderr empty) when an agent reads."""

    def error(self, message):
        if not _JSON_ERRORS:
            super().error(message)
        message = message.split(' (choose from', 1)[0]
        core.emit({'ok': False, 'code': 'bad_args', 'error': message,
                   'fix': f'See the commands and options with: {_USAGE_NEXT}', 'next': _USAGE_NEXT}, True)
        sys.exit(2)


def _subparsers(p):
    return next((x for x in p._actions if isinstance(x, argparse._SubParsersAction)), None)


def _command_path(ap, argv):
    """['looks', 'apply'] for 'looks apply --who lucia ...': the command words argparse will route through."""
    path, parser = [], ap
    for tok in argv:
        if tok.startswith('-'):
            continue
        sub = _subparsers(parser)
        if not sub or tok not in sub.choices:
            break
        path.append(tok)
        parser = sub.choices[tok]
    return path


def _add_limit(p):
    p.add_argument('--limit', type=int, default=LIST_LIMIT, help=f'rows to return (default {LIST_LIMIT})')
    p.add_argument('--full', action='store_true', help='every match, no row limit')


def _add_target_flags(p):
    p.add_argument('--file', help='local decrypted save file (SARC000N); writes <file>-edited or --out')
    p.add_argument('--out', help='output file path when using --file')
    p.add_argument('--cloud', action='store_true', help='apply to Xbox cloud saves (downloads, patches, confirms upload)')
    p.add_argument('--saves', help='only these cloud saves: slot (SARC0002) or in-game name ("Child\'s Play")')
    p.add_argument('--dry-run', action='store_true', help='preview What You Get / What to Expect without writing or sending')
    p.add_argument('--yes', action='store_true', help='send to Xbox cloud without asking')
    p.add_argument('--wait', type=float, default=15, help='minutes to wait for GTA VI to be quit on Xbox (default 15)')


def _add_read_flags(p):
    p.add_argument('--file', help='local decrypted save file (default: newest Save Garage local copy)')
    p.add_argument('--cloud', action='store_true', help='read from Xbox cloud saves instead of local file')
    p.add_argument('--save', help='cloud save by slot (SARC0002) or in-game name ("Child\'s Play") (default: newest)')


def build_parser():
    ap = _Parser(
        prog='gta6forge',
        description='GTA 6 Save Forge: full AI-ready & human-friendly GTA VI save editing (outfits, playermodels, '
                    'body sliders, salon, money, weapons, garage, world, teleport, completion) via Save Garage.',
    )
    ap.add_argument('--version', action='version', version=__version__)
    ap.add_argument('--json', action='store_true', help='JSON output even at a terminal')
    sub = ap.add_subparsers(dest='cmd', metavar='command')

    def add(name, help_, fn, parent=sub, cat='power'):
        p = parent.add_parser(name, help=help_, description=help_)
        p.set_defaults(fn=fn, _cat=cat)
        if parent is sub:
            p.add_argument('--json', action='store_true', help=argparse.SUPPRESS)
        return p

    # ---- Meta & Discovery
    add('menu', 'the categorized interactive menu (default at a terminal)', 'menu', cat='power')
    p = add('doctor', 'check Save Garage, headless 3D browser, presets, knowledge, and workspace', 'doctor', cat='power')
    p.add_argument('--live', action='store_true', help="also start Save Garage's engine and check 3D models & catalogs")
    p = add('guide', 'list every command by category; "guide <command> [action]" shows its options', 'guide', cat='power')
    p.add_argument('topic', nargs='*', help='a command (and action) to show in full, e.g. looks apply')
    p.add_argument('--full', action='store_true', help='every command with every option (large)')
    p = add('capabilities', 'single-call categorized map of all 7 feature areas and live counts', 'capabilities', cat='power')
    p.add_argument('--live', action='store_true', help='query live item/garment/outfit counts from Save Garage engine')
    p = add('plan', 'route a plain-English request to the right command across all 7 categories', 'plan', cat='power')
    p.add_argument('request', nargs='+')
    add('saves', 'list your Xbox cloud saves with in-game names, slot, progress and save time', 'saves', cat='power')

    # ---- Category 1: Outfits & Wardrobe
    p = add('install', 'Xbox cloud: put a preset into Lucia or Jason saved outfits and upload', 'install', cat='outfits')
    p.add_argument('--preset', help='preset id or .json path (default: your default preset, lucia-curated)')
    p.add_argument('--who', choices=['lucia', 'jason'], help='target character (defaults to preset character)')
    p.add_argument('--only', help='only these outfit numbers, e.g. 1,3,7')
    p.add_argument('--saves', help='only these saves: slot (SARC0002) or in-game name ("Child\'s Play"), comma-separated')
    p.add_argument('--dry-run', action='store_true', help='check and show the plan, write and send nothing')
    p.add_argument('--yes', action='store_true', help='send without asking')
    p.add_argument('--wait', type=float, default=15, help='minutes to wait for GTA VI to be quit on Xbox (default 15)')
    p.add_argument('--layer', action='store_true',
                   help='experimental (1.64.0): let two pieces share one spot, e.g. fishnets under a thong')
    p.add_argument('--allow-untested', action='store_true',
                   help='experimental: pieces with an untested way of wearing go on in Save Garage\'s best guess')

    p = add('restore', 'put back the Xbox cloud saves from before the last send', 'restore', cat='power')
    p.add_argument('--yes', action='store_true')

    p = add('preview', 'render outfits, garments, vehicles, or weapons in Save Garage 3D viewer', 'preview', cat='outfits')
    p.add_argument('--preset')
    p.add_argument('--who', choices=['lucia', 'jason'], help='character (for outfits/garments)')
    p.add_argument('--kind', choices=['outfit', 'garment', 'vehicle', 'weapon'], default='outfit', help='3D asset kind')
    p.add_argument('--key', help='direct vehicle/weapon/garment key or comma-separated garment ids')
    p.add_argument('--ids', help='comma-separated garment ids (alias for --key)')
    p.add_argument('--config', help='vehicle configuration index (optional)')
    p.add_argument('--only', help='only these outfit numbers, e.g. 1,3')
    p.add_argument('--views', help='front,back (default), or front,side,back')
    p.add_argument('--out', help='picture path (.jpg)')

    p = add('make', 'make an outfit from words or garment ids for Lucia or Jason, preview it, optionally save', 'make', cat='outfits')
    p.add_argument('text', nargs='?', default='', help='e.g. "black bandeau, black sarong, gold hoops, heels"')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia', help='character (default: lucia)')
    p.add_argument('--ids', help='garment ids instead of (or as well as naming) the words: id,id,...')
    p.add_argument('--name', help='the game outfit name, e.g. "Afternoon Delight"')
    p.add_argument('--under', choices=['base', 'keep'], help='base: nudist base layer; keep: default underwear stays')
    p.add_argument('--avoid', help='words to steer away from, e.g. denim,leather')
    p.add_argument('--variants', type=int, default=1, help='generate up to N outfit variations (default 1)')
    p.add_argument('--layer', action='store_true',
                   help='keep two pieces on one spot (fishnets under a thong); install sends them with --layer')
    p.add_argument('--add-to', help='preset to add it to (default: my-outfits / jason-outfits)')
    p.add_argument('--save', dest='save_it', action='store_true', help='add it without asking')
    p.add_argument('--dry-run', action='store_true', help='never save it')
    p.add_argument('--no-preview', action='store_true')
    p.add_argument('--no-wardrobe', action='store_true', help="ignore your save's wardrobe (owned pieces, states)")
    p.add_argument('--from-save', dest='save', help='read the wardrobe from this decrypted save file')

    p = add('catalog', 'search Lucia & Jason garments (live catalogue, incl. NSFW/nudist/costume)', 'catalog', cat='outfits')
    p.add_argument('text', nargs='?', default='')
    p.add_argument('--who', choices=['lucia', 'jason', 'all'], default='lucia')
    p.add_argument('--cat', help='tops, bottoms, shoes, underwear, jewellery, piercings, hats, glasses, costume, ...')
    p.add_argument('--colour', '--color', dest='colour')
    p.add_argument('--owned', action='store_true', help='only pieces the character owns in your save')
    p.add_argument('--nsfw', action='store_true', help='filter to nudist/lingerie/bikini/thong/pasties/bondage/stripper pieces')
    p.add_argument('--costume', action='store_true', help='only costume / try-on pieces')
    _add_limit(p)
    p.add_argument('--refresh', action='store_true', help='read the catalogue and wardrobe again')

    p = add('outfits-builtin', 'list Save Garage game outfits + modded/tryhard/costume looks', 'outfits_builtin', cat='outfits')
    p.add_argument('text', nargs='?', default='')
    p.add_argument('--who', choices=['lucia', 'jason'])
    p.add_argument('--group', choices=['game', 'modded', 'costume'])
    _add_limit(p)
    p.add_argument('--refresh', action='store_true')

    p = add('show', 'list a preset\'s outfits and pieces', 'show', cat='outfits')
    p.add_argument('--preset')
    p.add_argument('--wardrobe', action='store_true', help="use your save's outfit names")

    p = add('presets', 'list presets; set the default one', 'presets', cat='outfits')
    p.add_argument('--default', help='make this preset the default')

    p = add('capture', 'capture Lucia or Jason saved outfits from a cloud save into a preset', 'capture', cat='outfits')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--save', help='which save, e.g. SARC0002 (default: the newest)')
    p.add_argument('--name')

    p = add('share', 'write a Save Garage outfit file and SG1 share codes from a preset', 'share', cat='outfits')
    p.add_argument('--preset')
    p.add_argument('--out', help='output path without extension')

    p = add('file', 'write an outfit preset into a local decrypted save file (PS5 / local saves)', 'file', cat='outfits')
    p.add_argument('path')
    p.add_argument('--preset')
    p.add_argument('--who', choices=['lucia', 'jason'])
    p.add_argument('--only')
    p.add_argument('--out')

    # ---- Category 2: Playermodels, NPC Swaps & Body Sliders
    plooks = add('looks', 'playermodels, NPC look swaps, body sliders, npcDress, and mmChar glitches', 'looks', cat='playermodels')
    lsub = plooks.add_subparsers(dest='looks_cmd', required=True, metavar='action')

    p = lsub.add_parser('list', help='list/search the NPC looks in the live Save Garage catalogue (confirmed, nudist, club_beach, story, ambient)')
    p.add_argument('--who', choices=['lucia', 'jason'])
    p.add_argument('--category', choices=['confirmed', 'nudist', 'club_beach', 'story', 'own', 'ambient'])
    p.add_argument('--query', default='')
    _add_limit(p)
    p.add_argument('--refresh', action='store_true')

    p = lsub.add_parser('sliders', help='list every body slider Save Garage defines (chest, butt/hips, thigh, muscle, weight)')
    p.add_argument('--cat', choices=['chest', 'butt_hips', 'thighs', 'muscle', 'weight', 'other'])
    p.add_argument('--full', action='store_true', help='include every slider step and its kit id')

    p = lsub.add_parser('apply', help='swap playermodel look (charLooks) and/or apply body sliders (auto-backups original)')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--preset', help='NPC look id (e.g. mandy, vicki, tal_sr, valentina, hitman, ped_5238feaf)')
    p.add_argument('--parts', help='comma-separated parts: face,hair,body,outfit or "all" (default: face,hair,body; '
                                   'the look\'s outfit can leave saved-outfit slots unwearable)')
    p.add_argument('--own-skin', action='store_true',
                   help='keep the character\'s own skin under the look (Save Garage ownSkin; confirmed looks since 1.63.0)')
    p.add_argument('--redraw', action='store_true',
                   help='experimental (1.64.0, Vicki only): also write the look\'s hair colour and body into empty render slots')
    p.add_argument('--add-pieces', action='store_true',
                   help='a recipe look\'s other pieces too (1.62.0, Niko Bellic on Jason)')
    p.add_argument('--clean', action='store_true',
                   help='reset to the character\'s own look first, so no piece of the previous look stays in the save '
                        '(use when switching looks, or to get an NPC look bare for dressing piece by piece)')
    p.add_argument('--slider', action='append', default=[], help='body slider slug=val (repeatable), e.g. --slider chest-volume=0.6')
    p.add_argument('--body', help='named body shape: thicc, thicc-belly, slim, max (expands to sliders; '
                                  '1.0 is the game\'s own ceiling, higher values snap to it)')
    p.add_argument('--body-scale', type=float, default=1.0,
                   help='dial the body shape down, 0.1..1.0 (default 1.0 = full preset; lower it until clothes fit)')
    p.add_argument('--fat', type=int, choices=[0, 1, 2, 3], default=None,
                   help='the character\'s fat level (stats Body Shape weight, 0 lean .. 3 heavy): the shape\'s '
                        'mass sliders shift so a lean character still gets the bigger chest/butt '
                        '(presets are tuned at level 2)')
    p.add_argument('--no-hand-mark', action='store_true',
                   help='experimental (1.67.0, Mandy on Lucia): the look without the mark on the right hand')
    _add_target_flags(p)

    p = lsub.add_parser('headswap', help="an NPC's face and hair on the character's body, skin matched (no seam)")
    p.add_argument('--preset', required=True, help='NPC look id (e.g. vicki, mandy, andrea, ped_5238feaf)')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--skin', choices=['look', 'own'], default='look',
                   help='look (default, proven on Xbox): the look\'s body skin too, so head and body match; '
                        'own: the character\'s own skin under the look\'s head (ownSkin, not console-tested)')
    p.add_argument('--clean', action='store_true', help='reset to the character\'s own look first')
    p.add_argument('--slider', action='append', default=[], help='body slider slug=val (repeatable)')
    p.add_argument('--body', help='named body shape: thicc, thicc-belly, slim')
    p.add_argument('--body-scale', type=float, default=1.0, help='dial the body shape down, 0.1..1.0')
    p.add_argument('--fat', type=int, choices=[0, 1, 2, 3], default=None, help='the character\'s fat level (0..3)')
    p.add_argument('--redraw', action='store_true', help='experimental (Vicki only): render redraw of hair colour and body')
    p.add_argument('--no-hand-mark', action='store_true', help='experimental (Mandy only): no mark on the right hand')
    _add_target_flags(p)

    p = lsub.add_parser('reset-sliders', help='every body slider back to the plain build (Save Garage 1.64.0)')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    _add_target_flags(p)

    p = lsub.add_parser('restore', help='restore original look from workspace/look-backups (or preset=own)')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--backup', help='optional path to specific backup .json')
    p.add_argument('--anyway', action='store_true',
                   help='after restore_mismatch: write the copy\'s own face, hair and body over the records as they are now')
    _add_target_flags(p)

    p = lsub.add_parser('closet', help="list a look's own clothes (NPC-only garments the stores never sell)")
    p.add_argument('--preset', required=True, help='look id, e.g. vicki, mandy, ped_5238feaf')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--part', choices=['outfit', 'body', 'face', 'hair'], default='outfit')

    p = lsub.add_parser('dress', help='dress an active NPC look directly (npcDress)')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--ids', help='garment ids (id or id:state, comma-separated)')
    p.add_argument('--preset', help="wear all of a look's own clothes (see 'looks closet') instead of --ids")
    p.add_argument('--force', action='store_true',
                   help='experimental (1.63.1): let NPC-only / other-body pieces through (they may not render)')
    p.add_argument('--wear', action='store_true',
                   help='experimental (1.64.0): also load forced pieces on when the save opens (implies --force)')
    p.add_argument('--as-outfit', action='store_true',
                   help='experimental (1.69.0): the clothes made for the --preset look, over any look or your own; '
                        'pieces the game cannot draw are left out and named')
    _add_target_flags(p)

    p = lsub.add_parser('eyes', help='change eye colour; without --colour, list the colours (experimental, 1.70.0)')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--colour', help='id or name, e.g. blue')
    _add_target_flags(p)

    p = lsub.add_parser('npc-wear', help="wear other characters' clothes, chains and badges with their drawing data; "
                                         'without --piece, list them (experimental, 1.68.0)')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--piece', help='ids or names, comma-separated, e.g. "roxy gold"')
    p.add_argument('--query', default='', help='list only pieces whose name has these words, e.g. "bikini vicki"')
    _add_limit(p)
    _add_target_flags(p)

    p = lsub.add_parser('glitch-catalog', help='search raw mmChar look kits (tattoos, hair, colour, piercings, npc cosmetics)')
    p.add_argument('--kind', choices=['tattoo', 'hair', 'colour', 'piercing', 'clothing'])
    p.add_argument('--query', default='')
    _add_limit(p)
    p.add_argument('--refresh', action='store_true')

    p = lsub.add_parser('glitch', help='apply mmChar raw look-kit add/drop or direct PlayerPed model swap')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--add', help='comma-separated 8-hex kit ids to add')
    p.add_argument('--drop', help='comma-separated 8-hex kit ids to drop')
    p.add_argument('--model', help='ped model name (cs_vicki, cs_mandy, player_lucia, player_jason...) or 8-hex hash')
    _add_target_flags(p)

    # ---- Category 3: Salon & Style
    psalon = add('salon', 'barber, Lucia story hair + repair, tattoos, and manicure/pedicure nails', 'salon', cat='salon')
    ssub = psalon.add_subparsers(dest='salon_cmd', required=True, metavar='action')

    p = ssub.add_parser('inspect', help='inspect current barber, story hair, tattoos, and nails in a save')
    _add_read_flags(p)

    p = ssub.add_parser('barber', help='set barber hair style, colour, brows, lashes, or beard (+ beard reset)')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--style')
    p.add_argument('--colour')
    p.add_argument('--brows')
    p.add_argument('--lashes')
    p.add_argument('--beard')
    p.add_argument('--beard-colour')
    p.add_argument('--beard-reset', action='store_true')
    _add_target_flags(p)

    p = ssub.add_parser('story-hair', help='set Lucia story hairstyle/colour or repair broken shop hair rows')
    p.add_argument('--style', help='8-hex story hairstyle id')
    p.add_argument('--colour', choices=['story', 'keep'], default='keep')
    p.add_argument('--repair', action='store_true', help='run Lucia look repair after story hair')
    _add_target_flags(p)

    p = ssub.add_parser('tattoos', help='add or remove parlour tattoos')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--add', help='comma-separated 8-hex tattoo ids')
    p.add_argument('--remove', help='comma-separated 8-hex tattoo ids')
    _add_target_flags(p)

    p = ssub.add_parser('nails', help='keep one manicure/pedicure or remove all ("none")')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--manicure', help='8-hex polish id or "none"')
    p.add_argument('--pedicure', help='8-hex polish id or "none"')
    _add_target_flags(p)

    # ---- Category 4: Money, Weapons & Items
    pmoney = add('money', 'inspect or edit cash, bank (with BuckMe stacks/repair), stash, savings, pending', 'money', cat='gear')
    msub = pmoney.add_subparsers(dest='money_cmd', required=True, metavar='action')
    p = msub.add_parser('inspect', help='show all money accounts in a save')
    _add_read_flags(p)
    p = msub.add_parser('set', help='set cash, bank, stash, savings, or pending balance (or "max")')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--kind', choices=['cash', 'bank', 'savings', 'stash', 'pending'], default='bank')
    p.add_argument('--value', required=True, help='integer amount or "max"')
    p.add_argument('--stacks', action='store_true', help='include extra bank stacks (up to 10.5M)')
    p.add_argument('--repair', action='store_true', help='repair BuckMe foreign boxes on bank')
    _add_target_flags(p)

    pweap = add('weapons', 'inspect or add guns, variants, ammo, consumables, and gun attachments', 'weapons', cat='gear')
    wsub = pweap.add_subparsers(dest='weap_cmd', required=True, metavar='action')
    p = wsub.add_parser('inspect', help='show held weapons, ammo, and gun gear')
    _add_read_flags(p)
    p = wsub.add_parser('add', help='add guns, unlock variants, max ammo, add missing ammo, refill consumables')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--guns', help='"all" or comma-separated weapon ids')
    p.add_argument('--fix-variants', action='store_true')
    p.add_argument('--consumables', help='"all" or comma-separated consumable ids')
    p.add_argument('--missing-ammo', help='"all" or comma-separated ammo types')
    p.add_argument('--max-ammo', action='store_true', help='fill all owned ammo rows to max')
    _add_target_flags(p)
    p = wsub.add_parser('gear', help='edit or reset gun attachments (gunGear JSON)')
    p.add_argument('--data', '--body', dest='json_payload', help='JSON payload')
    p.add_argument('--patch-file')
    _add_target_flags(p)

    pitems = add('items', 'search the live item catalogue, look up item codes, add/equip/remove items, repair inventory', 'items', cat='gear')
    isub = pitems.add_subparsers(dest='items_cmd', required=True, metavar='action')
    p = isub.add_parser('search', help='search Save Garage\'s live item catalog')
    p.add_argument('query', nargs='?', default='')
    p.add_argument('--kind', help='clothing, weapon, attachment, camo, finish, hair, makeup, tattoo, piercing, nail_polish...')
    p.add_argument('--who', choices=['lucia', 'jason'])
    _add_limit(p)
    p.add_argument('--refresh', action='store_true')
    p = isub.add_parser('code', help='look up a Save Garage item code')
    p.add_argument('code')
    p = isub.add_parser('add', help='add items by 8-hex id to Lucia or Jason inventory')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--ids', required=True, help='comma-separated 8-hex item ids')
    p.add_argument('--gun', help='optional gun 8-hex id for attachments/camos')
    _add_target_flags(p)
    p = isub.add_parser('remove-clothing', help='remove owned non-worn clothing rows or fix wornUnmarked rows')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--ids', help='comma-separated clothing ids')
    p.add_argument('--all', action='store_true')
    p.add_argument('--worn-fix', action='store_true')
    _add_target_flags(p)
    p = isub.add_parser('remove-cosmetics', help='remove shop-breaking bulk cosmetics')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    _add_target_flags(p)
    p = isub.add_parser('equip', help='equip or unequip an item by 8-hex hash')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--id', required=True)
    p.add_argument('--unequip', action='store_true')
    _add_target_flags(p)
    p = isub.add_parser('repair', help='repair damaged inventory layout')
    p.add_argument('--who', choices=['lucia', 'jason', 'both'], default='both')
    _add_target_flags(p)

    # ---- Category 5: Garage & Vehicles
    pgar = add('garage', 'inspect garages/vehicles/properties, mods, part swaps, presets, share codes, edits', 'garage', cat='garage')
    gsub = pgar.add_subparsers(dest='garage_cmd', required=True, metavar='action')
    p = gsub.add_parser('inspect', help='inspect vehicles, spots, and properties in a save')
    _add_read_flags(p)
    gsub.add_parser('mods', help='get static vehicle mod slots and options')
    p = gsub.add_parser('partswap', help='get cross-car part swaps (optional --model)')
    p.add_argument('--model')
    gsub.add_parser('presets', help='get saved vehicle build presets')
    p = gsub.add_parser('share', help='generate vehicle share codes for parked cars')
    p.add_argument('--keys', required=True, help='comma-separated parked vehicle record keys')
    _add_read_flags(p)
    p = gsub.add_parser('import', help='decode a vehicle share code or .sgvehicle.json file')
    p.add_argument('--code')
    p.add_argument('--file', dest='import_file')
    p = gsub.add_parser('edit', help='apply a garage edit JSON (add/mods/upgrades/plates/sirens/properties)')
    p.add_argument('--data', '--body', dest='json_payload', help='JSON payload')
    p.add_argument('--patch-file')
    _add_target_flags(p)

    # ---- Category 6: World, Physique & Teleport
    pworld = add('world', 'inspect or edit clock, health, armour, levels/weight, capacities, fog, radio, news', 'world', cat='world')
    wldsub = pworld.add_subparsers(dest='world_cmd', required=True, metavar='action')
    p = wldsub.add_parser('inspect', help='show world clock, health, armour, levels, fog, radio, contacts, news')
    _add_read_flags(p)
    p = wldsub.add_parser('set', help='update world, physique levels, capacities, fog, radio, news, or raw world JSON')
    p.add_argument('--who', choices=['lucia', 'jason'], default='lucia')
    p.add_argument('--time', help='HH:MM')
    p.add_argument('--health', help='1-250 or "full" (250; above 100 is overpowered health)')
    p.add_argument('--armour', help='"full"')
    p.add_argument('--relationship', type=int)
    p.add_argument('--strength', type=int, help='0-4 Lucia, 0-3 Jason')
    p.add_argument('--cardio', type=int, help='0-3')
    p.add_argument('--focus', type=int, help='0-3')
    p.add_argument('--weight', type=int, help='0-3')
    p.add_argument('--repair-body', type=int, help='repair body copies at given strength level')
    p.add_argument('--skills', type=int, help='protagonist skills value (e.g. 99)')
    p.add_argument('--meter-full', action='store_true')
    p.add_argument('--vest', action='store_true')
    p.add_argument('--fog', help='"all" to reveal known map, or region name to leave unrevealed')
    p.add_argument('--radio', choices=['music', 'all'])
    p.add_argument('--read-news', action='store_true')
    p.add_argument('--data', '--body', dest='json_payload', help='JSON payload')
    p.add_argument('--patch-file')
    _add_target_flags(p)

    ptp = add('teleport', 'list named spots, probe ground Z height, or teleport player spawn position', 'teleport', cat='world')
    tsub = ptp.add_subparsers(dest='tp_cmd', required=True, metavar='action')
    p = tsub.add_parser('list', help='list named teleport spots')
    p.add_argument('--area')
    p.add_argument('--query', default='')
    _add_limit(p)
    p = tsub.add_parser('ground', help='query Save Garage ground Z height at X,Y')
    p.add_argument('--x', type=float, required=True)
    p.add_argument('--y', type=float, required=True)
    p.add_argument('--level', choices=['street', 'lowest', 'upper'], default='street')
    p = tsub.add_parser('go', help='teleport to a named spot id or X,Y[,Z] coordinates')
    p.add_argument('--spot')
    p.add_argument('--x', type=float)
    p.add_argument('--y', type=float)
    p.add_argument('--z', type=float)
    p.add_argument('--level', choices=['street', 'lowest', 'upper'], default='street')
    _add_target_flags(p)

    # ---- Category 7: Completion, Trophies & Power Tools
    pcomp = add('completion', 'inspect/export 100%% progress & trophies, or unlock cheats/awards/modules', 'completion', cat='power')
    csub = pcomp.add_subparsers(dest='comp_cmd', required=True, metavar='action')
    p = csub.add_parser('inspect', help='inspect every completion module and trophy')
    _add_read_flags(p)
    p = csub.add_parser('export', help='export progress as json or csv')
    p.add_argument('--format', choices=['json', 'csv'], default='json')
    _add_read_flags(p)
    p = csub.add_parser('apply', help='apply completion updates (--cheats all, --awards all, or JSON)')
    p.add_argument('--cheats', help='"all" or comma-separated cheat ids')
    p.add_argument('--awards', help='"all" or comma-separated award ids')
    p.add_argument('--data', '--body', dest='json_payload', help='JSON payload')
    p.add_argument('--patch-file')
    _add_target_flags(p)

    p = add('inspect', 'inspect a local or cloud save across all 11 Save Garage categories', 'inspect', cat='power')
    p.add_argument('--sections', help='comma-separated: state,slot,world,items,outfits,charlooks,glitches,storyhair,garage,completion,trophies,savedata')
    _add_read_flags(p)

    praw = add('raw', 'browse raw /api/savedata sections or apply raw savebrowse patches', 'raw', cat='power')
    rsub = praw.add_subparsers(dest='raw_cmd', required=True, metavar='action')
    p = rsub.add_parser('browse', help='list sections or read a section path')
    p.add_argument('--section')
    p.add_argument('--path', default='[]', help='JSON array path inside section')
    _add_read_flags(p)
    p = rsub.add_parser('patch', help='apply raw savebrowse patch JSON array')
    p.add_argument('--data', '--body', dest='json_payload', help='JSON array payload')
    p.add_argument('--patch-file')
    _add_target_flags(p)

    p = add('patch', 'atomic multi-domain /api/patch (combine outfits, looks, money, world, garage, completion in one write)', 'patch', cat='power')
    p.add_argument('--data', '--body', dest='json_payload', help='JSON patch object')
    p.add_argument('--patch-file')
    _add_target_flags(p)

    p = add('api', 'direct authenticated GET/POST passthrough to any Save Garage engine endpoint', 'api', cat='power')
    p.add_argument('method', choices=['GET', 'POST', 'get', 'post'])
    p.add_argument('path', help='endpoint path, e.g. /api/state or /api/world?file={file}')
    p.add_argument('--file', help='open this local save first and substitute {file}')
    p.add_argument('--data', '--body', dest='json_payload', help='JSON request body')
    p.add_argument('--patch-file')

    return ap


# ------------------------------------------------------------------ doctor, guide, plan
SKILL_NAME = 'gta6-save-forge'


def _tree_hashes(d):
    """{relative/posix/path: sha256} for every file under d (content, never a version stamp)."""
    d = Path(d)
    return {p.relative_to(d).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(d.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}


def skill_drift(src=None, homes=None):
    """Installed copies of the agent skill vs the source, by content hash.

    Returns [(target_dir, problem)] for every agent home that exists (~/.claude/skills, ~/.agents/skills, the
    same ones Install.ps1 writes); problem is '' when the copy matches the source exactly.
    """
    src = Path(src) if src else core.ROOT / 'skills' / SKILL_NAME
    if homes is None:
        homes = [Path.home() / '.claude' / 'skills', Path.home() / '.agents' / 'skills']
    want = _tree_hashes(src) if src.is_dir() else {}
    out = []
    for h in homes:
        h = Path(h)
        if not h.is_dir() or not want:
            continue
        dst = h / SKILL_NAME
        if not dst.is_dir():
            out.append((dst, 'not installed'))
            continue
        have = _tree_hashes(dst)
        diff = sorted(k for k in set(want) | set(have) if want.get(k) != have.get(k))
        out.append((dst, ('differs from source: ' + ', '.join(diff)) if diff else ''))
    return out


def run_doctor(a):
    from . import presets, sg, catalog
    from .preview import find_browser
    checks = []

    def chk(group, name, ok, detail='', fix='', required=True):
        checks.append({'group': group, 'check': name, 'ok': bool(ok), 'required': required, 'detail': detail,
                       'fix': '' if ok else fix})

    chk('toolchain', 'python', sys.version_info >= (3, 10), sys.version.split()[0], 'Install Python 3.10 or newer.')
    venv = core.ROOT / '.venv' / 'pyvenv.cfg'
    if venv.is_file():
        home = next((ln.split('=', 1)[1].strip() for ln in venv.read_text('utf-8').splitlines() if ln.startswith('home')), '')
        chk('toolchain', 'venv base python', os.path.isdir(home), home, 'Run Install.ps1 again (its Python moved or was removed).')
    h = sg.find_home(required=False)
    chk('savegarage', 'installed', h, str(h) if h else '', f'Install Save Garage from {sg.DOWNLOAD}, or set SAVEGARAGE_HOME.')
    if h:
        chk('savegarage', 'version', sg.version(h), sg.version(h) or 'unknown', 'Update Save Garage.', required=False)
        chk('savegarage', 'app closed', not sg.app_running(), 'the Save Garage app is open' if sg.app_running() else 'closed',
            'Close Save Garage before engine commands.', required=False)
        try:
            sl = sg.body_sliders(h)
            tp = sg.teleport_spots(h)
            chk('savegarage', 'engine data', len(sl) > 0 and len(tp['spots']) > 0,
                f'{len(sl)} body sliders, {len(tp["spots"])} teleport spots', required=False)
        except Stop as s:
            chk('savegarage', 'engine data', False, str(s), s.fix, required=False)
    b = find_browser()
    chk('preview', 'browser', b, str(b) if b else '', 'Install Microsoft Edge or Google Chrome (previews only), or set GTA6FORGE_BROWSER.',
        required=False)
    try:
        lst = presets.listing()
        bad = [x for x in lst if x.get('problem')]
        chk('payload', 'presets', lst and not bad, f'{len(lst)} presets' + (f', broken: {[x["id"] for x in bad]}' if bad else ''),
            'Fix or remove the broken preset files listed.')
        p, _ = presets.load(presets.DEFAULT)
        chk('payload', 'default preset', p, f'{presets.DEFAULT}: {len(p["outfits"])} outfits', 'Reinstall the forge.')
        lim = catalog.limits()
        chk('payload', 'knowledge', lim.get('base_layer') and lim.get('base_layer_by_character') and catalog.labels(),
            'known-limits.json v2, labels.json', 'Reinstall the forge.')
    except Stop as s:
        chk('payload', 'presets', False, str(s), s.fix)
    try:
        w = core.workspace()
        t = w / 'cache' / '.write-test'
        t.write_text('ok')
        t.unlink()
        chk('workspace', 'writable', True, str(w))
    except OSError as e:
        chk('workspace', 'writable', False, str(e), 'Set GTA6FORGE_HOME to a folder you can write.')
    ward = (core.workspace() / 'cache' / 'wardrobe.json').is_file()
    chk('workspace', 'wardrobe read', ward, 'cached' if ward else 'not yet: install, capture or make reads it',
        'Run "gta6forge catalog --refresh" or any install once.', required=False)
    for var in ('SAVEGARAGE_HOME', 'GTA6FORGE_BROWSER'):
        val = os.environ.get(var)
        if val:
            chk('config', var, os.path.exists(val), val, f'{var} points at a path that no longer exists: fix or unset it.',
                required=False)
    for dst, problem in skill_drift():
        chk('agent', f'skill {dst.parent.parent.name}', not problem, problem or 'matches source',
            'Run Install.ps1 -SkipTests -NoPath from the forge folder to refresh the installed skill.', required=False)
    if a.live and h:
        try:
            with sg.Engine(h) as e:
                st = e.state()
                m = e.get('/api/models3d')
                g = e.get('/api/garments')
                ic = e.get('/api/items/catalog')
            chk('live', 'engine starts', True, f'Save Garage {st.get("version") or ""}'.strip())
            chk('live', '3D models list', (m.get('assets') or {}).get('base'), (m.get('assets') or {}).get('base', ''),
                'Turn on 3D models in Save Garage (Settings) and check the internet connection.', required=False)
            chk('live', 'catalogs live', len(g.get('garments') or []) > 0 and len(ic.get('items') or []) > 0,
                f'{len(g.get("garments") or [])} garments, {len(g.get("outfits") or [])} outfits, {len(ic.get("items") or [])} items',
                required=False)
        except Stop as s:
            chk('live', 'engine starts', False, str(s), s.fix)
    failures = [c for c in checks if c['required'] and not c['ok']]
    warnings = [c for c in checks if not c['required'] and not c['ok']]
    lines = [f'GTA 6 Save Forge {__version__} doctor']
    lines += [f'  {"OK  " if c["ok"] else ("FAIL" if c["required"] else "warn")} {c["group"]:<10} {c["check"]:<18} {c["detail"]}'
              + (f'\n         fix: {c["fix"]}' if c['fix'] else '') for c in checks]
    lines.append('All good.' if not failures else f'{len(failures)} check(s) failed.')
    return {'ok': not failures, 'version': __version__, 'checks': checks, 'failures': failures, 'warnings': warnings,
            'lines': lines, 'exit': 0 if not failures else 1}


def _options(p):
    return [{'flags': x.option_strings or [x.dest], 'help': x.help} for x in p._actions
            if x.help != argparse.SUPPRESS and not isinstance(x, (argparse._HelpAction, argparse._SubParsersAction))]


def _command_detail(name, p, only_action=None, action_options=True):
    """One command with its options, and its actions when it has any (with their options unless told not to)."""
    entry = {'command': name, 'category': p.get_default('_cat') or 'power', 'help': p.description,
             'options': _options(p)}
    sub = _subparsers(p)
    if sub:
        helps = {ca.dest: ca.help for ca in sub._choices_actions}
        entry['actions'] = [dict({'action': n, 'help': helps.get(n, '')}, **({'options': _options(sp)} if action_options else {}))
                            for n, sp in sub.choices.items() if only_action in (None, n)]
    return entry


def run_guide(a):
    """Default: every command with one line of help (small enough for an agent to read whole).

    'guide <command> [action]' gives that command's options; --full gives every option of every command.
    """
    from . import saveops
    ap = build_parser()
    sub = _subparsers(ap)
    topic = list(getattr(a, 'topic', None) or [])
    if topic:
        name = topic[0]
        p = sub.choices.get(name)
        if p is None:
            raise Stop(f'No command "{name}".', fix='List the commands with: gta6forge guide', code='bad_args',
                       next_cmd='gta6forge guide')
        action = topic[1] if len(topic) > 1 else None
        psub = _subparsers(p)
        if action and (not psub or action not in psub.choices):
            raise Stop(f'"{name}" has no action "{action}".', fix=f'See its actions with: gta6forge guide {name}',
                       code='bad_args', next_cmd=f'gta6forge guide {name}')
        # a command with actions lists them first; 'guide <command> <action>' then gives that action's options
        d = _command_detail(name, p, action, action_options=bool(action) or bool(getattr(a, 'full', False)))
        lines = [f'gta6forge {name}: {d["help"]}']
        lines += [f'  {", ".join(o["flags"]):<28} {o["help"] or ""}' for o in d['options']]
        for act in d.get('actions') or []:
            lines.append(f'  {name} {act["action"]}: {act["help"]}')
            lines += [f'    {", ".join(o["flags"]):<28} {o["help"] or ""}' for o in act.get('options') or []]
        if psub and not action:
            d['next'] = f'gta6forge guide {name} <action>'
            lines.append(f'\nOptions of one action: {d["next"]}')
        return dict(d, ok=True, lines=lines)
    full = bool(getattr(a, 'full', False))
    cmds = []
    by_cat = {c['id']: [] for c in saveops.CATEGORIES}
    for name, p in sub.choices.items():
        cat = p.get_default('_cat') or 'power'
        entry = _command_detail(name, p) if full else {'command': name, 'category': cat, 'help': p.description}
        cmds.append(entry)
        by_cat.setdefault(cat, []).append(name)
    lines = [f'GTA 6 Save Forge {__version__}: commands by category']
    helps = {c['command']: c['help'] for c in cmds}
    cats_out = []
    for c in saveops.CATEGORIES:
        names = by_cat.get(c['id']) or []
        cats_out.append({'id': c['id'], 'title': c['title'], 'commands': names})
        lines.append(f'\n[{c["title"]}]')
        lines += [f'  {n:<16} {helps[n]}' for n in names]
    nxt = 'gta6forge guide <command> [action]'
    lines += ['', f'Options: {nxt} | Everything: gta6forge guide --full | Feature map: gta6forge capabilities']
    # the JSON form already carries every line as 'commands': keep the default listing small for agents
    return {'ok': True, 'version': __version__, 'categories': cats_out, 'commands': cmds, 'next': nxt, 'lines': lines,
            '_lines_human_only': True}


ROUTES = [
    ('restore', ('undo', 'restore', 'revert', 'roll back', 'rollback', 'put back'), 'gta6forge restore'),
    # looks before salon/world: "make lucia thicc" or "look like andrea" is a look/body edit, never an outfit
    ('looks', ('head swap', 'headswap', 'face swap', 'swap head', 'swap face', 'skin mismatch', 'skin match',
               'mismatched skin', 'skin tone'), 'gta6forge looks headswap --who lucia --preset vicki --dry-run'),
    ('looks', ('eye colour', 'eye color', 'blue eyes', 'green eyes', 'change eyes', 'her eyes', 'his eyes'),
     'gta6forge looks eyes --who lucia'),
    ('looks', ('npc chain', 'npc necklace', 'npc bracelet', 'npc clothes', 'npc piece', 'npc pants', 'chrome hearts',
               'npc-only'), 'gta6forge looks npc-wear --who lucia'),
    ('looks', ('reset slider', 'reset body', 'reset my body', 'reset her body', 'reset his body', 'undo body',
               'plain body', 'default body', 'body back to normal'),
     'gta6forge looks reset-sliders --who lucia --dry-run'),
    ('looks', ('playermodel', 'player model', 'ped swap', 'mandy', 'vicki', 'valentina', 'sexyy', 'niko', 'andrea',
               'nicole', 'npc swap', 'body slider', 'sliders', 'body shape', 'thicc', 'thick', 'curvy', 'slim body',
               'slimmer', 'look like', 'looks like', 'closet', 'chest', 'butt', 'waist', 'thigh', 'npc dress'),
     'gta6forge looks apply --who lucia --preset andrea --body thicc --fat 2 --dry-run'),
    ('salon', ('hair', 'hairstyle', 'barber', 'beard', 'tattoo', 'tattoos', 'nail', 'manicure', 'pedicure', 'brows', 'lashes'),
     'gta6forge salon inspect'),
    ('money', ('money', 'cash', 'bank', 'buckme', 'dollar', 'million', 'rich'), 'gta6forge money inspect'),
    ('teleport', ('teleport', 'spawn', 'location', 'vice city', 'port gellhorn', 'leonida', 'coordinates'), 'gta6forge teleport list'),
    ('garage', ('car', 'vehicle', 'garage', 'plate', 'siren', 'police car', 'part swap', 'turbo', 'nitrous'), 'gta6forge garage inspect'),
    ('weapons', ('gun', 'weapon', 'ammo', 'grenade', 'consumable', 'attachment', 'scope', 'suppressor'), 'gta6forge weapons inspect'),
    # 'fat' is the game's own weight level (world set --weight); looks --fat only tells a body shape that level
    ('world', ('health', 'armour', 'armor', 'strength', 'muscle', 'stamina', 'cardio', 'weight', 'fat', 'fog', 'map', 'radio', 'time of day', 'skills'),
     'gta6forge world inspect'),
    ('completion', ('100%', 'completion', 'trophy', 'trophies', 'cheat', 'cheats', 'award', 'collectible', 'stunt'), 'gta6forge completion inspect'),
    ('capabilities', ('capabilities', 'what can', 'everything', 'all features'), 'gta6forge capabilities'),
    ('inspect', ('inspect', 'summary', 'read save'), 'gta6forge inspect'),
    ('share', ('share', 'friend', 'code', 'codes', 'send to'), 'gta6forge share --preset lucia-curated'),
    ('capture', ('capture', 'copy my', 'save my outfits', 'backup my', 'back up my', 'export my'), 'gta6forge capture --name "My set"'),
    ('file', ('ps5', 'decrypted', 'local file', 'sarc'), 'gta6forge file C:\\path\\SARC0001'),
    ('preview', ('preview', 'see', 'look at', 'show me', 'render', 'picture'), 'gta6forge preview --only 1,3'),
    ('catalog', ('search', 'find garment', 'which garments', 'what tops', 'list garments', 'catalog', 'catalogue', 'id of'),
     'gta6forge catalog bandeau --colour black'),
    ('install', ('install', 'apply', 'upload', 'put in', 'unlock', 'add to my save', 'into my save', 'lock in', 'curated'),
     'gta6forge install --dry-run, then gta6forge install'),
    ('doctor', ('broken', 'not working', 'error', 'health check', 'doctor'), 'gta6forge doctor --live'),
]
GARMENT_HINTS = ('top', 'skirt', 'heels', 'dress', 'bikini', 'jacket', 'hoodie', 'boots', 'sarong', 'bandeau', 'bra', 'mini',
                 'thong', 'shorts', 'blazer', 'bralette', 'stilettos', 'sneakers', 'outfit for', 'make', 'create', 'design', 'nudist', 'lingerie')


def run_plan(a):
    req = ' '.join(a.request).lower()
    route = next((r for r in ROUTES if any(k in req for k in r[1])), None)
    if not route or (route[0] in ('preview', 'install') and any(k in req for k in GARMENT_HINTS) and 'preset' not in req):
        if any(k in req for k in GARMENT_HINTS):
            route = ('make', (), f'gta6forge make "{" ".join(a.request)}"')
    if not route:
        route = ('capabilities', (), 'gta6forge capabilities')
    docs = {'make': ['README.md#make-an-outfit-from-words', 'skills/gta6-save-forge/SKILL.md'],
            'looks': ['skills/gta6-save-forge/SKILL.md'],
            'install': ['README.md#install-the-curated-outfits'], 'preview': ['README.md#preview-limits']}
    avoid = {'install': ['GTA VI open on the Xbox (the cloud locks its saves)', 'the Save Garage app open at the same time'],
             'looks': ['Continue/auto-resume on console: use Load Game on the edited slot', 'forgetting to test --dry-run first'],
             'make': ['pieces in knowledge/known-limits.json "dropped_from_saved_outfits"',
                      'trusting the 3D viewer for colours (README: Preview limits)'],
             'file': ['encrypted saves: Save Garage must decrypt them first']}
    lines = [f'Use: {route[0]}', f'Example: {route[2]}'] + [f'Watch out: {x}' for x in avoid.get(route[0], [])]
    return {'ok': True, 'command': route[0], 'example': route[2], 'docs': docs.get(route[0], ['README.md']),
            'avoid': avoid.get(route[0], []), 'lines': lines}


# ------------------------------------------------------------------ menu
def run_menu(a):
    from . import commands as C
    from . import saveops as S
    if not C.interactive():
        return run_guide(a)
    core.HUMAN = True
    st = C.settings()
    while True:
        print(f'\n  GTA 6 Save Forge {__version__}  -  default preset: {st["default_preset"]}\n')
        print('  [Outfits & Wardrobe]')
        print('   1  Install preset into Xbox cloud saves (Lucia or Jason)')
        print('   2  Preview outfits in 3D (front and back)')
        print('   3  Make a new outfit from a description (Lucia or Jason)')
        print('   4  List outfits in a preset / choose default')
        print('   5  Capture in-game outfits or write share codes')
        print('  [Playermodels, Body Sliders & Salon]')
        print('   6  Browse NPC playermodels & body sliders (looks)')
        print('   7  Swap playermodel / apply body sliders (dry-run preview first)')
        print('  [Gear, Garage, World & Completion]')
        print('   8  Inspect local/cloud save summary across all categories')
        print('   9  Show all 7 capability categories')
        print('  10  Undo last Xbox cloud send (restore)')
        print('  11  Health check (doctor --live)')
        print('   0  Exit')
        try:
            ch = input('\n  Pick a number: ').strip()
        except (EOFError, KeyboardInterrupt):
            return {'ok': True, 'lines': []}
        ns = argparse.Namespace
        try:
            if ch == '0' or ch.lower() in ('q', 'exit'):
                return {'ok': True, 'lines': []}
            elif ch == '1':
                only = input('  Which outfits? (Enter = all, or numbers like 1,3,7): ').strip() or None
                dry = input('  Dry run first (shows what changes, sends nothing)? [Y/n]: ').strip().lower() in ('', 'y', 'yes')
                r = C.cmd_install(ns(preset=None, who=None, only=only, saves=None, dry_run=dry, yes=False, wait=15))
            elif ch == '2':
                only = input('  Which outfits? (Enter = all, or numbers like 1,3): ').strip() or None
                r = C.cmd_preview(ns(preset=None, who=None, kind='outfit', key=None, ids=None, config=None, only=only, views=None, out=None))
            elif ch == '3':
                who = input('  Character [lucia/jason] (Enter = lucia): ').strip().lower() or 'lucia'
                text = input('  Describe the look: ').strip()
                if not text:
                    continue
                r = C.cmd_make(ns(text=text, who=who, ids=None, name=None, under=None, avoid=None, variants=1,
                                  add_to=None, save_it=False, dry_run=False, no_preview=False, no_wardrobe=False, save=None))
            elif ch == '4':
                r = C.cmd_presets(ns(default=None))
                core.emit(r, False)
                d = input('  New default (Enter = keep): ').strip()
                if d:
                    r = C.cmd_presets(ns(default=d))
                    st = C.settings()
            elif ch == '5':
                mode = input('  [c]apture from cloud or [s]hare codes from preset? [c/s]: ').strip().lower()
                if mode == 'c':
                    who = input('  Character [lucia/jason] (Enter = lucia): ').strip().lower() or 'lucia'
                    r = C.cmd_capture(ns(who=who, save=None, name=input('  Name for preset: ').strip() or None))
                else:
                    r = C.cmd_share(ns(preset=None, out=None))
            elif ch == '6':
                r = S.cmd_looks(ns(looks_cmd='list', who=None, category='confirmed', query='', limit=30, refresh=False))
                core.emit(r, False)
                r = S.cmd_looks(ns(looks_cmd='sliders', cat=None))
            elif ch == '7':
                who = input('  Character [lucia/jason] (Enter = lucia): ').strip().lower() or 'lucia'
                preset = input('  Look preset id (e.g. mandy, vicki, hitman, or Enter to skip): ').strip() or None
                sl_raw = input('  Sliders (space-separated slug=val, e.g. chest-volume=0.6, or Enter): ').strip()
                sliders = sl_raw.split() if sl_raw else []
                r = S.cmd_looks(ns(looks_cmd='apply', who=who, preset=preset, parts=None, own_skin=False,
                                   redraw=False, add_pieces=False, slider=sliders, file=None, out=None, cloud=False, saves=None, dry_run=True, yes=False, wait=15))
            elif ch == '8':
                r = S.cmd_inspect(ns(file=None, cloud=False, save=None, sections=None))
            elif ch == '9':
                r = S.cmd_capabilities(ns(live=False))
            elif ch == '10':
                r = C.cmd_restore(ns(yes=False))
            elif ch == '11':
                r = run_doctor(ns(live=True))
            else:
                continue
            core.emit(r, False)
        except Stop as s:
            core.emit({'error': str(s), 'fix': s.fix}, False)
        except KeyboardInterrupt:
            print('\n  Cancelled.')
        input('\n  Enter to go back to the menu...')


# ------------------------------------------------------------------ main
SAVEOPS_CMDS = {'capabilities', 'inspect', 'looks', 'salon', 'money', 'world', 'teleport',
                'weapons', 'items', 'garage', 'completion', 'raw', 'patch', 'api'}


def main(argv=None):
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    force_json = False
    argv = []
    seen_sep = False
    for tok in raw_argv:
        if tok == '--':
            seen_sep = True
            argv.append(tok)
        elif not seen_sep and tok == '--json':
            force_json = True
        else:
            argv.append(tok)
    global _JSON_ERRORS, _USAGE_NEXT
    ap = build_parser()
    _JSON_ERRORS = force_json or '--json' in argv or not sys.stdout.isatty()
    _USAGE_NEXT = ' '.join(['gta6forge guide'] + _command_path(ap, argv))
    a = ap.parse_args(argv)
    as_json = force_json or getattr(a, 'json', False) or not sys.stdout.isatty()
    core.HUMAN = not as_json
    if not a.cmd:
        a = ap.parse_args(['menu'] + argv)
    if getattr(a, 'full', False) and getattr(a, 'limit', None) is not None:
        a.limit = 10 ** 9
    fn = a.fn
    try:
        if fn == 'menu':
            r = run_menu(a)
        elif fn == 'doctor':
            r = run_doctor(a)
        elif fn == 'guide':
            r = run_guide(a)
        elif fn == 'plan':
            r = run_plan(a)
        elif fn in SAVEOPS_CMDS:
            from . import saveops
            r = getattr(saveops, 'cmd_' + fn)(a)
        else:
            from . import commands
            r = getattr(commands, 'cmd_' + fn)(a)
        if getattr(a, 'answered_from', None):
            r.setdefault('save', a.answered_from)
        code = r.pop('exit', 0)
        if r.pop('_lines_human_only', False) and as_json:
            r.pop('lines', None)
        core.emit(r, as_json)
        return code
    except Stop as s:
        err = {'ok': False, 'error': str(s), 'code': s.code, 'fix': s.fix}
        if s.next_cmd:
            err['next'] = s.next_cmd
        core.emit(err, as_json)
        return 2
    except KeyboardInterrupt:
        core.emit({'ok': False, 'error': 'cancelled', 'code': 'cancelled'}, as_json)
        return 130
    except (TypeError, ValueError, AttributeError, KeyError, IndexError, StopIteration) as exc:
        # A value nobody checked: one named answer, not a traceback in place of the JSON.
        where = traceback.extract_tb(exc.__traceback__)[-1]
        core.emit({'ok': False, 'error': f'{type(exc).__name__}: {exc}', 'code': 'internal',
                   'fix': f'check the values given; the fault is in {Path(where.filename).name}:{where.lineno}'}, as_json)
        return 2
