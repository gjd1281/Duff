"""
check_card.py — independent CHECKER for the Tiger card of Sun 29 Nov 2026
WHAT: reads out/data.json and the raw Sportsbet / R&S pages and runs the 11 checks
      the lead asked for, printing PASS/FAIL plus the evidence lines for each.
WHY:  the card must be checked by code that does NOT share build_card.py's logic,
      so a builder bug cannot hide itself. Prices are read here with a separate
      LINE-BASED reader (flucs line -> win line -> place line), not parse_sb's
      "last two numbers" rule. The engine is only re-run for check 8 (as allowed).
NOTE: report only — this script writes nothing.
"""
import json, re, sys, math, glob
sys.path.insert(0, '/home/claude/tiger')

ROOT = '/home/claude/tiger'
CARD = json.load(open(sys.argv[1] if len(sys.argv) > 1 else f'{ROOT}/out/data.json'))  # optional path: mutation tests only
PREV = json.load(open('/home/claude/duff/data.json'))
SLUG = {'scst': 'sunshine-coast', 'bun': 'bunbury'}
RES = {}
def rep(n, ok, lines):
    RES[n] = ok
    print(f'\n### CHECK {n}: {"PASS" if ok else "FAIL"}')
    for l in lines: print('   ', l)

# ---------------------------------------------------------------- independent Sportsbet reader
HEAD = re.compile(r'^(\d+)\. (.+?) \((\d+)\)$')
NUMLINE = re.compile(r'^\d+\.\d\d(?: \d+\.\d\d)*$')
def norm(s): return re.sub(r'[^a-z]', '', re.sub(r'\(\s*[A-Z]{2,3}\s*\)', '', s).lower())

def read_sb(path):
    t = open(path).read().replace('\\', '')
    pre, _, tips = t.partition('### Expert Tips')
    L = [l.strip() for l in pre.split('\n')]
    out = {'going': None, 'place_mkt': 'Fixed Place' in pre, 'runners': {},
           'jumped': bool(re.search(r'Final Results|Interim Results', t)), 'tips': {}}
    for i, l in enumerate(L):
        if l.startswith('# '):
            nxt = [x for x in L[i + 1:] if x][0]; out['going'] = nxt; break
    m = re.search(r'Session: .*?(\d\d):(\d\d):\d\d AEDT', t); out['clock_aedt'] = m.group(0) if m else None
    start = next(i for i, l in enumerate(L) if l.startswith('Open Fluc'))
    nz = [l for l in L[start:] if l]
    k = 0
    while k < len(nz):
        h = HEAD.match(nz[k])
        if not h: k += 1; continue
        em = k > 0 and re.fullmatch(r'Em\d+', nz[k - 1]) is not None
        j = k + 1; blk = []
        while j < len(nz) and not HEAD.match(nz[j]): blk.append(nz[j]); j += 1
        if blk and re.fullmatch(r'Em\d+', blk[-1]): blk = blk[:-1]          # next runner's Em tag
        r = {'no': int(h.group(1)), 'name': h.group(2), 'barrier': int(h.group(3)), 'em': em,
             'scr': bool(blk) and blk[0].startswith('Scratched')}   # also "Scratched 29 Nov 10:34" (late scr)
        nl = [b for b in blk if NUMLINE.match(b)]
        if not r['scr']:
            r['flucs'] = nl[0] if nl else None
            r['win'] = float(nl[1]) if len(nl) > 1 else None
            r['place'] = float(nl[2]) if (out['place_mkt'] and len(nl) > 2) else None
            r['nlines'] = len(nl)
        out['runners'][r['no']] = r
        k = j
    # Expert Tips "Runner Win" list = second, independent copy of win prices
    for m in re.finditer(r'\n(\d+)\. [^\n]+\n\n(?:Top Tip\n\n)?(\d+\.\d\d)\n', tips):
        out['tips'][int(m.group(1))] = float(m.group(2))
    return out

