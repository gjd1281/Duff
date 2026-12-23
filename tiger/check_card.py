"""
check_card.py — independent CHECKER for any Tiger card (generic; no day edits needed)
=====================================================================================
WHAT: reads a shipped/built Tiger card (data.json) and the raw pages it was built from
      (<ROOT>/raw/{ef,sm,sbp}/<slug>_Rnn.txt) and runs the 11 card checks plus the four
      sub-checks that used to live in check_extra_*.py:
        1  schema + nrl block unchanged vs the previous shipped card
        2  every horse string is "N. Name" and N is that horse's saddlecloth on the page
        3  TOP/GEM prices equal the page (GEM place / win-only rules); why has pull time
        3b every why's pull time equals that race page's own session clock
        4  no scratched runner or emergency on the card
        4b GEM why states the right place terms for the live field size
        5  GEM is never the TOP
        5b GEM recompute with tiger_engine.gem_points (highest points, tiebreak model p)
        6  going: card condition = Sportsbet header of every page; no soft/heavy in Good text
        7  gd = 6 + 5 x model p of the TOP (raw), in 6..11
        8  TOP = highest 60/40 blend (engine re-run + my own blend from page prices)
        8b K used matches the K written in meta.sample
        9  meeting MULTIs (top-3 blends) and COMBINED (best of each meeting), odds = products
        10 unique ids/race nos, flags are emoji, race times = R&S local time - tz (minutes)
        11 no race on the card whose page shows results (jumped)
      Prints PASS/FAIL per check with the evidence lines; exits 1 on any FAIL, 2 on bad inputs.
WHY:  the card must be checked by code that does NOT share build_card.py's logic, so a
      builder bug cannot hide itself. Prices are read here with a separate LINE-BASED
      reader (flucs line -> win line -> place line), not parse_sb's rule. The engine is
      re-run only for the model numbers (checks 5b, 7, 8), as the lead allowed.
      The meeting list (ids, slugs, tz, metro, track) is read from build_card.py's
      ALL_MEETINGS with ast — the builder is never imported or executed — so the checker
      follows whatever day the builder is set up for, with no edits here.
USE:  python3 check_card.py [--root DIR] [--card PATH] [--prev PATH] [--k FLOAT] [--prices-from-card]
        --root   folder holding raw/ and out/ (default /home/claude/work)
        --card   card to check (default ROOT/out/data.json)
        --prev   previous shipped card, for the nrl-unchanged check (default /home/claude/duff/data.json)
        --k      use this K instead of solving it (patched cards: one meeting re-scored on a
                 new going at the card K, so a fresh solve would not reproduce the card)
        --prices-from-card  races whose TOP or GEM why says "Price update" are exempt from the
                 price-equals-page and pull-time-equals-page-clock checks (their prices were
                 refreshed after the raw pull, so the page is older than the card)
NOTE: report only — this script writes nothing.
"""
import argparse, ast, glob, json, math, os, re, sys

# ================================================================ args + fixed paths
BUILDER = '/home/claude/duff/tiger/build_card.py'           # meeting list source (read, never run)
ENGINE_DIR = os.path.dirname(BUILDER)                        # tiger_engine / parse_rs / parse_sb live beside it
ap = argparse.ArgumentParser(description='Independent Tiger card checker')
ap.add_argument('--root', default='/home/claude/work')
ap.add_argument('--card')
ap.add_argument('--prev', default='/home/claude/duff/data.json')
ap.add_argument('--k', type=float)
ap.add_argument('--prices-from-card', action='store_true')
A_ = ap.parse_args()
ROOT = A_.root.rstrip('/')
CARD_PATH = A_.card or f'{ROOT}/out/data.json'

def die(msg):
    """Bad inputs (missing file, unknown meeting) are not a card FAIL — stop with exit 2."""
    print('INPUT ERROR:', msg); sys.exit(2)

CARD = json.load(open(CARD_PATH))
PREV = json.load(open(A_.prev))
print(f'card {CARD_PATH}\nroot {ROOT}\nprev {A_.prev}\nK {"fixed " + str(A_.k) if A_.k is not None else "solved"}'
      f'{"; prices-from-card ON" if A_.prices_from_card else ""}')

