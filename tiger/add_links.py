"""
add_links.py — writes each carded race's Sportsbet race-page link into data.json (5 Dec 2026)

WHAT: race.sbu = "https://www.sportsbet.com.au/horse-racing/australia-nz/<sb slug>/race-<n>-<id>"
      for every race on the card, taken from the Sportsbet race pages already fetched for the
      card (Parallel web_fetch dumps in the tool-results dir).
WHY:  Gavin 5 Dec: "transfer bet from duffs way to betting app". The app's ⭐ Bet button
      (bookies.js) opens THIS race in the Sportsbet app when race.sbu is there. Sportsbet's
      apple-app-site-association lists "/*-racing/*/*/race-*-*", so iPhone opens the app.
      Display only: never changes picks, prices or scores.
USAGE: python3 tiger/add_links.py <tool-results dir> [data.json]
       Meetings come from ALL_MEETINGS in tiger/build_card.py (read with ast), as in
       settle_results.py / add_speedmap.py. Prints "links X of Y races".
"""
import json, re, glob, os, sys, ast

# ---------- inputs ----------
src = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else 'data.json'
def meetings(path):
    for node in ast.walk(ast.parse(open(path).read())):
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'ALL_MEETINGS' for t in node.targets):
            return [{kw.arg: ast.literal_eval(kw.value) for kw in el.keywords} for el in node.value.elts]
    sys.exit('ALL_MEETINGS not found in ' + path)
BUILDER = next((p for p in ('tiger/build_card.py', 'build_card.py',
                            os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_card.py'))
                if os.path.exists(p)), None) or sys.exit('build_card.py not found')
SB_TO_ID = {M.get('sb', M['slug']): M['id'] for M in meetings(BUILDER)}

# ---------- every Sportsbet race URL seen in the dumps ----------
links = {}
for f in glob.glob(os.path.join(src, '*')):
    try:
        d = json.loads(open(f).read())
        if isinstance(d, list):
            d = json.loads(d[0]['text'])
    except Exception:
        continue
    for r in (d.get('results') or []) if isinstance(d, dict) else []:
        m = re.search(r'(https://www\.sportsbet\.com\.au/horse-racing/australia-nz/([a-z\-]+)/race-(\d+)-(\d+))', r.get('url', ''))
        if m and m.group(2) in SB_TO_ID:
            links[(SB_TO_ID[m.group(2)], int(m.group(3)))] = m.group(1)   # query string (?t=) dropped

# ---------- write race.sbu (text-level edit keeps add_speedmap's one-line maps) ----------
D = json.load(open(out)); n = tot = 0
for mt in D['racing']['meetings']:
    for race in mt['races']:
        tot += 1
        u = links.get((mt['id'], race['no']))
        if u:
            race['sbu'] = u; n += 1
compact = {}
for mt in D['racing']['meetings']:
    for race in mt['races']:
        if 'map' in race and not isinstance(race['map'], str):
            k = '@@MAP_%s_%d@@' % (mt['id'], race['no'])
            compact[k] = json.dumps(race['map'], ensure_ascii=False, separators=(',', ':'))
            race['map'] = k
txt = json.dumps(D, ensure_ascii=False, indent=1)
for k, v in compact.items():
    txt = txt.replace('"%s"' % k, v)
open(out, 'w').write(txt)
print('links %d of %d races' % (n, tot))
