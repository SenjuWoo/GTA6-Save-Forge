"""The forge's outfit & wardrobe commands. Each takes parsed arguments and returns a dict: 'lines' for people, the rest for agents."""
import os
import sys
import time
from pathlib import Path

from .core import Stop, load_json, say, workspace, write_json
from . import catalog, presets, sg

# ------------------------------------------------------------------ settings (workspace/settings.json)
DEFAULT_SETTINGS = {'default_preset': presets.DEFAULT, 'avoid': [], 'views': ['front', 'back'], 'open_previews': True}


def settings():
    p = workspace() / 'settings.json'
    s = dict(DEFAULT_SETTINGS)
    if p.is_file():
        try:
            s.update(load_json(p))
        except (OSError, ValueError):
            pass
    return s


def save_settings(s):
    write_json(workspace() / 'settings.json', s)


def interactive():
    return sys.stdin is not None and sys.stdin.isatty() and sys.stdout.isatty()


def open_file(path):
    if os.name == 'nt' and settings().get('open_previews', True) and interactive():
        try:
            os.startfile(str(path))                       # the default picture viewer
        except OSError:
            pass


def preset_arg(a):
    return getattr(a, 'preset', None) or settings()['default_preset']


def pick_outfits(p, only):
    """Outfits of preset p, or only the 1-based numbers in only ("1,3,7")."""
    outs = p['outfits']
    if not only:
        return outs
    try:
        nums = [int(x) for x in str(only).replace(' ', '').split(',') if x]
    except ValueError:
        raise Stop(f'--only takes outfit numbers like 1,3,7 (got {only}).', code='bad_args')
    bad = [n for n in nums if not 1 <= n <= len(outs)]
    if bad:
        raise Stop(f'--only {only}: the preset has outfits 1 to {len(outs)}.', code='bad_args')
    return [outs[n - 1] for n in nums]


def piece_names(o, items=None):
    names = o.get('pieces') or {}
    by = {x['id']: x['name'] for x in items or []}
    return [names.get(g) or by.get(g) or g for g, _ in o['kits']]


# ------------------------------------------------------------------ plan one save
def plan_save(c, outs, lim, who='lucia', layer=False, allow_untested=False):
    """-> (edit or None, notes, used): outfitEditor edit putting outfits into character's listed slots in order."""
    who = (who or 'lucia').lower()
    order_key = 'jason_display_order' if who == 'jason' else 'lucia_display_order'
    order = (lim.get(order_key) or lim['lucia_display_order'])['slots']
    worn = (c.get('current') or {}).get('slot')
    labels = {x['hash'] for x in c.get('labels') or []}
    notes, slots, edit = [], [s for s in c['slots'] if s.get('listed')], {}
    free = sorted((s for s in slots if s['slot'] != worn), key=lambda s: order.index(s['slot']) if s['slot'] in order else 99)
    if len(free) < len(slots):
        notes.append(f'{who.title()} is wearing one of their saved outfits, so that slot is left alone: change into another outfit '
                     'in game and run this again to fill it')
    if len(outs) > len(free):
        notes.append(f'only {len(free)} free slots: the last {len(outs) - len(free)} outfit(s) are left out')
    used = {}
    for s, o in zip(free, outs):
        label = o.get('label', presets.GENERIC_LABEL)
        if label not in labels:
            label = presets.GENERIC_LABEL
        flag = o.get('flag', 0)
        if flag not in (0, s.get('flag')):
            flag = 0
        kits = [list(k) for k in o['kits']]
        have = [[k['id'], k['state']] for k in s.get('kits') or []]
        used[s['slot']] = o
        if have == kits and s.get('label') == label and s.get('flag') == flag:
            continue
        edit[s['slot']] = {'kits': kits, 'label': label, 'flag': flag, 'allowUnwritten': True}
    if not edit:
        return None, notes + ['already has this set'], used
    ack = any(used[k].get('acknowledgeState') for k in edit)
    entry = {'slots': edit, 'acknowledgeUnverified': ack}
    if allow_untested:
        entry['allowUntested'] = True                 # 1.51.0: a piece with no known way of wearing goes on in a guess
    out = {who: entry}
    if layer or any(used[k].get('layered') for k in edit):
        out['allowSlotClash'] = True                  # 1.64.0: two pieces may share one spot (fishnets under a thong)
    return out, notes, used