SB = {}
for mid, slug in SLUG.items():
    for f in sorted(glob.glob(f'{ROOT}/raw/sbp/{slug}_R*.txt')):
        SB[(mid, int(f.split('_R')[1][:2]))] = read_sb(f)

meets = CARD['racing']['meetings']
def horse_no(s):
    m = re.match(r'^(\d+)\. (.+)$', s or ''); return (int(m.group(1)), m.group(2)) if m else (None, None)
def money(x): return '$%.2f' % x
def px(s): return float(s.replace('$', ''))

# ---------------------------------------------------------------- 1 schema
ev, ok = [], True
def need(obj, key, typ, where):
    global ok
    if key not in obj: ok = False; ev.append(f'MISSING {where}.{key}'); return
    if not isinstance(obj[key], typ): ok = False; ev.append(f'TYPE {where}.{key} = {type(obj[key]).__name__}')
for k in ('engine', 'generated', 'label', 'sample'): need(CARD['meta'], k, str, 'meta')
for m in meets:
    for k, t in (('id', str), ('track', str), ('condition', str), ('rail', str), ('direction', str),
                 ('sigMax', int), ('races', list), ('multi', dict)): need(m, k, t, m.get('id'))
    if m.get('direction') not in ('clockwise', 'anticlockwise'): ok = False; ev.append(f'{m["id"]} direction {m.get("direction")}')
    for r in m['races']:
        w = f'{m["id"]}R{r.get("no")}'
        for k, t in (('no', int), ('time', str), ('horse', str), ('price', str), ('gd', (int, float)),
                     ('pace', str), ('fc', int), ('flags', list), ('value', bool), ('stake', bool), ('why', str), ('gem', dict)):
            need(r, k, t, w)
        if r.get('pace') not in ('on', 'mid', 'back'): ok = False; ev.append(f'{w} pace {r.get("pace")}')
        for k, t in (('horse', str), ('price', str), ('why', str), ('fc', int)): need(r['gem'], k, t, w + '.gem')
    for i, l in enumerate(m['multi'].get('legs', [])):
        for k, t in (('no', int), ('horse', str), ('price', str)): need(l, k, t, f'{m["id"]}.multi.legs[{i}]')
    need(m['multi'], 'odds', str, m['id'] + '.multi')
cb = CARD['racing'].get('combined', {})
for i, l in enumerate(cb.get('legs', [])):
    for k, t in (('track', str), ('no', int), ('horse', str), ('price', str)): need(l, k, t, f'combined.legs[{i}]')
need(cb, 'odds', str, 'combined')
same = json.dumps(CARD['nrl'], sort_keys=True) == json.dumps(PREV['nrl'], sort_keys=True)
if not same: ok = False
ev.append(f'nrl block identical to /home/claude/duff/data.json: {same}')
ev.append('top-level keys new %s vs prev %s; meeting keys prev %s' % (sorted(CARD), sorted(PREV), sorted(PREV['racing']['meetings'][0])))
rep(1, ok, ev or ['all keys present'])

# ---------------------------------------------------------------- 2 TOP present + saddlecloth numbers
ev, ok = [], True
def chk_name(mid, rno, s, tag):
    global ok
    n, nm = horse_no(s)
    if n is None: ok = False; ev.append(f'{mid} R{rno} {tag} no "N. Name" prefix: {s!r}'); return None
    sb = SB[(mid, rno)]['runners']
    hit = [x for x in sb.values() if norm(x['name']) == norm(nm)]
    if not hit: ok = False; ev.append(f'{mid} R{rno} {tag} {s!r}: name not on Sportsbet page'); return None
    if hit[0]['no'] != n: ok = False; ev.append(f'{mid} R{rno} {tag} {s!r}: page number is {hit[0]["no"]}')
    return hit[0]
