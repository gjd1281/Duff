"""
check_new.py — independent CHECKER for the merged 29 Nov card (second batch: war, tra, ncle)
WHAT: runs checks 1-11 on the NEW meetings only, plus 12 (shipped SC/BUN lines + COMBINED
      unchanged vs out/data_1051.json), 13 (going + Wet Edge shadow) and 14 (no jumped /
      too-early race on the card).
WHY:  same rule as check_card.py — the checks must not share build_card.py's logic. Prices
      come from check_card.py's line-based reader (read_sb), not parse_sb. The engine is
      re-run only for the blend / Wet Edge recompute (8, 13), as the lead allowed.
NOTE: K is solved over the races actually carded for war/tra/ncle (that is the set the builder
      solves over); every page race NOT carded is listed with its reason so a wrong drop shows.
      Report only — writes nothing.
"""
import json, re, sys, math, glob
sys.path.insert(0, '/home/claude/tiger')
ROOT = '/home/claude/tiger'
exec(open(f'{ROOT}/check/check_card.py').read().split('SB = {}')[0].split("CARD = json.load")[0])   # imports + read_sb/norm/HEAD
exec('\n'.join(l for l in open(f'{ROOT}/check/check_card.py').read().split('SB = {}')[0].split('\n')
               if l.startswith(('HEAD', 'NUMLINE', 'def norm')) ))
src = open(f'{ROOT}/check/check_card.py').read()
exec(src[src.index('def read_sb'):src.index('SB = {}')])

CARD = json.load(open(f'{ROOT}/out/data.json'))
SHIP = json.load(open(f'{ROOT}/out/data_1051.json'))
PREV = json.load(open('/home/claude/duff/data.json'))
NEW = {'war': ('warrnambool', 1), 'tra': ('traralgon', 1), 'ncle': ('newcastle', 1)}   # slug, hours ahead of AEST
RES = {}
def rep(n, ok, lines):
    RES[n] = ok; print(f'\n### CHECK {n}: {"PASS" if ok else "FAIL"}')
    for l in lines: print('   ', l)
def horse_no(s):
    m = re.match(r'^(\d+)\. (.+)$', s or ''); return (int(m.group(1)), m.group(2)) if m else (None, None)
def money(x): return '$%.2f' % x
def px(s): return float(s.replace('$', ''))

SB, LOC = {}, {}
for mid, (slug, tz) in NEW.items():
    for f in sorted(glob.glob(f'{ROOT}/raw/sbp/{slug}_R*.txt')):
        rno = int(f.split('_R')[1][:2]); SB[(mid, rno)] = read_sb(f)
        t = open(f'{ROOT}/raw/ef/{slug}_R{rno:02d}.txt').read().replace('\\', '')
        h, m = map(int, re.search(r'\n(\d\d:\d\d)  \n\(local\)', t).group(1).split(':'))
        LOC[(mid, rno)] = ((h - tz) % 24) * 60 + m          # AEST minutes
meets = [m for m in CARD['racing']['meetings'] if m['id'] in NEW]
def ampm(mins): h, m = divmod(mins, 60); return '%d:%02d%s' % ((h - 1) % 12 + 1, m, 'am' if h < 12 else 'pm')

# ---------------------------------------------------------------- 1 schema
ev, ok = [], True
for k in ('engine', 'generated', 'label', 'sample'):
    if not isinstance(CARD['meta'].get(k), str): ok = False; ev.append(f'meta.{k} missing')
T = {'id': str, 'track': str, 'condition': str, 'rail': str, 'direction': str, 'sigMax': int, 'races': list, 'multi': dict}
RT = {'no': int, 'time': str, 'horse': str, 'price': str, 'gd': (int, float), 'pace': str, 'fc': int, 'flags': list,
      'value': bool, 'stake': bool, 'why': str, 'gem': dict}
for m in meets:
    for k, t in T.items():
        if not isinstance(m.get(k), t): ok = False; ev.append(f'{m["id"]}.{k} bad')
    for r in m['races']:
        for k, t in RT.items():
            if not isinstance(r.get(k), t): ok = False; ev.append(f'{m["id"]}R{r.get("no")}.{k} bad')
        if r['pace'] not in ('on', 'mid', 'back'): ok = False
        for k in ('horse', 'price', 'why'):
            if not isinstance(r['gem'].get(k), str): ok = False; ev.append(f'{m["id"]}R{r["no"]}.gem.{k} bad')
    for l in m['multi']['legs']:
        if not (isinstance(l.get('no'), int) and isinstance(l.get('horse'), str) and isinstance(l.get('price'), str)): ok = False
    if not isinstance(m['multi'].get('odds'), str): ok = False
