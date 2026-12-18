"""Describe an outfit in plain words, get a saved outfit for Lucia or Jason.

"black bandeau, black sarong, gold hoops, heels" becomes garment ids with their states, checked against
what the game is known to keep. Built for two kinds of caller:

  * a person: the words go straight in (gta6forge make "...") and the forge picks the best match per piece, preferring
    garments the character owns and garments the game was seen keeping;
  * an AI agent: it reads the catalogue (gta6forge catalog ...), picks garment ids itself and passes them with
    --ids; the forge resolves states, applies the known limits and renders the preview the same way.

Lucia base layer by default: unless underwear is asked for, the two base-layer pieces go under the outfit in place of
the game's default underwear. "with underwear" (or --under keep) turns that off.
Jason nudist layer: added when nudist/naked/base-layer/commando/no-underwear words are asked for or with --under base.
"""
import hashlib
import re

from . import catalog

STOP = set('a an the and with plus or of in on to for her him she he lucia jason outfit look wearing wear some very really '
           'kind like style styled just only also that this'.split())

# request words -> words found in Save Garage's garment names/types (all lower case)
SYN = {
    'heels': ['stilettos', 'stiletto', 'courts', 'heels', 'heeled', 'pumps'], 'heel': ['stilettos', 'courts', 'heels'],
    'stilettos': ['stilettos', 'stiletto'], 'pumps': ['courts', 'pumps'],
    'sneakers': ['sneakers', 'trainers', 'eris'], 'trainers': ['trainers', 'sneakers', 'eris'], 'shoes': ['shoes'],
    'boots': ['boots', 'boot'], 'thigh': ['thigh'], 'sandals': ['sandals', 'sandal', 'flip'], 'slides': ['slides', 'sliders'],
    'socks': ['socks'], 'stockings': ['stockings', 'tights', 'hold'], 'tights': ['tights'], 'pantyhose': ['tights'],
    'fishnet': ['fishnet'], 'fishnets': ['fishnet'],
    'bandeau': ['bandeau', 'strapless'], 'tube': ['bandeau', 'tube', 'strapless'], 'strapless': ['strapless', 'bandeau'],
    'bra': ['bra', 'bralette'], 'bralette': ['bralette', 'bra'], 'underboob': ['bigness', 'underboob'],
    'crop': ['cropped', 'crop'], 'cropped': ['cropped', 'crop'], 'tank': ['tank'], 'tee': ['tee', 't-shirt', 'tshirt'],
    'shirt': ['shirt'], 'blouse': ['blouse', 'shirt'], 'halter': ['halter'], 'corset': ['corset'],
    'hoodie': ['hoodie'], 'hoody': ['hoodie'], 'sweater': ['sweater', 'jumper', 'knit'], 'cardigan': ['cardigan'],
    'jacket': ['jacket'], 'blazer': ['blazer'], 'coat': ['coat'], 'bomber': ['bomber'], 'racer': ['racer'],
    'trousers': ['trousers', 'pants', 'chinos', 'slacks'], 'pants': ['pants', 'trousers', 'jeans'], 'jeans': ['jeans'],
    'cargos': ['cargo', 'cargos'], 'suit': ['suit'], 'swim': ['swim'], 'trunks': ['swim', 'shorts'],
    'skirt': ['skirt'], 'mini': ['mini'], 'miniskirt': ['mini', 'skirt'], 'pleated': ['pleated'], 'sarong': ['sarong'],
    'dress': ['dress'], 'shorts': ['shorts'], 'hotpants': ['shorts', 'hot'], 'leggings': ['leggings'],
    'bikini': ['bikini'], 'swimsuit': ['swimsuit', 'swim'], 'thong': ['thong'], 'panties': ['briefs', 'panties', 'knickers', 'thong'],
    'boxers': ['boxer', 'briefs'], 'briefs': ['briefs'],
    'lingerie': ['lingerie', 'lace', 'bra'], 'lace': ['lace'], 'sequin': ['sequin'], 'glitter': ['glitter'],
    'hoops': ['hoop'], 'hoop': ['hoop'], 'earrings': ['earrings', 'earring', 'hoop', 'studs'],
    'necklace': ['necklace', 'chain', 'pendant'], 'chain': ['chain'], 'chains': ['chain', 'chains'],
    'bracelet': ['bracelet', 'bangle'], 'choker': ['choker'], 'watch': ['watch'], 'ring': ['ring'],
    'glasses': ['glasses', 'aviators', 'shades', 'sunglasses'], 'sunglasses': ['sunglasses', 'aviators', 'shades', 'glasses'],
    'shades': ['shades', 'sunglasses', 'aviators'], 'aviators': ['aviators'],
    'hat': ['hat', 'cap', 'beanie', 'visor'], 'cap': ['cap'], 'beanie': ['beanie'], 'visor': ['visor'], 'helmet': ['helmet'],
    'mask': ['mask'], 'gloves': ['gloves'], 'pasties': ['pasties'], 'bag': ['bag', 'purse'],
}
COLOURS = ['black', 'white', 'ivory', 'cream', 'red', 'pink', 'fuchsia', 'purple', 'lilac', 'blue', 'navy', 'teal', 'green',
           'olive', 'khaki', 'yellow', 'gold', 'silver', 'orange', 'brown', 'tan', 'camel', 'beige', 'gray', 'grey', 'nude',
           'burgundy', 'leopard', 'snakeskin', 'zebra', 'camo', 'denim', 'chartreuse', 'mint', 'coral', 'turquoise',
           'rose', 'champagne', 'bronze', 'copper', 'russet', 'midnight']
