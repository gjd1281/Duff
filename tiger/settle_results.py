"""
settle_results.py — writes race results into data.json so the app fills W/P/L itself (2 Dec 2026)

WHAT: reads saved Parallel web_fetch dumps of Sportsbet race pages
      (sportsbet.com.au/horse-racing/australia-nz/<sb slug>/race-<n>-<id>) and, for
      every carded race that has run, writes:
        race.out     = {"st": "Interim"|"Final", "t": "3:20pm", "pl": [[pos, no, "Name", win, place], ...]}
                       the top 4 as Sportsbet shows them, win price on the winner and the
                       fixed place price on every horse that paid a place (null if none)
        race.res     = "W" / "P" / "L" for the TOP
        race.gem.res = "W" / "P" / "L" for the GEM
WHY:  Gavin 2 Dec 14:38 ("5"): stop tapping W/P/L race by race. The app already
      fills race.res / race.gem.res (home.js autofill) unless he has tapped that race
      himself — his tap always wins.
RULES:
  - W = finished 1st (a dead heat for 1st counts as W).
  - P = finished 2nd-4th AND Sportsbet shows a Place price for it. So 3rd in a
    field under 8 ("No 3rd Dividend") is L, and races with no place betting give
    no P. A TOP that runs 2nd is P (it lost the win bet; the app's tally reads it
    that way); a GEM that runs 2nd is P (its place bet paid).
  - A scratched pick (not in the results and marked Scratched) gets no result.
  - "Interim" results are written and re-written on the next run; a corrected
    result replaces the old one in the app (home.js dwA list) unless he tapped.
      Also stamps meta.res_at (time of the results pull, for the record). Open phones
      reload themselves on ANY new data.json push (home.js check(), HEAD request).
USAGE: python3 tiger/settle_results.py <tool-results dir> [data.json]
       Meetings come from ALL_MEETINGS in tiger/build_card.py (read with ast).
NOTE: results are only on the page after the race; a pull before the jump simply
      writes nothing for that race. Times on Sportsbet pages are AEDT — converted
      to AEST (one hour behind) for the app.
"""
import json, re, glob, os, sys, ast

# ---------- inputs + meeting config (same method as check_card.py / add_speedmap.py) ----------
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

# ---------- parse one Sportsbet results block ----------
def aest(hh, mm):
    """AEDT clock -> '3:20pm' AEST."""
    h = (int(hh) - 1) % 24
    return '%d:%s%s' % (h % 12 or 12, mm, 'am' if h < 12 else 'pm')

def parse_results(text):
    t = text.replace('\\', '')
    st = 'Final' if 'Final Results' in t else 'Interim' if 'Interim Results' in t else None
    if not st:
        return None                                   # race not run yet
    head = t.split('Open Fluc 1 Fluc 2')[0]          # results sit above the race card
    tm = re.search(r'Race Results\n\n\d+ \w+ (\d\d):(\d\d)', head)
    blocks = list(re.finditer(r'\n(1st|2nd|3rd|4th)\n\n(\d+)\. ([^\n]+?) \((\d+)\)\n', head))
    pl = []
    for k, b in enumerate(blocks):
        seg = head[b.end(): blocks[k + 1].start() if k + 1 < len(blocks) else len(head)]
        w = re.search(r'\nWin ([\d.]+)', seg)
        p = re.search(r'\nPlace ([\d.]+)', seg)
        name = re.sub(r'\s*\(\s*[A-Z]{2,3}\s*\)\s*$', '', b.group(3)).strip()
        pl.append([int(b.group(1)[0]), int(b.group(2)), name,
                   float(w.group(1)) if w else None, float(p.group(1)) if p else None])
    return {'st': st, 't': aest(*tm.groups()) if tm else '', 'pl': pl} if pl else None

def verdict(no, res):
    """W / P / L for saddlecloth `no` from a parsed result (see RULES above)."""
    for pos, n, _, _, place in res['pl']:
        if n == no:
            return 'W' if pos == 1 else ('P' if place else 'L')
    return 'L'

# ---------- read every dump (newest copy of each page wins) ----------
found = {}
for f in sorted(glob.glob(os.path.join(src, '*')), key=os.path.getmtime):
    try:
        d = json.loads(open(f).read())
        if isinstance(d, list):
            d = json.loads(d[0]['text'])
    except Exception:
        continue
    for r in (d.get('results') or []) if isinstance(d, dict) else []:
        m = re.search(r'sportsbet\.com\.au/horse-racing/australia-nz/([a-z\-]+)/race-(\d+)-\d+(?:\?[^/]*)?$', r.get('url', ''))
        if m and m.group(1) in SB_TO_ID and r.get('full_content'):
            res = parse_results(r['full_content'])
            if res:
                found[(SB_TO_ID[m.group(1)], int(m.group(2)))] = (res, r['full_content'])

# ---------- write into data.json (keeps add_speedmap.py's one-line maps) ----------
D = json.load(open(out))
n = 0
for mt in D['racing']['meetings']:
    for race in mt['races']:
        hit = found.get((mt['id'], race['no']))
        if not hit:
            continue
        res, page = hit
        race['out'] = res
        for pick, key in ((race, 'res'), (race.get('gem'), 'res')):
            if not pick:
                continue
            no = int(pick['horse'].split('.')[0])
            if re.search(r'\n%d\. [^\n]+\n\nScratched' % no, page.replace('\\', '')):
                pick.pop(key, None)                   # scratched pick: void, no result
            else:
                pick[key] = verdict(no, res)
        n += 1
import datetime
D['meta']['res_at'] = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=10)).strftime('%H:%M AEST')  # info only
txt, compact = None, {}
for mt in D['racing']['meetings']:
    for race in mt['races']:
        if 'map' in race:
            k = '@@MAP_%s_%d@@' % (mt['id'], race['no'])
            compact[k] = json.dumps(race['map'], ensure_ascii=False, separators=(',', ':'))
            race['map'] = k
txt = json.dumps(D, ensure_ascii=False, indent=1)
for k, v in compact.items():
    txt = txt.replace('"%s"' % k, v)
open(out, 'w').write(txt)
print('results written:', n, 'races')
