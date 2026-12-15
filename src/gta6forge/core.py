"""Paths, output and errors shared by every command.

Every command returns a dict. The CLI prints it as JSON when stdout is not a terminal or --json is given (agents), and
as plain lines for a person at a terminal. Errors are Stop(message, fix=...) and map to exit code 2.
"""
import json
import os
import sys
import time
from pathlib import Path

PKG = Path(__file__).resolve().parent
ROOT = PKG.parent.parent                     # the checkout (src/gta6forge -> root)
PRESETS = ROOT / 'presets'
KNOWLEDGE = PKG / 'knowledge'
WEB = PKG / 'web'


def workspace():
    """The forge's own writable folder: presets you make, previews, logs, caches. GTA6FORGE_HOME overrides it."""
    w = Path(os.environ.get('GTA6FORGE_HOME') or (ROOT / 'workspace'))
    for sub in ('presets', 'previews', 'logs', 'cache'):
        (w / sub).mkdir(parents=True, exist_ok=True)
    return w


class Stop(Exception):
    """A plain-language reason a command stopped, with the fix."""

    def __init__(self, message, fix='', code='stopped', next_cmd=None):
        super().__init__(message)
        self.fix, self.code, self.next_cmd = fix, code, next_cmd


# ------------------------------------------------------------------ output
HUMAN = False          # set by the CLI: True when a person reads the terminal


def say(msg=''):
    """Progress for people (stderr stays empty: Windows PowerShell treats stderr lines as errors). Always logged."""
    if HUMAN:
        print(msg, flush=True)
    try:
        log = workspace() / 'logs' / 'last-run.log'
        with log.open('a', encoding='utf-8') as f:
            f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + str(msg) + '\n')
    except OSError:
        pass


def emit(result, as_json):
    if as_json:
        # compact for agents and pipes; indented only when a person asked for --json at a terminal
        tty = sys.stdout.isatty()
        sys.stdout.write(json.dumps(result, indent=1 if tty else None, separators=None if tty else (',', ':'),
                                    ensure_ascii=False) + '\n')
        return
    for line in result.get('lines') or []:
        print(line)
    if result.get('error'):
        print(f"\nStopped: {result['error']}")
        if result.get('fix'):
            print(f"Fix: {result['fix']}")


def load_json(path):
    return json.loads(Path(path).read_text('utf-8'))


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n', 'utf-8')
    os.replace(tmp, path)                     # atomic: a crash never leaves half a preset
