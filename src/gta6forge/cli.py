"""gta6forge: the command line. Run with no command at a terminal for the menu.

Output: plain lines at a terminal, JSON when piped or with --json (agents). Exit codes: 0 done, 1 a check failed,
2 stopped with a reason (the JSON carries error, code and fix), 130 cancelled.
"""
import argparse
import json
import os
import sys

from . import __version__, core
from .core import Stop


def build_parser():
    ap = argparse.ArgumentParser(prog='gta6forge', description='GTA 6 Save Forge: outfits for Lucia in GTA VI story saves, '
                                 'through Save Garage. Run with no command for the menu.')
    ap.add_argument('--version', action='version', version=__version__)
    ap.add_argument('--json', action='store_true', help='JSON output even at a terminal')
    sub = ap.add_subparsers(dest='cmd', metavar='command')

    def add(name, help_, fn):
        p = sub.add_parser(name, help=help_, description=help_)
        p.set_defaults(fn=fn)
        p.add_argument('--json', action='store_true', help=argparse.SUPPRESS)
        return p

    p = add('menu', 'the friendly menu (default at a terminal)', 'menu')
    p = add('doctor', 'check Save Garage, the browser for previews, presets and the workspace', 'doctor')
    p.add_argument('--live', action='store_true', help="also start Save Garage's engine and check its 3D models list")
    p = add('guide', 'the commands this version has, with their options (generated)', 'guide')
    p = add('plan', 'route a request in plain words to the right command', 'plan')
    p.add_argument('request', nargs='+')

    p = add('install', 'Xbox cloud: put a preset into Lucia\'s saved outfits in every story save and send them back', 'install')
    p.add_argument('--preset', help='preset id or .json path (default: your default preset, lucia-curated)')
    p.add_argument('--only', help='only these outfit numbers, e.g. 1,3,7')
    p.add_argument('--saves', help='only these saves, e.g. SARC0002,SARC0015')
    p.add_argument('--dry-run', action='store_true', help='check and show the plan, write and send nothing')
    p.add_argument('--yes', action='store_true', help='send without asking')
    p.add_argument('--wait', type=float, default=15, help='minutes to wait for GTA VI to be quit on the Xbox (default 15)')
    p = add('restore', 'put back the Xbox cloud saves from before the last send', 'restore')
    p.add_argument('--yes', action='store_true')
    p = add('preview', 'render a preset\'s outfits in Save Garage\'s 3D viewer (front and back) to one picture', 'preview')
    p.add_argument('--preset')
    p.add_argument('--only', help='only these outfit numbers, e.g. 1,3')
    p.add_argument('--views', help='front,back (default), or front,side,back')
    p.add_argument('--out', help='picture path (.jpg)')
    p = add('make', 'make an outfit from a description (or garment ids), preview it, save it to a preset', 'make')
    p.add_argument('text', nargs='?', default='', help='e.g. "black bandeau, black sarong, gold hoops, heels"')
    p.add_argument('--ids', help='garment ids instead of (or as well as naming) the words: id,id,... (see catalog)')
    p.add_argument('--name', help='the game\'s outfit name to use, e.g. "Afternoon Delight" (default: an unused one)')
    p.add_argument('--under', choices=['base', 'keep'], help='base (default): the base layer replaces the default underwear; keep: underwear stays')
    p.add_argument('--avoid', help='words to steer away from, e.g. denim,leather (adds to settings.json "avoid")')
    p.add_argument('--add-to', help='preset to add it to (default: my-outfits)')
    p.add_argument('--save', dest='save_it', action='store_true', help='add it without asking')
    p.add_argument('--dry-run', action='store_true', help='never save it')
    p.add_argument('--no-preview', action='store_true')
    p.add_argument('--no-wardrobe', action='store_true', help="ignore your save's wardrobe (owned pieces, states)")
    p.add_argument('--from-save', dest='save', help='read the wardrobe from this decrypted save file')
    p = add('catalog', 'search Lucia\'s garments (names, colours, ids)', 'catalog')
    p.add_argument('text', nargs='?', default='')
    p.add_argument('--cat', help='tops, bottoms, shoes, underwear, jewellery, piercings, hats, glasses, costume, ...')
    p.add_argument('--colour', '--color', dest='colour')
    p.add_argument('--owned', action='store_true', help='only pieces Lucia owns (needs a wardrobe read)')
    p.add_argument('--limit', type=int, default=40)
    p.add_argument('--refresh', action='store_true', help='read the catalogue and your wardrobe again')
    p = add('show', 'list a preset\'s outfits and pieces', 'show')
    p.add_argument('--preset')
    p.add_argument('--wardrobe', action='store_true', help="use your save's outfit names")
    p = add('presets', 'list presets; set the default one', 'presets')
    p.add_argument('--default', help='make this preset the default')
    p = add('capture', 'make a preset from Lucia\'s saved outfits in a cloud save (to keep or share your own set)', 'capture')
    p.add_argument('--save', help='which save, e.g. SARC0002 (default: the newest)')
    p.add_argument('--name')
    p = add('share', 'write a Save Garage outfit file and share codes from a preset (friends on any platform)', 'share')
    p.add_argument('--preset')
    p.add_argument('--out', help='output path without extension')
    p = add('file', 'put a preset into a decrypted save file on this computer (PS5 / local saves)', 'file')
    p.add_argument('path')
    p.add_argument('--preset')
    p.add_argument('--only')
    p.add_argument('--out')
    return ap


