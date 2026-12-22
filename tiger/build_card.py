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

ALL_MEETINGS = [  # id, R&S slug, Sportsbet slug (sb), display name, going band (None = read from the live
                  # Sportsbet header), tz = hours local time is AHEAD of AEST (halves allowed: SA = 0.5, NT = -0.5),
                  # metro = locked v14 metro weights + jockey-only COMBO, rail, direction
    # ---- Wed 23 Dec 2026 ("Run tiger for today": Sandown, Canterbury, Ipswich, Ascot, "Strathpine").
    #      No Strathpine meeting exists; read as Strathalbyn (SA). Metro weights at Sandown/Canterbury/Ascot.
    #      Rail + direction: Ladbrokes Affiliate API. Strathalbyn going is FORCED to Soft 5 (Racing SA +
    #      Ladbrokes) because the Sportsbet header still showed Good (4) at 07:37 AEST.
    dict(id='san', slug='sandown-lakeside', sb='sandown', track='Sandown', band=None, tz=1, metro=True,
         rail='Out 8m entire circuit', direction='anticlockwise'),
    dict(id='can', slug='canterbury', sb='canterbury', track='Canterbury', band=None, tz=1, metro=True,
         rail='+6m entire', direction='clockwise'),
    dict(id='ips', slug='ipswich', sb='ipswich', track='Ipswich', band=None, tz=0, metro=False,
         rail='True', direction='clockwise'),
    dict(id='str', slug='strathalbyn', sb='strathalbyn', track='Strathalbyn', band='Soft', rating=5, going='Soft 5',
         going_src='Racing SA and Ladbrokes race-morning rating; Sportsbet header still Good (4)', tz=0.5, metro=False,
         rail='+3m post to 400m and in the 1350m/1600m chutes, true remainder', direction='anticlockwise'),
    dict(id='asc', slug='ascot', sb='ascot', track='Ascot', band=None, tz=-2, metro=True,
         rail='+15m with a cutaway', direction='anticlockwise'),
]
# ---- run selection ----
#   python3 build_card.py                      -> every meeting above
#   python3 build_card.py bel ips              -> only these meetings
#   python3 build_card.py bel --merge          -> score only these, ADD them to the live data.json;
#       meetings already shipped (and the COMBINED multi) are left exactly as shipped
#       (no re-shipping picks once a card is out — 26 Nov lesson).
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
MERGE = '--merge' in sys.argv
MEETINGS = [m for m in ALL_MEETINGS if m['id'] in ARGS] if ARGS else ALL_MEETINGS
NOW = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=10)

def money(x): return '$%.2f' % x
def ampm(hhmm, tz):
    """Local race time -> AEST clock text. Works in minutes so half-hour zones (SA) are right."""
    h, m = map(int, hhmm.split(':')); t = (h * 60 + m - int(round(tz * 60))) % 1440
    h, m = divmod(t, 60)
    return '%d:%02d%s' % ((h - 1) % 12 + 1, m, 'am' if h < 12 else 'pm')
def band_of(going):
    """'Soft 7' -> ('Soft', 7). Record band used for the GOING variable."""
    w, n = going.split()
    return ('Good' if w in ('Good', 'Firm') else w), int(n)

# ---- TOP rule switch (18 Dec 2026, Gavin: "If you can see a problem I want it fixed") ----
# 'BLEND' = TOP is the plain 60/40 (70/30 before 23 Dec 2026) price-weighted blend #1; the EDGE pick is only tracked, as a no-stake shadow.
# 'EDGE'  = the 5 Dec rule: the highest edge score takes the TOP and blend #1 is the shadow. Set this to roll back.
# WHY: where the two disagreed (5-17 Dec, 49 races, card prices) EDGE won 8 (-36%) and blend #1 won 14 (-18%).
# Under 200 races, so keep settling the shadow. GEM is worked out from the non-TOP runners, so it can move too.
# 'MODEL' = Tiger's own #1: the runner with the highest MODEL win chance (form only, no price in the pick).
#           (22 Dec 2026, Gavin: "you just back favs and not applying our engine" -> "Always tigers own".)
#           The 70/30 blend #1 is then a no-stake shadow named in the why. Multis use model chance order.
#           WHY: on 22 Dec Mackay (Heavy 8) the price weighting took the TOP off Tiger's #1 in 4 of 8 races.
#           Caution logged: on Good/Soft 2-15 Dec, model #1 did no better than the blend (260 races).
TOP_RULE = 'BLEND'   # 23 Dec 2026: back to the default after the one-day MODEL trial (22 Dec: MODEL 1/7 v BLEND 3/7 where they differed)

