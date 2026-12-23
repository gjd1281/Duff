"""
tiger_engine.py — TIGER scoring engine (locked v14 + GEM rev 26 Nov + MULTI)
Saved as code 29 Nov 2026 so it is never rebuilt from memory again (26 Nov defect).

WHAT IT DOES, PER RACE
  1. Scores every live runner 1-10 on the locked v14 variables (country set):
       COMBO .20  FORM .13  CLASS .07  BARRIER .06  WEIGHT .06 (.08 handicaps <=1200m)
       GOING .05  DIST .05  PACE .05  SECTIONALS .05  FRESHNESS .05  COURSE .04
       PRIZE .02  MARKET .02          OUT of the divisor: SPEED .10, GEAR .05 (unsourced)
  2. Weighted score S -> model probability p = exp(K*S) / sum; K is set once for the
     whole card so the top-rated runner averages 30% (11 Sep K rule).
  3. Stage 2: market prob from live Sportsbet win prices (de-overrounded);
     TOP = highest 60/40 log blend toward price. EDGE tag when model/market >= 1.25.
  4. GEM = own form-only points (max 12), a PLACE bet, never the TOP; tiebreak model p.
     Old GEM rule runs as an unstaked shadow (2+ of 5 signals, most signals wins).
WHY THESE RULES: see memory tiger-playbook / tiger-v18-log. Engine FROZEN 23 Nov —
  only defects get fixed; never change a weight here without Gavin's OK.
"""
import math, re

# ---------------------------------------------------------------- weights (locked v14 country)
W = {'COMBO': .20, 'FORM': .13, 'CLASS': .07, 'BARRIER': .06, 'WEIGHT': .06, 'GOING': .05,
     'DIST': .05, 'PACE': .05, 'SECTIONALS': .05, 'FRESHNESS': .05, 'COURSE': .04,
     'PRIZE': .02, 'MARKET': .02}
OUT = ['SPEED .10 (no source)', 'GEAR .05 (not scored)']

# ---------------------------------------------------------------- weights (locked v14 METRO)
# 2 Dec 2026: the metro set used on the 28 Nov Saturday card (memory tiger-v18-log:
# "Locked v14 METRO weights (COMBO .15 jockey strike, FORM .15, SECTIONALS .08)") was never
# saved as code — added here unchanged so metro meetings stop being scored on country weights.
# Same .85 total as the country set. Metro COMBO scores the JOCKEY'S OWN strike rate with no
# pairing bonus (playbook: at NSW/VIC/SA metro the jockey's rate matters, not the pairing).
W_METRO = dict(W, COMBO=.15, FORM=.15, SECTIONALS=.08)

def s_combo_metro(rr):
    """Metro COMBO 1-10: jockey's last-350-ride win %, same anchors as the country pairing scale."""
    j = rr.get('j350', {'w': 0, 'n': 0})
    if j.get('n', 0) < 20:
        return 4.0                                   # too few rides to judge — below average, not a default 5
    w = j['w']
    return 10.0 if w >= 25 else 9.0 if w >= 20 else 8.0 if w >= 15 else 7.0 if w >= 10 else 6.0 if w >= 5 else 3.0

def clip(x, lo=1.0, hi=10.0):
    return max(lo, min(hi, x))

# ---------------------------------------------------------------- variable scorers
POS_PTS = {'1': 10, '2': 8, '3': 7, '4': 5.5, '5': 4.5, '6': 3.5, '7': 3, '8': 2.5, '9': 2, '0': 1.5}
def last_figs(figs, n=5):
    """Most recent first, spell markers dropped. '0' = finished 10th or worse."""
    return [c for c in reversed(figs) if c in POS_PTS][:n]

def s_form(figs):
    f = last_figs(figs)
    if not f:
        return 4.0                                   # debutant: no form (7 Nov debutant fix)
    wts = [1, .8, .6, .45, .35][:len(f)]
    return sum(POS_PTS[c] * w for c, w in zip(f, wts)) / sum(wts)

def rate_score(rec, p0=0.10, k=3, slope=30):
    """Shrunk WIN strike rate -> 1-10 (v14: course/going/dist scored as rates, not categories)."""
    r = (rec['w'] + k * p0) / (rec['s'] + k)
    return clip(5 + (r - p0) * slope)

