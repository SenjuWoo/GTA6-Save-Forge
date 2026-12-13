"""Garment catalogues, built-in/modded outfits, and private wardrobes (Lucia & Jason), read from Save Garage.

catalogue: every garment Save Garage knows for Lucia and Jason (GET /api/garments), cached once per Save Garage version
           in workspace/cache/.
builtin_outfits: Save Garage's 443 game outfits plus modded/tryhard/costume looks (/api/modded-looks), cached per version.
wardrobe:  what one story save says about Lucia or Jason: owned garments, seen states, modelStates, guessStates, labels.
           Cached in workspace/cache/wardrobe.json (Lucia) and workspace/cache/wardrobe-jason.json (Jason).
"""
import re
import time
from pathlib import Path

from .core import KNOWLEDGE, Stop, load_json, say, workspace, write_json
from . import sg

READABLE = re.compile(r'^(?P<shop>[^(,]+?)\s*(?:\((?P<colour>[^)]*)\))?\s*(?:,|$)')
NSFW_RX = re.compile(
    r'nudist|naked|nude|base layer|stripper|lingerie|bikini|thong|g-?string|pasties|bondage|harness|corset|'
    r'fishnet|underboob|lace|sheer|mesh|gimp|maid|bunny|nightgown|teddy|officer xxx',
    re.I,
)


def _parse(x):
    r = x.get('readable') or x.get('label') or ''
    m = READABLE.match(r)
    shop, colour = (m.group('shop').strip(), (m.group('colour') or '').strip()) if m else (r, '')
    return {
        'id': x['id'],
        'name': r.split(', style')[0].strip() or shop,
        'shop': shop,
        'colour': colour,
        'who': x.get('who') or [],
        'type': x.get('type') or '',
        'typeLabel': x.get('label') or '',
        'cat': x.get('cat') or '',
        'kind': x.get('kind') or '',
        'slot': x.get('slot') or '',
        'tags': x.get('tags') or [],
        'states': x.get('states') or [],
        'inCatalogue': bool(x.get('inCatalogue')),
    }


def cache_path(version, scope='all'):
    ver = re.sub(r'[^0-9A-Za-z.]+', '_', str(version or 'unknown'))
    if scope == 'all':
        return workspace() / 'cache' / f'garments-{ver}-all.json'
    return workspace() / 'cache' / f'garments-{ver}.json'


def _load_full_garments(refresh=False, e=None):
    home = sg.find_home()
    ver = sg.version(home)
    path = cache_path(ver, 'all')
    if path.is_file() and not refresh:
        return load_json(path)
    say('Reading the garment catalogue from Save Garage (once per Save Garage version)...')

    def fetch(eng):
        return eng.get('/api/garments')

    g = fetch(e) if e else _with_engine(fetch)
    items = [_parse(x) for x in g.get('garments') or []]
    payload = {
        'savegarage': ver,
        'read': time.strftime('%Y-%m-%d %H:%M:%S'),
        'garments': items,
        'outfits': g.get('outfits') or [],
        'states': g.get('states') or {},
    }
    write_json(path, payload)
    return payload


def catalogue(refresh=False, e=None, who='lucia'):
    """Garments [{id, name, shop, colour, who, type, cat, kind, slot, ...}] filtered by character ('lucia'|'jason'|'all')."""
    who = (who or 'lucia').lower()
    data = _load_full_garments(refresh=refresh, e=e)
    items = data.get('garments') or []
    if who == 'all':
        return items
    return [x for x in items if not x.get('who') or who in x['who']]


def modded_looks(refresh=False, e=None):
    """Save Garage's Tryhard, Modded, and Costume looks (/api/modded-looks), cached per Save Garage version."""
    home = sg.find_home()
    ver = sg.version(home)
    ver_s = re.sub(r'[^0-9A-Za-z.]+', '_', str(ver or 'unknown'))
    path = workspace() / 'cache' / f'modded-looks-{ver_s}.json'
    if path.is_file() and not refresh:
        return load_json(path)

    def fetch(eng):
        return eng.get('/api/modded-looks')

    data = fetch(e) if e else _with_engine(fetch)
    write_json(path, {'savegarage': ver, 'read': time.strftime('%Y-%m-%d %H:%M:%S'), 'data': data})
    return {'savegarage': ver, 'data': data}


def builtin_outfits(refresh=False, e=None, who=None, query='', group=None, limit=60):
    """Game built-in outfits (443) + Save Garage modded/costume looks, normalized and searchable."""
    who_f = who.lower() if who else None
    gdata = _load_full_garments(refresh=refresh, e=e)
    mdata = (modded_looks(refresh=refresh, e=e).get('data') or {}).get('looks') or {}
    out = []
    for o in gdata.get('outfits') or []:
        w = (o.get('who') or '').lower()
        if who_f and w != who_f:
            continue
        rec = {
            'id': o.get('id'),
            'who': w,
            'name': o.get('name') or o.get('id'),
            'group': 'game',
            'slot': o.get('slot'),
            'kits': o.get('kits') or [],
            'experimental': False,
        }
        out.append(rec)
    for w, lst in mdata.items():
        if who_f and w.lower() != who_f:
            continue
        for o in lst or []:
            tgt = o.get('target') or {}
            rec = {
                'id': o.get('id'),
                'who': w.lower(),
                'name': o.get('title') or o.get('id'),
                'group': o.get('group') or 'modded',
                'kits': tgt.get('kits') or [],
                'label': tgt.get('label'),
                'flag': tgt.get('flag', 0),
                'code': o.get('code'),
                'trunkPieces': o.get('trunkPieces') or [],
                'combos': o.get('combos') or [],
                'experimental': bool(o.get('experimental', True)),
            }
            out.append(rec)
    words = [w for w in re.split(r'\W+', (query or '').lower()) if w]
    filtered = []
    for x in out:
        if group and x['group'] != group.lower():
            continue
        if words:
            hay = f'{x["id"]} {x["name"]} {x["group"]} {x["who"]}'.lower()
            if not all(w in hay for w in words):
                continue
        filtered.append(x)
    return filtered[:limit]


