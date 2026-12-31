"""Full Save Garage (1.60+) save operations, categorized AI capabilities map, and "What You Get / What to Expect" envelope.

Seven categories organize every feature across CLI, JSON output, guide, menu, and agent skill:
  1. outfits      - Outfits & Wardrobe (Lucia & Jason garments, describe-to-outfit, presets, 3D previews, install)
  2. playermodels - Playermodels, NPC Swaps & Body Sliders (charLooks, npcDress, mmChar glitches & PlayerPed swap)
  3. salon        - Salon & Style (barber, story hair, tattoos, nails)
  4. gear         - Money, Weapons & Items (cash/bank, items, guns, attachments, ammo, consumables, equip)
  5. garage       - Garage & Vehicles (parked cars, properties, mods, part swaps, police kits, plates, share codes)
  6. world        - World, Physique & Teleport (clock, health, armour, levels, body repair, capacities, fog, teleport)
  7. power        - Completion, Trophies & Power Tools (completion modules, trophies, raw browser/patch, atomic patch, API)
"""
import json
import re
import time
import urllib.parse
from pathlib import Path

from .core import Stop, load_json, say, workspace, write_json
from . import catalog, looks, sg

CATEGORIES = [
    {
        'id': 'outfits',
        'title': 'Outfits & Wardrobe',
        'summary': 'Lucia & Jason garments, built-in game outfits + modded/costume looks, NSFW/nudist base layers, presets, 3D renders, Xbox cloud & local save install.',
        'commands': ['catalog', 'outfits-builtin', 'make', 'preview', 'presets', 'show', 'install', 'capture', 'share', 'file'],
        'evidence': 'tested (Lucia curated & cloud install); experimental-confirmed (Jason & costume try-ons)',
    },
    {
        'id': 'playermodels',
        'title': 'Playermodels, NPC Swaps & Body Sliders',
        'summary': 'Swap Lucia or Jason into any NPC look in the live Save Garage catalogue (Mandy, Vicki, Sexyy Red, Valentina, Niko Bellic, Nudist/Dancer NPCs), head swaps with matching skin, tune or reset the body sliders, dress NPCs (npcDress, forced NPC-only pieces), or apply raw mmChar kit glitches & PlayerPed swaps.',
        'commands': ['looks list', 'looks sliders', 'looks apply', 'looks headswap', 'looks reset-sliders', 'looks restore', 'looks closet', 'looks dress', 'looks eyes', 'looks npc-wear', 'looks glitch', 'looks glitch-catalog'],
        'evidence': 'experimental-confirmed (charLooks Mandy/Vicki/Sexyy Red/Valentina/Niko/Nicole/Andrea/Dre\'Quan); experimental-untested (other NPCs, npcDress, mmChar)',
    },
    {
        'id': 'salon',
        'title': 'Salon & Style',
        'summary': 'Barber hairstyles/colours/brows/lashes/beards (+ beard reset), Lucia story hairstyles & look repair, tattoos, and manicure/pedicure nails.',
        'commands': ['salon inspect', 'salon barber', 'salon story-hair', 'salon tattoos', 'salon nails'],
        'evidence': 'tested (story-hair repair, tattoos); experimental-untested (barber, nails)',
    },
    {
        'id': 'gear',
        'title': 'Money, Weapons & Items',
        'summary': 'Cash, bank (up to stacks/BuckMe repair), stash, savings, pending, every catalogue item, guns, variants, ammo, consumables, weapon gear, equip-by-hash, wardrobe cleanup.',
        'commands': ['money inspect', 'money set', 'weapons inspect', 'weapons add', 'weapons gear', 'items search', 'items code', 'items add', 'items remove-clothing', 'items remove-cosmetics', 'items equip', 'items repair'],
        'evidence': 'tested (money, guns, variants, consumables); experimental-untested (gun gear, removeClothing, equip)',
    },
    {
        'id': 'garage',
        'title': 'Garage & Vehicles',
        'summary': 'Inspect garages/vehicles/properties, vehicle mods, cross-car part swaps, build presets, plates, sirens/police kits, vehicle share codes & imports.',
        'commands': ['garage inspect', 'garage mods', 'garage partswap', 'garage presets', 'garage share', 'garage import', 'garage edit'],
        'evidence': 'experimental-confirmed (vehicle share & upgrades); experimental-untested (part swaps, police variants, garage removal)',
    },
    {
        'id': 'world',
        'title': 'World, Physique & Teleport',
        'summary': 'Time of day, health, armour, protagonist meter/skills/vest/relationship, strength/cardio/focus/weight levels & body repair, health/stamina/focus capacities, fog reveal, radio, contacts, news, and named/coordinate teleport.',
        'commands': ['world inspect', 'world set', 'teleport list', 'teleport ground', 'teleport go'],
        'evidence': 'tested (health, armour, skills, capacities, fog); experimental-untested (teleport, weight, radio, contacts)',
    },
    {
        'id': 'power',
        'title': 'Completion, Trophies & Power Tools',
        'summary': 'Every completion module (cheats, challenges, collectibles, compendium, gyms, gangs, heists, encounters...), trophies, progress export, raw /api/savedata browser/patch, atomic multi-domain patch, and direct Save Garage API passthrough.',
        'commands': ['capabilities', 'inspect', 'completion inspect', 'completion export', 'completion apply', 'raw browse', 'raw patch', 'patch', 'api', 'restore', 'doctor', 'plan'],
        'evidence': 'tested (compendium, cheats, trophies); power tools operate directly on Save Garage endpoints',
    },
]

EVIDENCE_NOTES = {
    'tested': 'Verified in game or on console via Save Garage.',
    'experimental-confirmed': 'Experimental Save Garage feature with community PS5/Xbox confirmation.',
    'experimental-untested': 'Experimental Save Garage feature (not yet confirmed in game on console; Save Garage still validates & backs up).',
}


def _json_arg(text=None, file_path=None, what='JSON payload'):
    if file_path:
        p = Path(file_path)
        if not p.is_file():
            raise Stop(f'No file {p} for {what}.', code='no_file')
        try:
            return json.loads(p.read_text('utf-8'))
        except ValueError as e:
            raise Stop(f'Invalid JSON in {p}: {e}', code='bad_args')
    if text:
        try:
            return json.loads(text)
        except ValueError as e:
            raise Stop(f'Invalid {what}: {e}', code='bad_args')
    return None


def _interactive():
    import sys
    return sys.stdin is not None and sys.stdin.isatty() and sys.stdout.isatty()


def _format_what_you_get(category, target_desc, changes, evidence, expect, backup_note, edit, dry_run):
    lines = [
        f'Category: {category}',
        f'Target:   {target_desc}',
        f'Mode:     {"DRY RUN (preview only; nothing written or uploaded)" if dry_run else "WRITE"}',
        'What you will get:',
    ]
    lines += [f'  + {c}' for c in (changes or ['Apply Save Garage edit'])]
    lines.append(f'Evidence: {evidence} — {EVIDENCE_NOTES.get(evidence, "")}')
    if expect:
        lines.append('What to expect:')
        lines += [f'  * {x}' for x in expect]
    if backup_note:
        lines.append(f'Safety / Undo: {backup_note}')
    return lines


def _open_read_target(file_path=None, cloud=False):
    """Open either a local save (--file or newest Save Garage copy) or Xbox cloud for read-only inspection."""
    if cloud:
        return 'cloud', None
    src = Path(file_path) if file_path else sg.newest_cloud_copy()
    if not src or not src.is_file():
        raise Stop('No local decrypted save found.',
                   fix='Pass --file <SARC000N> or --cloud, or run an install/capture once so Save Garage caches a copy.',
                   code='no_save_file')
    return 'local', src


def _pick_save(a, slots, saves):
    """The one cloud save a read command answers from: --save, else the newest. The answer names it."""
    names = [sg.slot_name(x['file']) for x in slots]
    want = getattr(a, 'save', None)
    if want:
        hits = sorted(sg.resolve_saves(want, slots, saves))
        if len(hits) > 1:
            raise Stop(f'--save {want} matches {len(hits)} saves: {", ".join(hits)}.', fix='name one of them', code='bad_args')
        pick = hits[0] if hits else None
    else:
        pick = max((k for k in saves if k in names), key=lambda k: str(saves[k].get('savedAt')), default=None)
    if pick not in names:
        raise Stop(f'No cloud save {want or ""}'.strip() + '.', fix='gta6forge saves lists them', code='no_save')
    a.answered_from = sg.save_label(pick, saves)
    return pick


def _left_out(job, name):
    """What the engine's log says it left out of one save's patch. Stops when that is a look part the edit asked for:
    since 1.68.0 the engine saves the other edits without it and calls the job done."""
    out = [m[len('Skipped: '):] for m in (str(x.get('m') or '') for x in job.get('log') or [] if isinstance(x, dict))
           if m.startswith('Skipped: ')]
    parts = [m.split(', so your other edits')[0] for m in out if 'was not applied to this save' in m]
    if parts:
        raise Stop(f'{name}: ' + '; '.join(parts) + '.',
                   fix='Nothing was written or sent. Run it again without that part, or change the save in game first '
                       '(see the code in brackets).', code='part_not_applied')
    return {'skipped': out} if out else {}


