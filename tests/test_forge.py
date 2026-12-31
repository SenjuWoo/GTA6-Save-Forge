import io
import json
import os
import re
import shlex
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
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

    def test_layer_keeps_two_pieces_on_one_spot(self):
        r = self.mk('black sarong, pleated mini skirt')
        self.assertIn('b348c562', self.ids(r))
        self.assertNotIn('6393b674', self.ids(r))
        self.assertTrue(any('--layer' in w for w in r['warnings']))
        self.assertNotIn('layered', r['outfit'])
        r = self.mk('black sarong, pleated mini skirt', layer=True)
        self.assertIn('b348c562', self.ids(r))
        self.assertIn('6393b674', self.ids(r))
        self.assertTrue(r['outfit']['layered'])
        p = presets.new('t')
        p['outfits'].append(r['outfit'])
        presets.validate(p)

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

    def test_look_backup_hook_keeps_the_own_look_from_items(self):
        class E:
            def __init__(self, ch):
                self.ch, self.paths = ch, []

            def get(self, path):
                self.paths.append(path)
                return {'charLooks': {'characters': {'lucia': self.ch}}}
        own = {'records': {'3db5f65a': [['11223344', '44e21c90']]}, 'size': 99}
        e = E({'now': 'own', 'own': own})
        saveops._looks_backup_hook('lucia')(e, 'f1', 'SARC0001')
        self.assertTrue(e.paths[0].startswith('/api/items?file='))   # Save Garage serves 'own' there, not /api/charlooks/now
        kept, _ = looks.load_look_backup('lucia')
        self.assertEqual(kept, own)
        # a later swap (the character already wears a look) keeps the first copy
        saveops._looks_backup_hook('lucia')(E({'now': 'vicki'}), 'f1', 'SARC0001')
        self.assertEqual(looks.load_look_backup('lucia')[0], own)
        self.assertEqual(saveops._summarize_inspection({'charlooks': {'characters': {'lucia': {'now': 'vicki'}}}})['playermodels'],
                         'lucia=vicki')

    def test_a_second_outfit_never_replaces_the_kept_own_look(self):
        def own(*kits):
            return {'now': 'own', 'own': {'records': {'3db5f65a': [['11223344', '44e21c90']],
                                                      looks.WORN: [[k, '44e21c90'] for k in kits]}, 'size': 99}}

        class E:
            def __init__(self, ch):
                self.ch = ch

            def get(self, path):
                return {'charLooks': {'characters': {'lucia': self.ch}}}

        def edit(ch, save='SARC0002', outfit=None, out=None):
            saveops._looks_backup_hook('lucia', outfit, out)(E(ch), 'f', save)
            return looks.load_look_backup('lucia')[0]
        a, b = {'pieces': [['aaaaaaaa', ['s1']], ['00000001', ['s2']]]}, {'pieces': [['bbbbbbbb', ['s1']]]}
        first = own('00000001', '00000002')                      # 00000001 is hers and part of outfit A too
        self.assertEqual(edit(first, outfit=a), first['own'])
        self.assertEqual(edit(own('00000001', 'aaaaaaaa'), 'SARC0002-edited', outfit=b, out='x/next'), first['own'])
        self.assertEqual(edit(own('00000001', 'bbbbbbbb'), 'next'), first['own'])      # any later look edit
        gone = own('00000001')                                    # no worn record at all: nothing better to keep
        del gone['own']['records'][looks.WORN]
        self.assertEqual(edit(gone, 'next'), first['own'])
        other = own('00000007')                                   # another save is copied, then this one's copy comes back
        self.assertEqual(edit(other, 'SARC0003'), other['own'])
        self.assertEqual(edit(own('bbbbbbbb'), 'next'), first['own'])
        changed = own('00000001', '00000005')                     # the outfit is off again: a new copy
        self.assertEqual(edit(changed, 'next'), changed['own'])

    def test_save_garage_164_builders(self):
        e = looks.build_charlooks_edit('lucia', preset='vicki', parts=['face', 'hair'], own_skin=True, redraw=True)
        self.assertEqual(e['charLooks']['lucia'], {'preset': 'vicki', 'parts': ['face', 'hair'], 'ownSkin': True,
                                                   'redraw': True})
        self.assertTrue(looks.build_charlooks_edit('jason', preset='hitman', add_pieces=True)['charLooks']['jason']['addPieces'])
        with self.assertRaises(core.Stop):
            looks.build_charlooks_edit('lucia', sliders={'e52a2d00': 'f944e496'}, redraw=True)
        # resetShape goes alone (Save Garage refuses it next to anything else)
        self.assertEqual(looks.build_reset_sliders_edit('jason'),
                         {'charLooks': {'experimental': True, 'jason': {'resetShape': True}}})
        r = looks.build_restore_edit('lucia', {'records': {'3db5f65a': []}}, anyway=True)['charLooks']['lucia']['restore']
        self.assertIs(r['anyway'], True)
        with self.assertRaises(core.Stop):
            looks.build_restore_edit('lucia', None, anyway=True)
        d = looks.build_npcdress_edit('lucia', ['28d00594'], wear=True)['npcDress']
        self.assertIs(d['force'], True)                     # wear implies force
        self.assertIs(d['wear'], True)
        self.assertNotIn('force', looks.build_npcdress_edit('lucia', ['28d00594'])['npcDress'])

    def test_headswap_skin_choice(self):
        self.assertEqual(looks.headswap_parts({'ownSkin': True}, 'look'), (['face', 'hair', 'body'], False, mock.ANY))
        self.assertEqual(looks.headswap_parts({'ownSkin': True}, 'own')[:2], (['face', 'hair'], True))
        # a look with no other skin (faceOnly) never sends ownSkin, which Save Garage would refuse
        self.assertEqual(looks.headswap_parts({'ownSkin': False}, 'own')[:2], (['face', 'hair'], False))
        with self.assertRaises(core.Stop):
            looks.headswap_parts(None, 'grey')

    def test_glitch_catalogue_opens_a_save_and_closes_it(self):
        # Save Garage serves /api/mymods/char only for an open save (?file=, else 404 no_slot)
        home = self._fake_sg_home()
        os.environ['SAVEGARAGE_HOME'] = str(home)
        save = Path(self.tmp.name) / 'SARC0015'
        save.write_bytes(b'x')
        calls = []

        class Eng:
            def post(self, path, body=None, **k):
                calls.append(('post', path, body))
                return {}

            def get(self, path, **k):
                calls.append(('get', path))
                if 'file=' not in path:
                    raise core.Stop('Save Garage refused /api/mymods/char?cat=1: no_slot', code='no_slot')
                return {'catalogue': [{'id': 'aa', 'n': 'Rose tattoo', 'k': 'tattoo', 'c': 'lucia'},
                                      {'id': 'bb', 'n': 'Bob', 'k': 'hair', 'c': 'lucia'}], 'models': ['m']}

        with mock.patch.object(sg, 'newest_cloud_copy', lambda: save), \
                mock.patch.object(sg, 'open_local', lambda e, p: ('sel1', 'SARC0015')):
            r = looks.glitch_catalogue(refresh=True, e=Eng(), kind='tattoo')
        self.assertEqual((r['total'], [x['id'] for x in r['kits']]), (2, ['aa']))
        self.assertIn(('get', '/api/mymods/char?cat=1&file=SARC0015'), calls)
        self.assertEqual(calls[-1], ('post', '/api/local-close', {'selectionId': 'sel1'}))
        with mock.patch.object(sg, 'newest_cloud_copy', lambda: None):
            with self.assertRaises(core.Stop) as c:
                looks.glitch_catalogue(refresh=True, e=Eng())
        self.assertEqual(c.exception.code, 'no_save_file')

    def test_needs_save_garage_version(self):
        home = self._fake_sg_home()
        (home / 'engine' / 'app.py').write_text("VERSION = '1.62.0'\n", 'utf-8')
        os.environ['SAVEGARAGE_HOME'] = str(home)
        self.assertEqual(sg.vtuple('1.64.0'), (1, 64, 0))
        sg.needs('1.62.0', 'x')
        with self.assertRaises(core.Stop) as c:
            sg.needs('1.64.0', 'The render redraw')
        self.assertEqual(c.exception.code, 'save_garage_too_old')
        os.environ['SAVEGARAGE_HOME'] = self.tmp.name + '/nope'
        sg.needs('99.0.0', 'x')                             # no Save Garage: never a blocker for a dry run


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

    def test_layer_and_untested_flags_reach_the_edit(self):
        p, _ = presets.load()
        edit, _, _ = commands.plan_save(self.lucia(worn=None), [p['outfits'][0]], catalog.limits())
        self.assertNotIn('allowSlotClash', edit)
        self.assertNotIn('allowUntested', edit['lucia'])
        edit, _, _ = commands.plan_save(self.lucia(worn=None), [p['outfits'][0]], catalog.limits(), layer=True,
                                        allow_untested=True)
        self.assertIs(edit['allowSlotClash'], True)           # top level, as Save Garage 1.64.0 reads it
        self.assertIs(edit['lucia']['allowUntested'], True)   # per character
        # an outfit the maker layered turns the relax on by itself
        edit, _, _ = commands.plan_save(self.lucia(worn=None), [dict(p['outfits'][0], layered=True)], catalog.limits())
        self.assertIs(edit['allowSlotClash'], True)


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
        self.assertEqual(d['whatYouGet']['edit']['world']['health'], 250)       # the engine takes a number only
        self.assertEqual(d['whatYouGet']['edit']['world']['levels']['lucia']['muscle'], 4)
        code, d = self.run_cli('world', 'set', '--armour', '50', '--time', '10:30', '--dry-run')
        self.assertEqual((code, d['code']), (2, 'bad_args'))                    # it would write the time and drop this
        code, d = self.run_cli('world', 'set', '--armour', 'full', '--dry-run')
        self.assertEqual(d['whatYouGet']['edit']['world']['armour'], 'full')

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