# ================================================================ meeting config from build_card.py (ast only)
def read_all_meetings(path):
    """Pull ALL_MEETINGS out of build_card.py WITHOUT importing it (importing would run a build).
    Entries are written as dict(id=..., ...) calls; plain {...} literals are accepted too.
    Every value must be a literal (ast.literal_eval), which they are in the builder."""
    tree = ast.parse(open(path).read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'ALL_MEETINGS' for t in node.targets):
            out = []
            for el in node.value.elts:
                if isinstance(el, ast.Call) and getattr(el.func, 'id', None) == 'dict':
                    out.append({kw.arg: ast.literal_eval(kw.value) for kw in el.keywords})
                else:
                    out.append(ast.literal_eval(el))
            return out
    die(f'ALL_MEETINGS not found in {path}')

meets = CARD['racing']['meetings']
CFG_ALL = {m['id']: m for m in read_all_meetings(BUILDER)}
missing_cfg = [m['id'] for m in meets if m['id'] not in CFG_ALL]
if missing_cfg: die(f'card meetings {missing_cfg} are not in ALL_MEETINGS of {BUILDER}')
CFG = {m['id']: CFG_ALL[m['id']] for m in meets}              # only the meetings on this card
RSSLUG = {k: v['slug'] for k, v in CFG.items()}               # R&S slug (ef/sm pages)
SLUG = {k: v.get('sb', v['slug']) for k, v in CFG.items()}    # Sportsbet slug (sbp pages); builder falls back to slug too
TZ_MIN = {k: int(round(v['tz'] * 60)) for k, v in CFG.items()}  # minutes local is AHEAD of AEST (SA = +30)
METRO = {k: bool(v.get('metro', False)) for k, v in CFG.items()}
TRACK = {k: v['track'] for k, v in CFG.items()}
print('meetings', {k: (RSSLUG[k], SLUG[k], TZ_MIN[k], 'metro' if METRO[k] else 'country') for k in CFG})

RES = {}
def rep(n, ok, lines):
    RES[n] = ok
    print(f'\n### CHECK {n}: {"PASS" if ok else "FAIL"}')
    for l in lines: print('   ', l)

# ================================================================ independent Sportsbet reader
# Page layout (after "Open Fluc"): "N. Name (barrier)" heading, then either "Scratched ..." or
# number lines: flucs line (several prices), win line, place line (place only when the page
# has a "Fixed Place" column — 4-or-fewer-runner races are WIN-ONLY). An "EmN" line BEFORE a
# heading marks that runner as an emergency; the one at the end of a block belongs to the next runner.
HEAD = re.compile(r'^(\d+)\. (.+?) \((\d+)\)$')
NUMLINE = re.compile(r'^\d+\.\d\d(?: \d+\.\d\d)*$')
def norm(s): return re.sub(r'[^a-z]', '', re.sub(r'\(\s*[A-Z]{2,3}\s*\)', '', s).lower())   # drop "(NZ)" etc.

def read_sb(path):
    t = open(path).read().replace('\\', '')
    pre, _, tips = t.partition('### Expert Tips')
    L = [l.strip() for l in pre.split('\n')]
    out = {'going': None, 'place_mkt': 'Fixed Place' in pre, 'runners': {},
           'jumped': bool(re.search(r'Final Results|Interim Results', t)), 'tips': {}}
    for i, l in enumerate(L):
        if l.startswith('# '):
            nxt = [x for x in L[i + 1:] if x]; out['going'] = nxt[0] if nxt else None; break
    # page clock: AEDT in summer (AEST = AEDT - 1h); a page already in AEST needs no shift
    # 18 Dec 2026: the clock can be in any Australian zone. UTC offsets in minutes; AEST = UTC+600.
    m = re.search(r'Session: .*?(\d\d):(\d\d):\d\d (AEDT|AEST|ACDT|ACST|AWST)', t)
    if m:
        utc = int(m.group(1)) * 60 + int(m.group(2)) - dict(AEDT=660, ACDT=630, AEST=600, ACST=570, AWST=480)[m.group(3)]
        aest = (utc + 600) % 1440
        out['clock_aest'] = '%d:%02d AEST' % (aest // 60, aest % 60)
    else:
        out['clock_aest'] = None
    start = next((i for i, l in enumerate(L) if l.startswith('Open Fluc')), None)
    if start is None: return out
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
             'scr': bool(blk) and blk[0].startswith('Scratched'),   # also "Scratched 1 Dec 17:27" (late scr)
             'flucs': None, 'win': None, 'place': None, 'nlines': 0}
        nl = [b for b in blk if NUMLINE.match(b)]
        if not r['scr']:
            r['flucs'] = nl[0] if nl else None
            r['win'] = float(nl[1]) if len(nl) > 1 else None
            r['place'] = float(nl[2]) if (out['place_mkt'] and len(nl) > 2) else None
            r['nlines'] = len(nl)
        out['runners'][r['no']] = r
        k = j
    # Expert Tips "Runner Win" list = second, independent copy of win prices (extras only)
    for m in re.finditer(r'\n(\d+)\. [^\n]+\n\n(?:Top Tip\n\n)?(\d+\.\d\d)\n', tips):
        out['tips'][int(m.group(1))] = float(m.group(2))
    return out

