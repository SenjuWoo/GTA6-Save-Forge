"""3D outfit previews, rendered by Save Garage's own 3D viewer in a hidden browser.

Starts Save Garage's engine, opens its page in headless Edge or Chrome (DevTools protocol over a small built-in
WebSocket client, so no extra package), opens the 3D outfit view for each outfit and captures the canvas from the
front and the back. The pictures are composed into one contact sheet inside the same page (a 2D canvas), so nothing
beyond the standard library is needed. The browser runs headless with its own profile under the workspace, never
takes focus and is closed when done.

Known viewer limits (the game shows these right): see knowledge/known-limits.json (viewer_artifacts).
"""
import base64
import json
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

from .core import Stop, say, workspace
from . import sg

BROWSERS = [
    r'%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe',
    r'%ProgramFiles%\Microsoft\Edge\Application\msedge.exe',
    r'%ProgramFiles%\Google\Chrome\Application\chrome.exe',
    r'%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe',
    r'%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe',
    r'%LOCALAPPDATA%\Chromium\Application\chrome.exe',
    r'%ProgramFiles%\BraveSoftware\Brave-Browser\Application\brave.exe',
]


def find_browser():
    """A Chromium browser that can run headless: GTA6FORGE_BROWSER, else Edge, Chrome, Chromium, Brave."""
    own = os.environ.get('GTA6FORGE_BROWSER')
    if own and Path(own).is_file():
        return Path(own)
    for p in BROWSERS:
        q = Path(os.path.expandvars(p))
        if q.is_file():
            return q
    for name in ('msedge', 'chrome', 'chromium', 'google-chrome', 'brave'):
        w = shutil.which(name)
        if w:
            return Path(os.path.abspath(w))
    return None