class PickSaveTests(unittest.TestCase):
    """Read commands answered from the newest save whatever --save said."""
    SLOTS = [{'file': 'sdimg_SAVEDATASARC0001'}, {'file': 'sdimg_SAVEDATASARC0002'}]
    SAVES = {'SARC0001': {'savedAt': '2026-12-01', 'title': 'First'}, 'SARC0002': {'savedAt': '2026-12-20', 'title': 'Second'}}

    def pick(self, save):
        from types import SimpleNamespace
        from gta6forge import saveops
        a = SimpleNamespace(save=save)
        return saveops._pick_save(a, self.SLOTS, self.SAVES), a

    def test_the_named_save_or_the_newest(self):
        self.assertEqual(self.pick('SARC0001')[0], 'SARC0001')
        pick, a = self.pick(None)
        self.assertEqual(pick, 'SARC0002')
        self.assertIn('SARC0002', a.answered_from)

    def test_a_save_that_is_not_there_is_refused(self):
        from gta6forge.core import Stop
        with self.assertRaises(Stop):
            self.pick('SARC0099')

    def test_no_reader_picks_the_newest_by_itself(self):
        from gta6forge import saveops
        text = Path(saveops.__file__).read_text(encoding='utf-8')
        self.assertEqual(text.count("pick = max("), 1, 'a read command ignores --save')


class FakeEngine:
    """Stands in for the Save Garage engine: any write or send fails the test."""

    def __init__(self, *a, **k):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def state(self):
        return {'xboxCloud': {'canRestore': True}}

    def job(self, *a, **k):
        raise AssertionError(f'engine job started: {a}')

    def post(self, *a, **k):
        raise AssertionError(f'engine post: {a}')