# ---- inputs present? every carded race needs its sbp + ef + sm page
need_files = [f'{ROOT}/raw/{d}/{(SLUG if d == "sbp" else RSSLUG)[m["id"]]}_R{r["no"]:02d}.txt'
              for m in meets for r in m['races'] for d in ('sbp', 'ef', 'sm')]
gone = [f for f in need_files if not os.path.exists(f)]
if gone: die('missing raw pages: ' + ', '.join(gone[:8]) + (' ...' if len(gone) > 8 else ''))

SB = {}   # (meeting id, race no) -> my reading of every Sportsbet page of the card's meetings
for mid, slug in SLUG.items():
    for f in sorted(glob.glob(f'{ROOT}/raw/sbp/{slug}_R*.txt')):
        SB[(mid, int(f.split('_R')[-1][:2]))] = read_sb(f)

def horse_no(s):
    m = re.match(r'^(\d+)\. (.+)$', s or ''); return (int(m.group(1)), m.group(2)) if m else (None, None)
def money(x): return '$%.2f' % x if x is not None else 'None'
def px(s):
    try: return float(str(s).replace('$', ''))
    except ValueError: return None
def runner(mid, rno, s):
    """Page runner for a card horse string, or {} if the number is not on the page."""
    return SB.get((mid, rno), {'runners': {}})['runners'].get(horse_no(s)[0], {})
def mid_of_track(trk):
    hit = [m['id'] for m in meets if m['track'] == trk]; return hit[0] if hit else None
# races exempt from price==page under --prices-from-card (their why says the price was updated later)
UPDATED = {(m['id'], r['no']) for m in meets for r in m['races']
           if A_.prices_from_card and ('Price update' in r.get('why', '') or 'Price update' in (r.get('gem') or {}).get('why', ''))}
if UPDATED: print('price-update races (page price check skipped):', sorted(UPDATED))

# ================================================================ 1 schema + nrl unchanged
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
cb = CARD['racing'].get('combined') or {}
for i, l in enumerate(cb.get('legs', [])):
    for k, t in (('track', str), ('no', int), ('horse', str), ('price', str)): need(l, k, t, f'combined.legs[{i}]')
need(cb, 'odds', str, 'combined')
same = json.dumps(CARD.get('nrl'), sort_keys=True) == json.dumps(PREV.get('nrl'), sort_keys=True)
if not same: ok = False
ev.append(f'nrl block identical to {A_.prev}: {same}')
ev.append('top-level keys card %s vs prev %s' % (sorted(CARD), sorted(PREV)))
rep('1', ok, ev)

# ================================================================ 2 horse strings vs page saddlecloths
ev, ok = [], True
def chk_name(mid, rno, s, tag):
    global ok
    n, nm = horse_no(s)
    if n is None: ok = False; ev.append(f'{mid} R{rno} {tag} no "N. Name" prefix: {s!r}'); return
    if (mid, rno) not in SB: ok = False; ev.append(f'{mid} R{rno} {tag}: no Sportsbet page'); return
    hit = [x for x in SB[(mid, rno)]['runners'].values() if norm(x['name']) == norm(nm)]
    if not hit: ok = False; ev.append(f'{mid} R{rno} {tag} {s!r}: name not on Sportsbet page'); return
    if hit[0]['no'] != n: ok = False; ev.append(f'{mid} R{rno} {tag} {s!r}: page number is {hit[0]["no"]}')
cnt = 0
for m in meets:
    for r in m['races']:
        chk_name(m['id'], r['no'], r['horse'], 'TOP'); chk_name(m['id'], r['no'], r['gem']['horse'], 'GEM'); cnt += 2
    for l in m['multi'].get('legs', []): chk_name(m['id'], l['no'], l['horse'], 'MULTI'); cnt += 1
for l in cb.get('legs', []):
    mid = mid_of_track(l['track'])
    if mid is None: ok = False; ev.append(f'COMBINED leg track {l["track"]!r} is not a meeting on the card'); continue
    chk_name(mid, l['no'], l['horse'], 'COMBINED'); cnt += 1
ev.append(f'{cnt} horse strings checked against page saddlecloths')
rep('2', ok, ev)

