"""Playermodels, NPC look swaps, body sliders, npcDress, mmChar glitches, and Salon helpers.

Two playermodel swap routes exist in Save Garage 1.60+:
  1. charLooks (recommended / console-confirmed): keeps PlayerPed as player_lucia/player_jason and writes the target
     NPC's face, hair, body, and/or outfit into the character's look records + worn cache (used by community Mandy,
     Vicki, Sexyy Red, Valentina, Niko Bellic, Nicole, Andrea, Dre'Quan saves).
  2. mmChar (experimental): adds/drops raw look-kit hashes on Lucia/Jason or swaps the PlayerPed hash directly.

Before any charLooks edit, save_look_backup() preserves the character's original look records for byte-exact restore.
"""
import difflib
import importlib
import re
import sys
import time
import urllib.parse
from pathlib import Path

from .core import Stop, load_json, say, workspace, write_json
from . import presets, sg

WHO = ('lucia', 'jason')
PARTS = ('face', 'hair', 'body', 'outfit')
PARTS_DEFAULT = ('face', 'hair', 'body')   # the look's own outfit can leave saved-outfit slots unwearable
LOOK_CATEGORIES = ('confirmed', 'nudist', 'club_beach', 'story', 'own', 'ambient')
NUDIST_RX = re.compile(r'\bnudist\b|\bnaked\b|\bnude\b', re.I)
CLUB_BEACH_RX = re.compile(
    r'strip|danc|bikini|car wash|beach|swim|club|bartend|barista|country club|nightlife|sexy|promot|sunbath',
    re.I,
)

NAMED_PED_MODELS = {
    'player_lucia': 'Lucia',
    'player_jason': 'Jason',
    'player_story000_00': 'player_story000_00 (guess)',
    'player_story000_01': 'player_story000_01 (guess)',
    'cs_andy': 'Andy',
    'cs_valentina': 'Valentina',
    'cs_vicki': 'Vicki',
    'cs_mandy': 'Mandy',
    'cs_bret_vogel': 'Bret Vogel',
}


def joaat(name):
    """32-bit Jenkins one-at-a-time hash matching Save Garage's featurelib.joaat."""
    h = 0
    for c in str(name).encode('utf-8'):
        h = (h + c) & 0xffffffff
        h = (h + (h << 10)) & 0xffffffff
        h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff
    h ^= h >> 11
    return (h + (h << 15)) & 0xffffffff


def resolve_ped_model(value):
    """Resolve a ped model name ('cs_vicki', 'lucia', 'jason') or 8-hex hash into an 8-hex lowercase hash."""
    v = (value or '').strip().lower()
    if v in ('lucia', 'player_lucia'):
        v = 'player_lucia'
    elif v in ('jason', 'player_jason'):
        v = 'player_jason'
    if v.startswith('0x'):
        v = v[2:]
    if presets.hex8(v):
        return v
    if re.fullmatch(r'[a-z0-9_]+', v):
        return f'{joaat(v):08x}'
    raise Stop(f'Invalid ped model "{value}".',
               fix='Pass an 8-hex hash or a ped model name like player_lucia, player_jason, cs_vicki, cs_mandy.',
               code='bad_args')


def _classify_look(pid, name, model, is_gen, is_confirmed):
    if pid == 'own':
        return 'own'
    if is_confirmed:
        return 'confirmed'
    hay = f'{pid} {name} {model}'
    if NUDIST_RX.search(hay):
        return 'nudist'
    if CLUB_BEACH_RX.search(hay):
        return 'club_beach'
    if not is_gen or pid.startswith('story_'):
        return 'story'
    return 'ambient'


# bump when a catalogue entry gains fields, so an older cache file is read again from Save Garage
CACHE_SCHEMA = 4


def _looks_cache_path(version):
    ver = re.sub(r'[^0-9A-Za-z.]+', '_', str(version or 'unknown'))
    return workspace() / 'cache' / f'charlooks-v{CACHE_SCHEMA}-{ver}.json'


def _engine_flag(fn, *args):
    try:
        return bool(fn(*args)) if fn else False
    except Exception:
        return False


def _coverage(fn, p):
    """{'face','hair','body': full | partial | none}: whether the game has what it needs to draw each part of a look."""
    try:
        parts = (fn(p) or {}).get('parts') if fn else None
        return dict(parts) if isinstance(parts, dict) else {}
    except Exception:
        return {}


def undrawn_parts(info, parts):
    """The parts of a look with pieces the game has no drawing data for (it loads its default there), as 'hair (partial)'."""
    cover = (info or {}).get('coverage') or {}
    return [f'{k} ({cover[k]})' for k in parts if cover.get(k) in ('partial', 'none')]