same = json.dumps(CARD['nrl'], sort_keys=True) == json.dumps(PREV['nrl'], sort_keys=True)
ok &= same; ev.append(f'nrl identical to duff/data.json: {same}; meta.label {CARD["meta"]["label"]!r}')
rep(1, ok, ev)

# ---------------------------------------------------------------- 2 saddlecloths
ev, ok, cnt = [], True, 0
def chk(mid, rno, s, tag):
    global ok, cnt
    cnt += 1; n, nm = horse_no(s)
    hit = [x for x in SB[(mid, rno)]['runners'].values() if nm and norm(x['name']) == norm(nm)]
    if n is None or not hit or hit[0]['no'] != n: ok = False; ev.append(f'{mid} R{rno} {tag} {s!r} page {hit[0]["no"] if hit else "not found"}')
for m in meets:
    for r in m['races']:
        if not r.get('horse'): ok = False; ev.append(f'{m["id"]} R{r["no"]} no TOP')
        chk(m['id'], r['no'], r['horse'], 'TOP'); chk(m['id'], r['no'], r['gem']['horse'], 'GEM')
    for l in m['multi']['legs']: chk(m['id'], l['no'], l['horse'], 'MULTI')
ev.append(f'{cnt} horse strings checked'); rep(2, ok, ev)

# ---------------------------------------------------------------- 3 prices (win-only strict, as before)
ev, ok = [], True
for m in meets:
    for r in m['races']:
        sb = SB[(m['id'], r['no'])]; w = f'{m["id"]} R{r["no"]}'
        t = sb['runners'][horse_no(r['horse'])[0]]
        if px(r['price']) != t['win']: ok = False; ev.append(f'{w} TOP card {r["price"]} page {t["win"]} ({t["flucs"]})')
        g = sb['runners'][horse_no(r['gem']['horse'])[0]]; gp, gw = r['gem']['price'], r['gem']['why']
        if sb['place_mkt']:
            mm = re.fullmatch(r'\$([\d.]+) / pl \$([\d.]+)', gp)
            if not mm or float(mm.group(1)) != g['win'] or float(mm.group(2)) != g['place']:
                ok = False; ev.append(f'{w} GEM card {gp!r} page {g["win"]}/{g["place"]}')
        else:
            mm = re.fullmatch(r'\$([\d.]+) / no place mkt', gp)
            if not mm or float(mm.group(1)) != g['win'] or re.search(r'pl \$|place \$', gp + gw, re.I) \
               or not (re.search(r'no place bet', gw, re.I) and re.search(r'not a bet', gw, re.I)):
                ok = False; ev.append(f'{w} win-only GEM bad: {gp!r}')
            ev.append(f'{w} win-only page; GEM {gp!r}')
        for tag, txt in (('TOP', r['why']), ('GEM', gw)):
            if not re.search(r'\d{1,2}:\d\d AEST', txt) or 'Sportsbet' not in txt: ok = False; ev.append(f'{w} {tag} why lacks pull/Sportsbet')
rep(3, ok, ev)

# ---------------------------------------------------------------- 4 scr / Em ; 5 GEM != TOP
ev, ok = [], True
for m in meets:
    for rno, h, tag in [(r['no'], r['horse'], 'TOP') for r in m['races']] + [(r['no'], r['gem']['horse'], 'GEM') for r in m['races']] + [(l['no'], l['horse'], 'MULTI') for l in m['multi']['legs']]:
        x = SB[(m['id'], rno)]['runners'][horse_no(h)[0]]
        if x['scr'] or x['em']: ok = False; ev.append(f'{m["id"]} R{rno} {tag} {h} scr={x["scr"]} em={x["em"]}')
ev.append('page Ems: ' + ', '.join(f'{k[0]}R{k[1]}#{n}' for k, v in SB.items() for n, x in v['runners'].items() if x['em']))
rep(4, ok, ev)
bad = [f'{m["id"]} R{r["no"]}' for m in meets for r in m['races'] if horse_no(r['gem']['horse'])[0] == horse_no(r['horse'])[0]]
rep(5, not bad, bad or ['no GEM == TOP'])

# ---------------------------------------------------------------- 13a going (also stands in for 6)
ev, ok = [], True
WANT = {'war': ('Soft 7', 'Soft (7)'), 'tra': ('Soft 7', 'Soft (7)'), 'ncle': ('Soft 6', 'Soft (6)')}
for m in meets:
    hd = sorted({v['going'] for (mid, _), v in SB.items() if mid == m['id']})
    good = m['condition'].startswith(WANT[m['id']][0]) and hd == [WANT[m['id']][1]]
    ok &= good; ev.append(f'{m["id"]} headers {hd}; condition {m["condition"]!r}')
rep(6, ok, ev)