# ================================================================ 3 prices vs raw page
# GEM price text has two legal shapes: "$W / pl $P" when the page has a Fixed Place column,
# "$W / no place mkt" when it is WIN-ONLY (then the why must also say no place bet / not a bet).
ev, ok = [], True
for m in meets:
    for r in m['races']:
        key = (m['id'], r['no']); sb = SB[key]; w = f'{m["id"]} R{r["no"]}'
        for tag, txt in (('TOP', r['why']), ('GEM', r['gem']['why'])):
            if not re.search(r'\d{1,2}:\d\d AEST', txt) or 'Sportsbet' not in txt:
                ok = False; ev.append(f'{w} {tag} why lacks pull time/Sportsbet')
        if key in UPDATED:
            ev.append(f'{w} skipped price==page ("Price update" in why): TOP {r["price"]}, GEM {r["gem"]["price"]!r}'); continue
        t = runner(*key, r['horse'])
        if px(r['price']) is None or px(r['price']) != t.get('win'):
            ok = False; ev.append(f'{w} TOP {r["horse"]} card {r["price"]} vs page win {money(t.get("win"))} (flucs "{t.get("flucs")}", tips {sb["tips"].get(t.get("no"))})')
        g = runner(*key, r['gem']['horse']); gpr, gwhy = r['gem']['price'], r['gem']['why']
        if sb['place_mkt']:
            mm = re.fullmatch(r'\$([\d.]+) / pl \$([\d.]+)', gpr)
            if not mm or float(mm.group(1)) != g.get('win') or g.get('place') is None or float(mm.group(2)) != g.get('place'):
                ok = False; ev.append(f'{w} GEM {r["gem"]["horse"]} card {gpr!r} vs page win {money(g.get("win"))} place {g.get("place")}')
        else:
            mm = re.fullmatch(r'\$([\d.]+) / no place mkt', gpr)
            if not mm or float(mm.group(1)) != g.get('win') or re.search(r'pl \$|place \$', gpr + ' ' + gwhy, re.I):
                ok = False; ev.append(f'{w} GEM win-only: card {gpr!r} vs page win {money(g.get("win"))}, no place mkt')
            if not re.search(r'no place bet', gwhy, re.I):   # 15 Dec: GEM is a WIN bet, so "not a bet" no longer applies
                ok = False; ev.append(f'{w} GEM win-only: why does not say "no place bet"')
            ev.append(f'{w} win-only GEM evidence: price {gpr!r}; page win {money(g.get("win"))}')
        # 15 Dec 2026 (Gavin "Apply all"): GEM = WIN bet only at $4.01–$21.00. gem.bet must say so.
        gw = px(gpr.split('/')[0])
        want = 'W' if (gw is not None and 4.0 < gw <= 21.0) else '-'
        if r['gem'].get('bet') != want:
            ok = False; ev.append(f'{w} GEM bet flag {r["gem"].get("bet")!r} but win {gpr!r} wants {want!r} ($4–$21 band)')
rep('3', ok, ev or ['all TOP/GEM prices match page; every why has "HH:MM AEST" + Sportsbet'])

# ================================================================ 3b why pull time == page clock
# Every "H:MM AEST" in a why must be the session clock printed on that race's own page
# (page clock is AEDT in summer; read_sb converts it). Price-update races may carry a later time.
bad = []
for m in meets:
    for r in m['races']:
        key = (m['id'], r['no']); want = SB[key]['clock_aest']
        if key in UPDATED: continue
        for tag, txt in (('TOP', r['why']), ('GEM', r['gem']['why'])):
            got = re.findall(r'\d{1,2}:\d\d AEST', txt)
            if want is None or not got or any(x != want for x in got):
                bad.append(f'{m["id"]} R{r["no"]} {tag} why times {got} vs page clock {want}')
rep('3b', not bad, bad or ['every why pull time equals its page session clock'])

# ================================================================ 4 scratched / emergency
ev, ok = [], True
for m in meets:
    lines = [(r['no'], r['horse'], 'TOP') for r in m['races']] + [(r['no'], r['gem']['horse'], 'GEM') for r in m['races']] \
          + [(l['no'], l['horse'], 'MULTI') for l in m['multi'].get('legs', [])]
    for rno, h, tag in lines:
        x = runner(m['id'], rno, h)
        if not x: ok = False; ev.append(f'{m["id"]} R{rno} {tag} {h}: number not on page'); continue
        # priced Ems are runners (5 Dec rule); an unpriced Em on the card is still a FAIL
        if x['scr'] or (x['em'] and not x.get('win')): ok = False; ev.append(f'{m["id"]} R{rno} {tag} {h} scr={x["scr"]} em={x["em"]}')