def engine_offer(module, table, who):
    """[{id, label}] of one of Save Garage's lists (its eye colours, its wearable NPC pieces), read from the installed
    engine so the list follows its version. Its hand-picked pieces carry 'curated' and come first (1.68.0 offers thousands
    and names that set; players asked for them, no console proof either way). Stops when that version has no such feature."""
    home = sg.find_home()
    eng_dir = str(home / 'engine')
    added = eng_dir not in sys.path
    if added:
        sys.path.insert(0, eng_dir)
    try:
        data = getattr(importlib.import_module(module), table)
        curated = getattr(sys.modules.get('charlooks'), 'NPC_WEAR_CURATED', ()) if module == 'npcwear' else ()
    except Exception as x:
        raise Stop(f'Save Garage {sg.version(home)} does not offer this ({type(x).__name__}).',
                   fix='Start the Save Garage app once so it updates itself (1.68.0 or later), then run this again.',
                   code='not_offered')
    finally:
        if added and eng_dir in sys.path:
            sys.path.remove(eng_dir)
    if who in data:
        return [{'id': c['kit'], 'label': c['label']} for c in data[who]]
    rows = [dict({'id': k, 'label': v['label']}, **({'curated': True} if k in curated else {}))
            for k, v in data.items() if v.get('who') == who]
    return sorted(rows, key=lambda x: 'curated' not in x)


def search_offer(offer, query):
    """The offered rows whose label has every word of `query` (each a word's start), or whose id is `query`."""
    words = re.findall(r'\w+', (query or '').lower())
    return [x for x in offer if x['id'] == (query or '').strip().lower().removeprefix('0x')
            or all(any(w.startswith(q) for w in re.findall(r'\w+', x['label'].lower())) for q in words)]


def pick_offer(offer, wanted, what, listing):
    """The ids of the offered rows that `wanted` names, each by id, by its whole label or by words of its label."""
    out = []
    for tok in [x.strip() for x in str(wanted).split(',') if x.strip()]:
        key = tok.lower().removeprefix('0x')
        words = set(re.findall(r'\w+', key))
        hit = [x for x in offer if x['id'] == key] or [x for x in offer if x['label'].lower() == key] or [
            x for x in offer if words and words <= set(re.findall(r'\w+', x['label'].lower()))]
        if len(hit) != 1:
            rows = hit or offer
            names = '; '.join(f'{x["id"]} {x["label"]}' for x in rows[:10])
            if len(rows) > 10:
                names += f'; and {len(rows) - 10} more'
            raise Stop(f'{"More than one" if hit else "No"} {what} matches "{tok}": {names}.',
                       fix=f'Pick one id from: {listing}', code='bad_args')
        if hit[0]['id'] not in out:
            out.append(hit[0]['id'])
    return out


LIBRARY_NOTE = 'Whole look collected by players (body and skin included); not tested on a console by Save Garage.'


def _engine_looks(cl):
    """{(who, id): look} as the app offers them: its presets, then the whole looks it keeps beside them (library(),
    1.69.0). A look with nothing to write (empty(), 1.69.0) is left out, as the app leaves it out."""
    library, empty = getattr(cl, 'library', None), getattr(cl, 'empty', None)
    looks = dict(cl._presets())
    for key, p in (library() if library else {}).items():
        looks.setdefault(key, p)
    return {k: p for k, p in looks.items() if not _engine_flag(empty, p)}


def _load_charlooks_from_sg_engine(home):
    """Read every preset cleanly from Save Garage's engine/charlooks.py without modifying Save Garage."""
    eng_dir = str(home / 'engine')
    added = eng_dir not in sys.path
    if added:
        sys.path.insert(0, eng_dir)
    try:
        cl = importlib.import_module('charlooks')
        raw = _engine_looks(cl)
        pc = getattr(cl, 'PLAYER_CONFIRMED', {}) or {}
        own_skin_ok = getattr(cl, 'own_skin_strips', None)          # 1.60.0 / 1.63.0: 'ownSkin' is accepted
        redraw = getattr(cl, 'REDRAW_ZONE1', {}) or {}              # 1.64.0: the experimental render redraw
        recipe_pieces = getattr(cl, 'RECIPE_PIECES', {}) or {}      # 1.62.0: 'addPieces'
        coverage = getattr(cl, 'coverage_brief', None)              # 1.65.0: which parts carry the game's drawing data
        out = []
        for (who, pid), p in raw.items():
            conf = bool(p.get('confirmed') or p.get('recipe') or pid in pc)
            is_gen = bool(p.get('gen'))
            name = p.get('name') or pid
            model = p.get('model') or ''
            cat = _classify_look(pid, name, model, is_gen, conf)
            pc_info = pc.get(pid) if isinstance(pc.get(pid), dict) else None
            whole = bool(p.get('library'))
            note = (pc_info.get('note') if pc_info else '') or p.get('note') or (LIBRARY_NOTE if whole else '')
            out.append({
                'id': pid,
                'who': who,
                'name': name,
                'model': model,
                'category': cat,
                'confirmed': conf,
                'evidence': 'base' if pid == 'own' else ('console-confirmed' if conf else 'experimental-untested'),
                'hasOutfit': bool(p.get('outfit')),
                'note': note,
                'about': p.get('about') or '',
                'ownSkin': _engine_flag(own_skin_ok, p),
                'redraw': (who, pid) in redraw,
                'addPieces': (who, pid) in recipe_pieces,
                'faceOnly': bool(p.get('faceOnly')),
                'wholeBody': whole,
                'aka': p.get('aka') or '',
                'coverage': _coverage(coverage, p),
                'platform': (pc_info or {}).get('platform') or '',
            })
        return out
    finally:
        if added and eng_dir in sys.path:
            sys.path.remove(eng_dir)


