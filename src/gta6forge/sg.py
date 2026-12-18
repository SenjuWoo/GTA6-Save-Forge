"""Save Garage's engine, driven through its local JSON API (docs/API.md in the Save Garage install).

The forge never edits a save itself: Save Garage reads, checks, backs up, writes and sends every save. This module
starts its engine on a private port with a one-time token, waits for its background jobs and wraps the Xbox cloud flow
plus read-only inspection and static Save Garage engine data helpers.
"""
import ast
import glob
import json
import os
import re
import secrets
import socket
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .core import Stop, say, workspace

GTA6_TITLE = '2035456122'          # GTA VI's Xbox title id (Save Garage refuses any other)
DOWNLOAD = 'https://savegarage.dev/download'


def candidates():
    return [os.environ.get('SAVEGARAGE_HOME', ''),
            os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'Save Garage', 'app'),
            os.path.join(os.environ.get('ProgramFiles', ''), 'Save Garage', 'app')]


def find_home(required=True):
    for c in candidates():
        if c and (Path(c) / 'engine' / 'main.py').is_file() and (Path(c) / 'python' / 'python.exe').is_file():
            return Path(c)
    if required:
        raise Stop('Save Garage is not installed.',
                   fix=f'Install it from {DOWNLOAD}, or set SAVEGARAGE_HOME to its "app" folder.', code='no_save_garage')
    return None


def version(home):
    """Save Garage's version, read from its engine (VERSION = 'x.y.z' in engine/app.py), else build.json."""
    try:
        m = re.search(r"^VERSION = '([^']+)'", (home / 'engine' / 'app.py').read_text('utf-8', 'replace')[:20000], re.M)
        if m:
            return m.group(1)
    except OSError:
        pass
    try:
        return json.loads((home / 'build.json').read_text('utf-8')).get('version')
    except (OSError, ValueError, AttributeError):
        return None


def vtuple(v):
    """'1.64.0' -> (1, 64, 0); anything unreadable -> ()."""
    try:
        return tuple(int(x) for x in re.findall(r'\d+', str(v or ''))[:3])
    except ValueError:
        return ()


def needs(minimum, what):
    """Stop when the installed Save Garage is older than `minimum` for `what` (an option it added in that version).

    No Save Garage, or a version that can't be read, passes: the engine itself refuses what it doesn't know, and an
    offline dry run keeps working.
    """
    home = find_home(required=False)
    have = version(home) if home else None
    if have and vtuple(have) and vtuple(have) < vtuple(minimum):
        raise Stop(f'{what} needs Save Garage {minimum} or newer (installed: {have}).',
                   fix='Start the Save Garage app once: 1.31.0 and later update themselves. Then run this again.',
                   code='save_garage_too_old')


def app_running():
    """Whether the Save Garage desktop app is open (it shares the saves folder, so the forge waits for it to close)."""
    try:
        out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Save Garage.exe', '/NH'], capture_output=True,
                             text=True, timeout=20).stdout
        return 'Save Garage.exe' in out
    except (OSError, subprocess.SubprocessError):
        return False


def require_closed():
    if app_running():
        raise Stop('The Save Garage app is open.', fix='Close Save Garage (it uses the same saves folder), then run this again.',
                   code='save_garage_open')


def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port