ems = [f'{k[0]}R{k[1]} #{n}' for k, v in SB.items() for n, x in v['runners'].items() if x['em'] and not x['scr']]
scr = [f'{k[0]}R{k[1]} #{n}' for k, v in SB.items() for n, x in v['runners'].items() if x['scr']]
ev.append('unscratched emergencies on pages (scored as runners when priced, 5 Dec rule): ' + (', '.join(ems) or 'none'))
ev.append('scratchings on pages (all must be off the card): ' + (', '.join(scr) or 'none'))
rep('4', ok, ev)

# ================================================================ 4b field size -> GEM place terms
# Live field = not scratched (priced emergencies count since 5 Dec). Builder wording: <=4 "no place betting",
# 5-7 "2 places paid", 8+ "3 places paid". A <=4 field must also be WIN-ONLY on the page.
ev, ok = [], True
for m in meets:
    row = []
    for r in m['races']:
        v = SB[(m['id'], r['no'])]
        n = len([x for x in v['runners'].values() if not x['scr'] and (not x['em'] or x.get('win'))])
        expect = 'no place betting' if n <= 4 else ('2 places paid' if n <= 7 else '3 places paid')
        tag = ''
        if expect not in r['gem']['why'].lower():  # builder capitalises 'No place betting' (5 Dec fix)
            ok = False; tag += f' <-- why lacks "{expect}"'
        if n <= 4 and v['place_mkt']: ok = False; tag += ' <-- page still has place column'
        row.append(f'R{r["no"]} {n}{tag}')
    ev.append(f'{m["id"]} live starters: ' + ', '.join(row))
rep('4b', ok, ev)

# ================================================================ 5 GEM != TOP
bad = [f'{m["id"]} R{r["no"]}' for m in meets for r in m['races'] if horse_no(r['gem']['horse'])[0] == horse_no(r['horse'])[0]]
rep('5', not bad, bad or ['no race has GEM == TOP'])

# ================================================================ 6 going
# The card condition must start "<Word> <n>" equal to the page header "<Word> (<n>)", every
# page of a meeting must agree, and a Good/Firm meeting's text must never contain soft/heavy
# (app.js wet() keys off those words and would shift pace wrongly).
ev, ok = [], True
BAND = {}   # meeting id -> going band used for the engine re-run
for m in meets:
    hd = {rno: v['going'] for (mid, rno), v in SB.items() if mid == m['id']}
    hdrs = sorted(set(x for x in hd.values() if x))
    if len(hdrs) != 1: ok = False; ev.append(f'{m["id"]} page headers disagree or missing: {hd}'); hdr = (hdrs or ['? (0)'])[0]
    else: hdr = hdrs[0]                                        # e.g. 'Good (4)'
    want0 = re.sub(r'\((\d+)\)', r'\1', hdr)                   # -> 'Good 4'
    cm = re.match(r'([A-Za-z]+) (\d+)', m['condition'])
    if not m['condition'].startswith(want0 + ' ') and m['condition'] != want0: ok = False; ev.append(f'{m["id"]} condition != page header')
    word = (cm.group(1) if cm else hdr.split()[0])
    # NOTE: the re-run uses the CARD's band (check 6 has just compared it with the page), so a
    # patched meeting's gd/edge are re-derived on the going the card claims.
    BAND[m['id']] = 'Good' if word in ('Good', 'Firm') else word
    ev.append(f'{m["id"]} condition: {m["condition"]!r}; page header {hdr!r} on races {sorted(hd)}')
    if re.match(r'(Good|Firm)', want0) and re.search(r'soft|heavy', m['condition'], re.I):
        ok = False; ev.append(f'{m["id"]} Good track condition contains soft/heavy -> app wet() would fire')
rep('6', ok, ev)