def _load_charlooks_via_api(e):
    gen = e.get('/api/charlooks/presets') or {}
    out = []
    for who, lst in gen.items():
        for p in lst or []:
            pid = p.get('id')
            name = p.get('name') or pid
            model = p.get('model') or ''
            conf = bool(p.get('confirmed') or p.get('playerConfirmed'))
            cat = _classify_look(pid, name, model, True, conf)
            out.append({
                'id': pid,
                'who': who,
                'name': name,
                'model': model,
                'category': cat,
                'confirmed': conf,
                'evidence': 'console-confirmed' if conf else 'experimental-untested',
                'hasOutfit': bool(p.get('outfit')),
                'note': p.get('note') or (LIBRARY_NOTE if p.get('fullBody') else ''),
                'about': p.get('about') or '',
                'wholeBody': bool(p.get('fullBody')),
                'aka': p.get('aka') or '',
            })
    return out


def catalogue(refresh=False, e=None, who=None, category=None, query='', limit=50):
    """Every Save Garage character look, cached per Save Garage version and filterable by character/category/words."""
    home = sg.find_home()
    ver = sg.version(home)
    path = _looks_cache_path(ver)
    if path.is_file() and not refresh:
        items = load_json(path).get('looks') or []
    else:
        try:
            items = _load_charlooks_from_sg_engine(home)
        except Exception:
            if e is not None:
                items = _load_charlooks_via_api(e)
            else:
                with sg.Engine(home) as eng:
                    items = _load_charlooks_via_api(eng)
        write_json(path, {'savegarage': ver, 'read': time.strftime('%Y-%m-%d %H:%M:%S'), 'looks': items})

    who_f = who.lower() if who else None
    cat_f = category.lower() if category else None
    words = [w for w in re.split(r'\W+', (query or '').lower()) if w]
    out = []
    for x in items:
        if who_f and x['who'] != who_f:
            continue
        if cat_f and x['category'] != cat_f:
            continue
        if words:
            hay = f'{x["id"]} {x["name"]} {x["model"]} {x["category"]} {x.get("aka", "")} {x.get("note", "")}'.lower()
            if not all(w in hay for w in words):
                continue
        out.append(x)
    order = {c: i for i, c in enumerate(LOOK_CATEGORIES)}
    out.sort(key=lambda x: (order.get(x['category'], 99), x['who'], x['name'].lower()))
    return out[:limit] if limit else out


def look_ids():
    """Every look id Save Garage knows (either character), lowercased; None when the catalogue cannot be read.

    Uses the per-version cache, else reads Save Garage's engine data in-process; it never starts the engine, so an
    offline dry run keeps working.
    """
    try:
        items = _cached_items()
    except Exception:
        return None
    if items is None:
        return None
    return {str(x.get('id') or '').lower() for x in items if x.get('id')} or None


def _cached_items():
    home = sg.find_home(required=False)
    if not home:
        return None
    ver = sg.version(home)
    path = _looks_cache_path(ver)
    if path.is_file():
        return load_json(path).get('looks') or []
    items = _load_charlooks_from_sg_engine(home)
    write_json(path, {'savegarage': ver, 'read': time.strftime('%Y-%m-%d %H:%M:%S'), 'looks': items})
    return items


def look_info(preset, who='lucia'):
    """The catalogue entry of a look for one character (what Save Garage allows with it: ownSkin, redraw, addPieces),
    or None when the catalogue can't be read or has no such look for that character. Never starts the engine."""
    key, who = str(preset or '').strip().lower(), (who or 'lucia').lower()
    try:
        items = _cached_items()
    except Exception:
        return None
    for x in items or []:
        if str(x.get('id') or '').lower() == key and x.get('who') == who:
            return x
    return None


def check_look(preset):
    """Stop on a look id Save Garage does not have (with close matches); a note when it could not be checked."""
    key = str(preset or '').strip().lower()
    if not key or key == 'own':
        return None
    ids = look_ids()
    if ids is None:
        return ('Look id not checked: the Save Garage look catalogue could not be read, so a wrong id only fails '
                'on the real write.')
    if key in ids:
        return None
    if key.startswith('cm_'):
        sg.needs('1.69.0', f'The look "{preset}"')
    near = difflib.get_close_matches(key, sorted(ids), n=5, cutoff=0.6)
    raise Stop(f'Unknown look "{preset}".' + (f' Close matches: {", ".join(near)}.' if near else ''),
               fix='Find the look id with "gta6forge looks list --query <words>".', code='unknown_look',
               next_cmd=f'gta6forge looks list --query {near[0] if near else key}')