def check_and_trim(e, file, edit, used, notes, who='lucia'):
    """Ask Save Garage to check the edit. A refused garment drops only the outfit(s) holding it, then checks again."""
    who = (who or 'lucia').lower()
    while edit and edit[who]['slots']:
        r = e.post('/api/outfit-editor/check', {'file': file, 'edit': edit})
        if not r.get('refused'):
            return edit
        bad = r.get('detail')
        hit = [sl for sl, v in edit[who]['slots'].items() if bad and any(k[0] == bad for k in v['kits'])]
        if not hit:
            fix = ('Two pieces share one spot: add --layer (experimental, Save Garage 1.64.0) to keep both, or take one out.'
                   if r['refused'] == 'slot_clash' else '')
            raise Stop(f'Save Garage refused the edit: {r["refused"]} {r.get("field") or ""} {bad or ""}'.strip(),
                       fix=fix, code=r['refused'])
        for sl in hit:
            notes.append(f'left out "{used[sl].get("name")}": Save Garage refused {bad} ({r["refused"]})')
            del edit[who]['slots'][sl]
    return None


# ------------------------------------------------------------------ install (Xbox cloud)
def cmd_install(a):
    p, path = presets.load(preset_arg(a))
    who = (getattr(a, 'who', None) or p.get('character') or 'lucia').lower()
    outs = pick_outfits(p, a.only)
    lim = catalog.limits()
    lines = [f'Installing "{p.get("name")}" ({len(outs)} {who.title()} outfits) into saved outfits:']
    lines += [f'  {i:2}. {o.get("name", "Outfit")}' for i, o in enumerate(outs, 1)]
    for ln in lines:
        say(ln)
    say('\nClose GTA VI on the Xbox (fully quit, not Quick Resume) before going on.')
    confirm = a.yes or (not a.dry_run and interactive())
    if not a.dry_run and not a.yes and not interactive():
        a.dry_run = True
        lines.append('No terminal to confirm in and no --yes: ran as a dry run.')
    results = []
    for attempt in (1, 2):
        try:
            results = _install_once(a, outs, lim, results, confirm, who=who)
            break
        except Stop as s:
            if s.code == 'xbox_cloud_changed' and attempt == 1:
                say('The cloud saves changed while this ran (the game saved?). Downloading them again and redoing it...')
                results = []
                continue
            raise
    lines.append('')
    for r in results:
        lines.append(f'{r["save"]}: {r["result"]}')
        lines += [f'    - {n}' for n in r['notes'] if n != 'already has this set']
    sent = [r['sent'] for r in results if r.get('sent')]
    if a.dry_run:
        lines.append('\nDry run: nothing was written or sent.')
    elif sent:
        lines += [f'\nDone: {", ".join(sent)} sent and verified in the Xbox cloud.',
                  'On the Xbox: load the save, then Wardrobe > Saved Outfits.',
                  'If a helmet or mask comes off: put the outfit in a car trunk and change from the trunk.']
    elif not any(r.get('cancelled') for r in results):
        lines.append('\nNothing to send: every save already has this set.')
    return {'ok': True, 'character': who, 'preset': str(path), 'dryRun': a.dry_run, 'saves': results, 'sent': sent, 'lines': lines}