def apply_patch(edit_or_fn, *, file_path=None, out_path=None, cloud=False, saves=None, dry_run=False, yes=False,
                wait=15, category='power', summary=None, evidence='tested', expect=None, pre_hook=None,
                backup_note=None, pre_patch=None):
    """Execute or preview a Save Garage /api/patch edit on a local file or Xbox cloud saves.

    Produces a consistent "What You Get / What to Expect" report and never uploads to Xbox cloud without --yes
    (or interactive confirmation).
    """
    changes = list(summary or [])
    expect = list(expect or [])
    if cloud:
        target_desc = f'Xbox cloud saves ({saves or "all story saves"})'
        if not dry_run and not yes and not _interactive():
            dry_run = True
            expect.append('No terminal to confirm in and no --yes: ran as a dry run (nothing written or uploaded).')
        b_note = backup_note or 'Save Garage keeps a pre-send cloud backup; undo with: gta6forge restore --yes'
    elif file_path:
        src = Path(file_path)
        if not src.is_file():
            raise Stop(f'No file {src}.', code='no_file')
        dst = Path(out_path) if out_path else src.with_name(src.name + '-edited')
        target_desc = f'Local save {src}' + ('' if dry_run else f' -> {dst}')
        b_note = backup_note or f'Original file {src} stays untouched; edited bytes go to {dst}'
    else:
        src = sg.newest_cloud_copy()
        if not dry_run:
            raise Stop('Specify a save target: --file <path> (local save), --cloud (Xbox cloud), or --dry-run (preview).',
                       fix='Add --dry-run to preview the exact plan, --file SARC000N for a local save, or --cloud for Xbox.',
                       code='no_target')
        target_desc = f'Dry-run against local copy {src.name}' if src else 'Dry-run plan (no local save on disk)'
        b_note = backup_note or 'Dry run: nothing written.'

    preview_edit = edit_or_fn if isinstance(edit_or_fn, dict) else None
    results = []

    if cloud:
        with sg.Engine() as e:
            sel, slots, cloud_saves = sg.xbox_open(e)
            want = sg.resolve_saves(saves, slots, cloud_saves)
            changed = []
            for sl in slots:
                file, name = sl['file'], sg.slot_name(sl['file'])
                label = sg.save_label(name, cloud_saves)
                if want and name not in want:
                    continue
                st = e.state()
                edit = edit_or_fn(e, file, st) if callable(edit_or_fn) else edit_or_fn
                preview_edit = preview_edit or edit
                if not edit:
                    results.append({'save': name, 'label': label, 'result': 'no change'})
                    continue
                if pre_hook and not dry_run:
                    pre_hook(e, file, name)
                if not dry_run:
                    if pre_patch:
                        pre_edit = pre_patch(e, file, st) if callable(pre_patch) else pre_patch
                        if pre_edit:
                            e.job('/api/patch', dict(pre_edit, slot=file, selectionId=sel), f'Clearing {name}')
                    patch_body = dict(edit, slot=file, selectionId=sel)
                    job = e.job('/api/patch', patch_body, f'Patching {name}')
                    try:
                        left = _left_out(job, name)
                    except Stop:
                        e.post('/api/restore', {'selectionId': sel})      # no patched copy stays ready to send
                        raise
                    changed.append(name)
                    results.append(dict({'save': name, 'label': label, 'result': 'patched', 'log': job.get('log') or []}, **left))
                else:
                    results.append({'save': name, 'label': label, 'result': 'would patch', 'edit': edit})
            if not dry_run and changed:
                if not yes:
                    for ln in _format_what_you_get(category, target_desc, changes, evidence, expect, b_note, preview_edit, False):
                        say(ln)
                    ans = input(f'\nSend {len(changed)} patched save(s) to the Xbox cloud now? [Y/n] ').strip().lower()
                    if ans not in ('', 'y', 'yes'):
                        e.post('/api/restore', {'selectionId': sel})
                        return {'ok': False, 'cancelled': True, 'category': category, 'target': target_desc,
                                'dryRun': False, 'results': results, 'lines': ['Cancelled; nothing sent to the cloud.']}
                say('Sending to the Xbox cloud...')
                sg.upload(e, wait)
                tr = (e.state().get('xboxCloud') or {}).get('transfer') or {}
                if tr.get('status') != 'verified':
                    raise Stop(f'The send did not verify (status {tr.get("status")}).',
                               fix='Run "gta6forge restore --yes" if the saves look wrong.', code='send_unverified')
                for r in results:
                    if r.get('save') in changed:
                        r['sent'] = True
    else:
        src = Path(file_path) if file_path else sg.newest_cloud_copy()
        if src and src.is_file():
            with sg.Engine() as e:
                sel, file = sg.open_local(e, src)
                try:
                    st = e.state()
                    edit = edit_or_fn(e, file, st) if callable(edit_or_fn) else edit_or_fn
                    preview_edit = edit
                    if not edit:
                        results.append({'save': src.name, 'result': 'no change'})
                    elif dry_run:
                        results.append({'save': src.name, 'result': 'would patch', 'edit': edit})
                    else:
                        if pre_hook:
                            pre_hook(e, file, src.name)
                        if pre_patch:
                            pre_edit = pre_patch(e, file, st) if callable(pre_patch) else pre_patch
                            if pre_edit:
                                e.job('/api/patch', dict(pre_edit, slot=file, selectionId=sel), f'Clearing {src.name}')
                        patch_body = dict(edit, slot=file, selectionId=sel)
                        job = e.job('/api/patch', patch_body, f'Patching {src.name}')
                        left = _left_out(job, src.name)
                        data = e.get('/api/local-file?selectionId=' + sel)
                        dst = Path(out_path) if out_path else src.with_name(src.name + '-edited')
                        dst.write_bytes(data)
                        results.append(dict({'save': src.name, 'result': 'written', 'out': str(dst),
                                             'log': job.get('log') or []}, **left))
                finally:
                    try:
                        e.post('/api/local-close', {'selectionId': sel})
                    except Stop:
                        pass
        else:
            if callable(edit_or_fn):
                raise Stop('Dry-run needs a local save to inspect current IDs/slots for this command.',
                           fix='Pass --file <SARC000N> or --cloud.', code='no_save_file')
            results.append({'save': 'offline', 'result': 'would patch', 'edit': preview_edit})

    what_you_get = {
        'category': category,
        'target': target_desc,
        'changes': changes,
        'evidence': evidence,
        'evidenceDetail': EVIDENCE_NOTES.get(evidence, ''),
        'expect': expect,
        'backup': b_note,
        'edit': preview_edit,
    }
    lines = _format_what_you_get(category, target_desc, changes, evidence, expect, b_note, preview_edit, dry_run)
    for r in results:
        lines.append(f'Result ({r.get("label") or r["save"]}): {r["result"]}' + (f' -> {r["out"]}' if r.get('out') else ''))
        lines += [f'  Left out: {x}' for x in r.get('skipped') or []]
    return {'ok': True, 'category': category, 'target': target_desc, 'dryRun': dry_run,
            'whatYouGet': what_you_get, 'results': results, 'lines': lines}


# ------------------------------------------------------------------ 1. capabilities
def cmd_capabilities(a):
    home = sg.find_home(required=False)
    ver = sg.version(home) if home else None
    counts = {}
    if home:
        try:
            counts['bodySliders'] = len(sg.body_sliders(home))
        except Stop:
            pass
        try:
            counts['teleportSpots'] = len(sg.teleport_spots(home)['spots'])
        except Stop:
            pass
        try:
            counts['charLooks'] = len(looks.catalogue(limit=0))
        except Exception:
            pass
        try:
            if getattr(a, 'live', False):
                with sg.Engine(home) as e:
                    g = e.get('/api/garments')
                    ic = e.get('/api/items/catalog')
                    ml = e.get('/api/modded-looks')
                    counts['garments'] = len(g.get('garments') or [])
                    counts['builtinOutfits'] = len(g.get('outfits') or [])
                    counts['items'] = len(ic.get('items') or [])
                    counts['moddedLooks'] = sum(len(v or []) for v in (ml.get('looks') or {}).values())
        except Stop:
            pass

    lines = [f'GTA 6 Save Forge (Save Garage {ver or "not detected"}) — 7 Capabilities Categories', '']
    for i, cat in enumerate(CATEGORIES, 1):
        lines.append(f'{i}. {cat["title"]} [{cat["id"]}]')
        lines.append(f'   What it does:   {cat["summary"]}')
        lines.append(f'   Commands:       {", ".join(cat["commands"])}')
        lines.append(f'   What to expect: {cat["evidence"]}')
        lines.append('')
    if counts:
        lines.append('Live counts: ' + ', '.join(f'{k}={v}' for k, v in counts.items()))
    return {'ok': True, 'saveGarageVersion': ver, 'categories': CATEGORIES, 'counts': counts, 'lines': lines}