# ------------------------------------------------------------------ doctor, guide, plan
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
            'Close Save Garage before install, restore, capture or file.', required=False)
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
        chk('payload', 'knowledge', lim.get('base_layer') and catalog.labels(), 'known-limits.json, labels.json', 'Reinstall the forge.')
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
    if a.live and h:
        try:
            with sg.Engine(h) as e:
                st = e.state()
                m = e.get('/api/models3d')
            chk('live', 'engine starts', True, f'Save Garage {st.get("version") or ""}'.strip())
            chk('live', '3D models list', (m.get('assets') or {}).get('base'), (m.get('assets') or {}).get('base', ''),
                'Turn on 3D models in Save Garage (Settings) and check the internet connection.', required=False)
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


def run_guide(a):
    ap = build_parser()
    sub = next(x for x in ap._actions if isinstance(x, argparse._SubParsersAction))
    cmds = []
    for name, p in sub.choices.items():
        opts = [{'flags': x.option_strings or [x.dest], 'help': x.help} for x in p._actions
                if x.help != argparse.SUPPRESS and not isinstance(x, argparse._HelpAction)]
        cmds.append({'command': name, 'help': p.description, 'options': opts})
    lines = [f'GTA 6 Save Forge {__version__}: commands'] + [f'  {c["command"]:<9} {c["help"]}' for c in cmds]
    lines += ['', 'Details: gta6forge <command> --help']
    return {'ok': True, 'version': __version__, 'commands': cmds, 'lines': lines}


ROUTES = [
    ('restore', ('undo', 'restore', 'revert', 'roll back', 'rollback', 'put back'), 'gta6forge restore'),
    ('share', ('share', 'friend', 'code', 'codes', 'send to'), 'gta6forge share --preset lucia-curated'),
    ('capture', ('capture', 'copy my', 'save my outfits', 'backup my', 'back up my', 'export my'), 'gta6forge capture --name "My set"'),
    ('file', ('ps5', 'decrypted', 'local file', 'sarc'), 'gta6forge file C:\\path\\SARC0001'),
    ('preview', ('preview', 'see', 'look at', 'show me', 'render', 'picture'), 'gta6forge preview --only 1,3'),
    ('catalog', ('search', 'find garment', 'which garments', 'what tops', 'list garments', 'catalog', 'catalogue', 'id of'),
     'gta6forge catalog bandeau --colour black'),
    ('install', ('install', 'apply', 'upload', 'put in', 'unlock', 'add to my save', 'into my save', 'lock in', 'curated'),
     'gta6forge install --dry-run, then gta6forge install'),
    ('doctor', ('broken', 'not working', 'error', 'health', 'check setup', 'doctor'), 'gta6forge doctor --live'),
]
GARMENT_HINTS = ('top', 'skirt', 'heels', 'dress', 'bikini', 'jacket', 'hoodie', 'boots', 'sarong', 'bandeau', 'bra', 'mini',
                 'thong', 'shorts', 'blazer', 'bralette', 'stilettos', 'sneakers', 'outfit for', 'make', 'create', 'design')