# ---------------------------------------------------------------- score every race
card = []
for M in MEETINGS:
    races = []
    for f in sorted(glob.glob(f"raw/ef/{M['slug']}_R*.txt")):
        rn = f.split('_R')[1][:2]
        import os   # 11 Dec defect: a race with no speedmap/Sportsbet page crashed the whole build; now it drops off
        if not (os.path.exists(f"raw/sm/{M['slug']}_R{rn}.txt") and os.path.exists(f"raw/sbp/{M.get('sb', M['slug'])}_R{rn}.txt")):
            print('DROPPED %s R%s: speedmap or Sportsbet page missing' % (M['id'], rn)); continue
        rs = parse_race(open(f).read(), open(f"raw/sm/{M['slug']}_R{rn}.txt").read())
        sb = parse_sb(open(f"raw/sbp/{M.get('sb', M['slug'])}_R{rn}.txt").read())
        if M['band'] is None:
            M['band'], M['rating'] = band_of(sb['going'])
            M['going'] = sb['going']
        hh, mm = map(int, rs['time_local'].split(':'))
        mins = (hh * 60 + mm - int(round(M['tz'] * 60))) % 1440       # local -> AEST, half hours allowed
        start = NOW.replace(hour=mins // 60, minute=mins % 60, second=0, microsecond=0)
        if sb['jumped'] or start <= NOW + datetime.timedelta(minutes=2):
            continue                                  # race run / about to jump — off the card
        hcp = any(k in sb.get('title', '') for k in ('Hcp', '(Bm', 'Bm', 'Benchmark', 'Rating'))
        rows = E.score_race(rs, sb, M['band'], M['track'], hcp, metro=M.get('metro', False))
        live = [n for n, v in sb['runners'].items() if not v['scr'] and 'win' in v]   # priced Ems count (5 Dec rule)
        if len(rows) < len(live):   # completeness gate: a runner with no form page is never filled with a default
            print('DROPPED %s R%s: form for %d of %d live runners (R&S page incomplete)' % (M['id'], rn, len(rows), len(live)))
            continue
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
        pulled = R['sb'].get('pulled', '?')
        nrun = rows[0]['n']
        # EDGE score, used for the TOP only when TOP_RULE = 'EDGE' (see the switch above); otherwise a shadow.
        # EDGE TOP (Gavin 5 Dec 2026 11:13-11:19: "things that come in deserve more points", "I don't want the
        # two shortest all the time", "find an edge to be different from markets", "Yes push"). Replaces the
        # 06:22 LOW rule. TOP = highest EDGE SCORE:
        #   base   = model^0.5 x market^0.5  (form weight raised from 0.3 to 0.5, so price matters less)
        #   x 1.15 came in   (live win price <= 90% of Sportsbet open)   x 0.90 drifted (>= 110% of open)
        #   x 1.10 bad luck last start (stewards: held up, checked, slow away...)
        #   x 1.10 finishing speed top 3 in the race (R&S AFS rank)
        #   x 1.10 strong GEM form score (8+ of 12 points)
        # A favourite still gets the TOP when its form and signals back it. Multis use edge score order.
        # Nothing is filtered: every race keeps a TOP. Shadow at settle: the plain 70/30 blend #1.
        def edge_score(x):
            sc = (x['p'] ** 0.5) * (x['mkt'] ** 0.5)
            op, win = x['sr'].get('open'), x['sr'].get('win')
            sig = []
            if op and win and win <= 0.9 * op: sc *= 1.15; sig.append('came in $%.2f→$%.2f' % (op, win))
            elif op and win and win >= 1.1 * op: sc *= 0.90; sig.append('drifted $%.2f→$%.2f' % (op, win))
            runs = x['rr'].get('runs') or []
            if runs and E.bad_luck(runs[0]): sc *= 1.10; sig.append('bad luck last start')
            if x.get('afs_rank') and x['afs_rank'] <= 3: sc *= 1.10; sig.append('finishing speed #%d' % x['afs_rank'])
            gp = sum(p for _, p in E.gem_points(x, R['rs'], M['band']))
            if gp >= 8: sc *= 1.10; sig.append('form points %d/12' % gp)
            return sc, sig
        for x in R['rows']:
            x['edge_sc'], x['edge_sig'] = edge_score(x)
        tot = sum(x['edge_sc'] for x in R['rows'])
        for x in R['rows']:
            x['edge_p'] = x['edge_sc'] / tot
        blend1 = rows[0]
        edge1 = max(R['rows'], key=lambda x: x['edge_sc'])
        model1 = max(R['rows'], key=lambda x: (x['p'], x['blend']))   # Tiger's own #1 (ties: higher blend)
        top = edge1 if TOP_RULE == 'EDGE' else (model1 if TOP_RULE == 'MODEL' else blend1)
        low_swap = None
        mrank = 1 + sum(1 for x in R['rows'] if x['p'] > top['p'])
        strong = sorted(top['v'].items(), key=lambda kv: -kv[1])[:2]
        edge = top['edge'] >= 1.25
        why = ('TOP: highest 60/40 price-weighted blend (%d%%). Model %d%% (rank %d), Sportsbet %d%%. '
               'Strongest inputs: %s. %s%s Price %s pulled %s (Sportsbet).') % (
            round(top['blend'] * 100), round(top['p'] * 100), mrank, round(top['mkt'] * 100),
            ', '.join('%s %.1f/10' % (NICE[k], v) for k, v in strong), form_line(top),
            (' Model/market edge %.2f, so it carries the 🧠 EDGE tag.' % top['edge']) if edge else '',
            money(top['sr']['win']), pulled)
        if TOP_RULE == 'MODEL':
            # ---- MODEL rule text: say it is Tiger's own pick, and name the blend pick as the shadow ----
            why = why.replace('TOP: highest 60/40 price-weighted blend (%d%%). ' % round(top['blend'] * 100),
                              "TOP: Tiger's own #1 (highest model win chance, no price in the pick). ", 1)
            if blend1['no'] != top['no']:
                why += ' BLEND shadow (no stake): %d. %s %s.' % (blend1['no'], blend1['name'], money(blend1['sr']['win']))
        elif TOP_RULE == 'BLEND':
            # name the EDGE pick when it is a different horse, so every settle can keep scoring it (no stake)
            if edge1['no'] != top['no']:
                why += ' EDGE shadow (no stake): %d. %s %s%s.' % (edge1['no'], edge1['name'], money(edge1['sr']['win']),
                       (' (%s)' % ', '.join(edge1['edge_sig'])) if edge1['edge_sig'] else '')
        else:
            why = ('EDGE TOP (%d%% edge score)%s. ' % (round(top['edge_p'] * 100),
                   (': ' + ', '.join(top['edge_sig'])) if top['edge_sig'] else ', no bonus signals')) + \
                  (('Plain 60/40 blend pick would be %d. %s %s (shadow). ' % (blend1['no'], blend1['name'], money(blend1['sr']['win'])))
                   if blend1['no'] != top['no'] else '') + why.replace('TOP: highest 60/40 price-weighted blend', 'TOP: 60/40 price-weighted blend', 1)
        # 18 Dec 2026: the GEM text already warned about emergencies; a TOP can be one too. Text only, pick unchanged.
        if top['sr'].get('em'):
            nxt = next((x for x in rows if x['no'] != top['no'] and not x['sr'].get('em')), None)
            why += ' ⚠️ EMERGENCY: only runs if enough horses ahead of it are scratched.' + \
                   ((' Next in line: %d. %s %s.' % (nxt['no'], nxt['name'], money(nxt['sr']['win']))) if nxt else '')
            summary.append('   (⚠️ %s R%d TOP is an EMERGENCY)' % (M['id'].upper(), R['no']))
        # 🌧️ WET EDGE shadow (15 Oct rule): official Soft 7+ only, unstaked. Model's highest-prob
        # runner priced $6–$21, model rank top 3, prob floor Soft 7 12% / Heavy 8 10% / Heavy 9-10 8%.
        if M.get('rating', 0) >= 7:
            floor = 0.12 if M['rating'] == 7 else 0.10 if M['rating'] == 8 else 0.08
            ranked = sorted(R['rows'], key=lambda x: -x['p'])
            we = [x for x in ranked[:3] if 6 <= x['sr']['win'] <= 21 and x['p'] >= floor]
            why += (' 🌧️ Wet Edge shadow (no stake): %d. %s %s (model %d%%).' % (we[0]['no'], we[0]['name'], money(we[0]['sr']['win']), round(we[0]['p'] * 100))) \
                   if we else ' 🌧️ Wet Edge shadow: no qualifier.'
            R['wet_edge'] = we[0] if we else None
        sig = E.old_signals(top, BAND)
        # GEM: own points, never the TOP
        cands = []
        for r in R['rows']:
            if r['no'] == top['no']: continue
            pts = E.gem_points(r, R['rs'], BAND)
            cands.append((sum(p for _, p in pts), r['p'], r, pts))
        cands.sort(key=lambda c: (-c[0], -c[1]))
        gem = None
        if cands:
            g_pts, _, g, pts = cands[0]
            places = 'no place betting (4 or fewer runners)' if nrun <= 4 else ('2 places paid (%d-runner field)' % nrun if nrun <= 7 else '3 places paid')
            sh = [(len(E.old_signals(r, BAND)), r['p'], r) for r in R['rows'] if r['no'] != top['no']]
            sh = [s for s in sh if s[0] >= 2]; sh.sort(key=lambda s: (-s[0], -s[1]))
            shadow = ('Old-rule shadow (no stake): %d. %s %s (%s).' % (sh[0][2]['no'], sh[0][2]['name'], money(sh[0][2]['sr']['win']),
                      ', '.join(E.old_signals(sh[0][2], BAND)))) if sh else 'Old-rule shadow: no runner with 2+ signals.'
            has_pl = g['sr'].get('place') is not None
            pl_txt = ('Place %s fixed (Sportsbet %s).' % (money(g['sr']['place']), pulled)) if has_pl else \
                     ('WIN-ONLY market, no place bet available (Sportsbet %s).' % pulled)   # 15 Dec: GEM is a win bet now, so a win-only race is still a bet
            # GEM = WIN BET from 15 Dec 2026 (Gavin 07:51 "Apply all": back the GEM to WIN, only at $4–$21).
            # WHY: repo cards 2–13 Dec (231 races, card prices): GEM to place 225 bets −13%; GEM to win
            # 229 bets +6%; GEM to win at $4–$21 164 bets +22% (3 of 4 days ahead); over $21 0 from 24.
            # Same pick as before (form points, never the TOP) — only the bet type changes.
            # gem.bet: "W" = a win bet ($4.01–$21.00), "-" = no bet (outside the band). The place price
            # stays on the card for reference.
            gwin = g['sr']['win']
            in_band = 4.0 < gwin <= 21.0
            bet_txt = ('WIN bet (inside the $4–$21 band).' if in_band else
                       'NO BET: $%.2f is outside the $4–$21 win band.' % gwin)
            gwhy = 'GEM (WIN) 💎 %d/12 points: %s. %s %s. %s %s' % (
                g_pts, '; '.join('%s (+%d)' % (t, p) for t, p in pts) or 'no points (best of a weak set)',
                bet_txt, places[0].upper() + places[1:], pl_txt, shadow)
            # 17 Dec 2026: card built 05:30, before race-morning scratchings, and 4 GEMs landed on emergencies.
            # Scoring is unchanged (priced Ems are scored, 5 Dec rule); the why text now says so. Text only.
            if g['sr'].get('em'):
                gwhy += ' ⚠️ EMERGENCY: only runs if a horse ahead of it is scratched.'
            gem = {'horse': '%d. %s' % (g['no'], g['name']),
                   'price': ('%s / pl %s' % (money(g['sr']['win']), money(g['sr']['place']))) if has_pl else ('%s / no place mkt' % money(g['sr']['win'])),
                   'why': gwhy, 'fc': g_pts, 'bet': 'W' if in_band else '-'}
        time = ampm(R['rs']['time_local'], M['tz'])
        races_json.append({'no': R['no'], 'time': time, 'horse': '%d. %s' % (top['no'], top['name']),
                           'price': money(top['sr']['win']), 'gd': round(6 + 5 * top['p'], 2),
                           'pace': 'on' if (top['aes_rank'] or 9) <= max(1, nrun // 3) else ('back' if (top['aes_rank'] or 0) > nrun - nrun // 3 else 'mid'),
                           'fc': len(sig), 'flags': [], 'value': edge, 'stake': edge, 'why': why, 'gem': gem,
                           # race.pl = the TOP's Sportsbet fixed PLACE price (3 Dec, Gavin "Apply all" on
                           # Race card 2.0: show win AND place for TOP like the GEM). Display only; None
                           # when Sportsbet has no place market (4 or fewer runners).
                           'pl': top['sr'].get('place')})
        tops.append((top['edge_p'] if TOP_RULE == 'EDGE' else (top['p'] if TOP_RULE == 'MODEL' else top['blend']), R['no'], top))   # multi legs follow the same rule as the TOP
        we = R.get('wet_edge')
        summary.append('%s R%d %s %s%s · GEM %s %s (%d/12)%s · pulled %s' % (
            M['id'].upper(), R['no'], races_json[-1]['horse'], money(top['sr']['win']), '🧠' if edge else '',
            gem['horse'] if gem else '-', gem['price'] if gem else '', gem['fc'] if gem else 0,
            (' · 🌧️ %d. %s %s' % (we['no'], we['name'], money(we['sr']['win']))) if we else '', pulled))
        # 15 Dec defect fix: the EDGE note now prints UNDER its own race line (it used to print above it,
        # so it read as the previous race's note — SCO R5's note showed under SCO R4).
        if blend1['no'] != top['no']: summary.append('   (%s TOP: blend #1 was' % TOP_RULE + ' %d. %s %s)' % (blend1['no'], blend1['name'], money(blend1['sr']['win'])))
        elif edge1['no'] != top['no']: summary.append('   (EDGE shadow, no stake: %d. %s %s)' % (edge1['no'], edge1['name'], money(edge1['sr']['win'])))
    tops.sort(key=lambda t: -t[0])
    legs = sorted(tops[:3], key=lambda t: t[1])
    odds = math.prod(t[2]['sr']['win'] for t in legs)
    multi = {'legs': [{'no': t[1], 'horse': '%d. %s' % (t[2]['no'], t[2]['name']), 'price': money(t[2]['sr']['win'])} for t in legs],
             'odds': money(odds)}
    combined_pool.append((M['track'], tops[0]))
    summary.append('%s MULTI %s = %s' % (M['id'].upper(), ' × '.join('R%d %s %s' % (l['no'], l['horse'], l['price']) for l in multi['legs']), multi['odds']))
    pulled_any = m['races'][0]['sb'].get('pulled', '?') if m['races'] else '?'
    cond = '%s (%s %s%s)' % (M['going'], M.get('going_src', 'Sportsbet live race-day rating'), pulled_any, '; wet band, Wet Edge shadow on' if M.get('rating', 0) >= 7 else '')
    if M['band'] == 'Good':
        assert 'soft' not in cond.lower() and 'heavy' not in cond.lower()   # app.js wet() keys off these words
    out_meetings.append({'id': M['id'], 'track': M['track'], 'condition': cond, 'rail': M['rail'],
                         'direction': M['direction'], 'sigMax': 5, 'races': races_json, 'multi': multi})

comb_legs = [{'track': trk, 'no': t[1], 'horse': '%d. %s' % (t[2]['no'], t[2]['name']), 'price': money(t[2]['sr']['win'])} for trk, t in combined_pool]
comb = {'legs': comb_legs, 'odds': money(math.prod(t[2]['sr']['win'] for _, t in combined_pool))}
summary.append('COMBINED ' + ' × '.join('%s R%d %s %s' % (l['track'], l['no'], l['horse'], l['price']) for l in comb_legs) + ' = ' + comb['odds'])

old = json.load(open('/home/claude/duff/data.json'))
now = NOW
data = {'meta': {'engine': 'TIGER v14 locked (metro set at metro tracks, country set elsewhere) + GEM rev 26 Nov + MULTI',
                 'generated': now.strftime('%Y-%m-%d %H:%M AEST'),
                 # full-precision K so going/price patches and the Checker re-score exactly (2 Dec defect:
                 # patch_going used the rounded 1.4977 and gd drifted by 0.01); app.js ignores this key
                 'k_full': K,
                 'label': NOW.strftime('%a %-d %b %Y') + ' — ' + ', '.join(m['M']['track'] for m in card),
                 'sample': ('gd = 6 + model×5 (raw). Prices: live Sportsbet win/place fixed, pull time in each why. '
                            'Going: Sportsbet live race-day rating (cache-busted race header; RA scratchings page not reachable this run). '
                            'Weights = locked v14: metro set (COMBO .15 jockey strike, FORM .15, SECTIONALS .08) at %s; country set (COMBO .20 pairing, FORM .13, SECTIONALS .05) at %s. K set so top-rated averages 30%% (K %.2f). '
                            'Out of divisor: SPEED, GEAR. SECTIONALS = R&S AFS rank, PACE = R&S AES rank. SIG = old GEM signals /5. GEM is a WIN bet at $4.01–$21 (15 Dec).') % (
                            ', '.join(m['M']['track'] for m in card if m['M'].get('metro')) or 'none',
                            ', '.join(m['M']['track'] for m in card if not m['M'].get('metro')) or 'none', K)},
        'racing': {'meetings': out_meetings, 'combined': comb},
        'nrl': old.get('nrl', {'games': [], 'multis': []})}
if MERGE:
    # keep every shipped meeting + the shipped COMBINED multi exactly as they are; add the new meetings
    new_ids = {m['id'] for m in out_meetings}
    kept = [m for m in old['racing']['meetings'] if m['id'] not in new_ids]
    data['racing'] = {'meetings': kept + out_meetings, 'combined': old['racing'].get('combined')}
    data['meta']['label'] = old['meta']['label'] + ', ' + ', '.join(m['track'] for m in out_meetings)
    data['meta']['sample'] = old['meta']['sample'] + (' Added %s (%s): K %.2f on these meetings only; COMBINED multi left as shipped. '
        'Soft 7+ meetings carry a 🌧️ Wet Edge shadow (no stake) in the TOP why.') % (
        ', '.join(m['track'] for m in out_meetings), now.strftime('%H:%M AEST'), K)
    summary[-1] = 'NEW-MEETINGS COMBINED (not on the app, shipped COMBINED kept): ' + summary[-1][len('COMBINED '):]
import os; os.makedirs('out', exist_ok=True)
json.dump(data, open('out/data.json', 'w'), ensure_ascii=False, indent=1)
open('out/card.txt', 'w').write('\n'.join(summary) + '\nK=%.3f\n' % K)
print('\n'.join(summary)); print('K', round(K, 3), '(full %r)' % K)