# ------------------------------------------------------------------ 2. inspect
def cmd_inspect(a):
    sections = [s.strip() for s in a.sections.split(',') if s.strip()] if getattr(a, 'sections', None) else None
    mode, src = _open_read_target(getattr(a, 'file', None), getattr(a, 'cloud', False))
    with sg.Engine() as e:
        if mode == 'cloud':
            sel, slots, saves = sg.xbox_open(e)
            pick = _pick_save(a, slots, saves)
            sl = next((x for x in slots if sg.slot_name(x['file']) == pick), None)
            if not sl:
                raise Stop(f'No cloud save {pick}.', code='no_save')
            data = sg.inspect_save(e, sl['file'], sections)
            target = f'Xbox cloud {sg.save_label(pick, saves)}'
        else:
            sel, file = sg.open_local(e, src)
            try:
                data = sg.inspect_save(e, file, sections)
            finally:
                try:
                    e.post('/api/local-close', {'selectionId': sel})
                except Stop:
                    pass
            target = f'Local save {src}'

    summary = _summarize_inspection(data)
    lines = [f'Inspect: {target}']
    for k, v in summary.items():
        lines.append(f'  {k:<14} {v}')
    return {'ok': True, 'target': target, 'summary': summary, 'data': data, 'lines': lines}


def _summarize_inspection(d):
    out = {}
    if 'state' in d:
        slots = (d['state'] or {}).get('slots') or []
        if slots and slots[0].get('items'):
            items = slots[0]['items']
            money_s = ', '.join(f'inv{x["inv"]}:{x["kind"]}=${x["value"]:,}' for x in items if x.get('kind') in ('cash', 'bank', 'savings'))
            if money_s:
                out['money'] = money_s
    if 'charlooks' in d:
        chars = (d['charlooks'] or {}).get('characters') or {}
        out['playermodels'] = ', '.join(f'{w}={v.get("now") or v.get("presetName") or v.get("name") or "own"}'
                                        for w, v in chars.items() if isinstance(v, dict)) or 'default'
    if 'glitches' in d:
        g = d['glitches'] or {}
        out['ped_model'] = f'{g.get("modelName") or g.get("model")}'
    if 'world' in d:
        w = d['world'] or {}
        clk = w.get('clock') or {}
        out['world'] = f'time={clk.get("hour")}:{clk.get("minute"):02d} health={w.get("health")}/{w.get("healthMax")} armour={w.get("armour")}'
    if 'garage' in d:
        gr = d['garage'] or {}
        out['garage'] = f'{len(gr.get("vehicles") or [])} vehicles, {len(gr.get("spots") or [])} spots'
    if 'completion' in d:
        st = (d['completion'] or {}).get('stunts') or {}
        cl = (d['completion'] or {}).get('checklist') or {}
        poss = len(cl['possible']) if isinstance(cl.get('possible'), list) else cl.get('possible')
        out['completion'] = f'checklist={cl.get("complete")}/{poss}, stunts={st.get("pct")}%'
    if 'trophies' in d:
        ov = (d['trophies'] or {}).get('overall') or {}
        aw = (d['trophies'] or {}).get('awards') or {}
        out['trophies'] = f'overall={ov.get("stored")}%, awards={aw.get("done")}/{aw.get("of")}'
    return out


# ------------------------------------------------------------------ 3. looks (playermodels, sliders, npcDress, mmChar)
def _looks_backup_hook(who, outfit=None, out=None):
    """Keep the character's own look before a look edit, the copy Save Garage's "Put back" writes byte for byte.

    Save Garage gives that copy ('own' in /api/items' charLooks) only while the character wears their own look, so the
    first swap keeps it and later swaps leave the kept one alone. Clothes put on by "dress --as-outfit" (outfit) are no
    swap to Save Garage: this forge remembers them, and a save that still wears them keeps the copy made before.
    """
    def hook(e, file, save_name):
        p = None
        try:
            got = e.get('/api/items?file=' + urllib.parse.quote(file)) or {}
            ch = ((got.get('charLooks') or {}).get('characters') or {}).get(who) or {}
            own = ch.get('own')
            dressed = looks.dressed_copy(who, save_name, own) if own else None
            if dressed:
                p = dressed
                looks.use_look_backup(who, dressed)
                say(f'  {who.title()} still wears an outfit put on before: the look kept before it stays the restore copy')
            elif own:
                p = looks.save_look_backup(save_name, who, own)
                if p:
                    say(f'  Saved look restore backup -> {p.name}')
            elif ch.get('now') not in (None, 'own'):
                say(f'  {who.title()} wears the "{ch.get("now")}" look already: the look kept before the first swap stays the restore copy')
        except Exception as x:
            say(f'  Look backup skipped ({type(x).__name__}); "looks restore" can still write the look the game gives.')
        if outfit:
            # a local save is written to another file, which the next edit may start from
            looks.remember_put_on(who, (save_name, Path(out).name if out else save_name + '-edited'), outfit['pieces'],
                                  p and p.name)
    return hook


# looks a console showed working: Save Garage's own confirmed list plus this forge's tests (docs/FINDINGS.md)
FORGE_CONFIRMED_LOOKS = {'mandy', 'vicki', 'tal_sr', 'valentina', 'hitman', 'nicole', 'andrea', 'drequan'}


def look_evidence(preset, info=None):
    if not preset:
        return 'experimental-untested'
    if str(preset).lower() in FORGE_CONFIRMED_LOOKS or (info or {}).get('confirmed'):
        return 'experimental-confirmed'
    return 'experimental-untested'