cnt = 0
for m in meets:
    for r in m['races']:
        if not r.get('horse'): ok = False; ev.append(f'{m["id"]} R{r["no"]} no TOP')
        chk_name(m['id'], r['no'], r['horse'], 'TOP'); chk_name(m['id'], r['no'], r['gem']['horse'], 'GEM'); cnt += 2
    for l in m['multi']['legs']: chk_name(m['id'], l['no'], l['horse'], 'MULTI'); cnt += 1
for l in cb['legs']:
    mid = [m['id'] for m in meets if m['track'] == l['track']][0]; chk_name(mid, l['no'], l['horse'], 'COMBINED'); cnt += 1
ev.append(f'{cnt} horse strings checked against page saddlecloths')
rep(2, ok, ev)

# ---------------------------------------------------------------- 3 prices vs raw page
ev, ok = [], True
for m in meets:
    for r in m['races']:
        sb = SB[(m['id'], r['no'])]; w = f'{m["id"]} R{r["no"]}'
        t = sb['runners'][horse_no(r['horse'])[0]]
        if px(r['price']) != t['win']:
            ok = False; ev.append(f'{w} TOP {r["horse"]} card {r["price"]} vs page win {money(t["win"])} (flucs line "{t["flucs"]}", tips {sb["tips"].get(t["no"])})')
        g = sb['runners'][horse_no(r['gem']['horse'])[0]]
        gpr, gwhy = r['gem']['price'], r['gem']['why']
        if sb['place_mkt']:
            # place market on the page: card must be exactly "$W / pl $P", both equal to the page
            mm = re.fullmatch(r'\$([\d.]+) / pl \$([\d.]+)', gpr)
            if not mm or float(mm.group(1)) != g['win'] or g['place'] is None or float(mm.group(2)) != g['place']:
                ok = False; ev.append(f'{w} GEM {r["gem"]["horse"]} card {gpr!r} vs page win {money(g["win"])} place {g["place"]}')
        else:
            # WIN-ONLY page (no "Fixed Place" header): card must carry the win price and NO place price,
            # and the why must say there is no place bet / it is not a bet (lead's 29 Nov fix, kept strict)
            mm = re.fullmatch(r'\$([\d.]+) / no place mkt', gpr)
            if not mm or float(mm.group(1)) != g['win'] or re.search(r'pl \$|place \$', gpr + ' ' + gwhy, re.I):
                ok = False; ev.append(f'{w} GEM win-only: card {gpr!r} vs page win {money(g["win"])}, no place mkt')
            if not (re.search(r'no place bet', gwhy, re.I) and re.search(r'not a bet', gwhy, re.I)):
                ok = False; ev.append(f'{w} GEM win-only: why does not say "no place bet" + "not a bet"')
            ev.append(f'{w} win-only GEM evidence: price {gpr!r}; page win {money(g["win"])}; why …{gwhy[-120:]!r}')
        if 'no place mkt' in gpr and sb['place_mkt']:
            ok = False; ev.append(f'{w} GEM says no place mkt but page HAS a place column')
        for tag, txt in (('TOP', r['why']), ('GEM', r['gem']['why'])):
            if not re.search(r'\d{1,2}:\d\d AEST', txt) or 'Sportsbet' not in txt:
                ok = False; ev.append(f'{w} {tag} why lacks pull time/Sportsbet')
rep(3, ok, ev or ['all TOP/GEM prices match page; every why has "HH:MM AEST" + Sportsbet'])

# ---------------------------------------------------------------- 4 scratched / emergency
ev, ok = [], True
for m in meets:
    lines = [(r['no'], r['horse'], 'TOP') for r in m['races']] + [(r['no'], r['gem']['horse'], 'GEM') for r in m['races']] \
          + [(l['no'], l['horse'], 'MULTI') for l in m['multi']['legs']]
    for rno, h, tag in lines:
        x = SB[(m['id'], rno)]['runners'][horse_no(h)[0]]
        if x['scr'] or x['em']: ok = False; ev.append(f'{m["id"]} R{rno} {tag} {h} scr={x["scr"]} em={x["em"]}')