def _with_engine(fn):
    with sg.Engine() as eng:
        return fn(eng)


# ------------------------------------------------------------------ wardrobe (private)
WARDROBE = 'wardrobe.json'


def wardrobe_filename(who='lucia'):
    who = (who or 'lucia').lower()
    return WARDROBE if who == 'lucia' else f'wardrobe-{who}.json'


def snapshot(c, source, who='lucia'):
    """The parts of a character's outfit-editor data the maker needs, from sg.character_outfits()."""
    return {
        'character': (who or 'lucia').lower(),
        'source': source,
        'read': time.strftime('%Y-%m-%d %H:%M:%S'),
        'owned': c.get('owned') or [],
        'shown': c.get('shown') or {},
        'modelStates': c.get('modelStates') or {},
        'guessStates': c.get('guessStates') or {},
        'untested': c.get('untested') or [],
        'labels': {x['hash']: x['name'] for x in c.get('labels') or []},
        'states': {x['hash']: x.get('name') for x in c.get('states') or []},
        'slots': [{'slot': s['slot'], 'listed': s.get('listed'), 'empty': s.get('empty'), 'label': s.get('label')}
                  for s in c.get('slots') or []],
        'worn': (c.get('current') or {}).get('slot'),
    }


def save_snapshot(snap, who=None):
    w = (who or snap.get('character') or 'lucia').lower()
    write_json(workspace() / 'cache' / wardrobe_filename(w), snap)


def wardrobe(refresh=False, save=None, e=None, who='lucia'):
    """The cached wardrobe for Lucia or Jason, or read it now from a save file. Returns None when no save exists."""
    who = (who or 'lucia').lower()
    path = workspace() / 'cache' / wardrobe_filename(who)
    if path.is_file() and not refresh and not save:
        return load_json(path)
    src = Path(save) if save else sg.newest_cloud_copy()
    if not src or not src.is_file():
        return load_json(path) if path.is_file() else None
    say(f'Reading {who.title()}\'s wardrobe from {src.name}...')

    def read(eng):
        sel, file = sg.open_local(eng, src)
        try:
            return snapshot(sg.character_outfits(eng, file, who=who), src.name, who=who)
        finally:
            try:
                eng.post('/api/local-close', {'selectionId': sel})
            except Stop:
                pass

    snap = read(e) if e else _with_engine(read)
    save_snapshot(snap, who=who)
    return snap


def labels(ward=None):
    """The outfit names {hash: name}: the save's, else the shipped list."""
    if ward and ward.get('labels'):
        return ward['labels']
    return load_json(KNOWLEDGE / 'labels.json')['labels']


def limits():
    return load_json(KNOWLEDGE / 'known-limits.json')


def state_for(gid, ward, cat_entry=None, words=()):
    """(state, known) for a garment: a state seen in the save (one whose name matches the request words first), else
    its model's other colours' state, else Save Garage's guess / the bundled outfits' state / base. known=False means
    the write needs acknowledgeUnverified (Save Garage's unknown_state)."""
    names = (ward or {}).get('states') or {}
    seen = ((ward or {}).get('shown') or {}).get(gid) or []
    if seen:
        for st in seen:
            nm = (names.get(st) or '').replace('_', '')
            if nm and nm in words:
                return st, True
        return seen[0], True
    ms = ((ward or {}).get('modelStates') or {}).get(gid)
    if ms:
        return ms, True
    g = ((ward or {}).get('guessStates') or {}).get(gid)
    if g:
        return g, gid not in set((ward or {}).get('untested') or [])
    if cat_entry and cat_entry.get('states'):
        return cat_entry['states'][0], False
    return '44e21c90', False


def search(items, text='', cat=None, colour=None, owned=None, ward=None, limit=40, nsfw=False, costume=None):
    """Search over the catalogue: every word must appear in name, type, category, or id."""
    words = [w for w in re.split(r'\W+', (text or '').lower()) if w]
    own = set((ward or {}).get('owned') or [])
    out = []
    for x in items:
        hay = f'{x["name"]} {x["typeLabel"]} {x["type"]} {x["cat"]} {x["id"]}'.lower()
        if words and not all(w in hay for w in words):
            continue
        if cat and x['cat'] != cat:
            continue
        if colour and colour.lower() not in x['colour'].lower():
            continue
        if owned is not None and (x['id'] in own) != owned:
            continue
        if nsfw and not NSFW_RX.search(hay):
            continue
        if costume is True and x['cat'] != 'costume':
            continue
        if costume is False and x['cat'] == 'costume':
            continue
        out.append(dict(x, owned=x['id'] in own))
    return out[:limit]