def _install_once(a, outs, lim, results, confirm, who='lucia'):
    results = []
    with sg.Engine() as e:
        sel, slots, saves = sg.xbox_open(e)
        want = sg.resolve_saves(a.saves, slots, saves)
        newest = max(saves, key=lambda k: str(saves[k].get('savedAt')), default=None)
        changed = []
        for sl in slots:
            file, name = sl['file'], sg.slot_name(sl['file'])
            if want and name not in want:
                continue
            info = saves.get(name, {})
            title = f'{name} ({info.get("title", "?")}, saved {str(info.get("savedAt", "?"))[:16]})'
            try:
                c = sg.character_outfits(e, file, who=who)
            except Stop as s:
                results.append({'save': title, 'result': f'skipped: {s}', 'notes': []})
                continue
            if name == newest:
                catalog.save_snapshot(catalog.snapshot(c, name, who=who), who=who)
            edit, notes, used = plan_save(c, outs, lim, who=who, layer=bool(getattr(a, 'layer', False)),
                                          allow_untested=bool(getattr(a, 'allow_untested', False)))
            if edit and edit.get('allowSlotClash'):
                sg.needs('1.64.0', 'Two pieces on one spot (--layer)')
                notes.append('two pieces share one spot (experimental): the game may hide that outfit on a console')
            if edit:
                edit = check_and_trim(e, file, edit, used, notes, who=who)
            if not edit:
                results.append({'save': title, 'result': 'no change', 'notes': notes})
                continue
            n = len(edit[who]['slots'])
            if not a.dry_run:
                e.job('/api/patch', {'slot': file, 'selectionId': sel, 'outfitEditor': edit}, f'Writing {name}')
                changed.append(name)
            results.append({'save': title, 'result': f'{n} outfit slot(s) {"would change" if a.dry_run else "written"}',
                            'notes': notes, 'slots': list(edit[who]['slots']), 'name': name})
        if a.dry_run or not changed:
            return results
        if not a.yes:
            for r in results:
                say(f'{r["save"]}: {r["result"]}')
            ans = input(f'\nSend {len(changed)} save(s) back to the Xbox cloud now? [Y/n] ').strip().lower()
            if ans not in ('', 'y', 'yes'):
                e.post('/api/restore', {'selectionId': sel})
                for r in results:
                    r['cancelled'] = True
                results.append({'save': 'all', 'result': 'not sent; nothing changed in the cloud', 'notes': [], 'cancelled': True})
                return results
        say('Sending to the Xbox cloud...')
        sg.upload(e, a.wait)
        t = (e.state().get('xboxCloud') or {}).get('transfer') or {}
        if t.get('status') != 'verified':
            raise Stop(f'The send did not verify (status {t.get("status")}).', fix='Run "gta6forge restore" if the saves look wrong.',
                       code='send_unverified')
        for r in results:
            if r.get('name') in changed:
                r['sent'] = r['name']
    return results


def cmd_restore(a):
    with sg.Engine() as e:
        if not (e.state().get('xboxCloud') or {}).get('canRestore'):
            say('Signing in to check the last send...')
            e.job('/api/xbox-cloud/signin', {}, 'Xbox sign-in')
            e.job('/api/xbox-cloud/confirm', {'titleId': sg.GTA6_TITLE}, 'Connecting to GTA VI cloud saves')
        if not (e.state().get('xboxCloud') or {}).get('canRestore'):
            raise Stop('Save Garage has no send to undo (its backup of the last send is missing or was already restored).',
                       code='nothing_to_restore')
        if not a.yes:
            if not interactive():
                raise Stop('Restoring needs a yes.', fix='Run "gta6forge restore --yes".', code='needs_yes')
            if input('Put the cloud saves back as they were before the last send? [y/N] ').strip().lower() not in ('y', 'yes'):
                return {'ok': False, 'cancelled': True, 'lines': ['Cancelled.']}
        e.job('/api/xbox-cloud/restore', {'confirmed': True}, 'Restore')
    return {'ok': True, 'lines': ['Restored the cloud saves from before the last send.']}


def cmd_capture(a):
    who = (getattr(a, 'who', None) or 'lucia').lower()
    with sg.Engine() as e:
        sel, slots, saves = sg.xbox_open(e)
        if a.save:
            pick = sorted(sg.resolve_saves(a.save, slots, saves))[0]
        else:
            pick = max(saves, key=lambda k: str(saves[k].get('savedAt')), default=None)
        sl = next((x for x in slots if sg.slot_name(x['file']) == pick), None)
        if not sl:
            raise Stop(f'No cloud save {pick}.', fix=f'Saves: {", ".join(sg.save_label(n, saves) for n in saves)}', code='no_save')
        c = sg.character_outfits(e, sl['file'], who=who)
        catalog.save_snapshot(catalog.snapshot(c, pick, who=who), who=who)
    outs = []
    for s in c['slots']:
        if not s.get('listed') or s.get('empty'):
            continue
        outs.append({'name': s.get('labelName') or 'Outfit', 'label': s.get('label') or presets.GENERIC_LABEL, 'flag': 0,
                     'kits': [[k['id'], k['state']] for k in s['kits']],
                     'pieces': {k['id']: (k.get('label') or k.get('name') or '?')[:100] for k in s['kits']}})
    if not outs:
        raise Stop(f'{pick} has no saved outfits for {who.title()}.', code='no_outfits')
    p = presets.new(a.name or f'Captured {who} from {pick}', 'Outfits in wardrobe order.', character=who)
    p['outfits'] = outs[:10]
    path = presets.save_user(p)
    return {'ok': True, 'character': who, 'preset': str(path), 'outfits': len(p['outfits']),
            'lines': [f'Wrote {len(p["outfits"])} {who.title()} outfits from {sg.save_label(pick, saves)} to {path}']}


