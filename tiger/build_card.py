"""
build_card.py — TIGER card builder (29 Nov 2026)
WHAT: runs parse_rs + parse_sb + tiger_engine over the chosen meetings and writes
      out/data.json in the schema app.js reads today (22 Nov layout):
        meeting {id, track, condition, rail, direction, sigMax, races[], multi}
        race    {no, time, horse "N. Name", price, gd (raw), pace, fc, flags[], value,
                 stake, why, gem{horse, price, why, fc}}
        racing.combined {legs[{track,no,horse,price}], odds}
      plus out/card.txt (the summary saved to memory, so settling never needs data.json).
WHY:  one script = the same card every time from the same inputs (no rebuild from memory).
RULES (do not change without Gavin): gd sent RAW (app adds the wet pace shift);
      never write the words soft/heavy in a Good track's condition text (app wet() keys off them);
      saddlecloth prefix on every horse; every price carries source + pull time.
"""
import json, glob, math, sys, datetime
from parse_rs import parse_race
from parse_sb import parse_sb
import tiger_engine as E

MEETINGS = [  # id, R&S/Sportsbet slug, display name, going band, hours ahead of AEST, rail, direction
    dict(id='scst', slug='sunshine-coast', track='Sunshine Coast', band='Soft', tz=0,
         rail='+6m entire (pen 6.20)', direction='clockwise'),
    dict(id='bun', slug='bunbury', track='Bunbury', band='Good', tz=-2,
         rail='+6m, cutaway in straight', direction='anticlockwise'),
]

def money(x): return '$%.2f' % x
def ampm(hhmm, tz):
    h, m = map(int, hhmm.split(':')); h = (h - tz) % 24
    return '%d:%02d%s' % ((h - 1) % 12 + 1, m, 'am' if h < 12 else 'pm')

# ---------------------------------------------------------------- score every race
card = []
for M in MEETINGS:
    races = []
    for f in sorted(glob.glob(f"raw/ef/{M['slug']}_R*.txt")):
        rn = f.split('_R')[1][:2]
        rs = parse_race(open(f).read(), open(f"raw/sm/{M['slug']}_R{rn}.txt").read())
        sb = parse_sb(open(f"raw/sbp/{M['slug']}_R{rn}.txt").read())
        if sb['jumped']:
            continue                                  # race already run — off the card
        hcp = any(k in sb.get('title', '') for k in ('Hcp', '(Bm', 'Bm', 'Benchmark', 'Rating'))
        rows = E.score_race(rs, sb, M['band'], M['track'], hcp)
        races.append(dict(no=int(rn), rs=rs, sb=sb, rows=rows, hcp=hcp))
    card.append(dict(M=M, races=races))

K = E.solve_K([r['rows'] for m in card for r in m['races']])
for m in card:
    for r in m['races']:
        E.model_probs(r['rows'], K); E.blend(r['rows'])

# ---------------------------------------------------------------- picks + text
NICE = {'COMBO': 'trainer-jockey', 'FORM': 'recent form', 'CLASS': 'class', 'BARRIER': 'barrier',
        'WEIGHT': 'weight', 'GOING': 'going record', 'DIST': 'distance record', 'PACE': 'early speed',
        'SECTIONALS': 'finishing speed', 'FRESHNESS': 'fitness', 'COURSE': 'track record',
        'PRIZE': 'prizemoney', 'MARKET': 'opening market'}

def form_line(r):
    figs = E.last_figs(r['sr']['figs'] or r['rr']['figs'])
    car = r['rr']['Car']
    if car['s'] == 0:
        return 'First starter, so there are no form lines to judge.'
    b = r['rr'][BAND]
    return 'Last starts %s (latest first); %d win%s from %d starts, %s on %s.' % (
        '-'.join(figs) or 'n/a', car['w'], '' if car['w'] == 1 else 's', car['s'],
        ('%d from %d' % (b['w'], b['s'])) if b['s'] else 'unraced', BAND)