class Engine:
    """Save Garage's engine on a private port with a token; stopped when the block ends."""

    def __init__(self, home=None):
        self.home = home or find_home()
        self.proc, self.port = None, free_port()
        self.token = secrets.token_urlsafe(32)
        self.base = f'http://127.0.0.1:{self.port}'

    def __enter__(self):
        require_closed()
        env = dict(os.environ, SAVEGARAGE_DESKTOP='1', SAVEGARAGE_NO_BROWSER='1', SAVEGARAGE_PORT=str(self.port),
                   SAVEGARAGE_TOKEN=self.token)
        self._out = open(workspace() / 'logs' / 'engine.log', 'w', encoding='utf-8', errors='replace')
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        self.proc = subprocess.Popen([str(self.home / 'python' / 'python.exe'), '-u', str(self.home / 'engine' / 'main.py')],
                                     cwd=str(self.home), env=env, stdout=self._out, stderr=subprocess.STDOUT,
                                     stdin=subprocess.DEVNULL, creationflags=flags)
        try:
            for _ in range(120):
                if self.proc.poll() is not None:
                    raise Stop("Save Garage's engine stopped while starting.", fix='Read workspace/logs/engine.log.', code='engine_start')
                try:
                    self.get('/api/state', timeout=5)
                    return self
                except (urllib.error.URLError, OSError):
                    time.sleep(0.5)
            raise Stop("Save Garage's engine didn't start in 60 seconds.", fix='Read workspace/logs/engine.log.', code='engine_start')
        except BaseException:
            self.__exit__()                         # never leave the engine or its log open on a failed start
            raise

    def __exit__(self, *a):
        if self.proc and self.proc.poll() is None:
            try:
                self.post('/api/quit', {}, timeout=10)
                self.proc.wait(10)
            except Exception:
                self.proc.kill()
        if getattr(self, '_out', None) and not self._out.closed:
            self._out.close()

    def _req(self, method, path, body=None, raw=None, ctype='application/json', timeout=120):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        r = urllib.request.Request(self.base + path, data=data, method=method, headers={
            'X-SaveGarage-Token': self.token, 'Origin': self.base, 'Content-Type': ctype})
        try:
            with urllib.request.urlopen(r, timeout=timeout) as resp:
                b, ct = resp.read(), resp.headers.get('Content-Type', '')
        except urllib.error.HTTPError as e:
            b = e.read()
            try:
                j = json.loads(b)
            except ValueError:
                raise Stop(f'Save Garage answered {e.code} to {path}.', code='engine_http')
            raise Stop(f'Save Garage refused {path}: {j.get("error") or j}', code=str(j.get('error') or 'engine_refused'))
        return json.loads(b) if 'json' in ct else b

    def request(self, method, path, body=None, **kw):
        """Generic authenticated HTTP call to Save Garage's local API."""
        return self._req(method.upper(), path, body=body, **kw)

    def get(self, path, **kw):
        return self._req('GET', path, **kw)

    def post(self, path, body=None, **kw):
        return self._req('POST', path, body, **kw)

    def state(self):
        return self.get('/api/state')

    def job(self, path, body=None, what='', limit=1800, **kw):
        """Start a background job and wait for it (up to limit seconds); returns the finished job. Raises Stop with the
        job's error code, and stops at once if the engine process dies."""
        r = self.post(path, body, **kw)
        if not isinstance(r, dict) or 'job' not in r:
            err = r.get('error') if isinstance(r, dict) else r
            raise Stop(f'{what or path}: {err} {r.get("detail", "") if isinstance(r, dict) else ""}'.strip(), code=str(err))
        jid, end = r['job'], time.time() + limit
        while True:
            if self.proc and self.proc.poll() is not None:
                raise Stop("Save Garage's engine stopped during " + (what or path) + '.', fix='Read workspace/logs/engine.log.',
                           code='engine_died')
            if time.time() > end:
                raise Stop(f'{what or path} took longer than {limit // 60} minutes.', fix='Run it again; read workspace/logs/engine.log.',
                           code='job_timeout')
            j = self.state().get('job') or {}
            if j.get('id') == jid and j.get('status') in ('done', 'error'):
                if j['status'] == 'error':
                    err = j.get('error') or {}
                    code = err.get('code', 'job_failed') if isinstance(err, dict) else str(err)
                    raise Stop(f'{what or path} failed: {code} {err.get("detail", "") if isinstance(err, dict) else ""}'.strip()
                               + (f' ({j["hint"]})' if j.get('hint') else ''), code=str(code))
                return j
            time.sleep(1.5)


# ------------------------------------------------------------------ Xbox cloud
def slot_name(file):
    return file.rsplit('SAVEDATA', 1)[-1]          # sdimg_SAVEDATASARC0002 -> SARC0002


def save_title(name, saves):
    """The in-game name Save Garage reports for a cloud save slot ("Child's Play"), or ''."""
    return str(((saves or {}).get(name) or {}).get('title') or '')


def save_label(name, saves):
    t = save_title(name, saves)
    return f'{name} "{t}"' if t else name


def _title_key(text):
    s = re.sub(r'\(\s*autosave\s*\)', ' ', str(text or ''), flags=re.I)
    s = s.replace("'", '').replace('\u2019', '')
    return re.sub(r'[^0-9a-z]+', ' ', s.casefold()).strip()


def _is_autosave(name, saves):
    return 'autosave' in save_title(name, saves).casefold()


def resolve_saves(want, slots, saves):
    """Turn a --saves value into slot names. Accepts slot names (SARC0003), in-game names ("Child's Play",
    "childs play") or a unique part of a name. A manual save beats its own autosave when both match."""
    names = [slot_name(sl['file']) for sl in slots]
    if not want:
        return set(names)
    out = set()
    for tok in [t.strip() for t in str(want).split(',') if t.strip()]:
        low = tok.casefold()
        exact_slot = [n for n in names if n.casefold() == low]
        if exact_slot:
            out.update(exact_slot)
            continue
        exact_title = [n for n in names if save_title(n, saves).casefold() == low]
        if exact_title:
            out.update(exact_title)
            continue
        key = _title_key(tok)
        norm = [n for n in names if key and _title_key(save_title(n, saves)) == key]
        if norm:
            manual = [n for n in norm if not _is_autosave(n, saves)]
            out.update(manual or norm)
            continue
        frag = [n for n in names if key and key in _title_key(save_title(n, saves))]
        if len(frag) == 1:
            out.update(frag)
            continue
        manual = [n for n in frag if not _is_autosave(n, saves)]
        if len(manual) == 1:
            out.update(manual)
            continue
        if frag:
            raise Stop(f'Save "{tok}" matches several cloud saves: ' + ', '.join(save_label(n, saves) for n in frag) + '.',
                       fix='Use the slot name (SARC000N) or more of the in-game name. Run "gta6forge saves" to list them.',
                       code='ambiguous_save')
        raise Stop(f'No cloud save matches "{tok}".',
                   fix='Saves: ' + ', '.join(save_label(n, saves) for n in names) + '. Run "gta6forge saves" to list them.',
                   code='no_save')
    return out