WANTS_BRA = re.compile(r'\b(bra|bralette|bikini top|bikini|lingerie|bandeau|pasties|corset)\b')
WANTS_PANTIES = re.compile(r'\b(panties|thong|briefs|knickers|bikini bottoms?|g-?string|lingerie|underwear on|boxers)\b')
KEEP_UNDER = re.compile(r'\b(with underwear|keep (the )?underwear|underwear on|modest)\b')
TOP_BASE = re.compile(r'\b(topless|no bra|braless|no top)\b')
BOTTOM_BASE = re.compile(r'\b(bottomless|no panties|commando|no underwear|nothing under(neath)?|no pants|without panties)\b')
CAT_HINT = {'thong': 'underwear', 'panties': 'underwear', 'bra': 'underwear', 'bralette': 'underwear', 'bikini': 'underwear',
            'lingerie': 'underwear', 'stockings': 'underwear', 'tights': 'underwear', 'fishnet': 'underwear',
            'heels': 'shoes', 'stilettos': 'shoes', 'sneakers': 'shoes', 'boots': 'shoes', 'sandals': 'shoes', 'socks': 'shoes',
            'skirt': 'bottoms', 'shorts': 'bottoms', 'sarong': 'bottoms', 'leggings': 'bottoms', 'jeans': 'bottoms', 'trousers': 'bottoms',
            'hoops': 'piercings', 'earrings': 'piercings', 'hat': 'hats', 'cap': 'hats', 'visor': 'hats',
            'glasses': 'glasses', 'sunglasses': 'glasses', 'aviators': 'glasses'}
FULL_BASE = re.compile(r'\b(nude|naked|nudist|nothing on|base layer( only)?)\b')


def words_of(text):
    return [w for w in re.split(r"[^a-z0-9'-]+", text.lower()) if w and w not in STOP]


def phrases(text):
    """The request split into pieces, with the underwear words taken out first."""
    t = text.lower()
    for rx in (KEEP_UNDER, TOP_BASE, BOTTOM_BASE, FULL_BASE):
        t = rx.sub(',', t)
    return [p.strip() for p in re.split(r',|;|\+|\band\b|\bwith\b|\bplus\b|\bover\b|\bunder\b|\bin\b', t) if p.strip()]


def _hay(x):
    return f'{x["name"]} {x["typeLabel"]} {x["type"]}'.lower()


def score(x, ws, colours, ward, lim, avoid, words=()):
    hay, name = _hay(x), x['name'].lower()
    s, hit = 0.0, 0
    for w in ws:
        c = CAT_HINT.get(w)
        if c and x['cat'] != 'costume':
            s += 3 if x['cat'] == c else -4
    for w in ws:
        alts = SYN.get(w, [w])
        if any(re.search(r'\b' + re.escape(a), name) for a in alts):
            s += 3
            hit += 1
        elif any(a in hay for a in alts):
            s += 2
            hit += 1
    if not hit:
        return None
    col = x['colour'].lower()
    for c in colours:
        s += 4 if c in col or c in name or (c == 'grey' and 'gray' in col) else -5
    own = set((ward or {}).get('owned') or [])
    if x['id'] in own:
        s += 1.5
    if x['id'] in ((ward or {}).get('shown') or {}):
        s += 1
    if x['id'] in set(lim['kept_in_saved_outfits']['ids']):
        s += 2
    if x['id'] in lim['dropped_from_saved_outfits']:
        s -= 100
    if x['cat'] == 'costume' and x['id'] not in set(lim['kept_in_saved_outfits']['ids']):
        s -= 3
    if any((a in hay or a in col) and a not in ws and a not in colours for a in avoid):
        s -= 6
    names = (ward or {}).get('states') or {}
    if words and any((names.get(st) or '').replace('_', '') in words for st in ((ward or {}).get('shown') or {}).get(x['id'], [])):
        s += 2
    s -= 0.002 * len(name)
    return s