def cmd_looks(a):
    act = a.looks_cmd
    if act == 'list':
        items = looks.catalogue(refresh=a.refresh, who=a.who, category=a.category, query=a.query or '', limit=a.limit)
        lines = [f'{len(items)} character looks' + (f' ({a.who})' if a.who else '') + (f' [{a.category}]' if a.category else '')]
        for x in items:
            tag = 'CONFIRMED' if x['confirmed'] else x['category']
            undrawn = [u for u in looks.undrawn_parts(x, looks.PARTS_DEFAULT) if u != 'hair (partial)']  # most looks: colour only
            lines.append(f'  {x["id"]:<30} {x["who"]:<6} [{tag:<12}] {x["name"]}' + (f'  ({x["note"]})' if x.get('note') else '')
                         + (f'  [may not draw: {", ".join(undrawn)}]' if undrawn else ''))
        return {'ok': True, 'count': len(items), 'looks': items, 'lines': lines}

    if act == 'sliders':
        sl = looks.sliders_catalog()
        if getattr(a, 'cat', None):
            sl = [s for s in sl if s['category'] == a.cat]
        lines = [f'{len(sl)} body sliders (use with: gta6forge looks apply --who lucia --slider slug=val)']
        for s in sl:
            lines.append(f'  {s["slug"]:<24} [{s["category"]:<9}] {s["min"]:>4}..{s["max"]:<4}  ({s["name"]})')
        if not getattr(a, 'full', False):
            # the per-step kit ids are only needed to write a raw edit; --full keeps them
            sl = [dict({k: v for k, v in s.items() if k != 'options'}, steps=len(s.get('options') or [])) for s in sl]
        return {'ok': True, 'count': len(sl), 'sliders': sl, 'lines': lines}

    if act == 'headswap':
        # a head swap is "looks apply" with the head parts and the skin choice made for the character
        who = (a.who or 'lucia').lower()
        looks.check_look(a.preset)
        info = looks.look_info(a.preset, who)
        parts, own_skin, skin_note = looks.headswap_parts(info, a.skin)
        if own_skin:
            sg.needs('1.63.0', 'Keeping the own skin on a confirmed look (--skin own)')
        a.parts, a.own_skin, a.looks_cmd = ','.join(parts), own_skin, 'apply'
        a.redraw = getattr(a, 'redraw', False)
        a.add_pieces = False
        a.note = f'Head swap ({a.skin} skin): {skin_note}'
        res = cmd_looks(a)
        res['headswap'] = {'parts': parts, 'skin': a.skin, 'ownSkin': own_skin}
        return res

    if act == 'reset-sliders':
        who = (a.who or 'lucia').lower()
        sg.needs('1.64.0', 'Resetting the body sliders')
        return apply_patch(
            looks.build_reset_sliders_edit(who), file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves,
            dry_run=a.dry_run, yes=a.yes, wait=a.wait, category='playermodels',
            summary=[f'Reset {who.title()} body sliders to the plain build (skin, build and look stay)'],
            evidence='experimental-untested',
            expect=['Every body slider kit comes out; the character loads with the game\'s plain body shape.',
                    'RELOAD the save to see it: Load Game on the edited slot.'],
            pre_hook=_looks_backup_hook(who),
            backup_note=f'Own look kept in workspace/look-backups/{who}-latest.json before the first swap; undo with: gta6forge looks restore --who {who}',
        )

    if act == 'apply':
        who = (a.who or 'lucia').lower()
        parts = [p.strip() for p in a.parts.split(',') if p.strip()] if getattr(a, 'parts', None) else None
        if parts and 'all' in parts:
            parts = list(looks.PARTS)
        redraw, add_pieces = bool(getattr(a, 'redraw', False)), bool(getattr(a, 'add_pieces', False))
        no_mark = bool(getattr(a, 'no_hand_mark', False))
        if no_mark:
            if (who, str(a.preset or '').lower()) != ('lucia', 'mandy') or (parts and 'face' not in parts):
                raise Stop('--no-hand-mark goes with the Mandy look on Lucia, with its face part.',
                           fix='Use: looks apply --who lucia --preset mandy --no-hand-mark', code='bad_args')
            sg.needs('1.67.0', 'Mandy without the hand mark (--no-hand-mark)')
        sliders, sl_sum = looks.parse_sliders((looks.body_preset(a.body, getattr(a, 'body_scale', 1.0), getattr(a, 'fat', None)) if getattr(a, 'body', None) else []) + (a.slider or []))
        edit = looks.build_charlooks_edit(who, preset=a.preset, parts=parts, own_skin=a.own_skin, sliders=sliders,
                                          redraw=redraw, add_pieces=add_pieces, no_hand_mark=no_mark)
        unchecked = looks.check_look(a.preset)      # an unknown id stops here, so a typo never passes a dry run
        info = looks.look_info(a.preset, who) if a.preset else None
        if a.own_skin and info is not None and not info.get('ownSkin'):
            raise Stop(f'Look "{a.preset}" brings no other skin, so there is nothing for --own-skin to keep out.',
                       fix='Drop --own-skin: the head already goes on the character\'s own skin.', code='bad_args')
        if redraw:
            sg.needs('1.64.0', 'The render redraw (--redraw)')
            if info is not None and not info.get('redraw'):
                raise Stop(f'Save Garage offers the render redraw on the Vicki look only, not "{a.preset}".',
                           fix='Drop --redraw.', code='bad_args')
        if add_pieces:
            sg.needs('1.62.0', 'A recipe look\'s other pieces (--add-pieces)')
            if info is not None and not info.get('addPieces'):
                raise Stop(f'Look "{a.preset}" has no recipe pieces to add (Niko Bellic on Jason has).',
                           fix='Drop --add-pieces.', code='bad_args')
        changes = []
        if getattr(a, 'body', None):
            fat_note = f', fat level {a.fat} -> {looks.fat_offset(a.fat):+g} mass' if getattr(a, 'fat', None) is not None else ''
            changes.append(f'Body shape "{a.body}" at {getattr(a, "body_scale", 1.0):.2g} scale{fat_note} ({len(sl_sum)} sliders)')
        if a.preset:
            changes.append(f'Swap {who.title()} look -> preset "{a.preset}" (parts: {", ".join(parts or looks.PARTS_DEFAULT)})')
            if a.own_skin:
                changes.append('Keep the character\'s own skin under the look (ownSkin)')
            if redraw:
                changes.append('Also write the look\'s hair colour and body into empty render-cache slots (redraw)')
            if no_mark:
                changes.append('Leave out Mandy\'s two make-up decals, the mark on the right hand (omitMandyDecals)')
            if add_pieces:
                changes.append('Add the recipe look\'s other pieces (addPieces)')
        if sl_sum:
            changes.append('Body sliders: ' + ', '.join(f'{x["slug"]}={x["value"]}' for x in sl_sum))
        ev = look_evidence(a.preset, info)
        if redraw or no_mark or (a.own_skin and ev == 'experimental-confirmed'):
            ev = 'experimental-untested'           # the opt-ins themselves have no console confirmation yet
        expect = ([a.note] if getattr(a, 'note', None) else []) + [
            'Confirmed looks (Mandy, Vicki, Sexyy Red, Valentina, Niko, Nicole, Andrea, Dre\'Quan) keep PlayerPed intact and load on PS5/Xbox.',
            'RELOAD the save to see the look: Load Game, or quit and reload. Auto-continue keeps the previous appearance and can draw limbs see-through until a manual load.',
            'Use "gta6forge looks dress" to wear clothes over an active NPC look without stripping look pieces.',
        ]
        if a.preset and parts and 'face' in parts and 'body' not in parts and not a.own_skin and info is not None and info.get('ownSkin'):
            expect.append('Head without body: this look brings its own skin, so the head can be lighter or darker than the body. '
                          'Add "body" to --parts (proven fix) or use --own-skin, or run "looks headswap".')
        if a.preset and 'outfit' in (parts or looks.PARTS_DEFAULT):
            expect.append('The look\'s own outfit can leave saved-outfit slots unwearable; drop "outfit" from --parts to keep the character\'s clothes.')
        if a.preset and (str(a.preset).startswith('ped_') or ev == 'experimental-untested'):
            expect.append('Generated look: choosing a saved outfit in game can put the character\'s own head back. Change single clothing pieces, or use "looks dress".')
        undrawn = looks.undrawn_parts(info, parts or looks.PARTS_DEFAULT)
        if undrawn:
            expect.append('Without drawing data the game can load the character\'s own for: ' + ', '.join(undrawn)
                          + '. "hair (partial)" is the hair colour; set it with "salon barber".')
        if redraw:
            expect.append('The redraw fills empty render slots only and may do nothing on some consoles (one PS5 report: no change).')
        if unchecked:
            expect.append(unchecked)
        clean = bool(getattr(a, 'clean', False)) and a.preset and a.preset != 'own'
        if clean:
            changes.append('Reset to the character\'s own look first (clears the previous look\'s face/hair/body pieces)')
        res = apply_patch(
            edit, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves, dry_run=a.dry_run, yes=a.yes,
            wait=a.wait, category='playermodels', summary=changes, evidence=ev, expect=expect,
            pre_hook=_looks_backup_hook(who),
            pre_patch={'charLooks': {'experimental': True, who: {'preset': 'own'}}} if clean else None,
            backup_note=f'Own look kept in workspace/look-backups/{who}-latest.json before the first swap; undo with: gta6forge looks restore --who {who}',
        )
        if sl_sum:
            res['sliders'] = sl_sum
        return res

    if act == 'restore':
        who = (a.who or 'lucia').lower()
        anyway = bool(getattr(a, 'anyway', False))
        if anyway:
            sg.needs('1.61.0', 'Putting a look back anyway (--anyway)')
        backup, bpath = looks.load_look_backup(who, getattr(a, 'backup', None))
        edit = looks.build_restore_edit(who, backup, anyway=anyway)
        changes = [f'Restore {who.title()} original look' + (f' from {bpath.name}' if bpath else ' (preset=own)')
                   + (' anyway: its own face, hair and body over the records as they are now' if anyway else '')]
        expect = ['Restores look records and worn cache back to the character\'s own look.']
        if backup and not anyway:
            expect.append('If Save Garage refuses with restore_mismatch (the game rewrote the look since the copy), '
                          'run again with --anyway.')
        return apply_patch(
            edit, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves, dry_run=a.dry_run, yes=a.yes,
            wait=a.wait, category='playermodels', summary=changes, evidence='experimental-confirmed',
            expect=expect,
        )

    if act in ('eyes', 'npc-wear'):
        who = (a.who or 'lucia').lower()
        eyes = act == 'eyes'
        what, wanted = ('eye colour', a.colour) if eyes else ('piece', a.piece)
        # 1.66.0 and 1.67.0 list both but drop the edit on its way to the save (no_change). Up to 1.69.1 the eyes went into
        # the look but not into the outfit the character wears, and the game could show no eyeballs
        sg.needs(*(('1.70.0', 'Changing the eye colour') if eyes else
                   ('1.68.0', 'Wearing NPC pieces with their drawing data')))
        offer = looks.engine_offer(*(('eyecolour', 'EYE_COLOURS') if eyes else ('npcwear', 'PIECES')), who)
        listing = f'gta6forge looks {act} --who {who}'
        if not wanted:
            use = f'{listing} {"--colour" if eyes else "--piece"} <id or name> --dry-run'
            found = offer if eyes else looks.search_offer(offer, a.query)
            rows = found if eyes else found[:a.limit]
            return {'ok': True, 'who': who, 'total': len(found), 'offer': rows, 'next': use,
                    'lines': [f'{len(rows)} of {len(found)} {what}(s) for {who.title()} (experimental)']
                    + [f'  {x["id"]}  {x["label"]}' + ('  (hand-picked)' if x.get('curated') else '') for x in rows]
                    + ([''] if len(rows) == len(found) else ['', f'More: {listing} --query <words>, or --full'])
                    + ['Use: ' + use]}
        ids = looks.pick_offer(offer, wanted, what, listing + ('' if eyes else ' --query <words>'))
        if eyes and len(ids) != 1:
            raise Stop('One eye colour at a time.', fix=listing, code='bad_args')
        names = ', '.join(x['label'] for x in offer if x['id'] in ids)
        return apply_patch(
            looks.build_eyes_edit(who, ids[0]) if eyes else looks.build_npcwear_edit(who, ids),
            file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves, dry_run=a.dry_run, yes=a.yes, wait=a.wait,
            category='playermodels', summary=[f'{who.title()} {what}: {names}'], evidence='experimental-untested',
            expect=['Save Garage adds the drawing data the game needs, into empty render slots only; it stops with '
                    'no_cache_room when none is free.',
                    'Players saw this method work on a PS5 for blue; the "own eyes" rows put the original back.' if eyes else
                    'Goes on the outfit the character has on, not on a saved outfit (it stops with no_active_outfit).',
                    'RELOAD the save to see it: Load Game on the edited slot.'])

    if act == 'closet':
        who = (a.who or 'lucia').lower()
        items = looks.closet(a.preset, who=who, part=a.part)
        ids = ','.join(f"{x['id']}:{x['state']}" for x in items)
        lines = [f'{len(items)} {a.part} piece(s) on look "{a.preset}" ({who})']
        lines += [f"  {x['id']}  {x['name'] or '(NPC-only piece, no wardrobe name)'}" for x in items]
        if items and a.part == 'outfit':
            lines.append('')
            lines.append('Wear them on the swapped character (works when the look hides them from the wardrobe):')
            lines.append(f'  gta6forge looks dress --who {who} --preset {a.preset} --cloud --saves <slot> --yes')
            lines.append(f'  # or a subset: --ids {ids}')
            lines.append('  # the whole outfit over any look, or none: --as-outfit (Save Garage 1.69.0)')
            lines.append('  # NPC-only pieces: add --force (and --wear to load them on); they may not render')
        return {'ok': True, 'preset': a.preset, 'who': who, 'part': a.part, 'items': items,
                'dressIds': ids, 'lines': lines}

    if act == 'dress':
        who = (a.who or 'lucia').lower()
        kits = []
        preset = getattr(a, 'preset', None)
        ids = a.ids
        force, wear = bool(getattr(a, 'force', False)), bool(getattr(a, 'wear', False))
        if getattr(a, 'as_outfit', False):
            if not preset or ids or force or wear:
                raise Stop('--as-outfit goes with --preset alone.',
                           fix='Use: looks dress --who lucia --preset cm_k13 --as-outfit', code='bad_args')
            got = looks.look_outfit(preset, who)
            changes = [f'Put on the clothes made for "{preset}": {len(got["custom"])} piece(s): '
                       + ', '.join(x['hash'] for x in got['custom'])]
            edit = looks.build_look_outfit_edit(who, got)
            drop = ((edit.get('mmChar') or {}).get(who) or {}).get('drop')
            if drop:
                changes.append(f'Take off what is still worn of an outfit put on before ({len(drop)} piece(s) known)')
            if got['missing']:
                changes.append('Left out, the game has no drawing data for them: ' + ', '.join(got['missing']))
            return apply_patch(
                edit, file_path=a.file, out_path=a.out, cloud=a.cloud,
                saves=a.saves, dry_run=a.dry_run, yes=a.yes, wait=a.wait, category='playermodels', summary=changes,
                evidence='experimental-untested',
                expect=['Works over any look and over the character\'s own: the character\'s own garments come off where the '
                        'outfit brings one for that part of the body, and stay in the wardrobe.',
                        'Not tested on a console as a whole outfit yet. Undo: gta6forge looks restore --who ' + who,
                        'RELOAD the save to see it: Load Game on the edited slot.'],
                pre_hook=_looks_backup_hook(who, got, a.out),
                backup_note=f'Own look kept in workspace/look-backups/{who}-latest.json before the first swap; undo with: gta6forge looks restore --who {who}')
        if force or wear:
            sg.needs('1.64.0' if wear else '1.63.1', 'Forcing NPC-only pieces' + (' on load (--wear)' if wear else ' (--force)'))
        if preset and not ids:
            ids = ','.join(f"{x['id']}:{x['state']}" for x in looks.closet(preset, who=who, part='outfit'))
        if not ids:
            raise Stop('dress needs --ids or --preset.', fix="Try 'gta6forge looks closet --preset vicki'.", code='bad_args')
        for tok in (ids or '').split(','):
            tok = tok.strip()
            if not tok:
                continue
            if ':' in tok:
                gid, st = tok.split(':', 1)
                kits.append([gid.strip().lower(), st.strip().lower()])
            else:
                kits.append([tok.lower(), '44e21c90'])
        edit = looks.build_npcdress_edit(who, kits, force=force, wear=wear)
        changes = [f'Dress {who.title()} NPC look in {len(kits)} piece(s): ' + ', '.join(k[0] for k in kits)]
        expect = ['Writes worn clothes onto the active NPC look while keeping its head/face/body pieces.']
        if force or wear:
            changes.append('Force NPC-only / other-body pieces into the worn record'
                           + (' and mark owned ones worn so they load on' if wear else ''))
            expect += ['Forced pieces are not made for the player body: the game may not draw them.',
                       'Look pieces (an NPC\'s head, hair or skin) are left off and named in Save Garage\'s log; the rest goes on.']
        return apply_patch(
            edit, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves, dry_run=a.dry_run, yes=a.yes,
            wait=a.wait, category='playermodels', summary=changes, evidence='experimental-untested', expect=expect,
        )

    if act == 'glitch-catalog':
        r = looks.glitch_catalogue(refresh=a.refresh, kind=a.kind, query=a.query or '', limit=a.limit)
        lines = [f'{len(r["kits"])} of {r["total"]} mmChar look kits']
        lines += [f'  {x["id"]}  {x.get("k",""):<9} {x.get("c",""):<4} {x.get("n","")}' for x in r['kits']]
        return dict(r, ok=True, lines=lines)

    if act == 'glitch':
        add = [x for x in (a.add or '').split(',') if x.strip()]
        drop = [x for x in (a.drop or '').split(',') if x.strip()]
        edit = looks.build_mmchar_edit(who=a.who, add=add, drop=drop, model=a.model)
        changes = []
        if add:
            changes.append(f'Add {len(add)} raw look kit(s) to {a.who or "lucia"}: {", ".join(add)}')
        if drop:
            changes.append(f'Drop {len(drop)} raw look kit(s) from {a.who or "lucia"}: {", ".join(drop)}')
        if a.model:
            changes.append(f'Swap PlayerPed model hash -> {edit["mmChar"]["model"]} ({a.model})')
        return apply_patch(
            edit, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves, dry_run=a.dry_run, yes=a.yes,
            wait=a.wait, category='playermodels', summary=changes, evidence='experimental-untested',
            expect=['Raw mmChar kit glitches and PlayerPed swaps are experimental and untested on consoles; the game may ignore or revert PlayerPed.'],
        )
    raise Stop(f'Unknown looks action {act}.', code='bad_args')