def cmd_saves(a):
    """List the Xbox cloud saves the way the game shows them: in-game name, slot, progress and save time."""
    with sg.Engine() as e:
        sel, slots, saves = sg.xbox_open(e)
    rows = []
    for sl in slots:
        name = sg.slot_name(sl['file'])
        info = saves.get(name) or {}
        rows.append({'slot': name, 'title': info.get('title'), 'percent': info.get('percent'),
                     'savedAt': info.get('savedAt'), 'autosave': sg._is_autosave(name, saves)})
    rows.sort(key=lambda r: str(r.get('savedAt') or ''), reverse=True)
    lines = [f'{len(rows)} Xbox cloud saves (newest first):']
    for i, r in enumerate(rows):
        mark = ' <- newest' if i == 0 else ''
        lines.append(f'  {r["slot"]:<10} "{r["title"]}"  {r["percent"]}%  saved {str(r["savedAt"])[:16]}'
                     + ('  [autosave]' if r['autosave'] else '') + mark)
    lines.append('Pick one with --saves by in-game name or slot, e.g. --saves "Child\'s Play" or --saves SARC0003.')
    return {'ok': True, 'saves': rows, 'lines': lines}


def cmd_share(a):
    p, path = presets.load(preset_arg(a))
    stem = Path(a.out) if a.out else workspace() / 'share' / path.stem
    f, c = presets.share_files(p, stem)
    return {'ok': True, 'character': p.get('character', 'lucia'), 'file': str(f), 'codes': str(c),
            'lines': [f'Save Garage outfit file: {f}', f'Share codes: {c}',
                      'Friends add them in Save Garage: Outfit editor > Import a shared outfit (any platform).']}


def cmd_file(a):
    p, _ = presets.load(preset_arg(a))
    who = (getattr(a, 'who', None) or p.get('character') or 'lucia').lower()
    outs = pick_outfits(p, a.only)
    src = Path(a.path)
    if not src.is_file():
        raise Stop(f'No file {src}.', code='no_file')
    lim = catalog.limits()
    with sg.Engine() as e:
        sel, file = sg.open_local(e, src)
        c = sg.character_outfits(e, file, who=who)
        edit, notes, used = plan_save(c, outs, lim, who=who)
        if edit:
            edit = check_and_trim(e, file, edit, used, notes, who=who)
        if not edit:
            return {'ok': True, 'changed': 0, 'notes': notes, 'lines': notes + ['Nothing to change.']}
        e.job('/api/patch', {'slot': file, 'selectionId': sel, 'outfitEditor': edit}, 'Writing the save')
        data = e.get('/api/local-file?selectionId=' + sel)
        out = Path(a.out) if a.out else src.with_name(src.name + '-outfits')
        out.write_bytes(data)
        e.post('/api/local-close', {'selectionId': sel})
    n = len(edit[who]['slots'])
    return {'ok': True, 'character': who, 'changed': n, 'out': str(out), 'notes': notes,
            'lines': [f'  - {x}' for x in notes] + [f'Wrote {n} {who.title()} outfit slot(s): {out}']}