def run_plan(a):
    req = ' '.join(a.request).lower()
    route = next((r for r in ROUTES if any(k in req for k in r[1])), None)
    if not route or (route[0] in ('preview', 'install') and any(k in req for k in GARMENT_HINTS) and 'preset' not in req):
        if any(k in req for k in GARMENT_HINTS):
            route = ('make', (), f'gta6forge make "{" ".join(a.request)}"')
    if not route:
        route = ('menu', (), 'gta6forge (the menu)')
    docs = {'make': ['README.md#make-an-outfit-from-words', 'skills/gta6-save-forge/SKILL.md'],
            'install': ['README.md#install-the-curated-outfits'], 'preview': ['README.md#preview-limits']}
    avoid = {'install': ['GTA VI open on the Xbox (the cloud locks its saves)', 'the Save Garage app open at the same time'],
             'make': ['pieces in knowledge/known-limits.json "dropped_from_saved_outfits"',
                      'trusting the 3D viewer for colours (README: Preview limits)'],
             'file': ['encrypted saves: Save Garage must decrypt them first']}
    lines = [f'Use: {route[0]}', f'Example: {route[2]}'] + [f'Watch out: {x}' for x in avoid.get(route[0], [])]
    return {'ok': True, 'command': route[0], 'example': route[2], 'docs': docs.get(route[0], ['README.md']),
            'avoid': avoid.get(route[0], []), 'lines': lines}


# ------------------------------------------------------------------ menu
def run_menu(a):
    from . import commands as C
    if not C.interactive():
        return run_guide(a)
    core.HUMAN = True
    st = C.settings()
    while True:
        print(f'\n  GTA 6 Save Forge {__version__}  -  default preset: {st["default_preset"]}\n')
        print('   1  Install outfits into my Xbox cloud saves')
        print('   2  Preview the outfits (3D, front and back)')
        print('   3  Make a new outfit from a description (with preview)')
        print('   4  List outfits in a preset')
        print('   5  Presets: list, choose the default')
        print('   6  Undo the last send (restore the cloud saves)')
        print('   7  Capture my in-game outfits into a preset')
        print('   8  Share codes for friends')
        print('   9  Health check')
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
                r = C.cmd_install(ns(preset=None, only=only, saves=None, dry_run=dry, yes=False, wait=15))
            elif ch == '2':
                only = input('  Which outfits? (Enter = all, or numbers like 1,3): ').strip() or None
                r = C.cmd_preview(ns(preset=None, only=only, views=None, out=None))
            elif ch == '3':
                print('  Describe the look, e.g.: black bandeau, black sarong, gold hoops, heels')
                print('  (The base layer replaces the default underwear unless you ask for underwear or say "with underwear".)')
                text = input('  > ').strip()
                if not text:
                    continue
                r = C.cmd_make(ns(text=text, ids=None, name=None, under=None, avoid=None, add_to=None, save_it=False,
                                  dry_run=False, no_preview=False, no_wardrobe=False, save=None))
            elif ch == '4':
                r = C.cmd_show(ns(preset=input('  Preset (Enter = default): ').strip() or None, wardrobe=False))
            elif ch == '5':
                r = C.cmd_presets(ns(default=None))
                core.emit(r, False)
                d = input('  New default (Enter = keep): ').strip()
                if d:
                    r = C.cmd_presets(ns(default=d))
                    st = C.settings()
            elif ch == '6':
                r = C.cmd_restore(ns(yes=False))
            elif ch == '7':
                r = C.cmd_capture(ns(save=None, name=input('  Name for the new preset: ').strip() or None))
            elif ch == '8':
                r = C.cmd_share(ns(preset=None, out=None))
            elif ch == '9':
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
def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    ap = build_parser()
    a = ap.parse_args(argv)
    as_json = a.json or not sys.stdout.isatty()
    core.HUMAN = not as_json
    if not a.cmd:
        a = ap.parse_args(['menu'] + argv)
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
        else:
            from . import commands
            r = getattr(commands, 'cmd_' + fn)(a)
        code = r.pop('exit', 0)
        core.emit(r, as_json)
        return code
    except Stop as s:
        core.emit({'ok': False, 'error': str(s), 'code': s.code, 'fix': s.fix}, as_json)
        return 2
    except KeyboardInterrupt:
        core.emit({'ok': False, 'error': 'cancelled', 'code': 'cancelled'}, as_json)
        return 130