# ------------------------------------------------------------------ 4. salon
def cmd_salon(a):
    act = a.salon_cmd
    if act == 'inspect':
        mode, src = _open_read_target(a.file, a.cloud)
        with sg.Engine() as e:
            if mode == 'cloud':
                _, slots, saves = sg.xbox_open(e)
                pick = _pick_save(a, slots, saves)
                file = next(x['file'] for x in slots if sg.slot_name(x['file']) == pick)
            else:
                sel, file = sg.open_local(e, src)
            try:
                it = e.get('/api/items?file=' + urllib.parse.quote(file))
                sh = e.get('/api/story-hair?file=' + urllib.parse.quote(file))
            finally:
                if mode == 'local':
                    e.post('/api/local-close', {'selectionId': sel})
        data = {'barber': it.get('barber'), 'tattoos': it.get('tattoos'), 'nails': it.get('nails'), 'storyHair': sh}
        lines = ['Salon state:']
        for ch in (it.get('barber') or {}).get('characters') or []:
            lines.append(f'  Barber ({ch.get("key")}): ' + ', '.join(f'{k}={v.get("name") or v.get("id")}' for k, v in (ch.get('current') or {}).items()))
        lines.append(f'  Story hair styles available: {len(sh.get("styles") or [])}')
        return {'ok': True, 'salon': data, 'lines': lines}

    if act == 'barber':
        edit = looks.build_barber_edit(a.who, style=a.style, colour=a.colour, brows=a.brows, lashes=a.lashes,
                                       beard=a.beard, beard_colour=a.beard_colour, beard_reset=a.beard_reset)
        return apply_patch(edit, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves, dry_run=a.dry_run,
                           yes=a.yes, wait=a.wait, category='salon',
                           summary=[f'Barber update for {a.who}: ' + ', '.join(edit['barber'][a.who].keys())],
                           evidence='experimental-untested',
                           expect=['Replaces current barber style/colour/brows/lashes/beard without leaving duplicate rows.'])

    if act == 'story-hair':
        edit = looks.build_story_hair_edit(style=a.style, colour=a.colour, repair=a.repair)
        return apply_patch(edit, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves, dry_run=a.dry_run,
                           yes=a.yes, wait=a.wait, category='salon',
                           summary=[f'Lucia story hair update: {edit["storyHair"]["lucia"]}'],
                           evidence='tested',
                           expect=['Updates Lucia story hairstyle/colour in look records; --repair clears broken shop hair rows.'])

    if act == 'tattoos':
        add = [x for x in (a.add or '').split(',') if x.strip()]
        rem = [x for x in (a.remove or '').split(',') if x.strip()]
        edit = looks.build_tattoos_edit(a.who, add=add, remove=rem)
        return apply_patch(edit, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves, dry_run=a.dry_run,
                           yes=a.yes, wait=a.wait, category='salon',
                           summary=[f'Tattoos ({a.who}): +{len(add)} / -{len(rem)}'],
                           evidence='tested',
                           expect=['Adds/removes parlour tattoos in both wardrobe inventory and character look records.'])

    if act == 'nails':
        edit = looks.build_nails_edit(a.who, manicure=a.manicure, pedicure=a.pedicure)
        return apply_patch(edit, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves, dry_run=a.dry_run,
                           yes=a.yes, wait=a.wait, category='salon',
                           summary=[f'Nails ({a.who}): {edit["nails"][a.who]}'],
                           evidence='experimental-untested',
                           expect=['Keeps exactly one manicure/pedicure polish (or removes all with "none").'])
    raise Stop(f'Unknown salon action {act}.', code='bad_args')