ems = [f'{k[0]}R{k[1]} #{n}' for k, v in SB.items() for n, x in v['runners'].items() if x['em']]
ev.append('emergencies on pages (all must be off the card): ' + ', '.join(ems))
rep(4, ok, ev)

# ---------------------------------------------------------------- 5 GEM != TOP
bad = [f'{m["id"]} R{r["no"]}' for m in meets for r in m['races'] if horse_no(r['gem']['horse'])[0] == horse_no(r['horse'])[0]]
rep(5, not bad, bad or ['no race has GEM == TOP'])

# ---------------------------------------------------------------- 6 going
ev, ok = [], True
for m in meets:
    want = {'scst': ('Soft 6', 'Soft (6)'), 'bun': ('Good 4', 'Good (4)')}[m['id']]
    if not m['condition'].startswith(want[0]): ok = False
    ev.append(f'{m["id"]} condition: {m["condition"]!r}')
    hd = {rno: v['going'] for (mid, rno), v in SB.items() if mid == m['id']}
    if set(hd.values()) != {want[1]}: ok = False
    ev.append(f'{m["id"]} page headers: {hd}')
    if m['id'] == 'bun' and re.search(r'soft|heavy', m['condition'], re.I): ok = False; ev.append('Bunbury condition contains soft/heavy -> app wet() would fire')
rep(6, ok, ev)

# ---------------------------------------------------------------- 8 (engine re-run) then 7
import tiger_engine as E
from parse_rs import parse_race
from parse_sb import parse_sb
MEET = {'scst': ('Soft', 'Sunshine Coast'), 'bun': ('Good', 'Bunbury')}
def run(fix_prices):
    allr = {}
    for (mid, rno), mine in SB.items():
        slug = SLUG[mid]
        rs = parse_race(open(f'{ROOT}/raw/ef/{slug}_R{rno:02d}.txt').read(), open(f'{ROOT}/raw/sm/{slug}_R{rno:02d}.txt').read())
        sb = parse_sb(open(f'{ROOT}/raw/sbp/{slug}_R{rno:02d}.txt').read())
        if sb['jumped']: continue
        if fix_prices:
            for n, x in sb['runners'].items():
                if n in mine['runners'] and mine['runners'][n].get('win'):
                    x['win'] = mine['runners'][n]['win']; x['place'] = mine['runners'][n]['place']
                    x['open'] = float(mine['runners'][n]['flucs'].split()[0])
        hcp = any(k in sb.get('title', '') for k in ('Hcp', '(Bm', 'Bm', 'Benchmark', 'Rating'))
        rows = E.score_race(rs, sb, MEET[mid][0], MEET[mid][1], hcp)
        allr[(mid, rno)] = (rows, rs, sb)
    K = E.solve_K([v[0] for v in allr.values()])
    for rows, _, _ in allr.values():
        E.model_probs(rows, K); E.blend(rows)   # my own market/blend recompute is done in check 8 below
    return allr, K