# ---------------------------------------------------------------- engine re-run (8, 7, 13b)
import tiger_engine as E
from parse_rs import parse_race
from parse_sb import parse_sb
carded = {(m['id'], r['no']) for m in meets for r in m['races']}
A = {}
for (mid, rno) in sorted(SB):
    slug = NEW[mid][0]
    sb = parse_sb(open(f'{ROOT}/raw/sbp/{slug}_R{rno:02d}.txt').read())
    rs = parse_race(open(f'{ROOT}/raw/ef/{slug}_R{rno:02d}.txt').read(), open(f'{ROOT}/raw/sm/{slug}_R{rno:02d}.txt').read())
    first = parse_sb(open(f'{ROOT}/raw/sbp/{slug}_R01.txt').read())['going'].split()
    band = 'Good' if first[0] in ('Good', 'Firm') else first[0]
    hcp = any(k in sb.get('title', '') for k in ('Hcp', '(Bm', 'Bm', 'Benchmark', 'Rating'))
    rows = E.score_race(rs, sb, band, mid, hcp)
    live = [n for n, x in SB[(mid, rno)]['runners'].items() if not x['scr'] and not x['em']]
    if (mid, rno) not in carded:
        print(f'   NOT CARDED {mid} R{rno}: start {ampm(LOC[(mid, rno)])} AEST, jumped={SB[(mid, rno)]["jumped"]}, rows {len(rows)}/{len(live)} live')
        continue
    A[(mid, rno)] = (rows, live, int(first[1]))
K = E.solve_K([v[0] for v in A.values()])
for rows, _, _ in A.values(): E.model_probs(rows, K); E.blend(rows)
ev, ok = [f'K over {len(A)} carded new races = {K:.3f} (builder printed 1.053)'], abs(K - 1.053) < 0.0005
for m in meets:
    for r in m['races']:
        rows, live, _ = A[(m['id'], r['no'])]; p = {x['no']: x['p'] for x in rows}
        if set(live) - set(p): ok = False; ev.append(f'{m["id"]} R{r["no"]} live runners with no engine row {sorted(set(live) - set(p))}')
        inv = {n: 1 / SB[(m['id'], r['no'])]['runners'][n]['win'] for n in live}; s = sum(inv.values())
        bl = {n: .3 * math.log(p[n]) + .7 * math.log(inv[n] / s) for n in live if n in p}
        mine = max(bl, key=bl.get)
        if mine != horse_no(r['horse'])[0]: ok = False; ev.append(f'{m["id"]} R{r["no"]} card TOP {r["horse"]} vs my blend TOP #{mine}')
rep(8, ok, ev)

ev, ok = [], True
for m in meets:
    for r in m['races']:
        t = [x for x in A[(m['id'], r['no'])][0] if x['no'] == horse_no(r['horse'])[0]][0]
        if not (6 <= r['gd'] <= 11) or abs(r['gd'] - round(6 + 5 * t['p'], 2)) > .005: ok = False; ev.append(f'{m["id"]} R{r["no"]} gd {r["gd"]} raw {round(6 + 5 * t["p"], 2)}')
ev.append('gd range %s..%s' % (min(r['gd'] for m in meets for r in m['races']), max(r['gd'] for m in meets for r in m['races'])))
rep(7, ok, ev)

# ---------------------------------------------------------------- 9 meeting multis (COMBINED is check 12)
ev, ok = [], True
for m in meets:
    tops = sorted(((([x for x in A[(m['id'], r['no'])][0] if x['no'] == horse_no(r['horse'])[0]][0]['blend']), r['no']) for r in m['races']), reverse=True)
    want = sorted(n for _, n in tops[:3]); got = [l['no'] for l in m['multi']['legs']]
    prod = math.prod(SB[(m['id'], l['no'])]['runners'][horse_no(l['horse'])[0]]['win'] for l in m['multi']['legs'])
    legok = all(l['horse'] == [r for r in m['races'] if r['no'] == l['no']][0]['horse'] for l in m['multi']['legs'])
    good = want == got and money(prod) == m['multi']['odds'] and money(math.prod(px(l['price']) for l in m['multi']['legs'])) == m['multi']['odds'] and legok
    ok &= good; ev.append(f'{m["id"]} legs {got} want {want}; odds {m["multi"]["odds"]} page product {money(prod)}')
rep(9, ok, ev)

# ---------------------------------------------------------------- 10 ids / flags / times
ev, ok = [], True
ids = [m['id'] for m in CARD['racing']['meetings']]; ok &= len(ids) == len(set(ids))
for m in meets:
    nos = [r['no'] for r in m['races']]; ok &= len(nos) == len(set(nos))
    for r in m['races']:
        if any(not f or ord(f[0]) < 0x2190 for f in r['flags']): ok = False; ev.append(f'{m["id"]} R{r["no"]} bad flag')
        if ampm(LOC[(m['id'], r['no'])]) != r['time']: ok = False; ev.append(f'{m["id"]} R{r["no"]} card {r["time"]} vs R&S-1h {ampm(LOC[(m["id"], r["no"])])}')
    ev.append(f'{m["id"]}: ' + ', '.join(f'R{r["no"]} {r["time"]}' for r in m['races']))