# ------------------------------------------------------------------ body sliders
# Named body shapes, expanded to slider pairs. Values are the game's own steps; 1.0 is the ceiling of
# every slider's kit list, so nothing here can go past what the game itself offers.
BODY_PRESETS = {
    # Tuned on an Xbox against the game's own clothes and a character at 3/4 of the game's fat scale:
    # chest volume gives length while weight-chest gives sag (so weight stays low and lift only nudges the
    # angle), butt weight 0.5 clips skirts so it stays at 0.3, and lower-thigh mass comes from muscle, not width.
    'thicc': {
        'chest-volume': 1.0, 'weight-chest': 0.5, 'chest-lift': 0.6, 'chest-height': -0.2,
        'weight-butt': 0.3, 'butt-shape': 0.4, 'muscle-butt': 0.6,
        'weight-hip': 0.2,
        'weight-thigh': 0.1, 'thigh-upper-width': 0.0, 'muscle-thigh': 0.2,
        'weight-calf': 0.2, 'muscle-calf': 0.2,
    },
    'thicc-belly': {
        'chest-volume': 1.0, 'weight-chest': 0.5, 'chest-lift': 0.6, 'chest-height': -0.2,
        'weight-butt': 0.3, 'butt-shape': 0.4, 'muscle-butt': 0.6,
        'weight-hip': 0.2,
        'weight-thigh': 0.1, 'thigh-upper-width': 0.0, 'muscle-thigh': 0.2,
        'weight-calf': 0.2, 'muscle-calf': 0.2,
        'weight-belly': 1.0, 'muscle-belly': 0.4,
    },
    'slim': {
        'chest-volume': -0.6, 'weight-chest': -1.0, 'chest-lift': 0.6,
        'weight-butt': -0.6, 'butt-shape': 1.0,
        'weight-hip': -1.0, 'weight-thigh': -1.0, 'thigh-upper-width': 0.2,
        'weight-belly': -1.0, 'muscle-belly': 0.0,
    },
}


FAT_TUNED_AT = 2
FAT_STEP = 0.2
MASS_SLIDERS = ('weight-chest', 'weight-butt', 'weight-thigh', 'weight-calf')


def fat_offset(fat):
    """Fat level 0..3 -> slider offset that keeps the same read the presets have at FAT_TUNED_AT.

    The game's fat scale (stats Body Shape, weight level 0..3) stacks on top of the sliders, so the same
    numbers read thinner on a lean character and heavier on a fat one. One level is treated as one 0.2
    slider step of mass: at weight 2 the presets are used as written, at weight 0 they gain +0.4.
    """
    try:
        f = int(fat)
    except (TypeError, ValueError):
        return 0.0
    f = min(3, max(0, f))
    return round((FAT_TUNED_AT - f) * FAT_STEP, 1)


def body_preset(name, scale=1.0, fat=None):
    """Named body shape -> ['slug=value', ...]; 'max' is every slider at its own ceiling.

    `scale` multiplies every value (0.1..1.0) so the same shape can be dialled down to where clothes still fit.
    `fat` is the character's fat level (0..3): the mass sliders shift so a lean character still gets the
    bigger chest/butt the shape promises.
    """
    key = str(name or '').strip().lower()
    try:
        k = float(scale)
    except (TypeError, ValueError):
        k = 1.0
    k = min(1.0, max(0.1, k))
    if key == 'max':
        return [f'{s["slug"]}={round(s["max"] * k, 1)}' for s in sliders_catalog()]
    shape = BODY_PRESETS.get(key)
    if not shape:
        raise Stop(f'Unknown body shape "{name}".',
                   fix='Use one of: ' + ', '.join(sorted(list(BODY_PRESETS) + ['max'])) + '.', code='bad_args')
    off = fat_offset(fat) if fat is not None else 0.0
    out = []
    for s, v in shape.items():
        val = v * k
        if off and s in MASS_SLIDERS:
            val = min(1.0, max(-1.0, val + off))
        out.append(f'{s}={round(val, 1)}')
    return out


def sliders_catalog(home=None):
    return sg.body_sliders(home)