A, K1 = run(False)          # same inputs as the builder (parse_sb prices)
B, K2 = run(True)           # prices from my line-based reader
ev, ok = [f'K builder-inputs {K1:.3f}, K corrected-prices {K2:.3f}'], True
for m in meets:
    for r in m['races']:
        key = (m['id'], r['no']); rows, rs, sb = A[key]
        live_pg = [n for n, x in SB[key]['runners'].items() if not x['scr'] and not x['em']]
        miss = sorted(set(live_pg) - {x['no'] for x in rows})
        if miss: ok = False; ev.append(f'{key} live page runners missing from engine rows (no R&S form): {miss}')
        # my own market prob + 70/30 blend over ALL live non-Em page runners, page win prices
        p = {x['no']: x['p'] for x in rows}
        inv = {n: 1 / SB[key]['runners'][n]['win'] for n in live_pg}; s = sum(inv.values())
        bl = {n: math.exp(.3 * math.log(p[n]) + .7 * math.log(inv[n] / s)) for n in live_pg if n in p}
        mytop = max(bl, key=bl.get)
        cardtop = horse_no(r['horse'])[0]
        btop = max(B[key][0], key=lambda x: x['blend'])['no']
        atop = max(rows, key=lambda x: x['blend'])['no']
        flag = '' if mytop == cardtop == atop else '  <-- DIFFERS'
        if flag: ok = False
        if flag or btop != cardtop:
            ev.append(f'{key}: card TOP #{cardtop}, engine(parse_sb prices) #{atop}, my blend(page prices) #{mytop}, engine(page prices) #{btop}{flag}')
rep(8, ok, ev)

ev, ok = [], True
for m in meets:
    for r in m['races']:
        rows = A[(m['id'], r['no'])][0]; t = [x for x in rows if x['no'] == horse_no(r['horse'])[0]][0]
        raw = round(6 + 5 * t['p'], 2)
        if not (6 <= r['gd'] <= 11) or abs(r['gd'] - raw) > 0.005:
            ok = False; ev.append(f'{m["id"]} R{r["no"]} gd {r["gd"]} vs raw {raw} (pace {r["pace"]})')
ev.append('gd range: %s..%s' % (min(r['gd'] for m in meets for r in m['races']), max(r['gd'] for m in meets for r in m['races'])))
rep(7, ok, ev)

# ---------------------------------------------------------------- 9 multis + combined
ev, ok = [], True
best = []
for m in meets:
    tops = []
    for r in m['races']:
        rows = A[(m['id'], r['no'])][0]; t = [x for x in rows if x['no'] == horse_no(r['horse'])[0]][0]
        tops.append((t['blend'], r['no'], r))
    tops.sort(key=lambda z: -z[0])
    want = sorted(z[1] for z in tops[:3]); got = [l['no'] for l in m['multi']['legs']]
    prod_card = math.prod(px(l['price']) for l in m['multi']['legs'])
    prod_page = math.prod(SB[(m['id'], l['no'])]['runners'][horse_no(l['horse'])[0]]['win'] for l in m['multi']['legs'])
    for l in m['multi']['legs']:
        rr = [r for r in m['races'] if r['no'] == l['no']][0]
        if l['horse'] != rr['horse'] or l['price'] != rr['price']: ok = False; ev.append(f'{m["id"]} leg R{l["no"]} != race TOP')
    if want != got: ok = False
    if money(prod_card) != m['multi']['odds'] or money(prod_page) != m['multi']['odds']: ok = False
    ev.append(f'{m["id"]} legs {got} want {want}; odds card {m["multi"]["odds"]}, product(card legs) {money(prod_card)}, product(page win) {money(prod_page)}')
    best.append((m['track'], tops[0][1], tops[0][2]))
cw = [(b[0], b[1]) for b in best]; cg = [(l['track'], l['no']) for l in cb['legs']]
pc = math.prod(px(l['price']) for l in cb['legs'])
pp = math.prod(SB[([m['id'] for m in meets if m['track'] == l['track']][0], l['no'])]['runners'][horse_no(l['horse'])[0]]['win'] for l in cb['legs'])
if cw != cg or money(pc) != cb['odds'] or money(pp) != cb['odds']: ok = False
ev.append(f'combined legs {cg} want {cw}; odds {cb["odds"]}, product(card) {money(pc)}, product(page) {money(pp)}')
rep(9, ok, ev)

