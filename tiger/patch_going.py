"""
patch_going.py — TIGER going-change patch (2 Dec 2026)
WHAT: re-scores ONE shipped meeting on a new official band (skill rule 23 Nov: re-score when
      the going moves), keeping the card's K and the card's shipped price pull, and rewrites
      only that meeting's condition text, gd, edge tag (value/stake) and TOP why. Picks are
      only replaced if the going change itself moves them (it is reported, never silent).
WHY:  a full rebuild would re-solve K over the whole card and could shift other meetings'
      lines, and fresh prices would re-ship picks on race morning (26 Nov lesson).
USE:  python3 patch_going.py <meeting id> <rs slug> <sb slug> <Band> <rating> <note>
"""
import json, sys, re
sys.path.insert(0, '/home/claude/duff/tiger')
from parse_rs import parse_race
from parse_sb import parse_sb
import tiger_engine as E

# ---- inputs ----
MID, RS, SB, BAND, RATING, NOTE = sys.argv[1:7]
CARD = '/home/claude/work/out/data.json'
d = json.load(open(CARD))
# card K at FULL precision — never round it (2 Dec: 1.4977 v 1.4977285… moved gd by 0.01).
# New cards carry meta.k_full (build_card.py); older cards: pass it as the 7th argument
# (check_card.py check 8b prints it in full).
K = float(sys.argv[7]) if len(sys.argv) > 7 else d['meta']['k_full']
M = [m for m in d['racing']['meetings'] if m['id'] == MID][0]

# ---- re-score each race on the new band ----
for r in M['races']:
    n = r['no']
    rs = parse_race(open(f'/home/claude/work/raw/ef/{RS}_R{n:02d}.txt').read(),
                    open(f'/home/claude/work/raw/sm/{RS}_R{n:02d}.txt').read())
    sb = parse_sb(open(f'/home/claude/work/raw/sbp/{SB}_R{n:02d}.txt').read())   # shipped price pull
    hcp = any(k in sb.get('title', '') for k in ('Hcp', '(Bm', 'Bm', 'Benchmark', 'Rating'))
    rows = E.score_race(rs, sb, BAND, M['track'], hcp, metro=True)
    E.model_probs(rows, K); E.blend(rows)
    top = max(rows, key=lambda x: x['blend'])
    if '%d. %s' % (top['no'], top['name']) != r['horse']:
        print('R%d TOP WOULD CHANGE: %s -> %d. %s (not applied, needs Gavin)' % (n, r['horse'], top['no'], top['name']))
        continue
    edge = top['edge'] >= 1.25
    mrank = 1 + sum(1 for x in rows if x['p'] > top['p'])
    # rewrite the numbers in the shipped why; keep its wording
    w = r['why']
    w = re.sub(r'blend \(\d+%\)', 'blend (%d%%)' % round(top['blend'] * 100), w)
    w = re.sub(r'Model \d+% \(rank \d+\)', 'Model %d%% (rank %d)' % (round(top['p'] * 100), mrank), w)
    w = re.sub(r' Model/market edge [\d.]+, so it carries the 🧠 EDGE tag\.', '', w)
    if edge:
        w = w.replace(' Price ', ' Model/market edge %.2f, so it carries the 🧠 EDGE tag. Price ' % top['edge'], 1)
    w += ' Re-scored on %s %s at %s (going change); pick unchanged.' % (BAND, RATING, NOTE)
    old = (r['gd'], r['value'])
    r['gd'] = round(6 + 5 * top['p'], 2); r['value'] = r['stake'] = edge; r['why'] = w
    print('R%d %s gd %s->%s edge %s->%s' % (n, r['horse'], old[0], r['gd'], old[1], edge))

M['condition'] = '%s %s (Sportsbet live race-day rating %s; upgraded from the 7:32 AEST overnight 5 rating)' % (BAND, RATING, NOTE)
assert not re.search(r'soft|heavy', M['condition'], re.I) or BAND != 'Good'   # app.js wet() keys off these words
d['meta']['generated'] = d['meta']['generated'] + ' · %s patch %s' % (M['track'], NOTE)
json.dump(d, open(CARD, 'w'), ensure_ascii=False, indent=1)
print(M['condition'])