class AgentContract(Env):
    """Every claim AGENTS.md makes, run."""
    CEILING = 8 * 1024

    def run_raw(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = cli.main(list(args))
            except SystemExit as e:
                code = e.code
        return code, out.getvalue(), err.getvalue()

    def test_agents_md_is_the_one_contract_and_its_commands_parse(self):
        agents = (ROOT / 'AGENTS.md').read_text('utf-8')
        self.assertLess(len(agents.encode('utf-8')), 6 * 1024)
        self.assertEqual((ROOT / 'CLAUDE.md').read_text('utf-8').strip(), '@AGENTS.md')
        named = re.findall(r'`gta6forge ([^`]+)`', agents)
        self.assertGreaterEqual(len(named), 6)
        ap = cli.build_parser()
        for c in named:
            ap.parse_args(shlex.split(c))          # every command the contract names exists with those flags
        skill = (ROOT / 'skills' / 'gta6-save-forge' / 'SKILL.md').read_text('utf-8')
        self.assertNotIn('<!--', skill)
        self.assertNotRegex(skill, r'(?i)exit `?0`? done')  # the contract is not repeated in the skill
        self.assertIn('gta6forge guide', skill)

    def test_listings_stay_under_8kb_compact_by_default(self):
        sub = cli._subparsers(cli.build_parser())
        drill = [('guide', n) for n in sub.choices]
        drill += [('guide', n, act) for n, p in sub.choices.items() if cli._subparsers(p)
                  for act in cli._subparsers(p).choices]
        for args in [('guide',), ('capabilities',), ('doctor',), ('plan', 'make lucia thicc')] + drill:
            code, out, err = self.run_raw(*args, '--json')
            self.assertLess(len(out.encode('utf-8')), self.CEILING, args)
            self.assertEqual(out.count('\n'), 1, args)      # one compact line when not a terminal
            json.loads(out)
        self.assertLess(len(self.run_raw('guide', '--json')[1].encode('utf-8')), 5000)  # the first call of a session
        code, out, _ = self.run_raw('guide', '--full', '--json')
        d = json.loads(out)
        self.assertTrue(all('options' in c for c in d['commands']))
        looks_cmd = next(c for c in d['commands'] if c['command'] == 'looks')
        self.assertIn('apply', [x['action'] for x in looks_cmd['actions']])

    def test_guide_drills_into_one_command(self):
        code, out, _ = self.run_raw('guide', 'looks', 'apply', '--json')
        d = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual([x['action'] for x in d['actions']], ['apply'])
        flags = {f for o in d['actions'][0]['options'] for f in o['flags']}
        self.assertTrue({'--preset', '--body', '--fat', '--dry-run', '--cloud'} <= flags)
        for args, nxt in ((('guide', 'nope'), 'gta6forge guide'), (('guide', 'looks', 'nope'), 'gta6forge guide looks')):
            code, out, _ = self.run_raw(*args, '--json')
            d = json.loads(out)
            self.assertEqual((code, d['code'], d['next']), (2, 'bad_args', nxt))

    def test_usage_error_is_one_json_envelope(self):
        for args, nxt in ((['--json', 'looks', 'apply', '--nope'], 'gta6forge guide looks apply'),
                          (['--json', 'bogus'], 'gta6forge guide'),
                          (['looks', '--json'], 'gta6forge guide looks'),
                          (['--json', 'plan'], 'gta6forge guide plan'),
                          (['looks', 'apply', '--fat', '9', '--json'], 'gta6forge guide looks apply')):
            code, out, err = self.run_raw(*args)
            self.assertEqual((code, err), (2, ''), args)
            d = json.loads(out)
            self.assertEqual((d['ok'], d['code'], d['next']), (False, 'bad_args', nxt), args)
            self.assertTrue(d['error'] and d['fix'], args)
            self.assertNotIn('choose from', d['error'])

    def test_help_and_version_start_nothing(self):
        with mock.patch.object(sg, 'Engine', side_effect=AssertionError('engine started')), \
                mock.patch('builtins.input', side_effect=AssertionError('prompted')):
            for args in (['--version'], ['--help'], ['looks', 'apply', '--help'], ['guide', '--help']):
                code, out, err = self.run_raw(*args)
                self.assertEqual(code, 0, args)
                self.assertTrue(out, args)
            self.assertIn(__version__, self.run_raw('--version')[1])

    def test_no_prompt_off_a_terminal(self):
        with mock.patch('builtins.input', side_effect=AssertionError('prompted')):
            code, out, _ = self.run_raw('--json')                  # no command: the menu prints the guide
            self.assertEqual(code, 0)
            self.assertEqual(len(json.loads(out)['categories']), 7)
            with mock.patch.object(sg, 'Engine', FakeEngine):
                code, out, _ = self.run_raw('restore', '--json')
            self.assertEqual((code, json.loads(out)['code']), (2, 'needs_yes'))
            slots = [{'file': 'sdimg_SAVEDATASARC0003'}]
            saves = {'SARC0003': {'title': 'Test', 'savedAt': '2026-12-13T02:05:23+00:00'}}
            with mock.patch.object(sg, 'Engine', FakeEngine), \
                    mock.patch.object(sg, 'xbox_open', lambda e: ('sel', slots, saves)), \
                    mock.patch.object(sg, 'upload', side_effect=AssertionError('sent')):
                code, out, _ = self.run_raw('world', 'set', '--health', 'full', '--cloud', '--json')
            d = json.loads(out)
            self.assertEqual(code, 0)
            self.assertTrue(d['dryRun'])
            self.assertEqual(d['results'][0]['result'], 'would patch')

    def test_listings_default_to_20_rows_and_full_lifts_it(self):
        ap = cli.build_parser()
        for args in (['looks', 'list'], ['catalog'], ['outfits-builtin'], ['items', 'search'], ['teleport', 'list'],
                     ['looks', 'glitch-catalog']):
            self.assertEqual(ap.parse_args(args).limit, 20, args)
            self.assertTrue(ap.parse_args(args + ['--full']).full, args)
        spots = [{'id': f's-{i}', 'area': 'Vice City', 'name': f'Vice City spot #{i}', 'what': '', 'n': i,
                  'kind': 'save', 'x': -1364.527344, 'y': 372.520416, 'z': 2.400885} for i in range(150)]
        with mock.patch.object(sg, 'teleport_spots', lambda home=None: {'spots': spots, 'areas': ['Vice City']}):
            code, out, _ = self.run_raw('teleport', 'list', '--json')
            self.assertEqual(json.loads(out)['count'], 20)
            self.assertLess(len(out.encode('utf-8')), self.CEILING)
            code, out, _ = self.run_raw('teleport', 'list', '--full', '--json')
            self.assertEqual(json.loads(out)['count'], 150)

    def test_sliders_drop_kit_ids_unless_full(self):
        home = LooksAndSaveOps._fake_sg_home(self)
        os.environ['SAVEGARAGE_HOME'] = str(home)
        code, out, _ = self.run_raw('looks', 'sliders', '--json')
        d = json.loads(out)
        self.assertEqual(code, 0)
        self.assertTrue(all('options' not in s and s['steps'] >= 2 for s in d['sliders']))
        d = json.loads(self.run_raw('looks', 'sliders', '--full', '--json')[1])
        self.assertTrue(all(s['options'] for s in d['sliders']))

    def test_unknown_look_stops_a_dry_run(self):
        with mock.patch.object(looks, 'look_ids', return_value={'andrea', 'mandy', 'own'}):
            code, out, _ = self.run_raw('looks', 'apply', '--preset', 'andra', '--dry-run', '--json')
            d = json.loads(out)
            self.assertEqual((code, d['code']), (2, 'unknown_look'))
            self.assertIn('andrea', d['error'])
            self.assertEqual(d['next'], 'gta6forge looks list --query andrea')
            code, out, _ = self.run_raw('looks', 'apply', '--preset', 'Andrea', '--dry-run', '--json')
            self.assertEqual(code, 0)
            self.assertTrue(json.loads(out)['dryRun'])
        # catalogue unreadable (no Save Garage): a note in the result, never a blocker
        code, out, _ = self.run_raw('looks', 'apply', '--preset', 'whatever', '--dry-run', '--json')
        self.assertEqual(code, 0)
        self.assertTrue(any('not checked' in x for x in json.loads(out)['whatYouGet']['expect']))

    def test_look_ids_read_the_version_cache(self):
        home = LooksAndSaveOps._fake_sg_home(self)
        (home / 'engine' / 'app.py').write_text("VERSION = '9.9.9'\n", 'utf-8')
        os.environ['SAVEGARAGE_HOME'] = str(home)
        self.assertIn(f'-v{looks.CACHE_SCHEMA}-', looks._looks_cache_path('9.9.9').name)  # new fields re-read old caches
        core.write_json(looks._looks_cache_path('9.9.9'),
                        {'looks': [{'id': 'Andrea', 'who': 'lucia'}, {'id': 'hitman', 'who': 'jason'}]})
        self.assertEqual(looks.look_ids(), {'andrea', 'hitman'})
        self.assertIsNone(looks.check_look('hitman'))
        with self.assertRaises(core.Stop) as c:
            looks.check_look('hitmen')
        self.assertEqual(c.exception.code, 'unknown_look')

    def test_headswap_and_164_options_dry_run(self):
        home = LooksAndSaveOps._fake_sg_home(self)
        (home / 'engine' / 'app.py').write_text("VERSION = '1.64.0'\n", 'utf-8')
        os.environ['SAVEGARAGE_HOME'] = str(home)
        core.write_json(looks._looks_cache_path('1.64.0'), {'looks': [
            {'id': 'vicki', 'who': 'lucia', 'confirmed': True, 'ownSkin': True, 'redraw': True},
            {'id': 'andrea', 'who': 'lucia', 'confirmed': True, 'ownSkin': False},
            {'id': 'hitman', 'who': 'jason', 'confirmed': True, 'ownSkin': True, 'addPieces': True}]})

        def edit(*args):
            code, out, err = self.run_raw('looks', *args, '--dry-run', '--json')
            self.assertEqual(code, 0, out + err)
            d = json.loads(out)
            return d, next(iter(v for k, v in d['whatYouGet']['edit']['charLooks'].items() if k != 'experimental'))

        d, e = edit('headswap', '--preset', 'vicki')
        self.assertEqual(e, {'preset': 'vicki', 'parts': ['face', 'hair', 'body']})
        self.assertEqual(d['whatYouGet']['evidence'], 'experimental-confirmed')
        self.assertTrue(d['whatYouGet']['expect'][0].startswith('Head swap (look skin)'))
        _, e = edit('headswap', '--preset', 'vicki', '--skin', 'own')
        self.assertEqual(e['parts'], ['face', 'hair'])
        self.assertIs(e['ownSkin'], True)
        _, e = edit('headswap', '--preset', 'andrea', '--skin', 'own')
        self.assertNotIn('ownSkin', e)
        _, e = edit('apply', '--who', 'jason', '--preset', 'hitman', '--add-pieces')
        self.assertIs(e['addPieces'], True)
        d, e = edit('reset-sliders')
        self.assertEqual(e, {'resetShape': True})
        # a head without the body on a look that brings its own skin says how to match it
        d, _ = edit('apply', '--preset', 'vicki', '--parts', 'face,hair')
        self.assertTrue(any('lighter or darker' in x for x in d['whatYouGet']['expect']))
        for bad in (('apply', '--preset', 'andrea', '--own-skin'), ('apply', '--preset', 'andrea', '--redraw'),
                    ('apply', '--preset', 'vicki', '--add-pieces')):
            code, out, _ = self.run_raw('looks', *bad, '--dry-run', '--json')
            self.assertEqual((code, json.loads(out)['code']), (2, 'bad_args'), bad)
        code, out, _ = self.run_raw('looks', 'dress', '--ids', '28d00594', '--wear', '--dry-run', '--json')
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)['whatYouGet']['edit']['npcDress']['force'], True)
        # an older engine moves cash waiting in the mailboxes on a stash edit: never reach it
        code, out, _ = self.run_raw('money', 'set', '--kind', 'stash', '--value', '5000', '--dry-run', '--json')
        self.assertEqual((code, json.loads(out)['code']), (2, 'save_garage_too_old'))

    def test_eyes_npc_wear_and_hand_mark_dry_run(self):
        # the lists come from the installed engine's own modules; the edits are the shapes 1.70.0 accepts
        home = LooksAndSaveOps._fake_sg_home(self)
        eng = home / 'engine'
        (eng / 'app.py').write_text("VERSION = '1.70.0'\n", 'utf-8')
        (eng / 'eyecolour.py').write_text("EYE_COLOURS = {'lucia': [{'kit': '9b098d4e', 'label': 'Own eyes'},"
                                          " {'kit': '56fa904d', 'label': 'Blue (PS5)'}], 'jason': []}\n", 'utf-8')
        (eng / 'npcwear.py').write_text("PIECES = {'10591fb9': {'who': 'lucia', 'label': 'Roxy Gold chain'},"
                                        " 'a1f5ca2e': {'who': 'lucia', 'label': 'Roxy Silver chain'},"
                                        " 'c3eec7e4': {'who': 'jason', 'label': 'Chrome Hearts pants'}}\n", 'utf-8')
        os.environ['SAVEGARAGE_HOME'] = str(home)
        self.addCleanup(lambda: [sys.modules.pop(m, None) for m in ('eyecolour', 'npcwear')])
        core.write_json(looks._looks_cache_path('1.68.0'), {'looks': [
            {'id': 'mandy', 'who': 'lucia', 'confirmed': True, 'coverage': {'face': 'full', 'hair': 'full', 'body': 'full'}},
            {'id': 'ped_1', 'who': 'lucia', 'confirmed': False, 'coverage': {'face': 'full', 'hair': 'none', 'body': 'full'}}]})

        def run(*args):
            code, out, err = self.run_raw('looks', *args, '--json')
            return code, json.loads(out)

        code, d = run('npc-wear', '--who', 'jason')
        self.assertEqual((code, d['offer']), (0, [{'id': 'c3eec7e4', 'label': 'Chrome Hearts pants'}]))
        code, d = run('eyes', '--colour', 'blue', '--dry-run')
        self.assertEqual(d['whatYouGet']['edit'], {'eyeColour': {'experimental': True, 'lucia': {'kit': '56fa904d'}}})
        code, d = run('npc-wear', '--piece', 'roxy gold,0xA1F5CA2E', '--dry-run')
        self.assertEqual(d['whatYouGet']['edit'], {'npcWear': {'experimental': True, 'lucia': {
            'kits': [['10591fb9', '44e21c90'], ['a1f5ca2e', '44e21c90']]}}})
        code, d = run('npc-wear', '--piece', 'roxy', '--dry-run')            # two match: never a guess
        self.assertEqual((code, d['code']), (2, 'bad_args'))
        # up to 1.67.0 the engine dropped both edits on the way to the save and answered no_change
        (eng / 'app.py').write_text("VERSION = '1.67.0'\n", 'utf-8')
        for args in (('eyes', '--colour', 'blue'), ('npc-wear', '--piece', 'roxy gold')):
            code, d = run(*args, '--dry-run')
            self.assertEqual((code, d['code']), (2, 'save_garage_too_old'), args)
        # up to 1.69.1 the worn outfit kept the old eyes and the game could show none; the pieces were fine
        (eng / 'app.py').write_text("VERSION = '1.69.1'\n", 'utf-8')
        code, d = run('eyes', '--colour', 'blue', '--dry-run')
        self.assertEqual((code, d['code']), (2, 'save_garage_too_old'))
        self.assertEqual(run('npc-wear', '--piece', 'roxy gold', '--dry-run')[0], 0)
        (eng / 'app.py').write_text("VERSION = '1.68.0'\n", 'utf-8')
        code, d = run('apply', '--preset', 'mandy', '--no-hand-mark', '--dry-run')
        self.assertIs(d['whatYouGet']['edit']['charLooks']['lucia']['omitMandyDecals'], True)
        self.assertFalse(any('drawing data' in x for x in d['whatYouGet']['expect']))
        code, d = run('apply', '--preset', 'ped_1', '--dry-run')
        self.assertTrue(any('hair (none)' in x for x in d['whatYouGet']['expect']))
        code, d = run('apply', '--preset', 'ped_1', '--no-hand-mark', '--dry-run')
        self.assertEqual((code, d['code']), (2, 'bad_args'))
        # an older Save Garage stops a 1.64.0 option with the fix, before anything starts
        (home / 'engine' / 'app.py').write_text("VERSION = '1.62.0'\n", 'utf-8')
        code, out, _ = self.run_raw('looks', 'reset-sliders', '--dry-run', '--json')
        self.assertEqual((code, json.loads(out)['code']), (2, 'save_garage_too_old'))

    def test_library_looks_beside_the_presets_are_offered(self):
        # 1.69.0 keeps 105 whole looks beside its presets, their clothes under 'npcOutfit'; a look with nothing to write
        # is off its list. Older versions have neither function.
        home = LooksAndSaveOps._fake_sg_home(self)
        eng = home / 'engine'
        old = ("def _presets():\n"
               "    return {('lucia', 'own'): {'name': 'Lucia'},\n"
               "            ('lucia', 'vicki'): {'name': 'Vicki', 'confirmed': True, 'outfit': [['aaaaaaaa', '44e21c90']]},\n"
               "            ('jason', 'alien'): {'name': 'Alien', 'gen': True, 'rawworn': True}}\n")
        new = old + ("def library():\n"
                     "    return {('lucia', 'cm_k13'): {'name': 'Baddie (look 0)', 'gen': True, 'library': True,\n"
                     "                                  'aka': 'Jack of Hearts', 'outfit': [],\n"
                     "                                  'npcOutfit': [['28d00594', '44e21c90']]},\n"
                     "            ('lucia', 'vicki'): {'name': 'not this one'}}\n"
                     "def empty(p):\n"
                     "    return bool(p.get('rawworn') and not p.get('worn') and not p.get('outfit'))\n")
        os.environ['SAVEGARAGE_HOME'] = str(home)
        self.addCleanup(lambda: sys.modules.pop('charlooks', None))

        def ids(version, engine):
            sys.modules.pop('charlooks', None)
            (eng / 'app.py').write_text(f"VERSION = '{version}'\n", 'utf-8')
            (eng / 'charlooks.py').write_text(engine, 'utf-8')
            shutil.rmtree(eng / '__pycache__', ignore_errors=True)
            return {x['id']: x for x in looks.catalogue(refresh=True, limit=None)}

        self.assertEqual(set(ids('1.68.0', old)), {'own', 'vicki', 'alien'})
        got = ids('1.69.0', new)
        self.assertEqual(set(got), {'own', 'vicki', 'cm_k13'})
        self.assertEqual(got['vicki']['name'], 'Vicki')
        self.assertTrue(got['cm_k13']['wholeBody'])
        self.assertFalse(got['cm_k13']['confirmed'])
        self.assertIn('not tested', got['cm_k13']['note'])
        self.assertEqual([x['id'] for x in looks.catalogue(query='hearts')], ['cm_k13'])
        self.assertIsNone(looks.check_look('cm_k13'))
        self.assertEqual([x['id'] for x in looks.closet('cm_k13')], ['28d00594'])
        self.assertEqual([x['id'] for x in looks.closet('vicki')], ['aaaaaaaa'])
        # 1.69.0's own route for the clothes made for a character: no NPC look needed, missing pieces named
        (eng / 'npcoutfits.py').write_text(
            "def of(p):\n"
            "    kits = p.get('outfit') or p.get('npcOutfit')\n"
            "    return [{'id': 'own', 'custom': [{'part': 'piece', 'hash': kits[0][0]}], 'missing': ['top']}] if kits else []\n"
            "AREAS = {'top': ('s1', 's9'), 'bra': ('s1',), 'hat': ('s5',)}\n"
            "def covers(kit, slot=None):\n"
            "    return {'28d00594': 'top', 'aaaaaaaa': 'bra'}.get(kit)\n", 'utf-8')
        self.addCleanup(lambda: sys.modules.pop('npcoutfits', None))

        def dress(*args):
            code, out, _ = self.run_raw('looks', 'dress', *args, '--dry-run', '--json')
            return code, json.loads(out)

        code, d = dress('--preset', 'cm_k13', '--as-outfit')
        self.assertEqual((code, d['whatYouGet']['edit']), (0, {'charLooks': {'experimental': True, 'lucia': {
            'custom': [{'part': 'piece', 'hash': '28d00594'}], 'bare': True}}}))
        self.assertTrue(any('drawing data' in x and 'top' in x for x in d['whatYouGet']['changes']))
        # a second outfit takes off what the first one has on the same part of the body, or on an unknown one
        looks.remember_put_on('lucia', ('SARC0001',), [['aaaaaaaa', ['s1']], ['bbbbbbbb', ['s5']], ['cccccccc', []]])
        code, d = dress('--preset', 'cm_k13', '--as-outfit')
        self.assertEqual(d['whatYouGet']['edit']['mmChar'], {'experimental': True, 'lucia': {'drop': ['aaaaaaaa', 'cccccccc']}})
        self.assertTrue(any('put on before (2 ' in x for x in d['whatYouGet']['changes']))
        looks.remember_put_on('lucia', ('SARC0001',), [['28d00594', ['s1', 's9']]])
        self.assertEqual(looks.put_on('lucia')['SARC0001']['pieces'], [['28d00594', ['s1', 's9']], ['bbbbbbbb', ['s5']]])
        for args, code in ((('--preset', 'own', '--as-outfit'), 'no_outfit'), (('--preset', 'nobody', '--as-outfit'), 'unknown_look'),
                           (('--ids', '28d00594', '--as-outfit'), 'bad_args'),
                           (('--preset', 'cm_k13', '--as-outfit', '--force'), 'bad_args')):
            self.assertEqual(dress(*args)[1]['code'], code, args)
        ids('1.68.0', old)
        self.assertEqual(dress('--preset', 'vicki', '--as-outfit')[1]['code'], 'save_garage_too_old')
        code, out, _ = self.run_raw('looks', 'apply', '--preset', 'cm_k13', '--dry-run', '--json')   # not "unknown look"
        self.assertEqual(json.loads(out)['code'], 'save_garage_too_old')

    def test_npc_wear_list_stays_small_with_thousands_of_pieces(self):
        # 1.68.0 offers over 2000 pieces per character; its hand-picked few come first
        home = LooksAndSaveOps._fake_sg_home(self)
        eng = home / 'engine'
        (eng / 'app.py').write_text("VERSION = '1.68.0'\n", 'utf-8')
        (eng / 'charlooks.py').write_text("NPC_WEAR_CURATED = frozenset({'63bdda43'})\n", 'utf-8')
        (eng / 'npcwear.py').write_text(
            "import charlooks\n"
            "PIECES = {'%08x' % i: {'who': 'jason', 'label': 'Gold chain (worn by Guard %d)' % i} for i in range(2500)}\n"
            "PIECES['63bdda43'] = {'who': 'jason', 'label': 'Gold chain'}\n", 'utf-8')
        os.environ['SAVEGARAGE_HOME'] = str(home)
        mods = ('charlooks', 'npcwear')
        [sys.modules.pop(m, None) for m in mods]
        self.addCleanup(lambda: [sys.modules.pop(m, None) for m in mods])

        def run(*args):
            code, out, err = self.run_raw('looks', 'npc-wear', '--who', 'jason', *args, '--json')
            if '--full' not in args:
                self.assertLess(len(out.encode('utf-8')), self.CEILING, args)
            return code, json.loads(out)

        code, d = run()
        self.assertEqual((code, d['total'], len(d['offer'])), (0, 2501, 20))
        self.assertEqual(d['offer'][0], {'id': '63bdda43', 'label': 'Gold chain', 'curated': True})
        code, d = run('--query', 'chain guard 249')                          # words by their start: 249, 2490-2499
        self.assertEqual((d['total'], d['offer'][0]['id']), (11, '000000f9'))
        self.assertEqual(len(run('--full')[1]['offer']), 2501)
        code, d = run('--piece', 'gold chain', '--dry-run')                  # a whole label beats rows that contain it
        self.assertEqual(d['whatYouGet']['edit']['npcWear']['jason']['kits'], [['63bdda43', '44e21c90']])
        code, d = run('--piece', 'chain', '--dry-run')                       # 2501 match: the error stays short
        self.assertEqual((code, d['code']), (2, 'bad_args'))
        self.assertIn('2491 more', d['error'])

    def test_a_skipped_look_part_stops_before_anything_is_written_or_sent(self):
        # 1.68.0 saves the other edits of a patch and only logs the look part it could not apply
        look = [{'t': 1, 'm': 'Skipped: Eye colour was not applied to this save (no_eye_kit), so your other edits were '
                              'saved without it.'}]
        pick = [{'t': 1, 'm': 'Skipped: Saved outfits no longer offered, skipped (Lucia): Red dress'}]

        class Engine(FakeEngine):
            log, posts = look, []

            def job(self, *a, **k):
                return {'status': 'done', 'log': self.log}

            def post(self, path, *a, **k):
                self.posts.append(path)
                return {}

            def get(self, path, **k):
                return b'edited'

        src = Path(self.tmp.name) / 'SARC0001'
        src.write_bytes(b'save')
        edit = Path(self.tmp.name) / 'edit.json'
        core.write_json(edit, {'money': [], 'eyeColour': {'experimental': True, 'lucia': {'kit': '56fa904d'}}})
        slots = [{'file': 'sdimg_SAVEDATASARC0003'}]

        def run(*args):
            code, out, _ = self.run_raw('patch', '--patch-file', str(edit), *args, '--json')
            return code, json.loads(out)

        with mock.patch.object(sg, 'Engine', Engine), mock.patch.object(sg, 'open_local', lambda e, p: ('sel', 'f')), \
                mock.patch.object(sg, 'xbox_open', lambda e: ('sel', slots, {})), \
                mock.patch.object(sg, 'upload', side_effect=AssertionError('sent')):
            code, d = run('--file', str(src))
            self.assertEqual((code, d['code']), (2, 'part_not_applied'))
            self.assertIn('no_eye_kit', d['error'])
            self.assertFalse(src.with_name('SARC0001-edited').exists())
            code, d = run('--cloud', '--yes')
            self.assertEqual((code, d['code']), (2, 'part_not_applied'))
            self.assertIn('/api/restore', Engine.posts)
            Engine.log = pick                                                # a pick left out: written, and said so
            code, d = run('--file', str(src))
            self.assertEqual((code, d['results'][0]['result']), (0, 'written'))
            self.assertIn('Red dress', d['results'][0]['skipped'][0])

    def test_plan_routes_head_swap_asks(self):
        for req in ('head swap lucia to vicki', 'fix the skin mismatch on my face swap', 'reset body sliders',
                    'reset my body shape'):
            code, out, _ = self.run_raw('plan', req, '--json')
            d = json.loads(out)
            self.assertEqual(d['command'], 'looks', req)
        self.assertIn('looks headswap', json.loads(self.run_raw('plan', 'head swap lucia', '--json')[1])['example'])

    def test_plan_routes_look_and_body_asks_to_looks(self):
        for req, want in (('make lucia thicc', 'looks'), ('make lucia look like andrea with thicc body', 'looks'),
                          ('give lucia a curvy body shape', 'looks'), ("list vicki's closet", 'looks'),
                          ('set fat to 0', 'world'), ('black bikini and heels', 'make'),
                          ('slim fit black dress', 'make'), ('make a red mini skirt', 'make')):
            code, out, _ = self.run_raw('plan', req, '--json')
            self.assertEqual(json.loads(out)['command'], want, req)
        d = json.loads(self.run_raw('plan', 'make lucia thicc', '--json')[1])
        self.assertIn('looks apply', d['example'])

    # an exact Save Garage catalogue size (1,306 looks, 7,045 items, 35 sliders...) goes stale on the next Save Garage
    # release; the live counts come from `capabilities`, so help, capabilities and the shipped docs quote none
    FIXED_COUNT = re.compile(r'\b\d{1,3},\d{3}\b|\b\d+ (?:NPC|body sliders?|game outfits|modded|completion modules|'
                             r'trophies|items|garments|looks|female nudist)\b', re.I)

    def test_no_fixed_catalogue_counts(self):
        texts = {'guide --full': self.run_raw('guide', '--full', '--json')[1],
                 'capabilities': json.dumps(saveops.CATEGORIES)}
        for doc in ('README.md', 'skills/gta6-save-forge/SKILL.md', 'pyproject.toml'):
            texts[doc] = (ROOT / doc).read_text('utf-8')
        for name, text in texts.items():
            self.assertEqual(self.FIXED_COUNT.findall(text), [], name)
        self.assertTrue(self.FIXED_COUNT.search('list/search 1,306 NPC looks'))   # the guard still bites

    def test_doctor_warns_on_skill_drift_and_dead_config(self):
        t = Path(self.tmp.name)
        src = t / 'src' / 'gta6-save-forge'
        src.mkdir(parents=True)
        (src / 'SKILL.md').write_text('new', 'utf-8')
        same, stale, absent = t / 'h1', t / 'h2', t / 'h3'
        for h, text in ((same, 'new'), (stale, 'old')):
            (h / 'gta6-save-forge').mkdir(parents=True)
            (h / 'gta6-save-forge' / 'SKILL.md').write_text(text, 'utf-8')
        absent.mkdir()
        res = {str(d.parent): p for d, p in cli.skill_drift(src, [same, stale, absent, t / 'no-agent-home'])}
        self.assertEqual(res, {str(same): '', str(stale): 'differs from source: SKILL.md', str(absent): 'not installed'})
        code, out, _ = self.run_raw('doctor', '--json')
        d = json.loads(out)
        self.assertTrue(any(c['check'] == 'SAVEGARAGE_HOME' and not c['ok'] and not c['required'] for c in d['checks']))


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


