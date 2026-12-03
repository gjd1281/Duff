"""
patch_prices.py — TIGER late price update (2 Dec 2026, Gavin: "See what's drifted and come in and apply to card")
WHAT: re-reads the live Sportsbet pages for every carded race and updates the card's TOP and GEM
      prices to the live ones, tags each pick FIRMED / DRIFTED / STEADY against the shipped price,
      and recomputes multi and COMBINED odds from the new leg prices.
WHY:  the playbook's firm/drift split (TOP firmers 29/61 v drifters 12/41 to 29 Nov) is only usable
      as a late check, so the app has to show the move. PICKS ARE NOT CHANGED — re-picking on
      race-morning prices cost a winner on 26 Nov; any race where the new prices alone would flip
      the TOP is printed for Gavin, not applied.
NOTE: a move of 5% or more either way counts as firmed/drifted; smaller is steady.
USE:  python3 patch_prices.py <raw dir with fresh sbp pages> <HH:MM AEST>
"""
import json, sys, re
sys.path.insert(0, '/home/claude/duff/tiger')
from parse_sb import parse_sb

RAW, STAMP = sys.argv[1], sys.argv[2]
CARD = '/home/claude/work/out/data.json'
SB = {'san': 'sandown', 'wfm': 'warwick-farm', 'bal': 'balaklava', 'bel': 'belmont', 'ips': 'ipswich'}
d = json.load(open(CARD))
num = lambda s: float(re.search(r'[\d.]+', s).group())

# ---- one pick: compare, tag, rewrite ----
def move(old, new):
    if new >= old * 1.05: return 'DRIFTED', '🔴'   # 🔴 not 📉: app.js uses 📉 for class drop (2 Dec)
    if new <= old / 1.05: return 'FIRMED', '🟢'
    return 'STEADY', ''

report = []
for m in d['racing']['meetings']:
    pages = {}
    for r in m['races']:
        B = parse_sb(open(f"{RAW}/sbp/{SB[m['id']]}_R{r['no']:02d}.txt").read()); pages[r['no']] = B
        # TOP
        no = int(r['horse'].split('.')[0]); x = B['runners'].get(no)
        if not x or x['scr'] or 'win' not in x:
            report.append(f"{m['id']} R{r['no']} TOP {r['horse']} SCRATCHED/NO PRICE"); continue
        old = num(r['price']); new = x['win']; tag, emo = move(old, new)
        r['flags'] = [f for f in r.get('flags', []) if not (re.match(r'^(📉|📈|🔴|🟢)', f) and ('FIRMED' in f or 'DRIFTED' in f))]  # drop old price-move tags only
        if emo: r['flags'].insert(0, f'{emo} {tag} ${old:.2f}→${new:.2f}')
        r['price'] = f'${new:.2f}'
        r['pl'] = x.get('place')   # TOP place price too (3 Dec, Race card 2.0); None = no place market
        r['why'] = re.sub(r' Price update [^.]*\.$', '', r['why']) + f' Price update {STAMP}: card ${old:.2f} → ${new:.2f} ({tag.lower()}).'
        report.append(f"{m['id']} R{r['no']} TOP {r['horse']} ${old:.2f}→${new:.2f} {tag}")
        # GEM (place bet: track the win price move, show both)
        g = r['gem']; gno = int(g['horse'].split('.')[0]); y = B['runners'].get(gno)
        if not y or y['scr'] or 'win' not in y:
            report.append(f"{m['id']} R{r['no']} GEM {g['horse']} SCRATCHED/NO PRICE"); continue
        gold = num(g['price']); gnew = y['win']; gtag, _ = move(gold, gnew)
        pl = y.get('place')
        g['price'] = f'${gnew:.2f}' + (f' / pl ${pl:.2f}' if pl else ' / no place mkt')
        g['why'] = re.sub(r' Price update [^.]*\.$', '', g['why']) + f' Price update {STAMP}: win ${gold:.2f} → ${gnew:.2f} ({gtag.lower()}).'
        report.append(f"{m['id']} R{r['no']} GEM {g['horse']} ${gold:.2f}→${gnew:.2f} {gtag}")
    # ---- multis: same legs, new prices ----
    by = {r['no']: r for r in m['races']}
    p = 1
    for l in m['multi']['legs']:
        l['price'] = by[l['no']]['price']; p *= num(l['price'])
    report.append(f"{m['id']} multi {m['multi']['odds']} → ${p:.2f}"); m['multi']['odds'] = f'${p:.2f}'
# ---- COMBINED ----
p = 1
for l in d['racing']['combined']['legs']:
    mm = [m for m in d['racing']['meetings'] if m['track'] == l['track']][0]
    l['price'] = {r['no']: r for r in mm['races']}[l['no']]['price']; p *= num(l['price'])
report.append(f"COMBINED {d['racing']['combined']['odds']} → ${p:.2f}"); d['racing']['combined']['odds'] = f'${p:.2f}'
d['meta']['generated'] = re.sub(r' · prices [^·]*$', '', d['meta']['generated']) + f' · prices {STAMP}'
json.dump(d, open(CARD, 'w'), ensure_ascii=False, indent=1)
print('\n'.join(report))