def s_combo(rr, stable_runners):
    """COMBO 1-10 anchors (30 Aug). Pairing record where it exists, else both strike rates."""
    jt = rr.get('jt', {'w': 0, 'n': 0}); j = rr.get('j350', {'w': 0}); t = rr.get('t350', {'w': 0})
    if jt['n'] >= 8:
        w = jt['w']
        sc = 10 if w >= 25 else 9 if w >= 20 else 8 if w >= 15 else 7 if w >= 10 else 6 if w >= 5 else 3
    else:
        jw, tw = j['w'], t['w']
        if jw >= 15 and tw >= 15: sc = 7
        elif (jw + tw) / 2 >= 10: sc = 6
        elif jw < 6 and tw < 6: sc = 2
        elif jt['n'] == 0: sc = 4                    # stable using an unfamiliar rider
        else: sc = 5
    # preferred / abandoned booking: stable has 2+ runners -> the one with the deepest J/T
    if stable_runners and len(stable_runners) >= 2:
        best = max(stable_runners, key=lambda x: x[1])
        sc += 1 if best[0] == rr['tab'] else -1
    return clip(sc)

def s_class(runs, prize_today):
    pz = [r['prize'] for r in runs[:3] if r.get('prize')]
    if not pz or not prize_today:
        return 5.0
    ratio = (sum(pz) / len(pz)) / prize_today
    return clip(5 + 3 * math.log2(ratio))

def s_barrier(b, n, dist):
    rel = (b - 1) / max(1, n - 1)
    if dist <= 1200: return clip(8.5 - 4 * rel)
    if dist <= 1600: return clip(8.0 - 3 * rel)
    return clip(7.5 - 2 * rel)

def prep_stage(figs, dls):
    """Runs this preparation: 0 = first up (count runs after the last spell 'x')."""
    if dls is not None and dls > 60:
        return 0
    tail = figs.split('x')[-1] if 'x' in figs.lower() else figs
    return len([c for c in tail if c in POS_PTS])

def s_fresh(rr, stage):
    if rr['Car']['s'] == 0:
        return 5.0
    dls = rr.get('dls')
    if dls is None: base = 5.0
    elif dls <= 6: base = 6.0
    elif dls <= 35: base = 8.0
    elif dls <= 60: base = 6.5
    else: base = 5.0
    if stage == 0: return (base + rate_score(rr['FU'])) / 2
    if stage == 1: return (base + rate_score(rr['2U'])) / 2
    return base

def rank_scores(vals, higher_better=True):
    """Shared ranks for ties (28 Nov tie-rule fix). Returns {key: (rank, score 3-9)}."""
    have = {k: v for k, v in vals.items() if v is not None}
    out = {}
    # 17 Dec 2026: a rank needs at least 2 runners with a figure. SEY R2 had ONE of 8, and it was scored
    # 'finishing speed #1' against nobody, which flipped the TOP. One figure now counts as no figures.
    if len(have) < 2:
        return out
    srt = sorted(set(have.values()), reverse=higher_better)
    n = len(have)
    for k, v in have.items():
        rank = 1 + sum(1 for x in have.values() if (x > v if higher_better else x < v))
        out[k] = (rank, 9 - 6 * (rank - 1) / max(1, n - 1))
    return out

# ---- SECTIONALS input switch (24 Dec 2026, Gavin: "Get sectionals for scoring") ----
# 'L600' = the horse's own last-600m figure from its recent runs (sect.py: distance, going, track and tempo allowed for).
# 'AFS'  = R&S's average finishing-speed rank, used up to 23 Dec. Set this to roll back.
# Same weight either way (.05 country, .08 metro), same 3-9 rank scale, no figure = neutral 5.0.
# The GEM points and the EDGE shadow still use the AFS rank.
SECTIONALS_RULE = 'L600'

BAD_LUCK = ['held up', 'checked', 'steadied', 'steadying', 'slow to begin', 'slowly away', 'slow into stride',
            'began awkwardly', 'began only fairly', 'blundered', 'wide without cover', 'raced wide', 'crowded',
            'hampered', 'inconvenienced', 'tightened', 'lost ground', 'buffeted', 'impeded', 'restricted',
            'clear running', 'lost a plate', 'lost its', 'carried wider', 'forced wider', 'knuckled',
            'awkwardly placed', 'reared', 'bumped', 'clipped heels', 'held up for a run']
def bad_luck(run):
    s = (run.get('stewards') or '').lower()
    return any(k in s for k in BAD_LUCK)