# ================================================================ engine re-run (feeds 5b, 7, 8, 8b, 9)
# Two runs: A = the builder's own inputs (parse_sb prices), B = prices swapped for my reader's.
# K is solved over the races ON THE CARD (the builder's set: it drops jumped / about-to-jump /
# incomplete-form races before solving) unless --k fixes it.
sys.path.insert(0, ENGINE_DIR)
import tiger_engine as E
from parse_rs import parse_race
from parse_sb import parse_sb
import sect as S6                                     # 24 Dec 2026: real last-600m figures feed the SECTIONALS input
SECT = S6.figures(sorted(glob.glob(f'{ROOT}/raw/ef/*_R*.txt')))
CARDED = [(m['id'], r['no']) for m in meets for r in m['races']]
def run(fix_prices):
    allr = {}
    for (mid, rno) in CARDED:
        mine = SB[(mid, rno)]
        rs = parse_race(open(f'{ROOT}/raw/ef/{RSSLUG[mid]}_R{rno:02d}.txt').read(), open(f'{ROOT}/raw/sm/{RSSLUG[mid]}_R{rno:02d}.txt').read())
        rs['sect'] = SECT.get(f'{ROOT}/raw/ef/{RSSLUG[mid]}_R{rno:02d}.txt', {})
        sb = parse_sb(open(f'{ROOT}/raw/sbp/{SLUG[mid]}_R{rno:02d}.txt').read())
        if fix_prices:
            for n, x in sb['runners'].items():
                if n in mine['runners'] and mine['runners'][n].get('win'):
                    x['win'] = mine['runners'][n]['win']; x['place'] = mine['runners'][n]['place']
                    x['open'] = float(mine['runners'][n]['flucs'].split()[0])
        hcp = any(k in sb.get('title', '') for k in ('Hcp', '(Bm', 'Bm', 'Benchmark', 'Rating'))
        rows = E.score_race(rs, sb, BAND[mid], TRACK[mid], hcp, metro=METRO[mid])
        allr[(mid, rno)] = (rows, rs, sb)
    Ks = E.solve_K([v[0] for v in allr.values()])
    K = A_.k if A_.k is not None else Ks
    for rows, _, _ in allr.values():
        E.model_probs(rows, K); E.blend(rows)
    return allr, K, Ks
A, K1, K1s = run(False)
B, K2, K2s = run(True)
def eng(key, s): return next((x for x in A[key][0] if x['no'] == horse_no(s)[0]), None)

# ================================================================ 5b GEM recompute
# GEM = highest gem_points among non-TOP runners, tiebreak higher model p; fc and the
# "N/12 points" in the why must equal those points. Ties are listed (not a fail).
bad, ties = [], []
for m in meets:
    for r in m['races']:
        rows, rs, _ = A[(m['id'], r['no'])]; top = horse_no(r['horse'])[0]
        cands = sorted(((sum(p for _, p in E.gem_points(x, rs, BAND[m['id']])), x['p'], x['no']) for x in rows if x['no'] != top),
                       key=lambda c: (-c[0], -c[1]))
        gno = horse_no(r['gem']['horse'])[0]
        mine = [c for c in cands if c[2] == gno]
        wp = re.search(r'(\d+)/12 points', r['gem']['why'])
        line = f'{m["id"]} R{r["no"]}: card GEM #{gno} fc {r["gem"]["fc"]} | mine #{cands[0][2] if cands else "-"} {cands[0][0] if cands else "-"}pts'
        if not cands or not mine or cands[0][2] != gno or mine[0][0] != r['gem']['fc'] or not wp or int(wp.group(1)) != r['gem']['fc']:
            bad.append(line + '  <-- FAIL')
        if len(cands) > 1 and cands[0][0] == cands[1][0]:
            ties.append(f'{m["id"]}R{r["no"]} #{cands[0][2]} p{cands[0][1]:.3f} > #{cands[1][2]} p{cands[1][1]:.3f}')
rep('5b', not bad, bad + ['points ties settled by model p: ' + ('; '.join(ties) or 'none')])

# ================================================================ 7 gd = 6 + 5p (raw)
ev, ok = [], True
for m in meets:
    for r in m['races']:
        t = eng((m['id'], r['no']), r['horse'])
        if t is None: ok = False; ev.append(f'{m["id"]} R{r["no"]} TOP not in engine rows'); continue
        raw = round(6 + 5 * t['p'], 2)
        if not (6 <= r['gd'] <= 11) or abs(r['gd'] - raw) > 0.005:
            ok = False; ev.append(f'{m["id"]} R{r["no"]} gd {r["gd"]} vs raw {raw} (pace {r["pace"]})')
ev.append('gd range: %s..%s' % (min(r['gd'] for m in meets for r in m['races']), max(r['gd'] for m in meets for r in m['races'])))
rep('7', ok, ev)