def xbox_open(e):
    """Sign in through the Xbox app, download every GTA VI cloud save and open them -> (selectionId, slots, saves)."""
    st = e.state().get('xboxCloud') or {}
    if not st.get('supported'):
        raise Stop("Save Garage says Xbox cloud saves aren't supported on this computer.", fix='Use Windows with the Xbox app signed in.',
                   code='xbox_unsupported')
    say('Signing in through the Xbox app on this PC...')
    e.job('/api/xbox-cloud/signin', {}, 'Xbox sign-in')
    ident = (e.state().get('xboxCloud') or {}).get('identity') or {}
    if ident:
        say(f'  Xbox account: {ident.get("gamertag") or ident.get("name") or "signed in"}')
    e.job('/api/xbox-cloud/confirm', {'titleId': GTA6_TITLE}, 'Connecting to GTA VI cloud saves')
    say('Downloading your GTA VI cloud saves (Save Garage keeps a backup)...')
    e.job('/api/xbox-cloud/download', {}, 'Download')
    keys = (e.state().get('xboxCloud') or {}).get('keys')
    e.job('/api/xbox-cloud/editor', {'fetchKeys': not keys}, 'Opening the saves')
    s = e.state()
    saves = {x['slot']: x for x in (s.get('xboxCloud') or {}).get('saves') or []}
    slots = s.get('slots') or []
    if not slots:
        raise Stop('No GTA VI story saves were found in this Xbox account\'s cloud storage.',
                   fix='Play GTA VI until it saves once, quit it, then run this again.', code='no_saves')
    return s['selectionId'], slots, saves


def upload(e, wait_min):
    """Send the edited saves. While GTA VI runs on the Xbox (Quick Resume included) the cloud locks its saves
    (xbox_cloud_locked, HTTP 409 code 2019): wait for the game to be quit and retry every 20 s. Never breaks the lock."""
    end, told = time.time() + wait_min * 60, False
    while True:
        try:
            return e.job('/api/xbox-cloud/upload', {'confirmed': True}, 'Send to Xbox')
        except Stop as s:
            if s.code != 'xbox_cloud_locked' and 'xbox_cloud_locked' not in str(s):
                raise
            if time.time() > end:
                raise Stop('GTA VI is still running on the Xbox, so the cloud keeps its saves locked.',
                           fix='Quit the game fully (Xbox button > highlight GTA VI > Menu > Quit), then run this again.',
                           code='xbox_cloud_locked')
            if not told:
                say('GTA VI is running on the Xbox, so its saves are locked. Quit it now: Xbox button > highlight '
                    f'GTA VI > Menu button > Quit. Waiting up to {wait_min:g} minutes...')
                told = True
            time.sleep(20)


# ------------------------------------------------------------------ local saves & character reads
def newest_cloud_copy():
    """The newest decrypted story save Save Garage kept from a cloud download, or None. Read-only use (catalog, make)."""
    root = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'SaveGarage', 'decrypted-edits')
    files = glob.glob(os.path.join(root, '*', 'dec', 'sdimg_SAVEDATA*', 'SARC*'))
    files = [f for f in files if os.path.isfile(f) and not f.endswith(('.tmp', '.bak'))]
    return Path(max(files, key=os.path.getmtime)) if files else None


def open_local(e, path):
    """Open a decrypted save file in the engine -> (selectionId, file)."""
    path = Path(path)
    r = e.post('/api/local-open?name=' + urllib.parse.quote(path.name), raw=path.read_bytes(), ctype='application/octet-stream')
    s = e.state()
    if not s.get('localEdit') or not s.get('slots'):
        raise Stop(f"Save Garage couldn't open {path.name} as a decrypted GTA VI story save "
                   f"({r.get('error') if isinstance(r, dict) else 'unknown'}).",
                   fix='Pass a decrypted SARC000N file (Save Garage > Saves > Export decrypted).', code='bad_save_file')
    return s['selectionId'], s['slots'][0]['file']


