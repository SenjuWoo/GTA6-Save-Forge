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

from gta6forge import __version__, catalog, cli, commands, core, looks, maker, presets, saveops, sg  # noqa: E402

FIX = Path(__file__).resolve().parent / 'fixtures'

# a small synthetic catalogue in Save Garage's /api/garments shape (parsed by catalog._parse)
RAW = [
    {'id': '28d00594', 'readable': 'Stretch Bandeau (Black), style 2, colour 5', 'label': 'Bra strapless', 'type': 'brastrapless', 'cat': 'underwear', 'kind': 'clothing', 'slot': 's-bra', 'who': ['lucia']},
    {'id': 'e7055eb5', 'readable': 'Hoop Bandeau (Black), style 3, colour 1', 'label': 'Bra strapless', 'type': 'brastrapless', 'cat': 'underwear', 'kind': 'clothing', 'slot': 's-bra', 'who': ['lucia']},
    {'id': 'b348c562', 'readable': 'Short Sarong (Black), style 2, colour 2', 'label': 'Skirt tube', 'type': 'skirttube', 'cat': 'bottoms', 'kind': 'clothing', 'slot': 's-low', 'who': ['lucia']},
    {'id': '6393b674', 'readable': 'Pleated Mini Skirt (Black), style 8, colour 2', 'label': 'Skirt pencil', 'type': 'skirtpencil', 'cat': 'bottoms', 'kind': 'clothing', 'slot': 's-low', 'who': ['lucia']},
    {'id': 'aaaa0001', 'readable': 'High Waisted Denim Shorts (Indigo), style 1, colour 1', 'label': 'Shorts', 'type': 'shorts', 'cat': 'bottoms', 'kind': 'clothing', 'slot': 's-low', 'who': ['lucia']},
    {'id': 'aaaa0002', 'readable': 'Lounge Shorts (Icy Blue), style 2, colour 1', 'label': 'Shorts', 'type': 'shorts', 'cat': 'bottoms', 'kind': 'clothing', 'slot': 's-low', 'who': ['lucia']},
    {'id': 'fa01d66f', 'readable': 'Ankle Strap Stilettos (Black Leather), style 15, colour 4', 'label': 'Shoes courts', 'type': 'shoescourts', 'cat': 'shoes', 'kind': 'clothing', 'slot': 's-feet', 'who': ['lucia']},
    {'id': 'aaaa0003', 'readable': 'Skinny Thong Flip Flops (Pink), style 1, colour 1', 'label': 'Sandals', 'type': 'sandals', 'cat': 'shoes', 'kind': 'clothing', 'slot': 's-feet', 'who': ['lucia']},
    {'id': 'aaaa0004', 'readable': 'String Thong (Pink), style 1, colour 1', 'label': 'Briefs thong', 'type': 'briefsthong', 'cat': 'underwear', 'kind': 'clothing', 'slot': 's-pant', 'who': ['lucia']},
    {'id': '4f4a1246', 'readable': 'Large Hoop Earrings (Gold), style 1, colour 4', 'label': 'Earrings', 'type': 'earrings', 'cat': 'piercings', 'kind': 'piercing', 'slot': 's-ear', 'who': ['lucia']},
    {'id': 'eaba8bc0', 'readable': 'Pullover hoodie, style 11, colour 5', 'label': 'Hoodie pullover', 'type': 'hoodiepullover', 'cat': 'tops', 'kind': 'clothing', 'slot': 's-top', 'who': ['lucia']},
    {'id': '356158ca', 'readable': 'Demon strap top (costume)', 'label': 'Demon strap top (costume)', 'cat': 'costume', 'kind': 'costume', 'who': ['lucia']},
    {'id': '71f2afc0', 'readable': 'Motorcycle helmet', 'label': 'Costume piece', 'cat': 'costume', 'kind': 'costume', 'who': ['lucia']},
    {'id': 'c3705dc9', 'readable': 'Hair: ponytail (story)', 'label': 'Costume piece', 'cat': 'costume', 'kind': 'costume', 'who': ['lucia']},
    {'id': '5de8bb60', 'readable': 'Nudist costume piece', 'label': 'Nudist costume piece', 'cat': 'costume', 'kind': 'costume', 'who': ['jason']},
    {'id': 'bbbb0001', 'readable': 'Black Cargo Shorts (Black), style 1, colour 1', 'label': 'Shorts', 'type': 'shorts', 'cat': 'bottoms', 'kind': 'clothing', 'slot': 's-low', 'who': ['jason']},
    {'id': 'c98f25b5', 'readable': 'Bondage suit (costume)', 'label': 'Bondage suit (costume)', 'cat': 'costume', 'kind': 'costume', 'who': ['jason']},
]
ITEMS = [catalog._parse(x) for x in RAW if 'lucia' in x['who']]
JASON_ITEMS = [catalog._parse(x) for x in RAW if 'jason' in x['who']]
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

    def test_jason_preset_and_share_code(self):
        p = presets.new('Jason test', character='jason')
        p['outfits'].append({'name': 'Nudist', 'label': presets.GENERIC_LABEL, 'flag': 0, 'kits': [['5de8bb60', '44e21c90']]})
        presets.validate(p)
        code = presets.share_code(p['outfits'][0], character='jason')
        self.assertTrue(code.startswith('SG1-J-'))
        f, c = presets.share_files(p, Path(self.tmp.name) / 'jshare')
        self.assertIn('"character": "jason"', f.read_text('utf-8'))
        self.assertIn('SG1-J-', c.read_text('utf-8'))

    def test_bad_preset_says_why(self):
        for bad in ({}, {'format': 'gta6-outfit-preset', 'version': 1, 'character': 'niko', 'outfits': []},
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
        self.assertNotIn('de83cfed', ids)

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

    def test_jason_nudist_and_normal_outfits(self):
        r1 = maker.make('nudist', JASON_ITEMS, WARD, who='jason')
        self.assertEqual([p['id'] for p in r1['pieces']], ['5de8bb60'])
        self.assertTrue(r1['baseLayer']['full'])
        r2 = maker.make('black shorts', JASON_ITEMS, WARD, who='jason')
        self.assertEqual([p['id'] for p in r2['pieces']], ['bbbb0001'])
        self.assertFalse(r2['baseLayer']['full'])

    def test_make_variants_and_nsfw_catalog(self):
        r = self.mk('black bandeau, black skirt', variants=2)
        self.assertEqual(len(r['variants']), 2)
        nsfw = catalog.search(ITEMS + JASON_ITEMS, nsfw=True)
        nsfw_ids = {x['id'] for x in nsfw}
        self.assertIn('aaaa0004', nsfw_ids)
        self.assertIn('c98f25b5', nsfw_ids)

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


class LooksAndSaveOps(Env):
    def _fake_sg_home(self):
        sg_home = Path(self.tmp.name) / 'sgapp'
        (sg_home / 'engine').mkdir(parents=True)
        (sg_home / 'python').mkdir(parents=True)
        (sg_home / 'engine' / 'main.py').write_text('# stub', 'utf-8')
        (sg_home / 'python' / 'python.exe').write_text('', 'utf-8')
        (sg_home / 'engine' / 'bodysliders.json').write_text(json.dumps({
            'v': 1,
            'sliders': [
                {'id': 'e52a2d00', 'name': 'Chest: volume', 'opts': [[-1.0, 'f952674d'], [0.0, '65fe1695'], [0.6, 'f944e496'], [1.0, '452ea98b']]},
                {'id': 'c3f0ff7d', 'name': 'Butt: shape', 'opts': [[0.1, 'e3a5b95a'], [0.9, '9b52d743']]},
            ]
        }), 'utf-8')
        return sg_home

    def test_ped_joaat_and_resolve(self):
        self.assertEqual(looks.joaat('player_lucia'), 0xd058819f)
        self.assertEqual(looks.resolve_ped_model('lucia'), 'd058819f')
        self.assertEqual(looks.resolve_ped_model('0xAABBCCDD'), 'aabbccdd')

    def test_sliders_parsing_snaps_and_clears(self):
        home = self._fake_sg_home()
        chosen, summ = looks.parse_sliders(['chest-volume=0.58', 'butt-shape=clear'], home=home)
        self.assertEqual(chosen['e52a2d00'], 'f944e496')
        self.assertEqual(chosen['c3f0ff7d'], '')
        self.assertEqual(summ[0]['value'], 0.6)

    def test_looks_builders_and_backup_restore(self):
        edit = looks.build_charlooks_edit('lucia', preset='mandy', parts=['face', 'body'], own_skin=True,
                                          sliders={'e52a2d00': 'f944e496'})
        self.assertTrue(edit['charLooks']['experimental'])
        self.assertTrue(edit['charLooks']['lucia']['ownSkin'])
        # default parts keep the character's own clothes: the look's outfit can leave saved-outfit slots unwearable
        self.assertEqual(looks.build_charlooks_edit('lucia', preset='mandy')['charLooks']['lucia']['parts'],
                         ['face', 'hair', 'body'])
        self.assertEqual(looks.build_charlooks_edit('lucia', preset='mandy', parts=list(looks.PARTS))['charLooks']['lucia']['parts'],
                         ['face', 'hair', 'body', 'outfit'])
        bp = looks.save_look_backup('SARC0001', 'lucia', {'records': {'3db5f65a': []}, 'size': 1234})
        self.assertTrue(bp.is_file())
        loaded, _ = looks.load_look_backup('lucia')
        rest = looks.build_restore_edit('lucia', loaded)
        self.assertEqual(rest['charLooks']['lucia']['restore']['size'], 1234)
        self.assertEqual(looks.build_npcdress_edit('lucia', ['28d00594']),
                         {'npcDress': {'experimental': True, 'lucia': {'kits': [['28d00594', '44e21c90']]}}})
        mm = looks.build_mmchar_edit(who='lucia', add=['11223344'], model='cs_vicki')
        self.assertIn('model', mm['mmChar'])
        self.assertEqual(looks.build_barber_edit('jason', beard_reset=True)['barber']['jason']['beardReset'], True)
        self.assertEqual(looks.build_nails_edit('lucia', manicure='none')['nails']['lucia']['manicure'], 'none')

    def test_looks_clean_flag_and_generated_warning(self):
        a = cli.build_parser().parse_args(['looks', 'apply', '--preset', 'ped_5238feaf', '--clean', '--dry-run'])
        self.assertTrue(a.clean)
        res = saveops.cmd_looks(a)
        self.assertTrue(any('Reset to the character' in c for c in res['whatYouGet']['changes']))
        self.assertTrue(any('Generated look' in e for e in res['whatYouGet']['expect']))
        b = cli.build_parser().parse_args(['looks', 'apply', '--preset', 'mandy', '--dry-run'])
        self.assertFalse(b.clean)
        res2 = saveops.cmd_looks(b)
        self.assertFalse(any('Reset to the character' in c for c in res2['whatYouGet']['changes']))
        self.assertFalse(any('Generated look' in e for e in res2['whatYouGet']['expect']))

    def test_body_presets_expand_to_sliders(self):
        thicc = looks.body_preset('thicc')
        self.assertEqual(len(thicc), 13)
        self.assertIn('chest-volume=1.0', thicc)
        self.assertIn('weight-chest=0.5', thicc)
        self.assertIn('muscle-thigh=0.2', thicc)
        self.assertIn('thigh-upper-width=0.0', thicc)
        self.assertIn('muscle-calf=0.2', thicc)
        belly = looks.body_preset('thicc-belly')
        self.assertIn('weight-belly=1.0', belly)
        self.assertEqual(len(belly), 15)
        self.assertIn('weight-belly=-1.0', looks.body_preset('slim'))
        self.assertIn('chest-volume=0.5', looks.body_preset('thicc', 0.5))
        self.assertEqual(looks.fat_offset(2), 0.0)
        self.assertEqual(looks.fat_offset(0), 0.4)
        self.assertEqual(looks.fat_offset(3), -0.2)
        lean = looks.body_preset('thicc', fat=0)
        self.assertIn('weight-chest=0.9', lean)
        self.assertIn('weight-thigh=0.5', lean)
        self.assertIn('thigh-upper-width=0.0', lean)
        self.assertIn('chest-volume=1.0', lean)
        heavy = looks.body_preset('thicc', fat=3)
        self.assertIn('weight-chest=0.3', heavy)
        with self.assertRaises(core.Stop) as c:
            looks.body_preset('nope')
        self.assertEqual(c.exception.code, 'bad_args')

    def test_slider_tie_snaps_up(self):
        # 0.5 sits between the 0.4 and 0.6 muscle steps: take the higher one rather than the lower
        fake = [{'id': '127bfc6a', 'slug': 'muscle-butt', 'name': 'Muscle: butt', 'min': 0.0, 'max': 1.0,
                 'options': [{'value': v, 'kit': 'k%.1f' % v} for v in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]}]
        orig = looks.sliders_catalog
        looks.sliders_catalog = lambda home=None: fake
        try:
            chosen, summ = looks.parse_sliders(['muscle-butt=0.5'])
        finally:
            looks.sliders_catalog = orig
        self.assertEqual(summ[0]['value'], 0.6)
        self.assertEqual(chosen['127bfc6a'], 'k0.6')

    def test_apply_patch_dry_run_what_you_get(self):
        res = saveops.apply_patch(
            {'world': {'health': 'full'}},
            dry_run=True,
            category='world',
            summary=['Set health full'],
            evidence='tested',
            expect=['Health bar fills to max'],
        )
        self.assertTrue(res['ok'])
        self.assertTrue(res['dryRun'])
        self.assertEqual(res['whatYouGet']['category'], 'world')
        self.assertEqual(res['whatYouGet']['edit'], {'world': {'health': 'full'}})

    def test_apply_patch_without_target_stops(self):
        with self.assertRaises(core.Stop) as c:
            saveops.apply_patch({'world': {'health': 'full'}})
        self.assertEqual(c.exception.code, 'no_target')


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

    def test_jason_plan_save_uses_jason_key(self):
        jp = presets.new('J', character='jason')
        jp['outfits'].append({'name': 'Nudist', 'label': presets.GENERIC_LABEL, 'flag': 0, 'kits': [['5de8bb60', '44e21c90']]})
        j_order = catalog.limits()['jason_display_order']['slots']
        jc = {'current': {'slot': None}, 'labels': [], 'slots': [{'slot': s, 'listed': True, 'kits': [], 'flag': 0} for s in j_order]}
        edit, _, _ = commands.plan_save(jc, jp['outfits'], catalog.limits(), who='jason')
        self.assertIn('jason', edit)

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

    def test_guide_and_capabilities_categorized(self):
        code, d = self.run_cli('guide')
        self.assertEqual(code, 0)
        self.assertEqual(len(d['categories']), 7)
        names = {c['command'] for c in d['commands']}
        self.assertTrue({'install', 'make', 'preview', 'restore', 'capture', 'share', 'file', 'doctor', 'plan',
                         'capabilities', 'inspect', 'looks', 'salon', 'money', 'world', 'teleport', 'weapons',
                         'items', 'garage', 'completion', 'raw', 'patch', 'api', 'outfits-builtin'} <= names)
        c2, caps = self.run_cli('capabilities')
        self.assertEqual(c2, 0)
        self.assertEqual([x['id'] for x in caps['categories']],
                         ['outfits', 'playermodels', 'salon', 'gear', 'garage', 'world', 'power'])

    def test_plan_routes_all_categories(self):
        for req, want in (('put the curated outfits in my save', 'install'), ('undo the last send', 'restore'),
                          ('red bikini top and heels', 'make'), ('give my friend the codes', 'share'),
                          ('preview preset lucia-curated', 'preview'),
                          ('swap lucia playermodel to mandy with chest slider', 'looks'),
                          ('max out bank money', 'money'), ('teleport to vice city', 'teleport'),
                          ('unlock all cheats and trophies', 'completion')):
            self.assertEqual(self.run_cli('plan', req)[1]['command'], want, req)

    def test_world_dry_run_cli(self):
        code, d = self.run_cli('world', 'set', '--health', 'full', '--strength', '4', '--dry-run')
        self.assertEqual(code, 0)
        self.assertTrue(d['dryRun'])
        self.assertEqual(d['whatYouGet']['edit']['world']['health'], 'full')
        self.assertEqual(d['whatYouGet']['edit']['world']['levels']['lucia']['muscle'], 4)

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


class Saves(unittest.TestCase):
    slots = [{'file': 'sdimg_SAVEDATASARC0003'}, {'file': 'sdimg_SAVEDATASARC0015'},
             {'file': 'sdimg_SAVEDATASARC0002'}, {'file': 'sdimg_SAVEDATASARC0001'}]
    saves = {
        'SARC0003': {'title': "Child's Play", 'savedAt': '2026-12-13T02:05:23+00:00'},
        'SARC0015': {'title': "(Autosave) Child's Play", 'savedAt': '2026-12-13T02:03:26+00:00'},
        'SARC0002': {'title': 'Fresh Evidence', 'savedAt': '2026-12-11T06:36:05+00:00'},
        'SARC0001': {'title': 'Fresh Evidence', 'savedAt': '2026-12-11T06:24:36+00:00'},
    }

    def test_slot_names_still_work(self):
        self.assertEqual(sg.resolve_saves('SARC0002', self.slots, self.saves), {'SARC0002'})
        self.assertEqual(sg.resolve_saves('sarc0002', self.slots, self.saves), {'SARC0002'})

    def test_in_game_name_beats_its_own_autosave(self):
        self.assertEqual(sg.resolve_saves("Child's Play", self.slots, self.saves), {'SARC0003'})
        self.assertEqual(sg.resolve_saves('childs play', self.slots, self.saves), {'SARC0003'})
        self.assertEqual(sg.resolve_saves('child', self.slots, self.saves), {'SARC0003'})

    def test_lists_and_all(self):
        self.assertEqual(sg.resolve_saves('child, SARC0002', self.slots, self.saves), {'SARC0003', 'SARC0002'})
        self.assertEqual(sg.resolve_saves(None, self.slots, self.saves),
                         {'SARC0003', 'SARC0015', 'SARC0002', 'SARC0001'})

    def test_unknown_and_ambiguous(self):
        with self.assertRaises(core.Stop) as e:
            sg.resolve_saves('nope', self.slots, self.saves)
        self.assertEqual(e.exception.code, 'no_save')
        with self.assertRaises(core.Stop) as e:
            sg.resolve_saves('fresh', self.slots, self.saves)
        self.assertEqual(e.exception.code, 'ambiguous_save')

    def test_labels(self):
        self.assertEqual(sg.save_label('SARC0003', self.saves), 'SARC0003 "Child\'s Play"')
        self.assertEqual(sg.save_label('SARC9999', self.saves), 'SARC9999')


class Release(unittest.TestCase):
    def test_release_zip_ships_the_findings(self):
        """The portable zip must carry docs/, so the console findings travel with the download."""
        import importlib.util
        import tempfile
        import zipfile
        spec = importlib.util.spec_from_file_location('build_release', ROOT / 'scripts' / 'build_release.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as td:
            mod.DIST = Path(td)
            z = mod.portable_zip('test')
            names = zipfile.ZipFile(z).namelist()
        self.assertTrue(any(n.endswith('docs/FINDINGS.md') for n in names), names[:5])

    def test_version_mirrors(self):
        ch = (ROOT / 'CHANGELOG.md').read_text('utf-8')
        self.assertIn(f'## {__version__}', ch)
        st = (ROOT / 'STATE.md').read_text('utf-8')
        self.assertIn(__version__, st)
        comp = json.loads((ROOT / 'uabs-companion.json').read_text('utf-8'))
        self.assertEqual(comp['id'], 'gta6-save-forge')

    def test_no_private_details_tracked(self):
        me = [] if os.environ.get('CI') else [r'\b' + re.escape(x) + r'\b' for x in
                                              {Path.home().name, os.environ.get('USERNAME', ''), os.environ.get('USER', '')} if len(x) > 2]
        bad = re.compile('(' + '|'.join(me + [r'[A-Z]:[\\/]Users[\\/]', r'@gmail\.com', r'AppData[\\/]Local[\\/]Temp']) + ')', re.I)
        for p in ROOT.rglob('*'):
            if p.is_file() and p.suffix in ('.py', '.md', '.json', '.txt', '.ps1', '.bat', '.cmd', '.toml', '.yml') \
                    and not any(x in p.parts for x in ('workspace', '.venv', '.git', 'build', 'lessons', 'lesson-inbox')):
                self.assertIsNone(bad.search(p.read_text('utf-8', 'replace')), str(p))

    def test_knowledge_ids_are_hex(self):
        lim = catalog.limits()
        for g in list(lim['dropped_from_saved_outfits']) + lim['kept_in_saved_outfits']['ids']:
            self.assertTrue(presets.hex8(g), g)
        for who_map in (lim.get('nsfw_and_notable_hashes') or {}).values():
            for g in who_map.values():
                self.assertTrue(presets.hex8(g), g)


if __name__ == '__main__':
    unittest.main()