def pick(items, phrase, ward, lim, avoid=(), taken=(), words=()):
    ws = words_of(phrase)
    colours = [w for w in ws if w in COLOURS]
    nouns = [w for w in ws if w not in COLOURS]
    if not nouns:
        return None, []
    scored = []
    for x in items:
        if x['id'] in taken:
            continue
        sc = score(x, nouns, colours, ward, lim, avoid, words)
        if sc is not None and sc > 0:
            scored.append((sc, x))
    scored.sort(key=lambda t: -t[0])
    return (scored[0][1] if scored else None), [x for _, x in scored[1:6]]


def choose_label(text, labels, used=(), name=None):
    """The game's outfit name: the one asked for (by words), else a low-key unused one picked from the description."""
    if name:
        n = name.lower().strip()
        for h, nm in labels.items():
            if nm.lower() == n or h == n:
                return h
        for h, nm in labels.items():
            if n in nm.lower():
                return h
    pool = sorted(h for h in labels if h not in used and h != 'cbe62f7c') or sorted(labels)
    i = int(hashlib.sha1(text.encode()).hexdigest(), 16) % len(pool)
    return pool[i]


def _assemble(text, chosen, alts, warn, unmatched, items, ward, lim, name, used_labels, under, who, ids=None, layered=False):
    by_id = {x['id']: x for x in items}
    low = (text or '').lower()
    words = set(words_of(low))
    words |= {'hoodup'} if 'hood up' in low else set()
    words |= {'hooddown'} if 'hood down' in low else set()
    kits, known_all = [], True
    pieces = {}
    want_top = want_bottom = want_jason = False

    if who == 'jason':
        jbase = (lim.get('base_layer_by_character') or {}).get('jason', {}).get('full') or {'id': '5de8bb60', 'state': '44e21c90'}
        want_jason = under == 'base' or (under != 'keep' and bool(FULL_BASE.search(low) or BOTTOM_BASE.search(low)))
        if want_jason and jbase['id'] not in {c['id'] for c in chosen}:
            kits.append([jbase['id'], jbase['state']])
            pieces[jbase['id']] = 'Nudist base layer (Jason)'
    else:
        base = lim['base_layer']
        mode = under or ('keep' if KEEP_UNDER.search(low) else 'base')
        want_top = mode == 'base' and (TOP_BASE.search(low) or FULL_BASE.search(low) or not WANTS_BRA.search(low))
        want_bottom = mode == 'base' and (BOTTOM_BASE.search(low) or FULL_BASE.search(low) or not WANTS_PANTIES.search(low))
        if want_top:
            kits.append([base['top']['id'], base['top']['state']])
            pieces[base['top']['id']] = 'Base layer (top)'
        if want_bottom:
            kits.append([base['bottom']['id'], base['bottom']['state']])
            pieces[base['bottom']['id']] = 'Base layer (bottom)'

    for x in chosen:
        if x['id'] in pieces:
            continue
        st, known = catalog.state_for(x['id'], ward, x, words)
        known_all &= known
        kits.append([x['id'], st])
        pieces[x['id']] = x['name']
        if x['id'] in lim['dropped_from_saved_outfits']:
            warn.append(f'{x["name"]}: {lim["dropped_from_saved_outfits"][x["id"]]["seen"]}')
        pair = lim['pairs'].get(x['id'])
        if pair and pair['needs'] not in {k[0] for k in kits} | {c['id'] for c in chosen}:
            kits.append([pair['needs'], '44e21c90'])
            pieces[pair['needs']] = by_id.get(pair['needs'], {}).get('name', pair['needs'])
            warn.append(f'added {pieces[pair["needs"]]}: {pair["why"]}')
        own = set((ward or {}).get('owned') or [])
        if ward and x['id'] not in own and x['cat'] == 'costume' and x['id'] not in set(lim['kept_in_saved_outfits']['ids']):
            warn.append(f'{x["name"]} is a costume piece {who.title()} does not own: the game may strip it from the saved outfit')
        if not known:
            warn.append(f'{x["name"]}: never seen worn in this save, so its state is Save Garage\'s best guess')
    if unmatched:
        warn.append('nothing matched: ' + '; '.join(f'"{u}"' for u in unmatched)
                    + f' (try other words, or "gta6forge catalog <word> --who {who}")')
    if not chosen and not kits:
        warn.append('the outfit is empty')
    labels = catalog.labels(ward)
    label = choose_label(low or ','.join(ids or []), labels, used_labels, name)
    outfit = {'name': (text or 'Custom outfit').strip()[:100], 'label': label, 'flag': 0, 'kits': kits, 'pieces': pieces}
    if not known_all:
        outfit['acknowledgeState'] = True
    if layered:
        outfit['layered'] = True      # two pieces on one spot: install sends Save Garage's allowSlotClash (1.64.0)
    base_info = {'full': bool(want_jason)} if who == 'jason' else {'top': bool(want_top), 'bottom': bool(want_bottom)}
    return {
        'character': who,
        'outfit': outfit,
        'labelName': labels.get(label),
        'pieces': [{'id': k[0], 'state': k[1], 'name': pieces.get(k[0])} for k in kits],
        'warnings': warn,
        'alternatives': alts,
        'baseLayer': base_info,
    }