# ------------------------------------------------------------------ preview, make, catalog
def cmd_preview(a):
    from . import preview
    kind = (getattr(a, 'kind', None) or 'outfit').lower()
    who = (getattr(a, 'who', None) or 'lucia').lower()
    key = getattr(a, 'key', None) or getattr(a, 'ids', None)
    views = tuple(a.views.split(',')) if getattr(a, 'views', None) else tuple(settings()['views'])
    if key:
        shots = [{'title': f'{kind.title()} {key}', 'key': key, 'sub': f'{who.title()} ({kind})',
                  'who': who, 'kind': kind, 'config': getattr(a, 'config', None)}]
        stem = f'{kind}-{who}'
    else:
        p, path = presets.load(preset_arg(a))
        who = (getattr(a, 'who', None) or p.get('character') or 'lucia').lower()
        outs = pick_outfits(p, a.only)
        items = None
        try:
            items = catalog.catalogue(who=who)
        except Stop:
            pass
        shots = [{'title': f'{i}. {o.get("name", "Outfit")}', 'ids': [k[0] for k in o['kits']],
                  'sub': ', '.join(n for n in piece_names(o, items) if not n.startswith(('Base layer', 'Nudist base'))),
                  'who': who, 'kind': kind}
                 for i, o in zip(_numbers(p, a.only), outs)]
        stem = path.stem
    out = Path(a.out) if a.out else workspace() / 'previews' / f'{stem}-{time.strftime("%Y%m%d-%H%M%S")}.jpg'
    r = preview.render(shots, out, views=views, who=who, kind=kind)
    open_file(r['sheet'])
    return dict(r, ok=True, lines=[f'Preview: {r["sheet"]} ({r["seconds"]} s, {len(r["pictures"])} item(s))']
                + [f'  problem: {x["outfit"]}: {x["problem"]}' for x in r['problems']]
                + ['The 3D viewer draws a few things the game does not: README > Preview limits.'])


def _numbers(p, only):
    if not only:
        return list(range(1, len(p['outfits']) + 1))
    return [int(x) for x in str(only).replace(' ', '').split(',') if x]


def cmd_make(a):
    from . import maker
    who = (getattr(a, 'who', None) or 'lucia').lower()
    items = catalog.catalogue(who=who)
    ward = catalog.wardrobe(save=a.save, who=who) if not a.no_wardrobe else None
    st = settings()
    default_target = 'my-outfits' if who == 'lucia' else 'jason-outfits'
    target = a.add_to or default_target
    try:
        tp, tpath = presets.load(target)
    except Stop:
        title = 'My outfits' if target == 'my-outfits' else ('Jason outfits' if target == 'jason-outfits' else target)
        tp, tpath = presets.new(title, character=who), None
    used = {o.get('label') for o in tp['outfits']}
    ids = [x for x in (a.ids or '').replace(' ', '').split(',') if x] or None
    variants = max(1, int(getattr(a, 'variants', 1) or 1))
    r = maker.make(a.text or '', items, ward, ids=ids, name=a.name, used_labels=used, layer=bool(getattr(a, 'layer', False)),
                   avoid=[w.lower() for w in (st.get('avoid') or []) + (a.avoid.split(',') if a.avoid else [])],
                   under=a.under, who=who, variants=variants)
    o = r['outfit']
    lines = [f'Outfit ({who.title()}): {o["name"]}', f'Name in game: {r["labelName"]}', 'Pieces:']
    lines += [f'  {p["id"]}  {p["name"]}' for p in r['pieces']]
    lines += [f'  ! {w}' for w in r['warnings']]
    res = dict(r, ok=True)
    if not a.no_preview:
        from . import preview
        out = workspace() / 'previews' / f'make-{who}-{time.strftime("%Y%m%d-%H%M%S")}.jpg'
        try:
            shots = []
            for idx, vr in enumerate(r.get('variants') or [r], 1):
                vo = vr['outfit']
                title = (f'V{idx}: ' if variants > 1 else '') + (vr['labelName'] or 'Outfit')
                shots.append({'title': title, 'ids': [k[0] for k in vo['kits']],
                              'sub': ', '.join(p['name'] for p in vr['pieces'] if not (p['name'] or '').startswith(('Base layer', 'Nudist base'))),
                              'who': who, 'kind': 'outfit'})
            pv = preview.render(shots, out, views=('front', 'back'), who=who)
            res['preview'] = pv
            lines.append(f'Preview: {pv["sheet"]}')
            open_file(pv['sheet'])
        except Stop as s:
            res['previewError'] = {'code': s.code, 'message': str(s), 'fix': s.fix}
            lines.append(f'No preview: {s} {s.fix}')
    if a.save_it or (not a.dry_run and interactive() and _ask(f'Add it to "{tp["name"]}"? [Y/n] ')):
        if tp.get('character', 'lucia') != who:
            raise Stop(f'Preset "{tp["name"]}" is for {tp.get("character")}, not {who}.',
                       fix=f'Use --add-to {who}-outfits.', code='bad_args')
        if len(tp['outfits']) >= 10:
            raise Stop(f'"{tp["name"]}" already holds 10 outfits.', fix='Use --add-to <another preset name>.', code='preset_full')
        tp['outfits'].append(o)
        saved = presets.save_user(tp)
        res['savedTo'] = str(saved)
        lines.append(f'Added as outfit {len(tp["outfits"])} of {saved.stem}. Install it: gta6forge install --preset {saved.stem}')
    elif not a.save_it:
        lines.append(f'Not saved. Add --save to keep it (into "{target}", or --add-to <preset>).')
    res['lines'] = lines
    return res