# ------------------------------------------------------------------ a minimal DevTools WebSocket client
class CDP:
    def __init__(self, ws_url, timeout=90):
        rest = ws_url.split('://', 1)[1]
        hostport, path = rest.split('/', 1)
        host, port = hostport.rsplit(':', 1)
        self.sock = socket.create_connection((host, int(port)), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f'GET /{path} HTTP/1.1\r\nHost: {hostport}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                           f'Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
        head = b''
        while b'\r\n\r\n' not in head:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise Stop('The browser closed the DevTools connection.', code='preview_failed')
            head += chunk
        if b' 101 ' not in head.split(b'\r\n', 1)[0]:
            raise Stop('The browser refused the DevTools connection.', code='preview_failed')
        self.buf = head.split(b'\r\n\r\n', 1)[1]
        self.next_id = 0

    def _recv_exact(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(1 << 20)
            if not chunk:
                raise Stop('The browser closed the DevTools connection.', code='preview_failed')
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def _frame(self):
        msg = b''
        while True:
            b0, b1 = self._recv_exact(2)
            n = b1 & 0x7f
            if n == 126:
                n = struct.unpack('>H', self._recv_exact(2))[0]
            elif n == 127:
                n = struct.unpack('>Q', self._recv_exact(8))[0]
            mask = self._recv_exact(4) if b1 & 0x80 else None
            data = self._recv_exact(n)
            if mask:
                data = bytes(c ^ mask[i % 4] for i, c in enumerate(data))
            op = b0 & 0x0f
            if op == 8:
                raise Stop('The browser closed the DevTools connection.', code='preview_failed')
            if op in (9, 10):                       # ping/pong: ignore
                continue
            msg += data
            if b0 & 0x80:
                return msg

    def _send(self, text):
        data = text.encode()
        head = bytes([0x81])
        n = len(data)
        if n < 126:
            head += bytes([0x80 | n])
        elif n < 65536:
            head += bytes([0x80 | 126]) + struct.pack('>H', n)
        else:
            head += bytes([0x80 | 127]) + struct.pack('>Q', n)
        mask = os.urandom(4)
        self.sock.sendall(head + mask + bytes(c ^ mask[i % 4] for i, c in enumerate(data)))

    def call(self, method, params=None, timeout=90):
        self.next_id += 1
        mid = self.next_id
        self._send(json.dumps({'id': mid, 'method': method, 'params': params or {}}))
        end = time.time() + timeout
        while time.time() < end:
            m = json.loads(self._frame())
            if m.get('id') == mid:
                if 'error' in m:
                    raise Stop(f'Browser: {method} failed: {m["error"].get("message")}', code='preview_failed')
                return m.get('result') or {}
        raise Stop(f'Browser: {method} timed out.', code='preview_timeout')

    def js(self, expr, timeout=90):
        """Evaluate an expression (await allowed) in the page; returns its JSON value."""
        r = self.call('Runtime.evaluate', {'expression': f'(async()=>{{{expr}}})()', 'awaitPromise': True,
                                           'returnByValue': True, 'timeout': timeout * 1000}, timeout + 5)
        if r.get('exceptionDetails'):
            d = r['exceptionDetails']
            raise Stop(f'Preview script failed: {(d.get("exception") or {}).get("description") or d.get("text")}',
                       code='preview_failed')
        return (r.get('result') or {}).get('value')

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


class Browser:
    """Headless Chromium with its own throwaway profile, on a DevTools port it picks itself."""

    def __init__(self, exe):
        self.exe, self.proc = exe, None
        self.profile = Path(tempfile.mkdtemp(prefix='gta6forge-browser-'))

    def __enter__(self):
        args = [str(self.exe), '--headless=new', '--remote-debugging-port=0', f'--user-data-dir={self.profile}',
                '--window-size=1100,1400', '--hide-scrollbars', '--mute-audio', '--no-first-run',
                '--no-default-browser-check', '--disable-extensions', '--ignore-gpu-blocklist', '--enable-gpu',
                '--use-angle=d3d11', '--enable-unsafe-swiftshader', '--disable-background-timer-throttling',
                '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows', 'about:blank']
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                                     creationflags=flags)
        port_file = self.profile / 'DevToolsActivePort'
        for _ in range(100):
            if port_file.is_file() and port_file.read_text().strip():
                break
            if self.proc.poll() is not None:
                raise Stop(f'{self.exe.name} closed while starting headless.', code='preview_unavailable',
                           fix='Update Edge or Chrome, or set GTA6FORGE_BROWSER to a Chromium browser.')
            time.sleep(0.2)
        else:
            self.__exit__()
            raise Stop(f'{self.exe.name} did not open its DevTools port.', code='preview_unavailable',
                       fix='Close other copies started with --headless, or set GTA6FORGE_BROWSER.')
        self.port = int(port_file.read_text().split()[0])
        for _ in range(50):
            try:
                with urllib.request.urlopen(f'http://127.0.0.1:{self.port}/json/list', timeout=5) as r:
                    pages = [t for t in json.loads(r.read()) if t.get('type') == 'page']
                if pages:
                    self.cdp = CDP(pages[0]['webSocketDebuggerUrl'])
                    return self
            except OSError:
                pass
            time.sleep(0.2)
        self.__exit__()
        raise Stop('The headless browser has no page to drive.', code='preview_failed')

    def __exit__(self, *a):
        if getattr(self, 'cdp', None):
            try:
                self.cdp.call('Browser.close', timeout=5)
            except Exception:
                pass
            self.cdp.close()
        if self.proc and self.proc.poll() is None:
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        shutil.rmtree(self.profile, ignore_errors=True)


# ------------------------------------------------------------------ the page scripts
# before the page's own scripts: keep WebGL frames readable (toDataURL) and a big resource-timing buffer (the page
# polls /api/state every second, which would push the 3D list's request out of the default 250 entries)
PATCH = r'''
performance.setResourceTimingBufferSize(100000);
const og=HTMLCanvasElement.prototype.getContext;
HTMLCanvasElement.prototype.getContext=function(t,o){ if(/webgl/.test(t)) o=Object.assign({},o||{},{preserveDrawingBuffer:true}); return og.call(this,t,o); };
'''

BOOT = r'''
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
for(let i=0;i<80 && !document.querySelector('[data-act]');i++) await sleep(250);
const help=document.querySelector('[data-act="go"][data-view="help"]')||[...document.querySelectorAll('button,a')].find(e=>/^(Help|Hilfe|Aide|Ayuda|Ajuda|Aiuto)$/.test(e.textContent.trim()));
if(help) help.click();
let ok=false, mAt=0;
for(let i=0;i<180;i++){
  const ents=performance.getEntriesByType('resource');
  if(!mAt && ents.some(e=>/assets3d\/(?:g\/[^/]+\/)?manifest\.json/.test(e.name)&&e.responseEnd>0)) mAt=Date.now();
  if(mAt && (ents.some(e=>/assets3d\/.*carpics\/manifest\.json/.test(e.name)&&e.responseEnd>0) || Date.now()-mAt>8000)){ok=true;break;}
  await sleep(300);
}
await sleep(1500);
const gl=document.createElement('canvas').getContext('webgl2');
let gpu='';
try{const x=gl.getExtension('WEBGL_debug_renderer_info'); gpu=String(gl.getParameter(x?x.UNMASKED_RENDERER_WEBGL:gl.RENDERER));}catch(e){}
return {manifest: ok, gpu};
'''

OPEN = r'''
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
document.querySelector('dialog.m3d[open]')?.close();
let b=document.getElementById('g6f-open');
if(!b){b=document.createElement('button'); b.id='g6f-open'; b.type='button'; b.dataset.act='m3d';
 b.style.cssText='position:fixed;top:0;left:0;opacity:0;z-index:-1'; document.body.appendChild(b);}
b.dataset.kind=%(kind)s; b.dataset.who=%(who)s; b.dataset.sub=%(sub)s;
if(%(config)s){b.dataset.config=%(config)s;}else{delete b.dataset.config;}
b.dataset.key=%(key)s; b.dataset.title=%(title)s; b.click();
let d=null;
for(let i=0;i<240;i++){ d=document.querySelector('dialog.m3d[open]');
  if(d){ const z=d.querySelector('[data-m3d="in"]'), st=d.querySelector('.m3d-status'); if(z && !z.disabled && st && st.hidden) break;
    if(d.querySelector('.m3d-msg.is-err')) return {error: d.querySelector('.m3d-msg').textContent}; }
  await sleep(250);}
if(!d) return {error:'the 3D view did not open'};
const q=d.querySelector('[data-m3d-q]');
if(q && q.value!=='hd' && %(hd)s){ q.value='hd'; q.dispatchEvent(new Event('change',{bubbles:true}));
  await sleep(500); for(let i=0;i<240;i++){ const z=d.querySelector('[data-m3d="in"]'), st=d.querySelector('.m3d-status'); if(z && !z.disabled && st && st.hidden) break; await sleep(250);} }
d.style.maxWidth='none'; d.style.width='980px'; d.style.maxHeight='none';
const c=d.querySelector('canvas'), p=c.parentElement; p.style.height=%(ch)s; p.style.maxHeight='none'; p.style.aspectRatio='auto';
window.dispatchEvent(new Event('resize')); await sleep(1500);
for(let n=0;n<%(zoom)d;n++){ d.querySelector('[data-m3d="out"]').click(); await sleep(700);} await sleep(800);
const r=c.getBoundingClientRect();
return {x:r.x, y:r.y, w:r.width, h:r.height, quality: q ? q.value : ''};
'''

TURN = r'''
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const d=document.querySelector('dialog.m3d[open]'), t=d.querySelector('[data-m3d="left"]');
for(let n=0;n<%(n)d;n++){ t.click(); await sleep(450);} await sleep(1200); return true;
'''

SHEET = r'''
const L=%(items)s, cols=%(cols)d, cropW=%(cropw)f;
const ims=await Promise.all(L.map(async it=>Promise.all(it.shots.map(async s=>{const im=new Image(); im.src='data:image/png;base64,'+s; await im.decode(); return im;}))));
const per=ims[0].length, TW=%(tw)d, TH=%(th)d, HD=78, FT=34;
const rows=Math.ceil(L.length/cols); const cv=document.createElement('canvas');
cv.width=TW*per*Math.min(cols,L.length); cv.height=(TH+HD)*rows+FT;
const g=cv.getContext('2d'); g.fillStyle='#14121c'; g.fillRect(0,0,cv.width,cv.height);
L.forEach((it,j)=>{const x0=(j%%cols)*TW*per, y=Math.floor(j/cols)*(TH+HD);
  ims[j].forEach((im,k)=>{const sw=im.width*cropW, sx=(im.width-sw)/2; g.drawImage(im,sx,0,sw,im.height,x0+k*TW,y+HD,TW,TH);});
  g.fillStyle='#fff'; g.font='bold 24px Segoe UI, sans-serif'; g.fillText(it.title, x0+12, y+31, TW*per-24);
  g.fillStyle='#b9b4d0'; g.font='15px Segoe UI, sans-serif'; g.fillText(it.sub||'', x0+12, y+60, TW*per-24);});
g.fillStyle='#8a86a0'; g.font='16px Segoe UI, sans-serif';
g.fillText('Save Garage 3D viewer preview. The viewer draws some things the game does not (see the forge README: Preview limits).', 12, cv.height-12);
return cv.toDataURL('image/jpeg',0.9).split(',')[1];
'''


def _shot(cdp):
    """The 3D canvas itself, as PNG base64 (its WebGL frame is kept: PATCH)."""
    return cdp.js("const c=document.querySelector('dialog.m3d[open] canvas'); await new Promise(r=>requestAnimationFrame(()=>r()));"
                  " return c.toDataURL('image/png').split(',')[1];", timeout=30)


def render(outfits, out, views=('front', 'back'), cols=None, hd=True, e=None, who='lucia', kind='outfit'):
    """Render items [{'title', 'ids': [garment ids] | 'key': str, 'sub': str, 'who'?, 'kind'?, 'config'?}]
    to one contact sheet at out (.jpg) plus one picture each. Supports kind: outfit | garment | vehicle | weapon."""
    exe = find_browser()
    if not exe:
        raise Stop('No Chromium browser for previews (Edge, Chrome, Chromium or Brave).', code='preview_unavailable',
                   fix='Install Microsoft Edge or Google Chrome, or set GTA6FORGE_BROWSER to one.')
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    turns = {'front': 0, 'side': 4, 'back': 8}
    items, problems, info, t0 = [], [], {}, time.time()
    own = e is None
    if own:
        e = sg.Engine().__enter__()
    try:
        return _render(e, exe, outfits, out, views, cols, hd, turns, items, problems, info, t0, who=who, kind=kind)
    finally:
        if own:
            e.__exit__(None, None, None)


def _render(e, exe, outfits, out, views, cols, hd, turns, items, problems, info, t0, who='lucia', kind='outfit'):
    wide = kind in ('vehicle', 'weapon')
    tw, th, cropw, ch, zoom = (680, 480, 0.94, '820px', 1) if wide else (420, 780, 0.62, '1150px', 2)
    with Browser(exe) as b:
        cdp = b.cdp
        cdp.call('Page.enable')
        cdp.call('Page.setBypassCSP', {'enabled': True})
        # the page polls /api/state every second: a bigger timing buffer keeps the 3D list's request in view
        cdp.call('Page.addScriptToEvaluateOnNewDocument', {'source': PATCH})
        cdp.call('Emulation.setDeviceMetricsOverride', {'width': 1100, 'height': 1400, 'deviceScaleFactor': 1, 'mobile': False})
        cdp.call('Page.navigate', {'url': f'{e.base}/?sg_token={e.token}'})
        say('Opening Save Garage\'s 3D viewer...')
        for _ in range(120):                         # navigate returns before the page loads: wait for the app itself
            try:
                if cdp.js("return location.origin + '|' + document.readyState + '|' + !!document.querySelector('[data-act]')",
                          timeout=10) == f'{e.base}|complete|true':
                    break
            except Stop:
                pass                                 # the old document went away mid-call
            time.sleep(0.5)
        info = cdp.js(BOOT, timeout=90) or {}
        if not info.get('manifest'):
            raise Stop("Save Garage's 3D models list didn't load.", code='preview_unavailable',
                       fix='Check the internet connection (3D models come from Save Garage\'s assets), then try again.')
        for o in outfits:
            say(f'  rendering {o["title"]}')
            o_who = (o.get('who') or who or 'lucia').lower()
            o_kind = o.get('kind') or kind or 'outfit'
            o_key = o.get('key') or ','.join(o.get('ids') or [])
            o_cfg = o.get('config') or ''
            box = cdp.js(OPEN % {
                'kind': json.dumps(o_kind),
                'who': json.dumps(o_who),
                'sub': json.dumps(o_who.title()),
                'config': json.dumps(str(o_cfg)),
                'key': json.dumps(o_key),
                'title': json.dumps(o['title']),
                'hd': 'true' if hd else 'false',
                'ch': json.dumps(ch),
                'zoom': zoom,
            }, timeout=120) or {}
            if box.get('error'):
                problems.append({'outfit': o['title'], 'problem': box['error']})
                continue
            info['quality'] = box.get('quality')
            shots, done = [], 0
            for v in views:
                need = turns.get(v, 0) - done
                if need > 0:
                    cdp.js(TURN % {'n': need}, timeout=60)
                    done += need
                shots.append(_shot(cdp))
            items.append({'title': o['title'], 'sub': o.get('sub', ''), 'shots': shots})
        if not items:
            raise Stop('No outfit rendered.', code='preview_failed', fix=json.dumps(problems))
        c = cols or (2 if len(items) > 1 else 1)
        data = cdp.js(SHEET % {'items': json.dumps(items), 'cols': c, 'tw': tw, 'th': th, 'cropw': cropw}, timeout=120)
        out.write_bytes(base64.b64decode(data))
        pics = []
        for i, it in enumerate(items):
            one = cdp.js(SHEET % {'items': json.dumps([it]), 'cols': 1, 'tw': tw, 'th': th, 'cropw': cropw}, timeout=60)
            p = out.with_name(f'{out.stem}-{i + 1:02d}.jpg')
            p.write_bytes(base64.b64decode(one))
            pics.append(str(p))
    return {'sheet': str(out), 'pictures': pics, 'gpu': info.get('gpu'), 'quality': info.get('quality'), 'problems': problems,
            'seconds': round(time.time() - t0)}
