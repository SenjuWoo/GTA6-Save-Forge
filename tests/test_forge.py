import argparse
import io
import json
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'src'))

from gta6forge import __version__, catalog, cli, commands, core, maker, presets  # noqa: E402

FIX = Path(__file__).resolve().parent / 'fixtures'

# a small synthetic catalogue in Save Garage's /api/garments shape (parsed by catalog._parse)
RAW = [
    {'id': '28d00594', 'readable': 'Stretch Bandeau (Black), style 2, colour 5', 'label': 'Bra strapless', 'type': 'brastrapless', 'cat': 'underwear', 'kind': 'clothing', 'slot': 's-bra'},
    {'id': 'e7055eb5', 'readable': 'Hoop Bandeau (Black), style 3, colour 1', 'label': 'Bra strapless', 'type': 'brastrapless', 'cat': 'underwear', 'kind': 'clothing', 'slot': 's-bra'},
    {'id': 'b348c562', 'readable': 'Short Sarong (Black), style 2, colour 2', 'label': 'Skirt tube', 'type': 'skirttube', 'cat': 'bottoms', 'kind': 'clothing', 'slot': 's-low'},
    {'id': '6393b674', 'readable': 'Pleated Mini Skirt (Black), style 8, colour 2', 'label': 'Skirt pencil', 'type': 'skirtpencil', 'cat': 'bottoms', 'kind': 'clothing', 'slot': 's-low'},
    {'id': 'aaaa0001', 'readable': 'High Waisted Denim Shorts (Indigo), style 1, colour 1', 'label': 'Shorts', 'type': 'shorts', 'cat': 'bottoms', 'kind': 'clothing', 'slot': 's-low'},
    {'id': 'aaaa0002', 'readable': 'Lounge Shorts (Icy Blue), style 2, colour 1', 'label': 'Shorts', 'type': 'shorts', 'cat': 'bottoms', 'kind': 'clothing', 'slot': 's-low'},
    {'id': 'fa01d66f', 'readable': 'Ankle Strap Stilettos (Black Leather), style 15, colour 4', 'label': 'Shoes courts', 'type': 'shoescourts', 'cat': 'shoes', 'kind': 'clothing', 'slot': 's-feet'},
    {'id': 'aaaa0003', 'readable': 'Skinny Thong Flip Flops (Pink), style 1, colour 1', 'label': 'Sandals', 'type': 'sandals', 'cat': 'shoes', 'kind': 'clothing', 'slot': 's-feet'},
    {'id': 'aaaa0004', 'readable': 'String Thong (Pink), style 1, colour 1', 'label': 'Briefs thong', 'type': 'briefsthong', 'cat': 'underwear', 'kind': 'clothing', 'slot': 's-pant'},
    {'id': '4f4a1246', 'readable': 'Large Hoop Earrings (Gold), style 1, colour 4', 'label': 'Earrings', 'type': 'earrings', 'cat': 'piercings', 'kind': 'piercing', 'slot': 's-ear'},
    {'id': 'eaba8bc0', 'readable': 'Pullover hoodie, style 11, colour 5', 'label': 'Hoodie pullover', 'type': 'hoodiepullover', 'cat': 'tops', 'kind': 'clothing', 'slot': 's-top'},
    {'id': '356158ca', 'readable': 'Demon strap top (costume)', 'label': 'Demon strap top (costume)', 'cat': 'costume', 'kind': 'costume'},
    {'id': '71f2afc0', 'readable': 'Motorcycle helmet', 'label': 'Costume piece', 'cat': 'costume', 'kind': 'costume'},
    {'id': 'c3705dc9', 'readable': 'Hair: ponytail (story)', 'label': 'Costume piece', 'cat': 'costume', 'kind': 'costume'},
]
ITEMS = [catalog._parse(dict(x, who=['lucia'])) for x in RAW]
WARD = {'source': 'test', 'owned': ['28d00594', 'b348c562', 'fa01d66f'], 'untested': ['e7055eb5'],
        'shown': {'28d00594': ['44e21c90'], 'eaba8bc0': ['9ed83011', 'a03cdd16'], 'fa01d66f': ['44e21c90']},
        'modelStates': {'b348c562': '44e21c90'}, 'guessStates': {'e7055eb5': '44e21c90'},
        'states': {'44e21c90': 'base', '9ed83011': 'hooddown', 'a03cdd16': 'hoodup'},
        'labels': {'f7fabd00': 'Afternoon Delight', 'b68ccbec': 'Meet the Heders', '9b42c930': 'Breakfast Run', 'cbe62f7c': 'Outfit'}}