def _ask(q):
    try:
        return input(q).strip().lower() in ('', 'y', 'yes')
    except EOFError:
        return False


def cmd_catalog(a):
    who = (getattr(a, 'who', None) or 'lucia').lower()
    items = catalog.catalogue(refresh=a.refresh, who=who)
    ward_who = 'lucia' if who == 'all' else who
    ward = catalog.wardrobe(refresh=a.refresh, who=ward_who) if (a.refresh or a.owned) else catalog.wardrobe(who=ward_who)
    costume_flag = True if getattr(a, 'costume', False) else None
    found = catalog.search(items, a.text or '', cat=a.cat, colour=a.colour, owned=True if a.owned else None, ward=ward,
                           limit=a.limit, nsfw=bool(getattr(a, 'nsfw', False)), costume=costume_flag)
    lines = [f'{len(found)} of {len(items)} {who.title()} garments' + (f' (wardrobe from {ward["source"]})' if ward else '')]
    lines += [f'  {x["id"]}  {x["cat"]:<10} {"owned " if x["owned"] else "      "}{x["name"]}' for x in found]
    return {'ok': True, 'character': who, 'count': len(found), 'garments': found, 'wardrobe': (ward or {}).get('source'), 'lines': lines}


def cmd_outfits_builtin(a):
    found = catalog.builtin_outfits(refresh=a.refresh, who=a.who, query=a.text or '', group=a.group, limit=a.limit)
    lines = [f'{len(found)} built-in / modded outfits']
    for x in found:
        exp = ' [exp]' if x.get('experimental') else ''
        lines.append(f'  {x["id"]:<22} {x["who"]:<6} [{x["group"]:<7}]{exp} {x["name"]} ({len(x.get("kits") or [])} pieces)')
    return {'ok': True, 'count': len(found), 'outfits': found, 'lines': lines}


def cmd_show(a):
    p, path = presets.load(preset_arg(a))
    who = p.get('character', 'lucia')
    labels = catalog.labels(catalog.wardrobe(who=who) if a.wardrobe else None)
    lines = [f'{p.get("name")} ({path.stem}, {who}): {len(p["outfits"])} outfits', p.get('note') or '']
    for i, o in enumerate(p['outfits'], 1):
        lines.append(f'{i:2}. {labels.get(o.get("label"), "Outfit")}: {o.get("name")}')
        lines += [f'      {g}  {(o.get("pieces") or {}).get(g, "")}' for g, _ in o['kits']]
    return {'ok': True, 'preset': p, 'path': str(path), 'lines': lines}


def cmd_presets(a):
    st = settings()
    if a.default:
        presets.find(a.default)
        st['default_preset'] = a.default
        save_settings(st)
    lst = presets.listing()
    for x in lst:
        x['default'] = x['id'] == st['default_preset']
    lines = [f'{"*" if x.get("default") else " "} {x["id"]:<24} {x.get("character","?"):<6} {x.get("outfits", "?")} outfits  {x.get("name") or x.get("problem")}'
             for x in lst] + ['(* = default; change it with: gta6forge presets --default <id>)']
    return {'ok': True, 'presets': lst, 'default': st['default_preset'], 'lines': lines}
