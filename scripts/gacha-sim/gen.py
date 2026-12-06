#!/usr/bin/env python3
"""Build gacha-sim data.json (+ optional portrait images).
usage: gen.py <srcdir with gacha.json char.json cn.json> <outdata.json> [<image outdir>]
"""
import json, sys, os, datetime as dt, re, urllib.request, io

here = os.path.dirname(os.path.abspath(__file__))
src, outjson = sys.argv[1], sys.argv[2]
imgdir = sys.argv[3] if len(sys.argv) > 3 else None

en = json.load(open(f'{src}/char.json'))
cn = json.load(open(f'{src}/cn.json'))
gacha_all = json.load(open(f'{src}/gacha.json'))
gacha = gacha_all['gachaPoolClient']

CLS = {'PIONEER': 'Vanguard', 'WARRIOR': 'Guard', 'TANK': 'Defender', 'SNIPER': 'Sniper',
       'CASTER': 'Caster', 'MEDIC': 'Medic', 'SUPPORT': 'Supporter', 'SPECIAL': 'Specialist'}
RAR = {'TIER_3': 3, 'TIER_4': 4, 'TIER_5': 5, 'TIER_6': 6}

# Operators newer than the EN data mirror: wiki name -> CN character id (rarity/class come from the CN table)
MANUAL = {
 'Bellone': 'char_4037_demetr', 'Closure': 'char_4228_closur', 'Crackborne': 'char_4225_tanya',
 "Kal'tsit Esperanta": 'char_1052_kalts2', 'Violet Mizutsune Orchid': 'char_1048_orchd2', 'Zinogre S Catapult': 'char_1049_catap2', 'Cairn': 'char_4214_cairn', "Ch'en the Dawnstreak": 'char_1050_chen3',
 'Haruka': 'char_4202_haruka', 'Hoshiguma the Breacher': 'char_1044_hsgma2', 'Kichisei': 'char_4203_kichi',
 'Leizi the Thunderbringer': 'char_1043_leizi2', 'Mantra': 'char_4204_mantra', 'Mutsumi Wakaba': 'char_4183_mortis',
 'Nasti': 'char_4212_nasti', 'Perfumer the Distilled': 'char_1022_flwr2', 'Pramanix the Prerita': 'char_1046_sbell2',
 'Record Keeper': 'char_4196_reckpr', 'Ripresa': 'char_4031_liesel', 'Sakiko Togawa': 'char_4182_oblvns',
 'SilverAsh the Reignfrost': 'char_1045_svash2', 'Snegurochka': 'char_4208_wintim', 'Snow Hunter': 'char_4211_snhunt',
 'Taraxacum': 'char_4222_taraxa', 'Titi': 'char_4056_titi', 'Uika Misumi': 'char_4184_dolris',
 'Ukusik': 'char_4224_turdus', 'Vetochki': 'char_4207_branch', 'Wang': 'char_2027_wang',
 'Zima the Raging Tide': 'char_1051_headb2',
}

ops = {}      # id -> dict(n, r, c)
byname = {}
for k, v in en.items():
    if k.startswith('char_'):
        byname.setdefault(v['name'].lower(), k)
for name, cid in MANUAL.items():
    v = cn[cid]
    assert v['rarity'] in RAR and v['profession'] in CLS, (name, cid)
    byname[name.lower()] = cid


def info(cid):
    v = en.get(cid) or cn[cid]
    return v


def add(cid, name=None):
    v = info(cid)
    ops[cid] = {'n': name or v['name'], 'r': RAR[v['rarity']], 'c': CLS[v['profession']]}


# ---------- banners
rows = [l.rstrip('\n').split('|') for l in open(f'{here}/banners.txt') if l.strip() and l[0] != '#']
release = {}
for l in open(f'{here}/release.txt'):
    n, d, lim = l.strip().split('|')
    release[n.lower()] = (d, lim == 'Y')

# game-data limited ops
limited = set()
gamepool = {}
for x in gacha:
    lp = x.get('limitParam')
    if lp and lp.get('limitedCharId'):
        limited.add(lp['limitedCharId'])
    s = dt.datetime.fromtimestamp(x['openTime'], dt.timezone.utc).date()
    gamepool.setdefault(s, []).append(x)

first_seen = {}
banners = []
for t, name, s, e, oplist in rows:
    ids = []
    for o in [x.strip() for x in oplist.split(', ')]:
        cid = byname[o.lower()]
        add(cid, o if cid in MANUAL.values() else None)
        ids.append(cid)
        first_seen[cid] = min(first_seen.get(cid, s), s)
    b = {'id': re.sub(r'[^a-z0-9]+', '-', f'{s}-{name}'.lower()).strip('-'), 'name': name, 'type': t,
         'start': s, 'end': e, 'ops': ids}
    banners.append(b)

# ---------- limited ops from release page
for n, (d, lim) in release.items():
    if lim and n in byname:
        limited.add(byname[n])
for b in banners:
    if b['type'] == 'link':
        for cid in b['ops']:
            limited.add(cid)

# ---------- full pool candidates
for k, v in en.items():
    if not k.startswith('char_') or v['rarity'] not in RAR or v.get('isNotObtainable'):
        continue
    if 'Headhunting' in (v.get('itemObtainApproach') or ''):
        add(k)

# ---------- availability date
known = {}
# operators in the very first (Starter) pool are available from launch
boot = gacha_all['newbeeGachaPoolClient'][0]['gachaPoolDetail']
for line in boot.split('\n'):
    if '/' in line and not line.startswith('<'):
        for n in line.split(' / '):
            cid = byname.get(n.strip().lower())
            if cid:
                known[cid] = '2020-01-16'