# ================================================================ 8 TOP = highest blend (or model #1)
# 22 Dec 2026: under TOP_RULE 'MODEL' the TOP must be the engine's highest MODEL chance (no price), and multis
# rank TOPs by model chance. The rule is read from build_card.py in --root, so the checker can't drift from it.
_RULE = re.search(r"^TOP_RULE = '(\w+)'", open(os.path.join(A_.root, 'build_card.py')).read(), re.M).group(1)
# Must agree three ways: card TOP, engine blend on parse_sb prices, and MY OWN 60/40 log-blend (70/30 before 23 Dec 2026)
# (0.4 model + 0.6 normalised 1/price over all live page runners, page win prices).
ev, ok = [f'K builder-inputs {K1:.3f} (solved {K1s:.3f}), K my-prices {K2:.3f} (solved {K2s:.3f}), over {len(A)} carded races'], True
for key in CARDED:
    rows = A[key][0]
    r = next(r for m in meets if m['id'] == key[0] for r in m['races'] if r['no'] == key[1])
    live_pg = [n for n, x in SB[key]['runners'].items() if not x['scr'] and x.get('win')]
    miss = sorted(set(live_pg) - {x['no'] for x in rows})
    if miss: ok = False; ev.append(f'{key} live page runners missing from engine rows (no R&S form): {miss}')
    p = {x['no']: x['p'] for x in rows}
    inv = {n: 1 / SB[key]['runners'][n]['win'] for n in live_pg}; s = sum(inv.values())
    bl = {n: math.exp(.4 * math.log(p[n]) + .6 * math.log(inv[n] / s)) for n in live_pg if n in p}
    mytop = max(bl, key=bl.get) if bl else None
    cardtop = horse_no(r['horse'])[0]
    atop = max(rows, key=lambda x: x['blend'])['no']
    btop = max(B[key][0], key=lambda x: x['blend'])['no']
    if _RULE == 'MODEL':
        mytop = atop = max(rows, key=lambda x: (x['p'], x['blend']))['no']
        btop = max(B[key][0], key=lambda x: (x['p'], x['blend']))['no']
    flag = '' if mytop == cardtop == atop else '  <-- DIFFERS'
    if flag: ok = False
    if flag or btop != cardtop:   # B differing alone is evidence (parse_sb vs line reader), not a fail
        ev.append(f'{key}: card TOP #{cardtop}, engine(parse_sb prices) #{atop}, my blend(page prices) #{mytop}, engine(my prices) #{btop}{flag}')
rep('8', ok, ev)

# ================================================================ 8b K matches meta.sample
# The builder writes "(K x.xx)" into meta.sample; the K used here (solved, or --k) must match at 2dp.
ms = re.search(r'\(K (\d+\.\d+)\)', CARD['meta'].get('sample', ''))
k_ok = bool(ms) and abs(float(ms.group(1)) - round(K1, 2)) < 0.005
# NOTE: print K at full precision — a 4dp K (e.g. 1.4977) can move a gd by 0.01 at a rounding
# boundary (seen 2 Dec: wfm R4 9.35 -> 9.34), so pass --k with all these digits.
rep('8b', k_ok, [f'meta.sample K {ms.group(1) if ms else "not found"}; K used {K1!r} ({"--k" if A_.k is not None else "solved"} over {len(A)} races)'])

# ================================================================ 9 multis + combined
# Meeting MULTI = the 3 races whose TOP has the highest blend (legs in race order), each leg
# identical to that race's TOP line; odds = product of leg prices (card and page). COMBINED =
# each meeting's single highest-blend TOP, in card meeting order. Price-update races use the
# card price in the page product (their page is older than the card).
ev, ok = [], True
best = []
def page_win(mid, l):
    if (mid, l['no']) in UPDATED: return px(l['price'])
    return runner(mid, l['no'], l['horse']).get('win')
for m in meets:
    tops = []
    for r in m['races']:
        t = eng((m['id'], r['no']), r['horse'])
        if t: tops.append((t['p'] if _RULE == 'MODEL' else t['blend'], r['no'], r))
    tops.sort(key=lambda z: -z[0])
    legs = m['multi'].get('legs', [])
    want = sorted(z[1] for z in tops[:3]); got = [l['no'] for l in legs]
    pw = [page_win(m['id'], l) for l in legs]
    prod_card = math.prod(px(l['price']) or 0 for l in legs)
    prod_page = math.prod(x or 0 for x in pw)
    for l in legs:
        rr = [r for r in m['races'] if r['no'] == l['no']]
        if not rr or l['horse'] != rr[0]['horse'] or l['price'] != rr[0]['price']: ok = False; ev.append(f'{m["id"]} leg R{l["no"]} != race TOP')
    if want != got: ok = False
    if money(prod_card) != m['multi']['odds'] or money(prod_page) != m['multi']['odds']: ok = False
    ev.append(f'{m["id"]} legs {got} want {want}; odds card {m["multi"]["odds"]}, product(card legs) {money(prod_card)}, product(page win) {money(prod_page)}')
    if tops: best.append((m['track'], tops[0][1]))
