#!/usr/bin/env python3
"""
tiger_log.py — builds tiger_log.json, the data behind the Duffs Way "Log" tab.

WHAT IT DOES
  Reads one or more SETTLED Tiger cards (data.json files) and adds every settled race to
  tiger_log.json at the repo root: one row per race with the TOP's card price, the system's
  rating for the TOP (model %, model rank), Sportsbet %, firmed/drifted, the rule that picked
  it, going, field size, metro/country, and the result — plus the GEM's points, win/place
  prices, its bet type and its result. The app (tigerlog.js) slices these rows into
  win %, top-3 % and ROI tables.

WHY (Gavin 15 Dec 2026 07:47 "Can we show tiger log in tab to show where winning % sits
  with algorithm" and 07:51 "Apply all and make tab")
  The memory logs only keep totals. Race-level rows let him see on his phone, card after
  card, which picks actually win — instead of relying on Claude's summaries.

HOW TO RUN
  Seed (done 15 Dec from the repo history: 2, 5, 12, 13 Dec):
      python3 tiger/tiger_log.py card1.json card2.json ... [--out tiger_log.json]
  Every settle, after settle_lb.py has written the results:
      python3 tiger/tiger_log.py data.json
  Rows are keyed "<card date>|<meeting id>|<race no>", so a re-run replaces a race's row
  (a corrected settle) and never double counts it.

RULES
  - Only races whose TOP result is W/P/L are added (unsettled and void races are skipped).
  - Prices are CARD prices (what Tiger showed), not SP — ROI in the tab is at card price.
  - Display/analysis only: never changes a card, a pick or a price.
"""
import json, re, sys, os, datetime

# ---------------------------------------------------------------- settings
# Metro venues (Saturday/midweek metro tracks). Everything else counts as country/provincial.
# Pakenham is grouped with metro, as the 12 Dec settle in memory did (tiger-v21-log).
METRO_TRACKS = {'randwick', 'rosehill', 'warwick farm', 'canterbury', 'randwick-kensington', 'randwick kensington',
                'flemington', 'caulfield', 'moonee valley', 'sandown', 'sandown lakeside', 'sandown hillside',
                'pakenham', 'eagle farm', 'doomben', 'morphettville', 'morphettville parks', 'ascot', 'belmont'}

def num(s):
    """'$3.50' -> 3.5 ; None-safe."""
    m = re.search(r'[\d.]+', s or '')
    return float(m.group()) if m else None

def rows_from_card(path):
    """One row per settled race in a data.json card."""
    d = json.load(open(path))
    date = str(d.get('meta', {}).get('generated', ''))[:10]
    out = []
    for m in d['racing']['meetings']:
        cond = m.get('condition', '')
        band = 'Good' if cond.startswith(('Good', 'Firm')) else 'Soft' if cond.startswith('Soft') else 'Heavy' if cond.startswith('Heavy') else '?'
        for r in m['races']:
            if r.get('res') not in ('W', 'P', 'L'):
                continue
            w = r.get('why', '')
            mm = re.search(r'Model (\d+)% \(rank (\d+)\), Sportsbet (\d+)%', w)
            # which rule picked the TOP (see build_card.py history): EDGE override = the EDGE score picked a
            # different horse from the plain 70/30 blend; LOW swap = 5 Dec LOW rule; BLEND = before 5 Dec and again from 18 Dec.
            rule = ('EDGE override' if ('Plain 70/30 blend pick would be' in w or 'Plain 60/40 blend pick would be' in w) else 'LOW swap' if w.startswith('LOW RULE')
                    else 'EDGE' if w.startswith('EDGE TOP') else 'BLEND')
            fl = r.get('fl') or [None]
            op = fl[0] if isinstance(fl[0], (int, float)) else None
            price = num(r.get('price'))
            move = ('firm' if op and price and price <= 0.95 * op else 'drift' if op and price and price >= 1.05 * op
                    else 'same' if op else '?')
            g = r.get('gem') or {}
            gp = re.search(r'pl \$([\d.]+)', g.get('price', ''))
            out.append({
                'key': '%s|%s|%s' % (date, m['id'], r['no']), 'date': date, 'mtg': m['id'], 'track': m.get('track', ''),
                'metro': int(m.get('track', '').lower() in METRO_TRACKS), 'band': band, 'race': r['no'],
                'field': len(r.get('map') or []) or None, 'rule': rule,
                'price': price, 'model': int(mm.group(1)) if mm else None, 'mrank': int(mm.group(2)) if mm else None,
                'mkt': int(mm.group(3)) if mm else None, 'brain': int(bool(r.get('value'))), 'move': move,
                'res': r['res'],
                'gem_res': g.get('res') if g.get('res') in ('W', 'P', 'L') else None,
                'gem_pts': g.get('fc'), 'gem_win': num(g.get('price', '').split('/')[0]) if g.get('price') else None,
                'gem_pl': float(gp.group(1)) if gp else None,
                'gem_bet': g.get('bet'),          # "W" win bet / "-" no bet / None = card from before 15 Dec (place bet)
            })
    return out

# ---------------------------------------------------------------- merge + write
if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    outp = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else 'tiger_log.json'
    args = [a for a in args if a != outp]
    log = json.load(open(outp)) if os.path.exists(outp) else {'races': []}
    have = {x['key']: x for x in log['races']}
    added = 0
    for p in args:
        for row in rows_from_card(p):
            added += row['key'] not in have
            have[row['key']] = row                     # replace = a corrected settle wins
    races = sorted(have.values(), key=lambda x: (x['date'], x['mtg'], x['race']))
    now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=10)
    json.dump({'updated': now.strftime('%Y-%m-%d %H:%M AEST'), 'price_basis': 'card prices (Sportsbet at card time)',
               'races': races}, open(outp, 'w'), separators=(',', ':'))
    print('tiger_log: %d races (%d new) from %d card(s) -> %s' % (len(races), added, len(args), outp))