def parse_sliders(pairs, home=None):
    """Parse ['chest-volume=0.6', 'butt-shape=0.9'] or ['e52a2d00=0.5'] -> (slider_dict, summary_list).

    Numeric values snap to the nearest valid step offered by Save Garage's bodysliders.json.
    Use 'none'/'clear'/'off' to clear a slider kit ('').
    """
    if not pairs:
        return {}, []
    sliders = sliders_catalog(home)
    by_id = {s['id'].lower(): s for s in sliders}
    by_slug = {s['slug']: s for s in sliders}
    chosen = {}
    summary = []
    for raw in pairs:
        if '=' not in str(raw):
            raise Stop(f'Slider "{raw}" must use key=value (e.g. chest-volume=0.6).',
                       fix='Run "gta6forge looks sliders" to see all 35 slider slugs and ranges.', code='bad_args')
        k, v = str(raw).split('=', 1)
        kl = k.strip().lower()
        vl = v.strip().lower()
        s = by_slug.get(kl) or by_id.get(kl)
        if not s:
            matches = [cand for cand in sliders if kl in cand['slug'] or kl in cand['name'].lower()]
            if len(matches) == 1:
                s = matches[0]
            elif len(matches) > 1:
                raise Stop(f'Slider "{k}" matches multiple sliders: {", ".join(m["slug"] for m in matches[:6])}.',
                           fix='Use the exact slug from "gta6forge looks sliders".', code='bad_args')
            else:
                raise Stop(f'Unknown body slider "{k}".',
                           fix='Run "gta6forge looks sliders" to list every slider.', code='bad_args')
        if vl in ('', 'none', 'off', 'clear'):
            chosen[s['id']] = ''
            summary.append({'id': s['id'], 'slug': s['slug'], 'name': s['name'], 'value': None, 'kit': ''})
            continue
        try:
            num = float(vl)
        except ValueError:
            raise Stop(f'Slider value "{v}" for {s["slug"]} must be a number ({s["min"]} to {s["max"]}) or "clear".',
                       code='bad_args')
        best = min(s['options'], key=lambda o: (abs(o['value'] - num), -o['value']))
        chosen[s['id']] = best['kit']
        summary.append({'id': s['id'], 'slug': s['slug'], 'name': s['name'], 'requested': num,
                        'value': best['value'], 'kit': best['kit']})
    # a later --slider overrides an earlier one for the same control: keep one line per slider
    dedup = {}
    for item in summary:
        dedup[item['id']] = item
    return chosen, list(dedup.values())


# ------------------------------------------------------------------ look backups & edit builders
def backup_dir():
    d = workspace() / 'look-backups'
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_look_backup(save_name, who, own_data):
    """Keep the character's own look (/api/items charLooks 'own') before swapping; the newest is {who}-latest.json."""
    who = who.lower()
    if not own_data:
        return None
    d = backup_dir()
    stamp = time.strftime('%Y%m%d-%H%M%S')
    safe_save = re.sub(r'[^A-Za-z0-9._-]+', '_', str(save_name or 'save'))
    payload = {
        'format': 'gta6forge-look-backup',
        'version': 1,
        'character': who,
        'save': save_name,
        'savedAt': time.strftime('%Y-%m-%d %H:%M:%S'),
        'restore': own_data,
    }
    p = d / f'{who}-{safe_save}-{stamp}.json'
    latest = d / f'{who}-latest.json'
    write_json(p, payload)
    write_json(latest, payload)
    return p


def load_look_backup(who, path=None):
    who = who.lower()
    p = Path(path) if path else (backup_dir() / f'{who}-latest.json')
    if not p.is_file():
        return None, None
    data = load_json(p)
    restore = data.get('restore') if isinstance(data, dict) and 'restore' in data else data
    return restore, p


WORN = '9d26590d'                                 # the worn-clothes record in Save Garage's copy of the own look


def put_on(who):
    """{save name: {'pieces': [[hash, [body slot, ...]], ...], 'copy': look copy or None}}: the clothes "dress --as-outfit"
    wrote into each save. Save Garage's page remembers the same in the browser: in the save itself a piece of an earlier
    outfit can't be told from the character's own clothes."""
    p = backup_dir() / f'{_who(who)}-put-on.json'
    try:
        data = load_json(p) if p.is_file() else {}
    except (OSError, ValueError):
        data = {}
    return data if isinstance(data, dict) else {}


def comes_off(piece, pieces):
    """Whether an earlier outfit's piece comes off for a new one: the new one covers the same part of the body, or the
    piece's part is unknown. One it brings nothing for stays, so a top alone never leaves the legs bare."""
    return piece[0] not in {h for h, _ in pieces} and (not piece[1] or bool({s for _, x in pieces for s in x} & set(piece[1])))


def remember_put_on(who, names, pieces, copy=None):
    data = put_on(who)
    old = next((data[n] for n in names if n in data), {})
    new = {h for h, _ in pieces}
    entry = {'pieces': pieces + [x for x in old.get('pieces') or [] if x[0] not in new and not comes_off(x, pieces)],
             'copy': copy or old.get('copy')}
    data.update({n: entry for n in names})
    write_json(backup_dir() / f'{_who(who)}-put-on.json', data)


def dressed_copy(who, save_name, own):
    """The look copy kept before an outfit that is still on in this save, else None (then 'own' is worth a new copy)."""
    entry = put_on(who).get(save_name) or {}
    p = backup_dir() / str(entry.get('copy') or '-')
    if not p.is_file():
        return None
    before = {k for k, _ in ((load_json(p).get('restore') or {}).get('records') or {}).get(WORN) or []}
    now = (own.get('records') or {}).get(WORN)
    return p if now is None or {k for k, _ in now} & ({h for h, _ in entry['pieces']} - before) else None