cg = [(l['track'], l['no']) for l in cb.get('legs', [])]
pc = math.prod(px(l['price']) or 0 for l in cb.get('legs', []))
pp = math.prod((page_win(mid_of_track(l['track']), l) or 0) if mid_of_track(l['track']) else 0 for l in cb.get('legs', []))
if best != cg or money(pc) != cb.get('odds') or money(pp) != cb.get('odds'): ok = False
ev.append(f'combined legs {cg} want {best}; odds {cb.get("odds")}, product(card) {money(pc)}, product(page) {money(pp)}')
rep('9', ok, ev)

# ================================================================ 10 ids, flags, times
# Race time: R&S event page prints the LOCAL jump time ("HH:MM  \n(local)"); AEST = local - tz.
# Done in minutes mod 1440 so half-hour zones (SA +30) and day wrap are exact.
ev, ok = [], True
ids = [m['id'] for m in meets]
if len(ids) != len(set(ids)): ok = False; ev.append(f'duplicate meeting ids {ids}')
for m in meets:
    nos = [r['no'] for r in m['races']]
    if len(nos) != len(set(nos)): ok = False; ev.append(f'{m["id"]} duplicate race nos {nos}')
    row = []
    for r in m['races']:
        for f in r['flags']:
            if not f or ord(f[0]) < 0x2190: ok = False; ev.append(f'{m["id"]} R{r["no"]} flag {f!r} (not an emoji/symbol)')
        t = open(f'{ROOT}/raw/ef/{RSSLUG[m["id"]]}_R{r["no"]:02d}.txt').read().replace('\\', '')
        lm = re.search(r'\n(\d\d:\d\d)  \n\(local\)', t)
        if not lm: ok = False; ev.append(f'{m["id"]} R{r["no"]} no local time on R&S page'); continue
        h, mm = map(int, lm.group(1).split(':'))
        h, mm = divmod((h * 60 + mm - TZ_MIN[m['id']]) % 1440, 60)
        exp = '%d:%02d%s' % ((h - 1) % 12 + 1, mm, 'am' if h < 12 else 'pm')
        if exp != r['time']: ok = False; ev.append(f'{m["id"]} R{r["no"]} card {r["time"]} vs R&S local {lm.group(1)} - {TZ_MIN[m["id"]]}min = {exp}')
        row.append(f'R{r["no"]} {lm.group(1)}->{r["time"]}')
    ev.append(f'{m["id"]} (tz {TZ_MIN[m["id"]]:+d}min): ' + ', '.join(row))
rep('10', ok, ev)

# ================================================================ 11 jumped races
jumped = sorted(k for k, v in SB.items() if v['jumped'])
on = [k for k in jumped if k in CARDED]
pages = {mid: sorted(r for (x, r) in SB if x == mid) for mid in SLUG}
offcard = {mid: [r for r in pages[mid] if (mid, r) not in CARDED] for mid in SLUG}
rep('11', not on, [f'jumped races on card: {on or "none"}; pages showing results: {jumped or "none"}',
                   f'pages not carded (builder drops jumped / about-to-jump / incomplete form): {offcard}'])

# ================================================================ extras (info only, never fail)
print('\n### EXTRAS (info)')
for k, v in sorted(SB.items()):
    for n, x in v['runners'].items():
        if x['scr']: continue
        if v['tips'].get(n) and v['tips'][n] != x['win']: print('   tips/win mismatch', k, n, v['tips'][n], x['win'])
        if x['place'] and x['win'] and x['place'] > x['win']: print('   place>win', k, n, x)
        if x['nlines'] != (3 if v['place_mkt'] else 2): print('   odd number-line count', k, n, x['nlines'])
for m in meets:
    for r in m['races']:
        if r['stake'] != r['value']: print(f'   {m["id"]} R{r["no"]} stake {r["stake"]} != value {r["value"]}')

print('\nSUMMARY ' + ' '.join(f'{k}:{"PASS" if v else "FAIL"}' for k, v in RES.items()))
fails = [k for k, v in RES.items() if not v]
print(f'{len(RES) - len(fails)}/{len(RES)} PASS' + (f'; FAIL {fails}' if fails else ''))
sys.exit(1 if fails else 0)