# ---------------------------------------------------------------- one race
def score_race(rs, sb, going_band, track_name, handicap, metro=False):
    """rs = parse_race() output, sb = parse_sb() output. Returns runner rows (no probabilities yet).
    metro=True -> locked v14 metro weights + jockey-only COMBO (2 Dec 2026)."""
    dist = rs.get('dist') or sb.get('dist')
    # EMERGENCIES (Gavin 5 Dec 2026 10:09 "Change"): an Em still unscratched and priced on the Sportsbet page after
    # race-morning scratchings is scored as a runner. 5 Dec: DMB R10 Em Military Tycoon was the $3.90 fav and the
    # book without Ems was 0.90; Sportsbet + Ladbrokes both list unscratched Ems in the final field.
    live = [n for n, v in sb['runners'].items() if not v['scr'] and 'win' in v]
    n = len(live)
    rows = []
    wt_key = 'WEIGHT'
    w_weight = .08 if (handicap and dist <= 1200) else .06
    # stables with 2+ runners (preferred-booking modifier)
    stables = {}
    for no in live:
        tr = sb['runners'][no]['trainer']
        jtn = rs['runners'].get(no, {}).get('jt', {'n': 0})['n']
        stables.setdefault(tr, []).append((no, jtn))
    allotted = sorted([sb['runners'][x]['wt'] for x in live], reverse=True)
    top_third = allotted[max(0, n // 3 - 1)] if n >= 3 else allotted[0]
    carried = {x: sb['runners'][x]['wt'] - sb['runners'][x]['claim'] for x in live}
    mean_c = sum(carried.values()) / n
    pace = rank_scores({x: rs['speed'].get(x, {}).get('aes') for x in live})
    fin = rank_scores({x: rs['speed'].get(x, {}).get('afs') for x in live})
    sect = rs.get('sect') or {}
    l600 = rank_scores({x: sect.get(x) for x in live})        # figure in seconds v normal, bigger = faster
    sec_in = l600 if SECTIONALS_RULE == 'L600' else fin
    opens = {x: 1 / sb['runners'][x]['open'] for x in live}
    mo = max(opens.values())
    pm = {x: (rs['runners'].get(x, {}).get('carpm', 0) / max(1, rs['runners'].get(x, {}).get('Car', {'s': 0})['s'])) for x in live}
    pm_rank = rank_scores(pm)
    for no in live:
        sr = sb['runners'][no]; rr = rs['runners'].get(no)
        if rr is None:
            continue
        runs = rr['runs']; stage = prep_stage(sr['figs'] or rr['figs'], rr.get('dls'))
        # PACE: speed map AES rank; else own settle positions; else neutral
        if no in pace: p_sc = pace[no][1]
        else:
            st = [r['settle'] / r['field'] for r in runs[:3] if r.get('settle') and r.get('field')]
            p_sc = clip(9 - 6 * (sum(st) / len(st))) if st else 5.0
        v = {
            'COMBO': s_combo_metro(rr) if metro else s_combo({**rr, 'tab': no}, stables.get(sr['trainer'])),
            'FORM': s_form(sr['figs'] if sr['figs'] not in ('', '-') else rr['figs']),
            'CLASS': s_class(runs, rs.get('prize')),
            'BARRIER': s_barrier(sr['barrier'], max(n, sr['barrier']), dist),
            'WEIGHT': clip(5 + 0.75 * (mean_c - carried[no]) + (1.5 if (sr['wt'] >= top_third and sr['claim'] >= 2) else 0)),
            'GOING': rate_score(rr[going_band]),
            'DIST': rate_score(rr['Dist']),
            'PACE': p_sc,
            'SECTIONALS': sec_in[no][1] if no in sec_in else 5.0,
            'FRESHNESS': s_fresh(rr, stage),
            'COURSE': rate_score(rr['Crs']),
            'PRIZE': pm_rank[no][1] if no in pm_rank else 5.0,
            'MARKET': clip(1 + 9 * opens[no] / mo),
        }
        wts = dict(W_METRO if metro else W); wts['WEIGHT'] = w_weight
        S = sum(wts[k] * v[k] for k in v) / sum(wts.values())
        rows.append({'no': no, 'name': sr['name'], 'S': S, 'v': v, 'sr': sr, 'rr': rr, 'stage': stage,
                     'aes_rank': pace.get(no, (None,))[0], 'afs_rank': fin.get(no, (None,))[0], 'sect_fig': sect.get(no), 'n': n})
    return rows

def model_probs(rows, K):
    ex = [math.exp(K * r['S']) for r in rows]; s = sum(ex)
    for r, e in zip(rows, ex):
        r['p'] = e / s

def solve_K(all_races, target=0.30):
    lo, hi = 0.01, 5.0
    for _ in range(60):
        K = (lo + hi) / 2
        tops = []
        for rows in all_races:
            model_probs(rows, K); tops.append(max(r['p'] for r in rows))
        if sum(tops) / len(tops) < target: lo = K
        else: hi = K
    return K

# ---- blend weights (23 Dec 2026, Gavin: "Change blend to 60/40") ----
# 60% Sportsbet price + 40% Tiger's own model, on a log scale. Was 70/30 from Sep to 22 Dec 2026.
# Roll back: BLEND_PRICE = 0.7. check_card.py keeps its own copy of these numbers on purpose (independent check).
BLEND_PRICE = 0.6
BLEND_MODEL = round(1 - BLEND_PRICE, 2)

def blend(rows):
    inv = {r['no']: 1 / r['sr']['win'] for r in rows}; s = sum(inv.values())
    for r in rows:
        r['mkt'] = inv[r['no']] / s
    lb = [math.exp(BLEND_MODEL * math.log(r['p']) + BLEND_PRICE * math.log(r['mkt'])) for r in rows]; s2 = sum(lb)
    for r, b in zip(rows, lb):
        r['blend'] = b / s2
        r['edge'] = r['p'] / r['mkt']

# ---------------------------------------------------------------- GEM (own algorithm, 26 Nov rev)
def surname(x):
    return re.sub(r'[^a-z\- ]', '', x.lower()).split()[-1] if x.strip() else ''

def gem_points(r, rs, going_band):
    rr, sr = r['rr'], r['sr']; pts = []; runs = rr['runs']
    figs = last_figs(sr['figs'] if sr['figs'] not in ('', '-') else rr['figs'])
    top3 = sum(1 for c in figs if c in '123')
    if top3 >= 3: pts.append(('placed top 3 in %d of last %d' % (top3, len(figs)), 2))
    elif top3 == 2: pts.append(('placed top 3 in 2 of last %d' % len(figs), 1))
    for lab, k in (('this track', 'Crs'), ('this distance', 'Dist')):
        rec = rr[k]
        if rec['s'] >= 2 and (rec['w'] + rec['p']) / rec['s'] >= 0.5:
            pts.append(('placed %d/%d at %s' % (rec['w'] + rec['p'], rec['s'], lab), 1)); break
    last_close = bool(runs) and runs[0].get('margin') is not None and (runs[0]['pos'] == 1 or runs[0]['margin'] <= 4)
    if r['afs_rank'] and last_close:   # 26 Nov fix: only if last start within 4L
        if r['afs_rank'] <= 3: pts.append(('finishing speed AFS rank %d' % r['afs_rank'], 2))
        elif r['afs_rank'] <= 5: pts.append(('finishing speed AFS rank %d' % r['afs_rank'], 1))
    if r['aes_rank'] and r['aes_rank'] <= 4:
        pts.append(('early speed rank %d — settles top 4 on the map' % r['aes_rank'], 1))
    if runs:
        lp = runs[0].get('prize'); lw = runs[0].get('wt')
        carried = sr['wt'] - sr['claim']
        if lp and rs.get('prize') and lp >= rs['prize'] * 1.15: pts.append(('class drop (last start $%dk race)' % (lp // 1000), 1))
        elif lw and lw - carried >= 2: pts.append(('%.1fkg weight drop since last start' % (lw - carried), 1))
    dls = rr.get('dls')
    if r['stage'] in (1, 2) or (dls is not None and dls <= 28 and rr['Car']['s'] > 0):
        pts.append(('fit: %s' % ({1: '2U', 2: '3U'}.get(r['stage'], 'last run %dd ago' % dls if dls else '')), 1))
    if runs and bad_luck(runs[0]):
        pts.append(('bad luck last start ("%s")' % runs[0]['stewards'][:60].rstrip('. '), 1))
    jt = rr.get('jt', {'w': 0, 'n': 0})
    fam = surname(sr['trainer']) and surname(sr['trainer']) == surname(sr['jockey'])
    if (jt['n'] >= 5 and jt['w'] >= 20) or fam:
        pts.append(('family pairing' if fam else 'trainer-jockey strike %d%% (%d rides)' % (jt['w'], jt['n']), 1))
    if '1' in figs[:3]:
        pts.append(('won one of its last 3 starts', 2))
    return pts

def old_signals(r, going_band):
    rr, runs = r['rr'], r['rr']['runs']; sig = []
    if rr['Soft']['w'] + rr['Heavy']['w'] >= 1: sig.append('Soft/Heavy winner')
    if runs and runs[0]['pos'] in (2, 3, 4) and (runs[0].get('margin') or 99) <= 2: sig.append('beaten <=2L last start')
    figs = last_figs(r['sr']['figs'] or rr['figs'])
    if '1' in figs[:3]: sig.append('won in last 3')
    if rr['Crs']['w'] >= 1: sig.append('course winner')
    if rr['Dist']['w'] >= 1: sig.append('distance winner')
    return sig