class Env(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = mock.patch.dict(os.environ, {'GTA6FORGE_HOME': self.tmp.name, 'SAVEGARAGE_HOME': self.tmp.name + '/nope',
                                                'LOCALAPPDATA': self.tmp.name, 'ProgramFiles': self.tmp.name,
                                                'GTA6FORGE_BROWSER': ''})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()


class Presets(Env):
    def test_default_preset_valid(self):
        p, path = presets.load()
        self.assertEqual(path.stem, 'lucia-curated')
        self.assertEqual(len(p['outfits']), 10)
        self.assertEqual(p['author'], 'SenjuWoo')

    def test_share_codes_golden(self):
        p, _ = presets.load()
        golden = (FIX / 'lucia-curated-codes.txt').read_text('utf-8')
        for o in p['outfits']:
            self.assertIn(presets.share_code(o), golden)

    def test_bad_preset_says_why(self):
        for bad in ({}, {'format': 'gta6-outfit-preset', 'version': 1, 'character': 'jason', 'outfits': []},
                    {'format': 'gta6-outfit-preset', 'version': 1, 'character': 'lucia',
                     'outfits': [{'kits': [['zz', '44e21c90']]}]},
                    {'format': 'gta6-outfit-preset', 'version': 1, 'character': 'lucia',
                     'outfits': [{'kits': [['28d00594', '44e21c90'], ['28d00594', '44e21c90']]}]}):
            with self.assertRaises(core.Stop):
                presets.validate(bad)

    def test_user_preset_wins_and_lists(self):
        p, _ = presets.load()
        p['id'] = 'lucia-curated'
        p['name'] = 'mine'
        presets.save_user(p)
        q, path = presets.load()
        self.assertEqual(q['name'], 'mine')
        self.assertTrue(str(path).startswith(self.tmp.name))

    def test_missing_preset_lists_choices(self):
        with self.assertRaises(core.Stop) as c:
            presets.find('nope')
        self.assertIn('lucia-curated', c.exception.fix)


class Maker(Env):
    def mk(self, text, **kw):
        return maker.make(text, ITEMS, kw.pop('ward', WARD), **kw)

    def ids(self, r):
        return [p['id'] for p in r['pieces']]

    def test_bandeau_sarong_base_bottom(self):
        r = self.mk('black bandeau, black sarong, no panties, gold hoops, heels')
        self.assertEqual(self.ids(r), ['de83cfed', '28d00594', 'b348c562', '4f4a1246', 'fa01d66f'])
        self.assertEqual(r['baseLayer'], {'top': False, 'bottom': True})

    def test_owned_piece_preferred(self):
        self.assertIn('28d00594', self.ids(self.mk('black bandeau')))

    def test_thong_is_underwear_not_flipflops(self):
        ids = self.ids(self.mk('pink thong'))
        self.assertIn('aaaa0004', ids)
        self.assertNotIn('aaaa0003', ids)
        self.assertNotIn('de83cfed', ids)          # underwear asked for: no base-layer bottom

    def test_avoid_unless_named(self):
        self.assertIn('aaaa0002', self.ids(self.mk('shorts', avoid=['denim'])))
        self.assertIn('aaaa0001', self.ids(self.mk('denim shorts', avoid=['denim'])))

    def test_dropped_piece_never_auto_picked(self):
        self.assertNotIn('356158ca', self.ids(self.mk('demon strap top')))

    def test_helmet_brings_ponytail(self):
        r = self.mk('motorcycle helmet')
        self.assertIn('c3705dc9', self.ids(r))

    def test_hood_up_state(self):
        r = self.mk('hoodie hood up')
        st = dict((p['id'], p['state']) for p in r['pieces'])
        self.assertEqual(st['eaba8bc0'], 'a03cdd16')

    def test_unknown_state_acknowledged(self):
        r = self.mk('hoop bandeau', ward=dict(WARD, owned=[]))
        self.assertIn('e7055eb5', self.ids(r))
        self.assertTrue(r['outfit'].get('acknowledgeState'))

    def test_with_underwear_keeps_it(self):
        r = self.mk('black sarong, with underwear')
        self.assertNotIn('de83cfed', self.ids(r))
        self.assertNotIn('c0c41438', self.ids(r))

    def test_base_layer_only(self):
        self.assertEqual(self.ids(self.mk('base layer only')), ['c0c41438', 'de83cfed'])

    def test_label_by_name_and_unused(self):
        r = self.mk('base layer only', name='afternoon')
        self.assertEqual(r['outfit']['label'], 'f7fabd00')
        r = self.mk('base layer only', used_labels={'f7fabd00', 'b68ccbec'})
        self.assertNotIn(r['outfit']['label'], ('f7fabd00', 'b68ccbec', 'cbe62f7c'))

    def test_ids_route(self):
        r = maker.make('', ITEMS, WARD, ids=['b348c562', 'ffffffff'])
        self.assertIn('b348c562', self.ids(r))
        self.assertTrue(any('ffffffff' in w for w in r['warnings']))

    def test_result_is_a_valid_preset_outfit(self):
        p = presets.new('t')
        p['outfits'].append(self.mk('black bandeau, black sarong, heels')['outfit'])
        presets.validate(p)


class Planning(Env):
    def lucia(self, worn='e251a9c6'):
        order = catalog.limits()['lucia_display_order']['slots']
        return {'current': {'slot': worn}, 'labels': [{'hash': 'b68ccbec'}, {'hash': 'f7fabd00'}],
                'slots': [{'slot': s, 'listed': True, 'kits': [], 'flag': 0} for s in reversed(order)]}

    def test_fills_in_display_order_and_skips_worn(self):
        p, _ = presets.load()
        edit, notes, used = commands.plan_save(self.lucia(), p['outfits'][:3], catalog.limits())
        order = catalog.limits()['lucia_display_order']['slots']
        self.assertEqual(list(edit['lucia']['slots']), order[1:4])
        self.assertTrue(any('wearing' in n for n in notes))

    def test_unknown_label_becomes_generic(self):
        p, _ = presets.load()
        o = dict(p['outfits'][0], label='12345678')
        edit, _, _ = commands.plan_save(self.lucia(worn=None), [o], catalog.limits())
        self.assertEqual(next(iter(edit['lucia']['slots'].values()))['label'], presets.GENERIC_LABEL)

    def test_ack_only_when_needed(self):
        p, _ = presets.load()
        edit, _, _ = commands.plan_save(self.lucia(worn=None), [p['outfits'][0]], catalog.limits())
        self.assertFalse(edit['lucia']['acknowledgeUnverified'])
        edit, _, _ = commands.plan_save(self.lucia(worn=None), [p['outfits'][1]], catalog.limits())
        self.assertTrue(edit['lucia']['acknowledgeUnverified'])

    def test_already_there_is_no_change(self):
        p, _ = presets.load()
        o = p['outfits'][0]
        c = self.lucia(worn=None)
        first = catalog.limits()['lucia_display_order']['slots'][0]
        for s in c['slots']:
            if s['slot'] == first:
                s.update(kits=[{'id': g, 'state': st} for g, st in o['kits']], label=o['label'])
        edit, notes, _ = commands.plan_save(c, [o], catalog.limits())
        self.assertIsNone(edit)

    def test_refused_garment_drops_only_its_outfit(self):
        p, _ = presets.load()
        edit, notes, used = commands.plan_save(self.lucia(worn=None), p['outfits'][:2], catalog.limits())
        bad = p['outfits'][1]['kits'][2][0]

        class E:
            calls = 0

            def post(self, path, body):
                E.calls += 1
                kits = [k for v in body['edit']['lucia']['slots'].values() for k in v['kits']]
                return {'refused': 'unowned_garment', 'detail': bad} if any(k[0] == bad for k in kits) else {'problems': []}
        out = commands.check_and_trim(E(), 'f', edit, used, notes)
        self.assertEqual(len(out['lucia']['slots']), 1)
        self.assertTrue(any('left out' in n for n in notes))


class Cli(Env):
    def run_cli(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli.main(list(args) + ['--json'])
        return code, json.loads(buf.getvalue())

    def test_guide_lists_every_command(self):
        code, d = self.run_cli('guide')
        self.assertEqual(code, 0)
        names = {c['command'] for c in d['commands']}
        self.assertTrue({'install', 'make', 'preview', 'restore', 'capture', 'share', 'file', 'doctor', 'plan'} <= names)
        for n in names:
            self.assertTrue(hasattr(commands, 'cmd_' + n) or n in ('menu', 'doctor', 'guide', 'plan'), n)

    def test_plan_routes(self):
        for req, want in (('put the curated outfits in my save', 'install'), ('undo the last send', 'restore'),
                          ('red bikini top and heels', 'make'), ('give my friend the codes', 'share'),
                          ('preview preset lucia-curated', 'preview')):
            self.assertEqual(self.run_cli('plan', req)[1]['command'], want, req)

    def test_doctor_names_missing_save_garage(self):
        code, d = self.run_cli('doctor')
        self.assertEqual(code, 1)
        f = [c for c in d['failures'] if c['check'] == 'installed']
        self.assertTrue(f and 'savegarage.dev' in f[0]['fix'])

    def test_stop_is_json_with_fix(self):
        code, d = self.run_cli('show', '--preset', 'nope')
        self.assertEqual(code, 2)
        self.assertEqual(d['code'], 'no_preset')
        self.assertTrue(d['fix'])

    def test_share_writes_files(self):
        code, d = self.run_cli('share')
        self.assertEqual(code, 0)
        self.assertTrue(Path(d['file']).is_file() and Path(d['codes']).is_file())

    def test_install_needs_save_garage(self):
        code, d = self.run_cli('install', '--dry-run')
        self.assertEqual((code, d['code']), (2, 'no_save_garage'))


class Release(unittest.TestCase):
    def test_version_mirrors(self):
        ch = (ROOT / 'CHANGELOG.md').read_text('utf-8')
        self.assertIn(f'## {__version__}', ch)
        st = (ROOT / 'STATE.md').read_text('utf-8')
        self.assertIn(__version__, st)
        comp = json.loads((ROOT / 'uabs-companion.json').read_text('utf-8'))
        self.assertEqual(comp['id'], 'gta6-save-forge')

    def test_no_private_details_tracked(self):
        # this machine's user name and home folder, plus any drive path into a user folder or temp
        me = [] if os.environ.get('CI') else [r'\b' + re.escape(x) + r'\b' for x in
                                              {Path.home().name, os.environ.get('USERNAME', ''), os.environ.get('USER', '')} if len(x) > 2]
        bad = re.compile('(' + '|'.join(me + [r'[A-Z]:[\\/]Users[\\/]', r'@gmail\.com', r'AppData[\\/]Local[\\/]Temp']) + ')', re.I)
        for p in ROOT.rglob('*'):
            if p.is_file() and p.suffix in ('.py', '.md', '.json', '.txt', '.ps1', '.bat', '.cmd', '.toml', '.yml') \
                    and not any(x in p.parts for x in ('workspace', '.venv', '.git', 'build', 'lessons')) \
                    :
                self.assertIsNone(bad.search(p.read_text('utf-8', 'replace')), str(p))

    def test_knowledge_ids_are_hex(self):
        lim = catalog.limits()
        for g in list(lim['dropped_from_saved_outfits']) + lim['kept_in_saved_outfits']['ids']:
            self.assertTrue(presets.hex8(g), g)


if __name__ == '__main__':
    unittest.main()