out_meetings, summary, combined_pool = [], [], []
for m in card:
    M = m['M']; BAND = M['band']; races_json = []; tops = []
    for R in m['races']:
        rows = sorted(R['rows'], key=lambda x: -x['blend'])
        top = rows[0]; pulled = R['sb'].get('pulled', '?')
        mrank = 1 + sum(1 for x in R['rows'] if x['p'] > top['p'])
        strong = sorted(top['v'].items(), key=lambda kv: -kv[1])[:2]
        edge = top['edge'] >= 1.25
        why = ('TOP: highest 70/30 price-weighted blend (%d%%). Model %d%% (rank %d), Sportsbet %d%%. '
               'Strongest inputs: %s. %s%s Price %s pulled %s (Sportsbet).') % (
            round(top['blend'] * 100), round(top['p'] * 100), mrank, round(top['mkt'] * 100),
            ', '.join('%s %.1f/10' % (NICE[k], v) for k, v in strong), form_line(top),
            (' Model/market edge %.2f, so it carries the 🧠 EDGE tag.' % top['edge']) if edge else '',
            money(top['sr']['win']), pulled)
        sig = E.old_signals(top, BAND)
        # GEM: own points, never the TOP
        cands = []
        for r in R['rows']:
            if r['no'] == top['no']: continue
            pts = E.gem_points(r, R['rs'], BAND)
            cands.append((sum(p for _, p in pts), r['p'], r, pts))
        cands.sort(key=lambda c: (-c[0], -c[1]))
        gem = None
        nrun = top['n']
        if cands:
            g_pts, _, g, pts = cands[0]
            places = 'no place betting (4 or fewer runners)' if nrun <= 4 else ('2 places paid (%d-runner field)' % nrun if nrun <= 7 else '3 places paid')
            sh = [(len(E.old_signals(r, BAND)), r['p'], r) for r in R['rows'] if r['no'] != top['no']]
            sh = [s for s in sh if s[0] >= 2]; sh.sort(key=lambda s: (-s[0], -s[1]))
            shadow = ('Old-rule shadow (no stake): %d. %s %s (%s).' % (sh[0][2]['no'], sh[0][2]['name'], money(sh[0][2]['sr']['win']),
                      ', '.join(E.old_signals(sh[0][2], BAND)))) if sh else 'Old-rule shadow: no runner with 2+ signals.'
            has_pl = g['sr'].get('place') is not None
            pl_txt = ('Place %s fixed (Sportsbet %s).' % (money(g['sr']['place']), pulled)) if has_pl else \
                     ('WIN-ONLY market, no place bet available, so this GEM is not a bet today (Sportsbet %s).' % pulled)
            gwhy = 'GEM (PLACE) 📍 %d/12 points: %s. %s. %s %s' % (
                g_pts, '; '.join('%s (+%d)' % (t, p) for t, p in pts) or 'no points (best of a weak set)',
                places[0].upper() + places[1:], pl_txt, shadow)
            gem = {'horse': '%d. %s' % (g['no'], g['name']),
                   'price': ('%s / pl %s' % (money(g['sr']['win']), money(g['sr']['place']))) if has_pl else ('%s / no place mkt' % money(g['sr']['win'])),
                   'why': gwhy, 'fc': g_pts}
        time = ampm(R['rs']['time_local'], M['tz'])
        races_json.append({'no': R['no'], 'time': time, 'horse': '%d. %s' % (top['no'], top['name']),
                           'price': money(top['sr']['win']), 'gd': round(6 + 5 * top['p'], 2),
                           'pace': 'on' if (top['aes_rank'] or 9) <= max(1, nrun // 3) else ('back' if (top['aes_rank'] or 0) > nrun - nrun // 3 else 'mid'),
                           'fc': len(sig), 'flags': [], 'value': edge, 'stake': edge, 'why': why, 'gem': gem})
        tops.append((top['blend'], R['no'], top))
        summary.append('%s R%d %s %s%s · GEM %s %s (%d/12) · pulled %s' % (
            M['id'].upper(), R['no'], races_json[-1]['horse'], money(top['sr']['win']), '🧠' if edge else '',
            gem['horse'] if gem else '-', gem['price'] if gem else '', gem['fc'] if gem else 0, pulled))
    tops.sort(key=lambda t: -t[0])
    legs = sorted(tops[:3], key=lambda t: t[1])
    odds = math.prod(t[2]['sr']['win'] for t in legs)
    multi = {'legs': [{'no': t[1], 'horse': '%d. %s' % (t[2]['no'], t[2]['name']), 'price': money(t[2]['sr']['win'])} for t in legs],
             'odds': money(odds)}
    combined_pool.append((M['track'], tops[0]))
    summary.append('%s MULTI %s = %s' % (M['id'].upper(), ' × '.join('R%d %s %s' % (l['no'], l['horse'], l['price']) for l in multi['legs']), multi['odds']))
    pulled_any = m['races'][0]['sb'].get('pulled', '?') if m['races'] else '?'
    cond = {'scst': 'Soft 6 (Sportsbet live race-day rating %s; R&S and the RQ page still showed the Fri 27/11 Good 4)' % pulled_any,
            'bun': 'Good 4 (Sportsbet live %s and R&S agree; WA rating final 8am WST)' % pulled_any}[M['id']]
    out_meetings.append({'id': M['id'], 'track': M['track'], 'condition': cond, 'rail': M['rail'],
                         'direction': M['direction'], 'sigMax': 5, 'races': races_json, 'multi': multi})

comb_legs = [{'track': trk, 'no': t[1], 'horse': '%d. %s' % (t[2]['no'], t[2]['name']), 'price': money(t[2]['sr']['win'])} for trk, t in combined_pool]
comb = {'legs': comb_legs, 'odds': money(math.prod(t[2]['sr']['win'] for _, t in combined_pool))}
summary.append('COMBINED ' + ' × '.join('%s R%d %s %s' % (l['track'], l['no'], l['horse'], l['price']) for l in comb_legs) + ' = ' + comb['odds'])

old = json.load(open('/home/claude/duff/data.json'))
now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=10)
data = {'meta': {'engine': 'TIGER v14 locked (country) + GEM rev 26 Nov + MULTI',
                 'generated': now.strftime('%Y-%m-%d %H:%M AEST'),
                 'label': 'Sun 29 Nov 2026 — Sunshine Coast, Bunbury',
                 'sample': ('gd = 6 + model×5 (raw). Prices: live Sportsbet win/place fixed, pull time in each why. '
                            'Going: Sportsbet live race-day rating (RA scratchings page not published; RQ page stale from Fri). '
                            'Weights = locked v14 country set (COMBO .20, FORM .13, SECTIONALS .05); K set so top-rated averages 30%% (K %.2f). '
                            'Out of divisor: SPEED, GEAR. SECTIONALS = R&S AFS rank, PACE = R&S AES rank. SIG = old GEM signals /5. GEM is a PLACE bet.') % K},
        'racing': {'meetings': out_meetings, 'combined': comb},
        'nrl': old.get('nrl', {'games': [], 'multis': []})}
import os; os.makedirs('out', exist_ok=True)
json.dump(data, open('out/data.json', 'w'), ensure_ascii=False, indent=1)
open('out/card.txt', 'w').write('\n'.join(summary) + '\nK=%.3f\n' % K)
print('\n'.join(summary)); print('K', round(K, 3))