def use_look_backup(who, path):
    write_json(backup_dir() / f'{_who(who)}-latest.json', load_json(path))


def _who(who):
    who = (who or 'lucia').lower()
    if who not in WHO:
        raise Stop(f'Character must be lucia or jason (got {who!r}).', code='bad_args')
    return who


def build_eyes_edit(who, kit):
    """Save Garage 'eyeColour' (1.70.0): the character's eye kit swapped in the look and in the outfit it wears, with
    its drawing data in the render cache."""
    return {'eyeColour': {'experimental': True, who: {'kit': kit}}}


def build_npcwear_edit(who, kits):
    """Save Garage 1.68.0 'npcWear': NPC-only pieces on the outfit the character has on, with their drawing data."""
    return {'npcWear': {'experimental': True, who: {'kits': [[k, '44e21c90'] for k in kits]}}}


def build_charlooks_edit(who, preset=None, parts=None, own_skin=False, sliders=None, redraw=False, add_pieces=False,
                         no_hand_mark=False):
    """A charLooks edit: a look (preset + parts, with Save Garage's opt-ins) and/or body sliders ('shape').

    own_skin: 'ownSkin' (1.60.0; confirmed looks too since 1.63.0) keeps the character's own skin under the look's head.
    redraw: 'redraw' (1.64.0, experimental, Vicki only today) also writes the look's hair colour and body into empty
    render-cache slots. add_pieces: 'addPieces' (1.62.0, a recipe look such as Niko Bellic) adds the recipe's other pieces.
    """
    who = _who(who)
    if not preset and not sliders:
        raise Stop('Specify --preset <look_id> and/or --slider <slug=val>.', code='bad_args')
    if (own_skin or redraw or add_pieces) and not preset:
        raise Stop('--own-skin, --redraw and --add-pieces go with a look.',
                   fix='Add --preset <look_id> (find one with "gta6forge looks list"), or drop those flags.', code='bad_args')
    entry = {}
    if preset:
        entry['preset'] = preset
        chosen = list(parts) if parts else list(PARTS_DEFAULT)
        bad = [p for p in chosen if p not in PARTS]
        if bad:
            raise Stop(f'Unknown look part(s): {", ".join(bad)}.',
                       fix=f'Valid parts: {", ".join(PARTS)} or "all".', code='bad_args')
        entry['parts'] = chosen
        if own_skin:
            entry['ownSkin'] = True
        if add_pieces:
            entry['addPieces'] = True
        if redraw:
            entry['redraw'] = True
        if no_hand_mark:
            entry['omitMandyDecals'] = True         # 1.67.0: Mandy without the two make-up decals on the right hand
    if sliders:
        entry['shape'] = dict(sliders)
    return {'charLooks': {'experimental': True, who: entry}}


def build_reset_sliders_edit(who):
    """Save Garage 1.64.0 'resetShape': every body slider back to the character's plain build (skin and look stay)."""
    return {'charLooks': {'experimental': True, _who(who): {'resetShape': True}}}


def headswap_parts(info, skin='look'):
    """(parts, own_skin, note) for a head swap: the look's face and hair on the character's body.

    skin 'look' adds the look's body skin so head and body match (the route proven on an Xbox: face,hair alone gave a
    light head on a darker body). skin 'own' keeps the character's own skin under the look's head through Save Garage's
    'ownSkin' (not tested on a console); a look that brings no other skin needs neither.
    """
    if skin not in ('look', 'own'):
        raise Stop(f'--skin must be look or own (got {skin!r}).', code='bad_args')
    if skin == 'look':
        return ['face', 'hair', 'body'], False, 'Head and body skin both come from the look, so they match.'
    if info is not None and not info.get('ownSkin'):
        return ['face', 'hair'], False, ("This look brings no other skin, so the head already sits on the character's "
                                         'own skin.')
    return ['face', 'hair'], True, ("The look's skin kits are left out, so the head sits on the character's own skin. "
                                    'Complexion and fine skin overlays live in the game model, so a small tone '
                                    'difference can remain.')


def build_restore_edit(who, backup=None, anyway=False):
    """Put the character's own look back: the kept copy byte for byte, or with anyway (1.61.0) the copy's own face,
    hair and body over records the game has rewritten since (restore_mismatch); without a copy, the game's own look."""
    who = _who(who)
    if backup:
        restore = dict(backup)
        if anyway:
            restore['anyway'] = True
        return {'charLooks': {'experimental': True, who: {'restore': restore}}}
    if anyway:
        raise Stop('--anyway needs a kept look copy (workspace/look-backups).',
                   fix='Without one, "looks restore" already writes the look the game gives the character.', code='bad_args')
    return {'charLooks': {'experimental': True, who: {'preset': 'own'}}}