# ---------------------------------------------------------------- 10 ids, flags, times
ev, ok = [], True
ids = [m['id'] for m in meets]
if len(ids) != len(set(ids)): ok = False
for m in meets:
    nos = [r['no'] for r in m['races']]
    if len(nos) != len(set(nos)): ok = False; ev.append(f'{m["id"]} duplicate race nos {nos}')
    for r in m['races']:
        for f in r['flags']:
            if not f or ord(f[0]) < 0x2190: ok = False; ev.append(f'{m["id"]} R{r["no"]} flag {f!r}')
    tz = {'scst': 0, 'bun': 2}[m['id']]
    row = []
    for r in m['races']:
        t = open(f'{ROOT}/raw/ef/{SLUG[m["id"]]}_R{r["no"]:02d}.txt').read().replace('\\', '')
        loc = re.search(r'\n(\d\d:\d\d)  \n\(local\)', t).group(1)
        h, mm = map(int, loc.split(':')); h = (h + tz) % 24
        exp = '%d:%02d%s' % ((h - 1) % 12 + 1, mm, 'am' if h < 12 else 'pm')
        if exp != r['time']: ok = False; ev.append(f'{m["id"]} R{r["no"]} card {r["time"]} vs R&S local {loc}+{tz}h = {exp}')
        row.append(f'R{r["no"]} {loc}->{r["time"]}')
    ev.append(f'{m["id"]}: ' + ', '.join(row))
ev.append(f'meeting ids {ids}; flags arrays: ' + str({m['id']: sum(len(r['flags']) for r in m['races']) for m in meets}))
rep(10, ok, ev)

# ---------------------------------------------------------------- 11 jumped races
jumped = [k for k, v in SB.items() if v['jumped']]
on = [k for k in jumped if any(m['id'] == k[0] and any(r['no'] == k[1] for r in m['races']) for m in meets)]
carded = {m['id']: [r['no'] for r in m['races']] for m in meets}
pages = {mid: sorted(r for (x, r) in SB if x == mid) for mid in SLUG}
rep(11, not on, [f'pages showing results: {jumped or "none"}; carded {carded}; pages {pages}'])

# ---------------------------------------------------------------- extras
print('\n### EXTRAS')
for k, v in sorted(SB.items()):
    for n, x in v['runners'].items():
        if x['scr']: continue
        if v['tips'].get(n) and v['tips'][n] != x['win']: print('   tips/win mismatch', k, n, v['tips'][n], x['win'])
        if x['place'] and x['place'] > x['win']: print('   place>win', k, n, x)
        exp = 3 if v['place_mkt'] else 2
        if x['nlines'] != exp: print('   odd number line count', k, n, x['nlines'])
    pb = parse_sb(open(f'{ROOT}/raw/sbp/{SLUG[k[0]]}_R{k[1]:02d}.txt').read())['runners']
    diff = [(n, pb[n].get('win'), x['win'], pb[n].get('place'), x['place']) for n, x in v['runners'].items()
            if not x['scr'] and (pb[n].get('win') != x['win'] or pb[n].get('place') != x['place'])]
    if diff: print(f'   parse_sb vs line-reader {k} (no, sb_win, page_win, sb_pl, page_pl): {diff}  place_mkt={v["place_mkt"]}')
for m in meets:
    for r in m['races']:
        for tag, txt in (('TOP', r['why']), ('GEM', r['gem']['why'])):
            if re.search(r'0 from 0 on', txt): print(f'   {m["id"]} R{r["no"]} {tag} why says "0 from 0 on ..."')
        npb = bool(re.search(r'no place bet', r['gem']['why'], re.I))
        if npb != (not SB[(m['id'], r['no'])]['place_mkt']):   # text must agree with the page's market type
            print(f'   {m["id"]} R{r["no"]} GEM why/no-place text disagrees with page; price {r["gem"]["price"]}')
        if r['stake'] != r['value']: print(f'   {m["id"]} R{r["no"]} stake {r["stake"]} != value {r["value"]}')
print('\nSUMMARY', {k: ('PASS' if v else 'FAIL') for k, v in sorted(RES.items())})