ev.append(f'all meeting ids {ids}; flags total {sum(len(r["flags"]) for m in meets for r in m["races"])}')
rep(10, ok, ev)

# ---------------------------------------------------------------- 11 + 14 jumped / too early
jumped = sorted(k for k, v in SB.items() if v['jumped'])
on = [k for k in jumped if k in carded]
rep(11, not on, [f'pages with results: {jumped or "none"}; on card: {on or "none"}'])
early = [f'{k[0]} R{k[1]} {ampm(LOC[k])}' for k in sorted(carded) if LOC[k] < 11 * 60 + 40]
w1 = ('war', 1) in carded
rep(14, not early and not w1, [f'war R1 on card: {w1} (page jumped={SB[("war", 1)]["jumped"]}, start {ampm(LOC[("war", 1)])})',
                               f'carded races starting before 11:40 AEST: {early or "none"}',
                               'earliest carded: ' + ', '.join(f'{mid} {ampm(min(LOC[k] for k in carded if k[0] == mid))}' for mid in NEW)])

# ---------------------------------------------------------------- 12 shipped lines unchanged
ev, ok = [], True
D = lambda o: json.dumps(o, ensure_ascii=False)
for mid in ('scst', 'bun'):
    a = [m for m in CARD['racing']['meetings'] if m['id'] == mid]; b = [m for m in SHIP['racing']['meetings'] if m['id'] == mid]
    s = bool(a and b) and D(a[0]) == D(b[0]); ok &= s; ev.append(f'{mid} identical to data_1051.json: {s} ({len(D(a[0])) if a else 0} bytes)')
s = D(CARD['racing']['combined']) == D(SHIP['racing']['combined']); ok &= s
ev.append(f'combined identical: {s} -> {CARD["racing"]["combined"]["odds"]}')
ev.append(f'meeting order {ids}')
rep(12, ok, ev)

# ---------------------------------------------------------------- 13 Wet Edge shadow (Soft 7 meetings)
ev, ok = [], True
for m in meets:
    rating = A[(m['id'], m['races'][0]['no'])][2]
    for r in m['races']:
        has = '🌧️ Wet Edge shadow' in r['why']
        if rating < 7:
            if has: ok = False; ev.append(f'{m["id"]} R{r["no"]} Wet Edge on a Soft {rating} meeting')
            continue
        # the why must END with exactly one of the two Wet Edge sentence forms (anchored at $; a naive
        # ". " sentence split broke on the saddlecloth "13. Name" inside the sentence — checker bug, fixed)
        ends = re.search(r' 🌧️ Wet Edge shadow(?: \(no stake\): \d+\. [^.$]+ \$[\d.]+ \(model \d+%\)|: no qualifier)\.$', r['why'])
        if not ends or r['why'].count('Wet Edge shadow') != 1: ok = False; ev.append(f'{m["id"]} R{r["no"]} why does not END with Wet Edge sentence: …{r["why"][-60:]!r}')
        mm = re.search(r'Wet Edge shadow \(no stake\): (\d+)\. ([^$]+?) \$([\d.]+) \(model (\d+)%\)\.$', r['why'])
        rows = sorted(A[(m['id'], r['no'])][0], key=lambda x: -x['p'])
        want = [x for x in rows[:3] if 6 <= SB[(m['id'], r['no'])]['runners'][x['no']]['win'] <= 21 and x['p'] >= .12]
        if mm:
            n = int(mm.group(1)); pg = SB[(m['id'], r['no'])]['runners'][n]['win']; rk = [x['no'] for x in rows].index(n) + 1
            pr = [x['p'] for x in rows if x['no'] == n][0]
            good = 6 <= pg <= 21 and rk <= 3 and pr >= .12 and float(mm.group(3)) == pg and want and want[0]['no'] == n
            ok &= bool(good)
            ev.append(f'{m["id"]} R{r["no"]} WE #{n} card ${mm.group(3)} page ${pg:.2f} rank {rk} p {pr:.3f}{"" if good else "  <-- FAIL"}')
        elif 'Wet Edge shadow: no qualifier.' in r['why']:
            if want: ok = False; ev.append(f'{m["id"]} R{r["no"]} says no qualifier but #{want[0]["no"]} qualifies')
            else: ev.append(f'{m["id"]} R{r["no"]} no qualifier (confirmed)')
        else: ok = False; ev.append(f'{m["id"]} R{r["no"]} Wet Edge sentence unreadable')
rep(13, ok, ev)

print('\nSUMMARY', {k: ('PASS' if v else 'FAIL') for k, v in sorted(RES.items())})