# ------------------------------------------------------------------ 5. money
def cmd_money(a):
    act = a.money_cmd
    if act == 'inspect':
        mode, src = _open_read_target(a.file, a.cloud)
        with sg.Engine() as e:
            if mode == 'cloud':
                _, slots, saves = sg.xbox_open(e)
                pick = _pick_save(a, slots, saves)
                items = next((x.get('items') for x in e.state().get('slots') or [] if sg.slot_name(x['file']) == pick), [])
            else:
                sel, _ = sg.open_local(e, src)
                try:
                    items = (e.state().get('slots') or [{}])[0].get('items') or []
                finally:
                    e.post('/api/local-close', {'selectionId': sel})
        lines = ['Money accounts in save:']
        for x in items:
            who = 'Lucia' if x.get('inv') == 0 else ('Jason' if x.get('inv') == 1 else f'inv{x.get("inv")}')
            lines.append(f'  {who:<6} {x.get("kind"):<8} value={x.get("value"):>10,}  max={x.get("max"):>10,}'
                         + (f'  maxStacks={x["maxStacks"]:,}' if x.get('maxStacks') else ''))
        return {'ok': True, 'items': items, 'lines': lines}

    if act == 'set':
        inv_want = 0 if (a.who or 'lucia').lower() == 'lucia' else 1
        kind_want = (a.kind or 'bank').lower()
        val_raw = a.value
        if kind_want == 'stash':
            # up to 1.65.0 the engine spread a stash edit over the mailbox boxes, which ate payouts waiting there
            sg.needs('1.66.0', 'Editing the bed stash without touching uncollected mailbox cash')

        def build(e, file, st):
            sl = next((x for x in st.get('slots') or [] if x.get('file') == file), None) or {}
            row = next((x for x in sl.get('items') or [] if x.get('inv') == inv_want and x.get('kind') == kind_want), None)
            if not row:
                raise Stop(f'No {kind_want} entry for {a.who} in this save.', code='not_offered')
            if str(val_raw).lower() == 'max':
                new_val = row.get('maxStacks') if (kind_want == 'bank' and a.stacks and row.get('maxStacks')) else row.get('max')
            else:
                try:
                    new_val = int(val_raw)
                except ValueError:
                    raise Stop(f'Money value must be an integer or "max" (got {val_raw!r}).', code='bad_args')
            ch = {'inv': row['inv'], 'idx': row['idx'], 'value': row['value'], 'newValue': new_val}
            if a.stacks:
                ch['stacks'] = True
            if a.repair:
                ch['repair'] = True
            return {'money': [ch]}

        return apply_patch(
            build, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves, dry_run=a.dry_run, yes=a.yes,
            wait=a.wait, category='gear',
            summary=[f'Set {a.who} {kind_want} -> {val_raw}' + (' (with stacks)' if a.stacks else '')],
            evidence='experimental-untested' if kind_want == 'stash' else 'tested',
            expect=['Updates inventory money + stats mirrors in step; values above game cap clamp cleanly to Save Garage limits.'],
        )
    raise Stop(f'Unknown money action {act}.', code='bad_args')


# ------------------------------------------------------------------ 6. world & teleport
def cmd_world(a):
    act = a.world_cmd
    if act == 'inspect':
        mode, src = _open_read_target(a.file, a.cloud)
        with sg.Engine() as e:
            if mode == 'cloud':
                _, slots, saves = sg.xbox_open(e)
                pick = _pick_save(a, slots, saves)
                file = next(x['file'] for x in slots if sg.slot_name(x['file']) == pick)
            else:
                sel, file = sg.open_local(e, src)
            try:
                w = e.get('/api/world?file=' + urllib.parse.quote(file))
            finally:
                if mode == 'local':
                    e.post('/api/local-close', {'selectionId': sel})
        clk = w.get('clock') or {}
        lines = [
            f'World: time={clk.get("hour")}:{clk.get("minute"):02d} health={w.get("health")}/{w.get("healthMax")} armour={w.get("armour")}/{w.get("armourMax")}',
            f'  Fog known cells: {(w.get("fog") or {}).get("knownCells")} / {(w.get("fog") or {}).get("cells")}',
            f'  Radio locked music: {(w.get("radio") or {}).get("lockedMusic")}, News unread: {(w.get("news") or {}).get("unread")}',
        ]
        return {'ok': True, 'world': w, 'lines': lines}

    if act == 'set':
        raw_world = _json_arg(getattr(a, 'json_payload', None), getattr(a, 'patch_file', None), 'world JSON') or {}
        if not isinstance(raw_world, dict):
            raise Stop('The world JSON must be an object.', fix='{"health": 250}', code='bad_args')
        w = dict(raw_world)
        if getattr(a, 'time', None):
            clock = re.fullmatch(r'(\d{1,2}):(\d{2})', a.time.strip())
            if not clock or int(clock[1]) > 23 or int(clock[2]) > 59:
                raise Stop(f'--time takes a 24-hour clock time, not {a.time!r}.', fix='--time 18:30', code='bad_args')
            w['time'] = {'hour': int(clock[1]), 'minute': int(clock[2])}
        if getattr(a, 'health', None) is not None:
            w['health'] = 250.0 if str(a.health).lower() == 'full' else float(a.health)     # its page's Fill: 250, not 'full'
        if getattr(a, 'armour', None) is not None:
            if str(a.armour).lower() != 'full':
                raise Stop('Save Garage can only fill armour, not set a value.', fix='Use --armour full.', code='bad_args')
            w['armour'] = 'full'
        if getattr(a, 'fog', None):
            w['fog'] = 'known' if a.fog == 'all' else {'leave': a.fog}
        if getattr(a, 'radio', None):
            w['radio'] = {'unlock': a.radio, 'vault': True}
        if getattr(a, 'read_news', False):
            w['news'] = {'read': 'all'}
        if getattr(a, 'relationship', None) is not None:
            w['relationship'] = int(a.relationship)
        who = (getattr(a, 'who', None) or 'lucia').lower()
        lvl = {}
        for k, attr in (('muscle', 'strength'), ('cardio', 'cardio'), ('focus', 'focus'), ('weight', 'weight')):
            v = getattr(a, attr, None)
            if v is not None:
                lvl[k] = int(v)
        if getattr(a, 'repair_body', None) is not None:
            lvl['body'] = int(a.repair_body)
        if lvl:
            w.setdefault('levels', {})[who] = lvl
        pl = {}
        if getattr(a, 'meter_full', False):
            pl['meter'] = 'full'
        if getattr(a, 'skills', None) is not None:
            pl['skills'] = int(a.skills)
        if getattr(a, 'vest', False):
            pl['vest'] = True
        if pl:
            w[who] = pl
        if not w:
            raise Stop('Specify at least one world/physique flag or --json.', code='bad_args')
        return apply_patch(
            {'world': w}, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves, dry_run=a.dry_run,
            yes=a.yes, wait=a.wait, category='world',
            summary=[f'World update keys: {", ".join(sorted(w))}'],
            evidence='tested',
            expect=['Note: setting strength to character max pins weight to 0 so gym progression does not lock.'],
        )
    raise Stop(f'Unknown world action {act}.', code='bad_args')


def cmd_teleport(a):
    act = a.tp_cmd
    if act == 'list':
        td = sg.teleport_spots()
        spots = td['spots']
        if a.area:
            spots = [s for s in spots if a.area.lower() in s['area'].lower()]
        if a.query:
            q = a.query.lower()
            spots = [s for s in spots if q in f'{s["id"]} {s["name"]} {s["area"]}'.lower()]
        spots = spots[:a.limit]
        lines = [f'{len(spots)} teleport spots']
        for s in spots:
            lines.append(f'  {s["id"]:<18} [{s["area"]:<15}] {s["name"]}  ({s["x"]:.1f}, {s["y"]:.1f}, {s["z"]:.1f})')
        return {'ok': True, 'count': len(spots), 'areas': td['areas'], 'spots': spots, 'lines': lines}

    if act == 'ground':
        level = a.level or 'street'
        with sg.Engine() as e:
            r = e.get(f'/api/teleport/ground?x={a.x}&y={a.y}&level={urllib.parse.quote(level)}')
        return {'ok': True, 'ground': r, 'lines': [f'Ground at ({a.x}, {a.y}, {level}): {r}']}

    if act == 'go':
        if a.spot:
            tp = {'spot': a.spot}
            desc = f'Teleport to spot "{a.spot}"'
        elif a.x is not None and a.y is not None:
            if a.z is not None:
                tp = {'custom': {'x': float(a.x), 'y': float(a.y), 'z': float(a.z)}}
                desc = f'Teleport to custom ({a.x}, {a.y}, {a.z})'
            else:
                tp = {'marker': {'x': float(a.x), 'y': float(a.y), **({'upper': True} if a.level == 'upper' else {})}}
                desc = f'Teleport to marker ({a.x}, {a.y})'
        else:
            raise Stop('Pass --spot <id> or --x <num> --y <num> [--z <num>].', code='bad_args')
        return apply_patch(
            {'world': {'teleport': tp}}, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves,
            dry_run=a.dry_run, yes=a.yes, wait=a.wait, category='world', summary=[desc],
            evidence='experimental-untested',
            expect=['Updates both PlayerPed and ScriptInitialSpawn positions; only affects the character the save was saved as.'],
        )
    raise Stop(f'Unknown teleport action {act}.', code='bad_args')