def make(text, items, ward=None, ids=None, name=None, used_labels=(), avoid=(), under=None, who='lucia', variants=1,
         layer=False):
    """-> {'character', 'outfit', 'labelName', 'pieces', 'warnings', 'alternatives', 'baseLayer', 'variants'?}"""
    who = (who or 'lucia').lower()
    lim = catalog.limits()
    by_id = {x['id']: x for x in items}
    low = (text or '').lower()
    base = lim['base_layer']
    jbase = (lim.get('base_layer_by_character') or {}).get('jason', {}).get('full') or {'id': '5de8bb60', 'state': '44e21c90'}
    chosen, alts, warn, unmatched = [], {}, [], []
    cand_lists = []
    layered = False
    words = set(words_of(low))
    words |= {'hoodup'} if 'hood up' in low else set()
    words |= {'hooddown'} if 'hood down' in low else set()

    if ids:
        for g in ids:
            g = g.strip().lower()
            if who == 'lucia' and g in (base['top']['id'], base['bottom']['id']):
                continue
            if who == 'jason' and g == jbase['id'] and under != 'keep':
                continue
            x = by_id.get(g)
            if not x:
                warn.append(f'{g} is not a {who.title()} garment in Save Garage\'s catalogue; left out')
                continue
            chosen.append(x)
    else:
        slots = {}
        for ph in phrases(low):
            x, more = pick(items, ph, ward, lim, avoid, taken={c['id'] for c in chosen}, words=words)
            if not x:
                if words_of(ph):
                    unmatched.append(ph)
                continue
            if x['slot'] and x['slot'] in slots:
                if not layer:
                    warn.append(f'"{ph}" and "{slots[x["slot"]]}" use the same wardrobe slot; kept the first '
                                '(--layer keeps both)')
                    continue
                layered = True
                warn.append(f'"{ph}" layered with "{slots[x["slot"]]}" on one spot (experimental: the game may hide '
                            'the outfit on a console)')
            slots[x['slot']] = ph
            chosen.append(x)
            cand_lists.append([x] + more)
            alts[x['id']] = [{'id': a['id'], 'name': a['name']} for a in more]

    if ids and layer:
        seen = {}
        for x in chosen:
            if x.get('slot') and x['slot'] in seen:
                layered = True
            seen[x.get('slot')] = x['id']
    primary = _assemble(text, chosen, alts, list(warn), unmatched, items, ward, lim, name, used_labels, under, who, ids=ids,
                        layered=layered)
    nvar = max(1, int(variants or 1))
    if nvar == 1 or ids or not cand_lists:
        return primary

    # Build up to nvar distinct outfit variations by swapping alternative matches per phrase
    out_vars = [primary]
    seen_kits = {tuple(k[0] for k in primary['outfit']['kits'])}
    for step in range(1, 6):
        if len(out_vars) >= nvar:
            break
        for idx in range(len(cand_lists)):
            if len(out_vars) >= nvar:
                break
            cands = cand_lists[idx]
            if step >= len(cands):
                continue
            alt_chosen = list(chosen)
            alt_chosen[idx] = cands[step]
            if len({c['id'] for c in alt_chosen}) != len(alt_chosen):
                continue
            v = _assemble(f'{text} (var {len(out_vars) + 1})', alt_chosen, alts, [], unmatched, items, ward, lim,
                          None, used_labels, under, who, layered=layered)
            key = tuple(k[0] for k in v['outfit']['kits'])
            if key not in seen_kits:
                seen_kits.add(key)
                out_vars.append(v)
    primary['variants'] = out_vars
    return primary
