"""Outfit presets: load, check, list, save, and Save Garage share codes / outfit files (Lucia & Jason).

A preset is JSON:
  {"format": "gta6-outfit-preset", "version": 1, "id", "name", "author", "character": "lucia" | "jason", "note",
   "outfits": [{"name", "label": "<8 hex: the game's outfit name>", "flag": 0,
                "kits": [["<garment id>", "<state id>"], ...], "pieces": {"<garment id>": "readable name"},
                "acknowledgeState": true?, "layered": true? (two pieces on one spot: install sends allowSlotClash)}]}
"""
import base64
import json
import struct
import zlib
from pathlib import Path

from .core import PKG, Stop, load_json, workspace, write_json

FORMATS = ('gta6-outfit-preset',)
CHARACTERS = ('lucia', 'jason')
GENERIC_LABEL = 'cbe62f7c'             # the game's "Outfit"
HEX8 = set('0123456789abcdef')
BUILTIN = PKG / 'presets'
DEFAULT = 'lucia-curated'


def hex8(v):
    return isinstance(v, str) and len(v) == 8 and set(v) <= HEX8


def validate(p, where='preset'):
    """Raise Stop naming the first problem; returns p."""
    if not isinstance(p, dict) or p.get('format') not in FORMATS or p.get('version') != 1:
        raise Stop(f'{where} is not a gta6-outfit-preset version 1 file.',
                   fix='Start from presets/lucia-curated.json or run "gta6forge capture".', code='bad_preset')
    if p.get('character') not in CHARACTERS:
        raise Stop(f'{where}: character must be "lucia" or "jason" (got {p.get("character")!r}).', code='bad_preset')
    outs = p.get('outfits')
    if not isinstance(outs, list) or not 1 <= len(outs) <= 10:
        raise Stop(f'{where}: a preset holds 1 to 10 outfits (the wardrobe lists 10 saved outfits).', code='bad_preset')
    for i, o in enumerate(outs, 1):
        kits = o.get('kits')
        if not isinstance(o, dict) or not hex8(o.get('label', GENERIC_LABEL)) or not isinstance(kits, list) \
                or not 1 <= len(kits) <= 60 \
                or not all(isinstance(k, list) and len(k) == 2 and hex8(k[0]) and hex8(k[1]) for k in kits) \
                or len({k[0] for k in kits}) != len(kits):
            raise Stop(f'{where}: outfit {i} ({o.get("name") if isinstance(o, dict) else "?"}) is malformed.',
                       fix='Each outfit needs "kits": [["8-hex garment", "8-hex state"], ...] with no garment twice.',
                       code='bad_preset')
    return p


def locations():
    """Where presets live: your own (workspace/presets) first, then the ones shipped with the forge."""
    return [workspace() / 'presets', BUILTIN]


def find(name=None):
    """A preset by id/file stem/path -> Path. Default: the curated Lucia set."""
    name = name or DEFAULT
    p = Path(name)
    if p.suffix == '.json' and p.is_file():
        return p
    for d in locations():
        q = d / f'{name}.json'
        if q.is_file():
            return q
    have = sorted({q.stem for d in locations() if d.is_dir() for q in d.glob('*.json')})
    raise Stop(f'No preset "{name}".', fix=f'Presets: {", ".join(have) or "none"}. Or pass a path to a .json file.',
               code='no_preset')


def load(name=None):
    path = find(name)
    try:
        data = load_json(path)
    except (OSError, ValueError) as e:
        raise Stop(f"Can't read the preset {path.name}: {e}", code='bad_preset')
    return validate(data, path.name), path


def listing():
    out = []
    for d in locations():
        if not d.is_dir():
            continue
        for q in sorted(d.glob('*.json')):
            try:
                p = validate(load_json(q), q.name)
                out.append({'id': q.stem, 'name': p.get('name'), 'character': p.get('character', 'lucia'),
                            'outfits': len(p['outfits']), 'path': str(q),
                            'builtin': d == BUILTIN, 'default': q.stem == DEFAULT})
            except (Stop, OSError, ValueError) as e:
                out.append({'id': q.stem, 'path': str(q), 'problem': str(e)})
    return out


def new(name, note='', character='lucia'):
    who = (character or 'lucia').lower()
    if who not in CHARACTERS:
        raise Stop(f'character must be "lucia" or "jason" (got {character!r}).', code='bad_args')
    return {'format': 'gta6-outfit-preset', 'version': 1, 'id': slug(name), 'name': name, 'author': '',
            'character': who, 'note': note, 'outfits': []}


def slug(text):
    s = ''.join(ch.lower() if ch.isalnum() else '-' for ch in str(text)).strip('-')
    while '--' in s:
        s = s.replace('--', '-')
    return s[:60] or 'my-outfits'


def save_user(p):
    """Save a preset you made into workspace/presets/<id>.json (never over a shipped one)."""
    validate(p)
    path = workspace() / 'presets' / f'{p.get("id") or slug(p.get("name"))}.json'
    write_json(path, p)
    return path


# ------------------------------------------------------------------ Save Garage sharing (docs/outfit-share.md)
def share_code(o, character='lucia'):
    """Save Garage share code SG1-L-... or SG1-J-... for one outfit."""
    who = (character or 'lucia').lower()
    letter = 'J' if who == 'jason' else 'L'
    states = []
    for _, st in o['kits']:
        if st not in states:
            states.append(st)
    b = bytes.fromhex(o.get('label', GENERIC_LABEL)) + struct.pack('>HB', o.get('flag', 0), len(states))
    b += b''.join(bytes.fromhex(s) for s in states) + bytes([len(o['kits'])])
    b += b''.join(bytes.fromhex(g) + bytes([states.index(st)]) for g, st in o['kits'])
    b += struct.pack('>I', zlib.crc32(f'SG1{letter}'.encode('ascii') + b) & 0xffffffff)
    return f'SG1-{letter}-' + base64.urlsafe_b64encode(b).decode().rstrip('=')


def clean_name(text):
    return ''.join(ch for ch in str(text or '') if ch.isprintable() and ch not in '<>')[:100]


def share_files(p, stem):
    """Write <stem>.sgoutfit.json (Save Garage outfit file) and <stem>-codes.txt; returns both paths."""
    who = p.get('character', 'lucia')
    stem = Path(stem)
    stem.parent.mkdir(parents=True, exist_ok=True)
    f = {'format': 'save-garage-outfits', 'version': 1, 'outfits': []}
    lines = [f'{p.get("name")} ({who.title()}): Save Garage share codes (Outfit editor > Import a shared outfit)', '']
    for o in p['outfits']:
        ent = {'character': who, 'label': o.get('label', GENERIC_LABEL), 'flag': o.get('flag', 0), 'kits': o['kits']}
        nm = clean_name(o.get('name'))
        if nm:
            ent['name'] = nm
        f['outfits'].append(ent)
        lines += [nm or 'Outfit', share_code(o, who), '']
    a, b = Path(str(stem) + '.sgoutfit.json'), Path(str(stem) + '-codes.txt')
    a.write_text(json.dumps(f, indent=1) + '\n', 'utf-8')
    b.write_text('\n'.join(lines), 'utf-8')
    return a, b