# ------------------------------------------------------------------ 7. weapons & items
def cmd_weapons(a):
    act = a.weap_cmd
    if act == 'inspect':
        mode, src = _open_read_target(a.file, a.cloud)
        with sg.Engine() as e:
            if mode == 'cloud':
                _, slots, saves = sg.xbox_open(e)
                pick = _pick_save(a, slots, saves)
                file = next(x['file'] for x in slots if sg.slot_name(x['file']) == pick)
            else:
                sel, file = sg.open_local(e, src)
            try:
                sl = e.get('/api/slot?file=' + urllib.parse.quote(file))
                it = e.get('/api/items?file=' + urllib.parse.quote(file))
            finally:
                if mode == 'local':
                    e.post('/api/local-close', {'selectionId': sel})
        lines = [f'Weapons ({len(sl.get("weapons") or [])} held):']
        for w in (sl.get('weapons') or [])[:30]:
            lines.append(f'  {w}')
        return {'ok': True, 'weapons': sl.get('weapons'), 'guns': sl.get('guns'), 'gunGear': it.get('gunGear'),
                'ammo': sl.get('ammo'), 'lines': lines}

    if act == 'add':
        who = (a.who or 'lucia').lower()
        edit = {}
        summary = []
        if a.guns:
            picks = 'all' if a.guns == 'all' else [x.strip().lower() for x in a.guns.split(',') if x.strip()]
            edit['guns'] = {who: picks}
            summary.append(f'Add guns ({who}): {picks}')
        if a.fix_variants:
            edit['fixVariants'] = True
            summary.append('Unlock owned weapon variants (fixVariants=true)')
        if a.consumables:
            picks = 'all' if a.consumables == 'all' else [x.strip().lower() for x in a.consumables.split(',') if x.strip()]
            edit['consumables'] = {who: picks}
            summary.append(f'Refill consumables ({who}): {picks}')
        if a.missing_ammo:
            picks = 'all' if a.missing_ammo == 'all' else [x.strip().lower() for x in a.missing_ammo.split(',') if x.strip()]
            edit['missingAmmo'] = {who: picks}
            summary.append(f'Add missing ordinary ammo ({who}): {picks}')
        if a.max_ammo:
            def build_ammo(e, file, st):
                sl = next((x for x in st.get('slots') or [] if x.get('file') == file), None) or {}
                ammo_ops = [{'inv': x['inv'], 'idx': x['idx'], 'value': x['value'], 'newValue': x['max']}
                            for x in sl.get('ammo') or [] if x.get('value', 0) < x.get('max', 0)]
                res = dict(edit)
                if ammo_ops:
                    res['ammo'] = ammo_ops
                return res
            summary.append('Max all existing ammo rows')
            payload = build_ammo
        else:
            if not edit:
                raise Stop('Specify --guns, --fix-variants, --consumables, --missing-ammo, or --max-ammo.', code='bad_args')
            payload = edit
        return apply_patch(
            payload, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves, dry_run=a.dry_run, yes=a.yes,
            wait=a.wait, category='gear', summary=summary, evidence='tested',
            expect=['Guns and ammo update inventory + compendium cleanly; already-owned guns are skipped.'],
        )

    if act == 'gear':
        body = _json_arg(a.json_payload, a.patch_file, 'gunGear JSON')
        if not body:
            raise Stop('Pass --json \'{"reset":[{"owner":"lucia","gun":"<hex>"}]}\' or --patch-file.', code='bad_args')
        return apply_patch(
            {'gunGear': body}, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves, dry_run=a.dry_run,
            yes=a.yes, wait=a.wait, category='gear', summary=['Update weapon attachments / gunGear'],
            evidence='experimental-untested',
            expect=['Modifies or resets weapon attachment rows under owned guns.'],
        )
    raise Stop(f'Unknown weapons action {act}.', code='bad_args')


def _items_catalog_cached(refresh=False):
    home = sg.find_home()
    ver = re.sub(r'[^0-9A-Za-z.]+', '_', str(sg.version(home) or 'unknown'))
    path = workspace() / 'cache' / f'items-catalog-{ver}.json'
    if path.is_file() and not refresh:
        return load_json(path)
    with sg.Engine(home) as e:
        raw = e.get('/api/items/catalog')
    write_json(path, raw)
    return raw


def cmd_items(a):
    act = a.items_cmd
    if act == 'search':
        cat = _items_catalog_cached(refresh=a.refresh)
        words = [w for w in re.split(r'\W+', (a.query or '').lower()) if w]
        kind_f = a.kind.lower() if a.kind else None
        who_f = {'lucia': 'L', 'jason': 'J'}.get((a.who or '').lower())
        out = []
        for x in cat.get('items') or []:
            if kind_f and (x.get('k') or '').lower() != kind_f:
                continue
            if who_f and who_f not in (x.get('c') or ''):
                continue
            if words:
                hay = f'{x.get("id", "")} {x.get("t", "")} {x.get("k", "")} {x.get("cat", "")}'.lower()
                if not all(w in hay for w in words):
                    continue
            out.append(x)
            if len(out) >= a.limit:
                break
        lines = [f'{len(out)} matching items (from {len(cat.get("items") or [])} total)']
        lines += [f'  {x["id"]}  {x.get("k",""):<11} {x.get("c",""):<3} {x.get("t","")}' for x in out]
        return {'ok': True, 'count': len(out), 'items': out, 'lines': lines}

    if act == 'code':
        with sg.Engine() as e:
            r = e.get('/api/item-code?code=' + urllib.parse.quote(a.code))
        return {'ok': True, 'lookup': r, 'lines': [json.dumps(r, indent=2)]}

    if act == 'add':
        who = (a.who or 'lucia').lower()
        adds = [{'owner': who, 'item': x.strip().lower(), **({'gun': a.gun.strip().lower()} if a.gun else {})}
                for x in a.ids.split(',') if x.strip()]
        return apply_patch({'items': {'add': adds}}, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves,
                           dry_run=a.dry_run, yes=a.yes, wait=a.wait, category='gear',
                           summary=[f'Add {len(adds)} item(s) to {who}'], evidence='tested',
                           expect=['Adds items directly to the character inventory; duplicates already owned are skipped.'])

    if act == 'remove-clothing':
        who = (a.who or 'lucia').lower()
        if a.all:
            ch = {'all': [who]}
        elif a.worn_fix:
            ch = {'wornFix': [who]}
        elif a.ids:
            ch = {'remove': [{'owner': who, 'item': x.strip().lower()} for x in a.ids.split(',') if x.strip()]}
        else:
            raise Stop('Specify --ids <hex,...>, --all, or --worn-fix.', code='bad_args')
        return apply_patch({'removeClothing': ch}, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves,
                           dry_run=a.dry_run, yes=a.yes, wait=a.wait, category='gear',
                           summary=[f'Remove clothing rows ({who}): {ch}'], evidence='experimental-untested',
                           expect=['Keeps story-given, currently worn, and saved-outfit pieces safe automatically.'])

    if act == 'remove-cosmetics':
        who = (a.who or 'lucia').lower()
        return apply_patch({'removeItems': {'who': [who]}}, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves,
                           dry_run=a.dry_run, yes=a.yes, wait=a.wait, category='gear',
                           summary=[f'Remove shop-breaking bulk cosmetics ({who})'], evidence='tested',
                           expect=['Restores barber, makeup, and tattoo shop usability.'])

    if act == 'equip':
        who = (a.who or 'lucia').lower()
        edit = {'equip': {who: {'item': a.id.strip().lower(), 'worn': not a.unequip}}}
        return apply_patch(edit, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves, dry_run=a.dry_run,
                           yes=a.yes, wait=a.wait, category='gear',
                           summary=[f'{"Unequip" if a.unequip else "Equip"} {a.id} on {who}'],
                           evidence='experimental-untested',
                           expect=['Updates EquippedFlags + active outfit kit if supported for that slot.'])

    if act == 'repair':
        chars = ['lucia', 'jason'] if a.who == 'both' else [a.who or 'lucia']
        return apply_patch({'fixInventory': {'characters': chars}}, file_path=a.file, out_path=a.out, cloud=a.cloud,
                           saves=a.saves, dry_run=a.dry_run, yes=a.yes, wait=a.wait, category='gear',
                           summary=[f'Repair inventory layout for {", ".join(chars)}'], evidence='experimental-untested',
                           expect=['Repairs damaged inventory column structure before other writes.'])
    raise Stop(f'Unknown items action {act}.', code='bad_args')