class Installer(unittest.TestCase):
    """Install.ps1 must run under Windows PowerShell 5.1, the shell its documented command starts (v0.9.0 did not)."""

    def test_python_c_arguments_survive_powershell_51(self):
        # 5.1 strips inner double quotes from a native argument: -c 'f("x")' reaches Python as f(x) -> NameError.
        # Every python -c in a .ps1 is written outer double, inner single.
        for ps1 in sorted(ROOT.glob('*.ps1')):
            for n, line in enumerate(ps1.read_text('utf-8').splitlines(), 1):
                m = re.search(r'\s-c\s+(.)', line)
                if not m or line.lstrip().startswith('#'):
                    continue
                self.assertEqual(m.group(1), '"', f'{ps1.name}:{n} -c argument must open with a double quote')
                body = re.match(r'"((?:[^"`]|`.)*)"', line[m.start(1):])
                self.assertTrue(body, f'{ps1.name}:{n} unterminated -c argument')
                self.assertNotIn('`"', body.group(1), f'{ps1.name}:{n} inner double quote')
                self.assertNotIn('$', body.group(1), f'{ps1.name}:{n} PowerShell would expand $ inside the -c text')

    @unittest.skipUnless(os.name == 'nt' and __import__('shutil').which('powershell.exe')
                         and __import__('shutil').which('python'), 'needs Windows PowerShell 5.1 and python on PATH')
    def test_dry_run_under_windows_powershell_51(self):
        """The documented shell, with PSModulePath cleared as a pwsh parent would leak it; -DryRun changes nothing."""
        import subprocess
        env = {k: v for k, v in os.environ.items() if k.upper() != 'PSMODULEPATH'}
        r = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File',
                            str(ROOT / 'Install.ps1'), '-DryRun'], capture_output=True, text=True, env=env, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('Dry run: nothing will be changed.', r.stdout)
        self.assertIn('(base interpreter)', r.stdout, r.stdout + r.stderr)      # the _base_executable probe ran
        self.assertNotIn('NameError', r.stdout + r.stderr)