def closet(preset, who='lucia', part='outfit'):
    """A look's own pieces (outfit/body/face/hair) as [{'id','state','name'}, ...].

    The swapped NPC's clothes are kits in the look record; 'looks dress' wears them on the character,
    which is the only way to get NPC-only garments that the stores and the wardrobe never list.
    """
    key = (str(who or 'lucia').lower(), str(preset or '').strip().lower())
    home = sg.find_home()
    eng_dir = str(home / 'engine')
    added = eng_dir not in sys.path
    if added:
        sys.path.insert(0, eng_dir)
    try:
        cl = importlib.import_module('charlooks')
        presets = _engine_looks(cl)
        rec = presets.get(key) or presets.get((('jason' if key[0] == 'lucia' else 'lucia'), key[1]))
        if not rec:
            raise Stop(f'Unknown look "{preset}" for {key[0]}.',
                       fix='Use "gta6forge looks list" to see the look ids.', code='bad_args')
        try:
            import garmentnames as G
        except Exception:
            G = None
        out = []
        # a library look's clothes are listed beside the look, not in it (1.69.0)
        for gid, st in (rec.get(part) or (rec.get('npcOutfit') if part == 'outfit' else None) or []):
            label = ''
            if G is not None:
                try:
                    label = G.label(gid) or ''
                except Exception:
                    label = ''
            out.append({'id': gid, 'state': st, 'name': label or ''})
        return out
    finally:
        if added and eng_dir in sys.path:
            sys.path.remove(eng_dir)


def look_outfit(preset, who='lucia'):
    """The clothes made for a look's character, as Save Garage's own route puts them on (npcoutfits, 1.69.0):
    {'custom': [entry], 'missing': [kind of each garment without drawing data], 'pieces': [[hash, [body slot it covers]]]}.
    Stops when the look brings none."""
    key = (str(who or 'lucia').lower(), str(preset or '').strip().lower())
    sg.needs('1.69.0', 'The clothes made for a character (--as-outfit)')
    eng_dir = str(sg.find_home() / 'engine')
    added = eng_dir not in sys.path
    if added:
        sys.path.insert(0, eng_dir)
    try:
        rec = _engine_looks(importlib.import_module('charlooks')).get(key)
        if not rec:
            raise Stop(f'Unknown look "{preset}" for {key[0]}.', fix='Use "gta6forge looks list" to see the look ids.',
                       code='unknown_look')
        outfits = importlib.import_module('npcoutfits')
        own = [x for x in outfits.of(rec) if x['id'] == 'own']
        pieces = []
        for x in own[0]['custom'] if own else []:
            area = outfits.covers(x['hash'], x.get('slot'))
            pieces.append([x['hash'], list(outfits.AREAS.get(area) or ([area] if area else []))])
    finally:
        if added and eng_dir in sys.path:
            sys.path.remove(eng_dir)
    if not own:
        raise Stop(f'Look "{preset}" has no clothes that Save Garage can put on.',
                   fix=f'See its pieces with "gta6forge looks closet --preset {preset}".', code='no_outfit')
    return {'custom': own[0]['custom'], 'missing': own[0]['missing'], 'pieces': pieces}


def build_look_outfit_edit(who, outfit):
    """Put on the clothes made for a character (look_outfit, 1.69.0). 'bare': the character's own garments come off where
    the outfit brings one for that part of the body; a part it has nothing for keeps what it has. 'bare' knows catalogue
    clothes only, so the pieces of an outfit put on earlier are taken off by name ('drop')."""
    who = _who(who)
    edit = {'charLooks': {'experimental': True, who: {'custom': outfit['custom'], 'bare': True}}}
    drop = sorted({x[0] for e in put_on(who).values() for x in e.get('pieces') or [] if comes_off(x, outfit['pieces'])})
    return dict(edit, **build_mmchar_edit(who, drop=drop)) if drop else edit


def build_npcdress_edit(who, kits, force=False, wear=False):
    """An npcDress edit. force (1.63.1) lets NPC-only and other-body pieces through as worn-record kits (they may not
    render); wear (1.64.0) also writes the worn mark for a forced piece the character owns, so the game loads it on.
    Look pieces (an NPC's head, hair, skin) are declined by Save Garage and named in its log; the rest still goes on."""
    who = _who(who)
    force = force or wear                       # wear loads a forced piece on: it implies force
    if not kits:
        raise Stop('Provide at least one garment id for npcDress.', code='bad_args')
    norm = []
    for k in kits:
        if isinstance(k, str):
            norm.append([k.strip().lower(), '44e21c90'])
        else:
            norm.append([str(k[0]).strip().lower(), str(k[1]).strip().lower()])
    edit = {'experimental': True, who: {'kits': norm}}
    if force:
        edit['force'] = True
    if wear:
        edit['wear'] = True
    return {'npcDress': edit}