def character_outfits(e, file, who='lucia'):
    """A character's outfit data in one open save ('lucia' or 'jason')."""
    who = (who or 'lucia').lower()
    r = e.get('/api/outfit-editor?file=' + urllib.parse.quote(file))
    c = next((x for x in (r.get('characters') if isinstance(r, dict) else None) or [] if x.get('key') == who), None)
    if not c or c.get('problem'):
        raise Stop(f"Can't read {who.title()}'s outfits ({(c or {}).get('problem') or (r or {}).get('refused') or 'no data'}).",
                   fix='Use a story save past the prologue.', code=f'no_{who}')
    return c


def lucia(e, file):
    """Lucia's outfit data in one open save (slots, labels, owned, modelStates, guessStates...)."""
    return character_outfits(e, file, 'lucia')


def _slider_category(name):
    low = name.lower()
    if low.startswith('chest:'):
        return 'chest'
    if low.startswith(('butt:', 'hip:')):
        return 'butt_hips'
    if low.startswith('thigh:'):
        return 'thighs'
    if low.startswith('muscle:'):
        return 'muscle'
    if low.startswith('weight:'):
        return 'weight'
    return 'other'


def _slider_slug(name):
    s = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
    return s


def body_sliders(home=None):
    """Read Save Garage's body sliders (engine/bodysliders.json) with friendly slugs and categories."""
    h = home or find_home()
    p = h / 'engine' / 'bodysliders.json'
    if not p.is_file():
        raise Stop('Save Garage bodysliders.json is missing.', fix='Update Save Garage to 1.60.0 or newer.', code='no_sliders')
    raw = json.loads(p.read_text('utf-8'))
    out = []
    for s in raw.get('sliders') or []:
        opts = [{'value': float(v), 'kit': k} for v, k in s.get('opts') or []]
        vals = [o['value'] for o in opts]
        out.append({
            'id': s['id'],
            'slug': _slider_slug(s['name']),
            'name': s['name'],
            'category': _slider_category(s['name']),
            'min': min(vals) if vals else 0.0,
            'max': max(vals) if vals else 0.0,
            'options': opts,
        })
    return out


def teleport_spots(home=None):
    """Read Save Garage's named teleport spots (engine/teleportdata.py) without importing Save Garage internals."""
    h = home or find_home()
    p = h / 'engine' / 'teleportdata.py'
    if not p.is_file():
        raise Stop('Save Garage teleportdata.py is missing.', fix='Update Save Garage.', code='no_teleport_data')
    tree = ast.parse(p.read_text('utf-8', 'replace'))
    areas, spots = [], []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id == 'AREA_ORDER':
                    areas = list(ast.literal_eval(node.value))
                elif isinstance(tgt, ast.Name) and tgt.id == 'SPOTS':
                    for row in ast.literal_eval(node.value):
                        sid, area, what, num, kind, x, y, z = row
                        label = what or (f'{area} spot' if kind == 'save' else 'Spot')
                        if num:
                            label = f'{label} #{num}'
                        spots.append({'id': sid, 'area': area, 'name': label, 'what': what, 'n': num,
                                      'kind': kind, 'x': x, 'y': y, 'z': z})
    return {'areas': areas, 'spots': spots}


INSPECT_SECTIONS = {
    'state': lambda e, q: e.state(),
    'slot': lambda e, q: e.get('/api/slot?file=' + q),
    'world': lambda e, q: e.get('/api/world?file=' + q),
    'items': lambda e, q: e.get('/api/items?file=' + q),
    'outfits': lambda e, q: e.get('/api/outfit-editor?file=' + q),
    'charlooks': lambda e, q: e.get('/api/charlooks/now?file=' + q),
    'glitches': lambda e, q: e.get('/api/mymods/char?file=' + q),
    'storyhair': lambda e, q: e.get('/api/story-hair?file=' + q),
    'garage': lambda e, q: e.get('/api/garage?file=' + q),
    'completion': lambda e, q: e.get('/api/completion?file=' + q),
    'trophies': lambda e, q: e.get('/api/trophies?file=' + q),
    'savedata': lambda e, q: e.get('/api/savedata?file=' + q),
}


def inspect_save(e, file, sections=None):
    """Read categorized inspection data from one open Save Garage slot."""
    q = urllib.parse.quote(file)
    want = list(sections) if sections else ['state', 'slot', 'world', 'items', 'outfits', 'charlooks',
                                           'glitches', 'storyhair', 'garage', 'completion', 'trophies']
    data = {}
    for sec in want:
        fn = INSPECT_SECTIONS.get(sec)
        if not fn:
            raise Stop(f'Unknown inspect section "{sec}".',
                       fix=f'Available sections: {", ".join(INSPECT_SECTIONS)}', code='bad_args')
        data[sec] = fn(e, q)
    return data