for cid, d in first_seen.items():
    known[cid] = min(known.get(cid, d), d)
for l in open(f'{here}/stdpools.txt'):
    d, names = l.strip().split('|')
    for n in names.split(', '):
        cid = byname.get(n.lower())
        if cid:
            known[cid] = min(known.get(cid, d), d)
for n, (d, lim) in release.items():
    cid = byname.get(n)
    if cid:
        known[cid] = min(known.get(cid, d), d)


def num(cid):
    return int(cid.split('_')[1])


avail = {}
LAUNCH = '2020-01-16'
for cid in ops:
    if cid in known:
        avail[cid] = known[cid]
for cid in sorted(ops, key=lambda c: (num(c) // 1000, num(c))):
    if cid in avail:
        continue
    n = num(cid)
    if n <= 300:
        avail[cid] = LAUNCH
    else:
        series = n // 1000
        prior = [avail[c] for c in avail if num(c) // 1000 == series and num(c) < n]
        avail[cid] = max(prior) if prior else LAUNCH
for cid, o in ops.items():
    o['a'] = avail[cid]
    o['l'] = 1 if cid in limited else 0
    appr = (en.get(cid) or cn[cid]).get('itemObtainApproach') or ''
    o['p'] = 1 if ('Headhunting' in appr or '招募寻访' in appr) else 0

# ---------- sanity: rate-up ops must be listed with right availability
for b in banners:
    for cid in b['ops']:
        assert ops[cid]['a'] <= b['start'], (b['name'], cid, ops[cid]['a'])

# ---------- split ops per rarity
for b in banners:
    b['up6'] = [c for c in b['ops'] if ops[c]['r'] == 6]
    b['up5'] = [c for c in b['ops'] if ops[c]['r'] == 5]
    b['up4'] = [c for c in b['ops'] if ops[c]['r'] == 4]
    del b['ops']

SERIES = {}
for s_, names_ in (
    ('cel', ["Exusiai the New Covenant", "Kal'tsit Esperanta", 'Lappland the Decadenza', 'Muelsyse', 'Nearl the Radiant Knight',
             'Rosmontis', 'SilverAsh the Reignfrost', 'Skadi the Corrupting Heart', 'Specter the Unchained',
             'Texas the Omertosa', 'Virtuosa', 'W', "Wiš'adel"]),
    ('fes', ['Chongyue', 'Dusk', 'Ling', 'Nian', 'Shu', 'Wang', 'Yu']),
    ('car', ["Ch'en the Holungday", 'Eyjafjalla the Hvít Aska', 'Gavial the Invincible', 'Hoshiguma the Breacher', 'Pepe']),
):
    for n_ in names_:
        SERIES[byname[n_.lower()]] = s_

for b in banners:
    if b['type'] == 'lim':
        b['primary'] = [c for c in b['up6'] if first_seen[c] == b['start']]
        b['series'] = next(SERIES[c] for c in b['primary'] + b['up6'] if c in SERIES)

# limited 6* of the same series that can show up as non-rate-up. Celebration limiteds return after one full Celebration
# banner has passed (W excepted); Festival and Carnival limiteds from the next banner of their series.
lim_banners = [b for b in banners if b['type'] == 'lim']
for b in lim_banners:
    k = [x['id'] for x in lim_banners if x['series'] == b['series']].index(b['id'])
    same = [x for x in lim_banners if x['series'] == b['series']]
    pool = []
    for cid, s_ in SERIES.items():
        if s_ != b['series'] or cid not in ops or cid in b['up6'] or ops[cid]['a'] > b['start']:
            continue
        debut = next((i for i, x in enumerate(same) if cid in x['primary']), None)
        gap = 1 if (s_ != 'cel' or ops[cid]['n'] == 'W') else 2
        if debut is None or k - debut >= gap:
            pool.append(cid)
    b['lpool'] = pool

json.dump({'banners': banners, 'ops': ops}, open(outjson, 'w'), ensure_ascii=False, separators=(',', ':'))

print('banners', len(banners), 'ops', len(ops))
for b in banners:
    if not b['up6']:
        print('no rate-up 6*:', b['name'])
    if b['type'] == 'lim' and len(b['primary']) != 2:
        print('limited banner without 2 primaries:', b['name'], [ops[c]['n'] for c in b['primary']])

# ---------- images
if imgdir:
    from PIL import Image
    os.makedirs(imgdir, exist_ok=True)
    base = 'https://raw.githubusercontent.com/yuanyan3060/ArknightsGameResource/main/'
    miss = []
    for cid in ops:
        out = f'{imgdir}/{cid}.webp'
        if os.path.exists(out):
            continue
        im = None
        for rel in (f'portrait/{cid}_1.png', f'portrait/{cid}_2.png', f'portrait/{cid}.png'):
            try:
                data = urllib.request.urlopen(base + rel, timeout=30).read()
                im = Image.open(io.BytesIO(data)).convert('RGBA')
                break
            except Exception:
                continue
        if im is None:
            try:
                data = urllib.request.urlopen(base + f'avatar/{cid}.png', timeout=30).read()
                im = Image.open(io.BytesIO(data)).convert('RGBA')
                miss.append(cid + ' (avatar only)')
            except Exception:
                miss.append(cid)
                continue
        w, h = im.size
        im = im.resize((110, int(110 * h / w)), Image.LANCZOS)
        im.save(out, 'WEBP', quality=72, method=6)
    print('image problems:', miss)