# ------------------------------------------------------------------ mmChar (raw look kits & PlayerPed swap)
def glitch_catalogue(refresh=False, e=None, kind=None, query='', limit=50):
    """All mmChar look kits (tattoos, hair, colour, piercing, clothing, npc cosmetics), cached per SG version."""
    home = sg.find_home()
    ver = sg.version(home)
    ver_s = re.sub(r'[^0-9A-Za-z.]+', '_', str(ver or 'unknown'))
    path = workspace() / 'cache' / f'mmchar-{ver_s}.json'
    if path.is_file() and not refresh:
        data = load_json(path)
    else:
        # The engine serves the catalogue only with an open save (?file=, else 404 no_slot), so open the newest local
        # copy read-only, read, and close it again.
        src = sg.newest_cloud_copy()
        if not src or not src.is_file():
            raise Stop('The mmChar kit catalogue needs a save open in Save Garage, and no local decrypted save was found.',
                       fix='Run an install/capture once so Save Garage caches a copy, then run this again.',
                       code='no_save_file')

        def fetch(eng):
            sel, file = sg.open_local(eng, src)
            try:
                return eng.get('/api/mymods/char?cat=1&file=' + urllib.parse.quote(file))
            finally:
                try:
                    eng.post('/api/local-close', {'selectionId': sel})
                except Stop:
                    pass
        if e is not None:
            raw = fetch(e)
        else:
            with sg.Engine(home) as eng:
                raw = fetch(eng)
        data = {'savegarage': ver, 'read': time.strftime('%Y-%m-%d %H:%M:%S'),
                'catalogue': raw.get('catalogue') or [], 'models': raw.get('models') or []}
        write_json(path, data)

    words = [w for w in re.split(r'\W+', (query or '').lower()) if w]
    kind_f = kind.lower() if kind else None
    out = []
    for x in data.get('catalogue') or []:
        if kind_f and (x.get('k') or '').lower() != kind_f:
            continue
        if words:
            hay = f'{x.get("id", "")} {x.get("n", "")} {x.get("k", "")} {x.get("c", "")}'.lower()
            if not all(w in hay for w in words):
                continue
        out.append(x)
    return {'models': data.get('models') or [], 'kits': out[:limit] if limit else out, 'total': len(data.get('catalogue') or [])}


def build_mmchar_edit(who=None, add=None, drop=None, model=None):
    edit = {'experimental': True}
    if add or drop:
        w = (who or 'lucia').lower()
        if w not in WHO:
            raise Stop(f'Character must be lucia or jason (got {who!r}).', code='bad_args')
        part = {}
        if add:
            part['add'] = [x.strip().lower().removeprefix('0x') for x in add if x.strip()]
        if drop:
            part['drop'] = [x.strip().lower().removeprefix('0x') for x in drop if x.strip()]
        edit[w] = part
    if model:
        edit['model'] = resolve_ped_model(model)
    if len(edit) == 1:
        raise Stop('Specify --add, --drop, or --model for mmChar.', code='bad_args')
    return {'mmChar': edit}


# ------------------------------------------------------------------ Salon builders
def build_barber_edit(who, style=None, colour=None, brows=None, lashes=None, beard=None, beard_colour=None, beard_reset=False):
    who = (who or 'lucia').lower()
    if who not in WHO:
        raise Stop(f'Character must be lucia or jason (got {who!r}).', code='bad_args')
    c = {}
    for k, v in (('style', style), ('colour', colour), ('brows', brows), ('lashes', lashes),
                 ('beard', beard), ('beardColour', beard_colour)):
        if v:
            c[k] = v.strip().lower()
    if beard_reset:
        c['beardReset'] = True
    if not c:
        raise Stop('Specify at least one barber option (--style, --colour, --brows, --lashes, --beard, --beard-colour, --beard-reset).',
                   code='bad_args')
    return {'barber': {who: c}}


def build_story_hair_edit(style=None, colour='keep', repair=False):
    c = {}
    if repair:
        c['repair'] = True
    if style:
        c['style'] = style.strip().lower()
        c['colour'] = colour or 'keep'
    if not c:
        raise Stop('Specify --style <8-hex> and/or --repair.', code='bad_args')
    return {'storyHair': {'lucia': c}}


def build_tattoos_edit(who, add=None, remove=None):
    who = (who or 'lucia').lower()
    if who not in WHO:
        raise Stop(f'Character must be lucia or jason (got {who!r}).', code='bad_args')
    c = {}
    if add:
        c['add'] = [{'owner': who, 'item': x.strip().lower()} for x in add if x.strip()]
    if remove:
        c['remove'] = [{'owner': who, 'item': x.strip().lower()} for x in remove if x.strip()]
    if not c:
        raise Stop('Specify --add <hex,...> and/or --remove <hex,...>.', code='bad_args')
    return {'tattoos': c}


def build_nails_edit(who='lucia', manicure=None, pedicure=None):
    who = (who or 'lucia').lower()
    if who not in WHO:
        raise Stop(f'Character must be lucia or jason (got {who!r}).', code='bad_args')
    c = {}
    if manicure:
        c['manicure'] = manicure.strip().lower()
    if pedicure:
        c['pedicure'] = pedicure.strip().lower()
    if not c:
        raise Stop('Specify --manicure <hex|none> and/or --pedicure <hex|none>.', code='bad_args')
    return {'nails': {who: c}}