# ------------------------------------------------------------------ 8. garage
def cmd_garage(a):
    act = a.garage_cmd
    if act in ('mods', 'partswap', 'presets'):
        ep = {'mods': '/api/garage/mods', 'partswap': '/api/garage/partswap', 'presets': '/api/garage/buildpresets'}[act]
        with sg.Engine() as e:
            r = e.get(ep + (f'?model={urllib.parse.quote(a.model)}' if getattr(a, 'model', None) and act == 'partswap' else ''))
        return {'ok': True, 'data': r, 'lines': [f'{act}: keys={list(r.keys()) if isinstance(r, dict) else type(r).__name__}']}

    if act == 'inspect':
        mode, src = _open_read_target(a.file, a.cloud)
        with sg.Engine() as e:
            if mode == 'cloud':
                _, slots, saves = sg.xbox_open(e)
                pick = _pick_save(a, slots, saves)
                file = next(x['file'] for x in slots if sg.slot_name(x['file']) == pick)
            else:
                sel, file = sg.open_local(e, src)
            try:
                gr = e.get('/api/garage?file=' + urllib.parse.quote(file))
            finally:
                if mode == 'local':
                    e.post('/api/local-close', {'selectionId': sel})
        lines = [f'Garage: {len(gr.get("vehicles") or [])} vehicles, {len(gr.get("spots") or [])} spots, {len(gr.get("properties") or [])} properties']
        for v in (gr.get('vehicles') or [])[:25]:
            lines.append(f'  {v.get("key")}  {v.get("name") or v.get("modelName")}  spot={v.get("spotName") or v.get("spot")}  plate={v.get("plate")}')
        return {'ok': True, 'garage': gr, 'lines': lines}

    if act == 'share':
        mode, src = _open_read_target(a.file, a.cloud)
        keys = [x.strip() for x in a.keys.split(',') if x.strip()]
        with sg.Engine() as e:
            if mode == 'cloud':
                _, slots, saves = sg.xbox_open(e)
                pick = _pick_save(a, slots, saves)
                file = next(x['file'] for x in slots if sg.slot_name(x['file']) == pick)
            else:
                sel, file = sg.open_local(e, src)
            try:
                r = e.post('/api/garage/share', {'file': file, 'keys': keys})
            finally:
                if mode == 'local':
                    e.post('/api/local-close', {'selectionId': sel})
        return {'ok': True, 'share': r, 'lines': [json.dumps(r, indent=2)]}

    if act == 'import':
        body = {'code': a.code} if a.code else {'file': _json_arg(None, a.import_file, 'sgvehicle.json')}
        with sg.Engine() as e:
            r = e.post('/api/garage/import', body)
        return {'ok': True, 'import': r, 'lines': [json.dumps(r, indent=2)]}

    if act == 'edit':
        body = _json_arg(a.json_payload, a.patch_file, 'garage edit JSON')
        if not body:
            raise Stop('Pass --json <garage edit object> or --patch-file.', code='bad_args')
        return apply_patch({'garage': body}, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves,
                           dry_run=a.dry_run, yes=a.yes, wait=a.wait, category='garage',
                           summary=[f'Garage edit keys: {", ".join(sorted(body))}'],
                           evidence='experimental-confirmed',
                           expect=['Applies vehicles, upgrades, plates, mods, sirens, or property changes through Save Garage checks.'])
    raise Stop(f'Unknown garage action {act}.', code='bad_args')


# ------------------------------------------------------------------ 9. completion & trophies
def cmd_completion(a):
    act = a.comp_cmd
    if act in ('inspect', 'export'):
        mode, src = _open_read_target(a.file, a.cloud)
        with sg.Engine() as e:
            if mode == 'cloud':
                _, slots, saves = sg.xbox_open(e)
                pick = _pick_save(a, slots, saves)
                file = next(x['file'] for x in slots if sg.slot_name(x['file']) == pick)
            else:
                sel, file = sg.open_local(e, src)
            try:
                if act == 'export':
                    fmt = a.format or 'json'
                    data = e.get(f'/api/progress-export?file={urllib.parse.quote(file)}&format={fmt}')
                    return {'ok': True, 'format': fmt, 'export': data if isinstance(data, (dict, list)) else data.decode('utf-8', 'replace'),
                            'lines': [f'Exported completion ({fmt})']}
                comp = e.get('/api/completion?file=' + urllib.parse.quote(file))
                trop = e.get('/api/trophies?file=' + urllib.parse.quote(file))
            finally:
                if mode == 'local':
                    e.post('/api/local-close', {'selectionId': sel})
        cl = comp.get('checklist') or {}
        st = comp.get('stunts') or {}
        ov = trop.get('overall') or {}
        aw = trop.get('awards') or {}
        poss = len(cl['possible']) if isinstance(cl.get('possible'), list) else cl.get('possible')
        lines = [
            f'Completion: checklist={cl.get("complete")}/{poss}, stunts={st.get("pct")}%',
            f'Trophies: overall={ov.get("stored")}%, awards={aw.get("done")}/{aw.get("of")}',
        ]
        return {'ok': True, 'completion': comp, 'trophies': trop, 'lines': lines}

    if act == 'apply':
        comp = _json_arg(a.json_payload, a.patch_file, 'completion JSON') or {}
        if a.cheats:
            comp['cheats'] = {'cheats': 'all' if a.cheats == 'all' else [x.strip() for x in a.cheats.split(',') if x.strip()]}
        if a.awards:
            comp['awards'] = {'awards': 'all' if a.awards == 'all' else [x.strip() for x in a.awards.split(',') if x.strip()]}
        if not comp:
            raise Stop('Pass --cheats, --awards, --json, or --patch-file.', code='bad_args')
        return apply_patch({'completion': comp}, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves,
                           dry_run=a.dry_run, yes=a.yes, wait=a.wait, category='power',
                           summary=[f'Completion update keys: {", ".join(sorted(comp))}'],
                           evidence='tested',
                           expect=['Marks requested completion/cheat/award trackers complete in-save so the game recognizes them on load.'])
    raise Stop(f'Unknown completion action {act}.', code='bad_args')


# ------------------------------------------------------------------ 10. raw, atomic patch, api passthrough
def cmd_raw(a):
    act = a.raw_cmd
    if act == 'browse':
        mode, src = _open_read_target(a.file, a.cloud)
        with sg.Engine() as e:
            if mode == 'cloud':
                _, slots, saves = sg.xbox_open(e)
                pick = _pick_save(a, slots, saves)
                file = next(x['file'] for x in slots if sg.slot_name(x['file']) == pick)
            else:
                sel, file = sg.open_local(e, src)
            try:
                q = f'/api/savedata?file={urllib.parse.quote(file)}'
                if a.section:
                    q += f'&section={urllib.parse.quote(a.section)}&path={urllib.parse.quote(a.path or "[]")}'
                r = e.get(q)
            finally:
                if mode == 'local':
                    e.post('/api/local-close', {'selectionId': sel})
        return {'ok': True, 'savedata': r, 'lines': [json.dumps(r, indent=2)[:4000]]}

    if act == 'patch':
        ops = _json_arg(a.json_payload, a.patch_file, 'raw ops JSON array')
        if not isinstance(ops, list):
            raise Stop('Raw patch expects a JSON array of Save Garage savebrowse operations.', code='bad_args')
        return apply_patch({'raw': ops}, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves,
                           dry_run=a.dry_run, yes=a.yes, wait=a.wait, category='power',
                           summary=[f'Raw savebrowse patch ({len(ops)} op(s))'],
                           evidence='experimental-untested',
                           expect=['Direct JSON path edit through Save Garage savebrowse.apply.'])
    raise Stop(f'Unknown raw action {act}.', code='bad_args')


def cmd_patch(a):
    body = _json_arg(a.json_payload, a.patch_file, 'composite /api/patch JSON')
    if not isinstance(body, dict) or not body:
        raise Stop('Pass --json \'{...}\' or --patch-file <file.json> with at least one Save Garage patch key.', code='bad_args')
    return apply_patch(body, file_path=a.file, out_path=a.out, cloud=a.cloud, saves=a.saves,
                       dry_run=a.dry_run, yes=a.yes, wait=a.wait, category='power',
                       summary=[f'Composite atomic patch keys: {", ".join(sorted(body))}'],
                       evidence='experimental-untested',
                       expect=['Applies all sections atomically in Save Garage\'s validated order in one save write.'])


def cmd_api(a):
    method = (a.method or 'GET').upper()
    body = _json_arg(a.json_payload, a.patch_file, 'API JSON body')
    with sg.Engine() as e:
        sel = None
        if a.file:
            sel, slot_file = sg.open_local(e, Path(a.file))
            if '{file}' in a.path:
                path = a.path.replace('{file}', urllib.parse.quote(slot_file))
            else:
                path = a.path
            if isinstance(body, dict) and 'selectionId' not in body and method == 'POST':
                body = dict(body, selectionId=sel)
                if 'file' not in body and 'slot' not in body:
                    body['file'] = slot_file
        else:
            path = a.path
        try:
            r = e.request(method, path, body=body)
        finally:
            if sel:
                try:
                    e.post('/api/local-close', {'selectionId': sel})
                except Stop:
                    pass
    out = r if isinstance(r, (dict, list)) else {'bytes': len(r)}
    return {'ok': True, 'method': method, 'path': path, 'response': out, 'lines': [json.dumps(out, indent=2)[:4000]]}
