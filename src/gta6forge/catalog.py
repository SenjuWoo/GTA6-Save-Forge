"""Lucia's garment catalogue and your wardrobe, read from the installed Save Garage.

catalogue: every garment Save Garage knows for Lucia (GET /api/garments), with its shop name, colour, type, category and
           wardrobe slot. Cached per Save Garage version in workspace/cache/ (no save needed).
wardrobe:  what one story save says about Lucia: garments she owns, the states each garment was seen in, the state of a
           never-worn colour (from its model's other colours), the outfit names the save offers. Read from a decrypted
           save (the newest copy Save Garage kept, or a file you name) and cached in workspace/cache/wardrobe.json.
           It is private (it describes your save) and never leaves the workspace.
"""
import json
import re
import time
from pathlib import Path

from .core import KNOWLEDGE, Stop, load_json, say, workspace, write_json
from . import sg

READABLE = re.compile(r'^(?P<shop>[^(,]+?)\s*(?:\((?P<colour>[^)]*)\))?\s*(?:,|$)')


def _parse(x):
    r = x.get('readable') or x.get('label') or ''
    m = READABLE.match(r)
    shop, colour = (m.group('shop').strip(), (m.group('colour') or '').strip()) if m else (r, '')
    return {'id': x['id'], 'name': r.split(', style')[0].strip() or shop, 'shop': shop, 'colour': colour,
            'type': x.get('type') or '', 'typeLabel': x.get('label') or '', 'cat': x.get('cat') or '',
            'kind': x.get('kind') or '', 'slot': x.get('slot') or '', 'tags': x.get('tags') or [],
            'states': x.get('states') or [], 'inCatalogue': bool(x.get('inCatalogue'))}


def cache_path(version):
    return workspace() / 'cache' / f'garments-{re.sub(r"[^0-9A-Za-z.]+", "_", str(version or "unknown"))}.json'


def catalogue(refresh=False, e=None):
    """Lucia's garments [{id, name, shop, colour, type, cat, kind, slot, ...}] from the installed Save Garage."""
    home = sg.find_home()
    path = cache_path(sg.version(home))
    if path.is_file() and not refresh:
        return load_json(path)['garments']
    say('Reading the garment catalogue from Save Garage (once per Save Garage version)...')

    def fetch(eng):
        return eng.get('/api/garments')

    g = fetch(e) if e else _with_engine(fetch)
    items = [_parse(x) for x in g.get('garments') or [] if 'lucia' in (x.get('who') or [])]
    write_json(path, {'savegarage': sg.version(home), 'read': time.strftime('%Y-%m-%d %H:%M:%S'), 'garments': items})
    return items


def _with_engine(fn):
    with sg.Engine() as eng:
        return fn(eng)


# ------------------------------------------------------------------ wardrobe (private)
WARDROBE = 'wardrobe.json'


def snapshot(c, source):
    """The parts of Lucia's outfit-editor data the maker needs, from sg.lucia()."""
    return {'source': source, 'read': time.strftime('%Y-%m-%d %H:%M:%S'),
            'owned': c.get('owned') or [], 'shown': c.get('shown') or {}, 'modelStates': c.get('modelStates') or {},
            'guessStates': c.get('guessStates') or {}, 'untested': c.get('untested') or [],
            'labels': {x['hash']: x['name'] for x in c.get('labels') or []},
            'states': {x['hash']: x.get('name') for x in c.get('states') or []},
            'slots': [{'slot': s['slot'], 'listed': s.get('listed'), 'empty': s.get('empty'), 'label': s.get('label')}
                      for s in c.get('slots') or []],
            'worn': (c.get('current') or {}).get('slot')}


def save_snapshot(snap):
    write_json(workspace() / 'cache' / WARDROBE, snap)


def wardrobe(refresh=False, save=None, e=None):
    """The cached wardrobe, or read it now from a save file (default: the newest decrypted copy Save Garage kept).
    Returns None when there is no save to read."""
    path = workspace() / 'cache' / WARDROBE
    if path.is_file() and not refresh and not save:
        return load_json(path)
    src = Path(save) if save else sg.newest_cloud_copy()
    if not src or not src.is_file():
        return load_json(path) if path.is_file() else None
    say(f'Reading Lucia\'s wardrobe from {src.name}...')

    def read(eng):
        sel, file = sg.open_local(eng, src)
        try:
            return snapshot(sg.lucia(eng, file), src.name)
        finally:
            try:
                eng.post('/api/local-close', {'selectionId': sel})
            except Stop:
                pass

    snap = read(e) if e else _with_engine(read)
    save_snapshot(snap)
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
            if nm and nm in words:                       # the state named in the request ("hood up" -> hoodup)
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


def search(items, text='', cat=None, colour=None, owned=None, ward=None, limit=40):
    """Plain search over the catalogue: every word must appear in the name, type or category."""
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
        out.append(dict(x, owned=x['id'] in own))
    return out[:limit]