class Release(unittest.TestCase):
    @staticmethod
    def builder():
        import importlib.util
        spec = importlib.util.spec_from_file_location('build_release', ROOT / 'scripts' / 'build_release.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_release_zip_ships_the_docs_but_not_the_art(self):
        """The zip carries the findings, agent contract and skill, never the README art."""
        import zipfile
        mod = self.builder()
        with tempfile.TemporaryDirectory() as td:
            mod.DIST = Path(td)
            z = mod.portable_zip('test')
            with zipfile.ZipFile(z) as zf:
                names = zf.namelist()
        for want in ('docs/FINDINGS.md', 'AGENTS.md', 'CLAUDE.md', 'README.md', 'skills/gta6-save-forge/SKILL.md',
                     'src/gta6forge/cli.py', 'src/gta6forge/knowledge/known-limits.json', 'gta6forge.cmd'):
            self.assertIn(f'GTA6-Save-Forge/{want}', names)
        self.assertFalse([n for n in names if 'presentation' in n or n.endswith(('.jpg', '.png', '.gif'))])
        self.assertFalse([n for n in names if '__pycache__' in n or '.egg-info' in n])

    # Named in the shipped docs but not meant to travel in the zip: the GitHub workflow runs on GitHub, dist/ is
    # what the builder writes, and workspace/ (with its sub-folders) is private data the forge creates at run time.
    # lesson-inbox/ is the maintainer's local (git-excluded) inbox and lesson.py belongs to the AI bundle.
    REPO_OR_RUNTIME_ONLY = {'release.yml', 'dist/', 'workspace/', 'workspace/look-backups/', 'cache/', 'logs/',
                            'look-backups/', 'previews/', 'share/', '.sgoutfit.json', 'lesson-inbox/', 'lesson.py'}
    SHIPPED_DOCS = ('AGENTS.md', 'CLAUDE.md', 'README.md', 'THIRD-PARTY.md', 'docs/FINDINGS.md',
                    'skills/gta6-save-forge/SKILL.md')

    @staticmethod
    def doc_file_names(text):
        """Backtick-quoted words that name a file (a known extension) or a folder (ends in /)."""
        out = set()
        for quoted in re.findall(r'`([^`\n]+)`', text):
            for w in quoted.split():
                if re.search(r'\.(md|py|cmd|ps1|bat|json|toml|txt|yml)$', w) or (w.endswith('/') and w[0] != '-'):
                    out.add(w)
        return out

    def test_release_zip_ships_every_file_the_docs_name(self):
        """Each file or folder the shipped docs name in backticks is in the zip, or on the explicit allowlist."""
        import fnmatch
        import zipfile
        mod = self.builder()
        with tempfile.TemporaryDirectory() as td:
            mod.DIST = Path(td)
            with zipfile.ZipFile(mod.portable_zip('test')) as zf:
                rel = [n.split('/', 1)[1] for n in zf.namelist()]
        for doc in self.SHIPPED_DOCS:
            self.assertIn(doc, rel)
            missing = []
            for name in sorted(self.doc_file_names((ROOT / doc).read_text('utf-8'))):
                if name in self.REPO_OR_RUNTIME_ONLY:
                    continue
                if name.endswith('/'):
                    found = any(r.startswith(name) or ('/' + name) in r for r in rel)
                else:   # a path from the root, or a bare name / glob as in the AGENTS map (cli.py, knowledge/*.json)
                    found = any(fnmatch.fnmatchcase(r, name) or fnmatch.fnmatchcase(r, '*/' + name) for r in rel)
                if not found:
                    missing.append(name)
            self.assertEqual(missing, [], f'{doc} names files the zip does not carry')
        for want in ('STATE.md', 'PLAN.md', 'DECISIONS.md', 'scripts/build_release.py', 'tests/run_tests.py',
                     'tests/test_forge.py', 'tests/fixtures/lucia-curated-codes.txt', 'pyproject.toml'):
            self.assertIn(want, rel)

    def test_clean_dist_drops_old_builds(self):
        mod = self.builder()
        with tempfile.TemporaryDirectory() as td:
            mod.DIST = Path(td)
            stale = ['gta6_save_forge-0.2.0-py3-none-any.whl', 'gta6_save_forge-0.2.0.tar.gz',
                     'GTA6-Save-Forge-win64.zip', 'SHA256SUMS.txt']
            for n in stale + ['keep.txt']:
                (Path(td) / n).write_text('x')
            mod.clean_dist()
            self.assertEqual(sorted(p.name for p in Path(td).iterdir()), ['keep.txt'])

    def test_version_mirrors(self):
        ch = (ROOT / 'CHANGELOG.md').read_text('utf-8')
        self.assertIn(f'## {__version__}', ch)
        st = (ROOT / 'STATE.md').read_text('utf-8')
        self.assertIn(__version__, st)
        comp = json.loads((ROOT / 'uabs-companion.json').read_text('utf-8'))
        self.assertEqual(comp['id'], 'gta6-save-forge')

    def test_no_private_details_tracked(self):
        # on the owner's PC also the user name and the drive layout above the checkout (public text names only SenjuWoo)
        me = [] if os.environ.get('CI') else [r'\b' + re.escape(x) + r'\b' for x in
                                              {Path.home().name, os.environ.get('USERNAME', ''), os.environ.get('USER', '')} if len(x) > 2]
        if not os.environ.get('CI'):
            me += [re.escape(str(ROOT.parent)), re.escape(ROOT.parent.as_posix())]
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
