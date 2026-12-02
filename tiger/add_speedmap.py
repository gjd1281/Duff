"""
add_speedmap.py — puts the R&S speed map into data.json for the app (2 Dec 2026)

WHAT: reads saved Parallel web_fetch dumps of the R&S speedmap pages
      (racingandsports.com.au/.../<track>/<date>/R<n>/speedmap) and writes, on
      every carded race, race.map = [[saddlecloth, "Name", AES, AFS], ...]
      sorted fastest early speed first. Also stamps meta.map_pulled.
      Then drops runners Sportsbet shows as Scratched and tags Sportsbet
      emergencies ("EmN") with a 5th item "em" — from saved Sportsbet race pages
      (sportsbet.com.au/horse-racing/australia-nz/<sb slug>/race-<n>-<id>).
      ALSO, from the same Sportsbet pages (read with tiger/parse_sb.py), on the TOP
      (race.*) and the GEM (race.gem.*):
        jk  = jockey as Sportsbet lists it, apprentice claim kept ("Jason Li (a3)")
              (2 Dec 14:36, Gavin: jockey beside picks) — app: "🏇 Jockey · B6"
        bar = barrier
        fl  = [opening fixed, latest fixed, "2:26pm" pull time or "final" once the
              race has jumped] (2 Dec 14:38, Gavin "3": price move since opening)
        ff  = Sportsbet form figures, most recent run LAST, x = spell
              (2 Dec 14:40, Gavin "1": last starts beside picks)
WHY:  the engine already uses the speed map (PACE = AES rank, GEM +1 point for
      "early speed rank 1-4", SECTIONALS = AFS rank) but data.json only carried
      one word for the TOP pick (race.pace on/mid/back). Gavin (2 Dec 14:21):
      "apply speed map to app". This adds DATA ONLY — no score, pick, price or
      weight changes. The app (app.js speedmap()) draws it.
USAGE: python3 tiger/add_speedmap.py <tool-results dir> [data.json]
       Run it from the repo root (or a work dir holding tiger/build_card.py) after
       build_card.py, and again after the pre-push Sportsbet re-pull (Tiger skill,
       Ship step). Meetings come from ALL_MEETINGS in tiger/build_card.py.
NOTES:
  - R&S drops early scratchings but LAGS on late ones (2 Dec: BEL R5/R8 No.17
    scratched 11:05 and BAL R1 No.3 were still on the map at 14:23) and lists
    emergencies without a jockey. So: rows with no jockey are skipped, and when
    a Sportsbet page for the race is in the dump, its Scratched runners are
    removed and its EmN runners tagged "em" (an emergency may or may not start).
    A scratching after the Sportsbet pull is not reflected.
  - AES/AFS = R&S average early / finishing speed in m/s; "-" (no data, e.g.
    first starters) is kept as null and the app shows those runners separately.
  - Track slugs are read from build_card.py ALL_MEETINGS with ast (same method as
    check_card.py — the builder is never imported, because importing runs a build).
"""
import json, re, glob, os, sys, datetime, ast

# ---------- inputs ----------
src = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else 'data.json'
def meetings(path):
    """ALL_MEETINGS out of build_card.py without importing it (every value is a literal)."""
    for node in ast.walk(ast.parse(open(path).read())):
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'ALL_MEETINGS' for t in node.targets):
            return [{kw.arg: ast.literal_eval(kw.value) for kw in el.keywords} for el in node.value.elts]
    sys.exit('ALL_MEETINGS not found in ' + path)
BUILDER = next((p for p in ('tiger/build_card.py', 'build_card.py',
                            os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_card.py'))
                if os.path.exists(p)), None) or sys.exit('build_card.py not found')
MEET = meetings(BUILDER)
SLUG_TO_ID = {M['slug']: M['id'] for M in MEET}                    # R&S slug -> meeting id
SB_TO_ID = {M.get('sb', M['slug']): M['id'] for M in MEET}         # Sportsbet slug -> id (they differ)

# ---------- helpers ----------
def name_case(s):
    """'SHE'S GOT THE CASH' -> "She's Got The Cash" (str.title() would give She'S)."""
    return ' '.join(w[:1].upper() + w[1:].lower() for w in s.split())

ROW = re.compile(r'^\|(\d+) \| \|\[([^\]]+)\].*\|([\d.]+|-) \|(\d+|-) \|([\d.]+|-) \|([\d.]+|-) \|\s*$')
def parse(page):
    """speedmap page -> [[no, name, aes, afs], ...] (same row regex as parse_rs.parse_speedmap)."""
    rows = []
    for line in page.replace('\\', '').split('\n'):
        m = ROW.match(line)
        if m and '/jockey/' in line:     # emergencies not yet in the field have no jockey: leave them off
            f = lambda v: None if v == '-' else float(v)
            rows.append([int(m.group(1)), name_case(m.group(2)), f(m.group(5)), f(m.group(6))])
    # fastest early speed first; no-data runners last, by saddlecloth
    return sorted(rows, key=lambda r: (r[2] is None, -(r[2] or 0), r[0]))

# Sportsbet race pages are read with the engine's own parser (tiger/parse_sb.py):
# scratched / emergency status, jockey + claim, barrier, open price, live win price, pull time.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_sb import parse_sb

# ---------- read every dump (keeps the fullest copy of each R&S page, newest Sportsbet page) ----------
maps, field = {}, {}
for f in sorted(glob.glob(os.path.join(src, '*')), key=os.path.getmtime):
    try:
        d = json.loads(open(f).read())
        if isinstance(d, list):
            d = json.loads(d[0]['text'])
    except Exception:
        continue
    for r in (d.get('results') or []) if isinstance(d, dict) else []:
        s = re.search(r'sportsbet\.com\.au/horse-racing/australia-nz/([a-z\-]+)/race-(\d+)-\d+(?:\?[^/]*)?$', r.get('url', ''))
        if s and s.group(1) in SB_TO_ID and r.get('full_content'):
            field[(SB_TO_ID[s.group(1)], int(s.group(2)))] = parse_sb(r['full_content'])
            continue
        m = re.search(r'australia/([a-z\-]+)/\d{4}-\d\d-\d\d/R(\d+)/speedmap', r.get('url', ''))
        if not m or m.group(1) not in SLUG_TO_ID:
            continue
        rows = parse(r.get('full_content') or '')
        key = (SLUG_TO_ID[m.group(1)], int(m.group(2)))
        if len(rows) >= len(maps.get(key, [])):
            maps[key] = rows

# ---------- write into data.json ----------
D = json.load(open(out))
done, miss = 0, []
NOW_HM = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=10)).strftime('%H:%M')   # AEST
for mt in D['racing']['meetings']:
    for race in mt['races']:
        rows = maps.get((mt['id'], race['no']))
        sb = field.get((mt['id'], race['no']), {'runners': {}})
        R = sb['runners']
        scr = {k for k, v in R.items() if v.get('scr')}
        em = {k for k, v in R.items() if v.get('em') and not v.get('scr')}
        when = 'final' if sb.get('jumped') else (sb.get('pulled') or '').replace(' AEST', '')
        if when not in ('', 'final') and when.zfill(5) > NOW_HM:
            when = ''          # 2 Dec: one cached page's Session clock read 17:32 AEDT at 14:41 AEST — a time
                               # in the future is wrong, so show no time rather than a wrong one
        for pick in (race, race.get('gem')):               # TOP and GEM: jockey, barrier, price move
            v = pick and R.get(int(pick['horse'].split('.')[0]))
            if not v or v.get('scr'):
                continue
            pick['jk'] = v['jockey'] + (' (a%g)' % v['claim'] if v.get('claim') else '')
            pick['bar'] = v['barrier']
            if v.get('figs') and v['figs'] != '-':
                pick['ff'] = v['figs']                    # Sportsbet form figures, latest run last ("2x3168")
            if v.get('open') and v.get('win'):
                pick['fl'] = [v['open'], v['win'], when]   # [opening fixed, latest fixed, pull time or "final"]
        if rows:
            rows = [x + (['em'] if x[0] in em else []) for x in rows if x[0] not in scr]
            race['map'] = rows; done += 1
        else:
            miss.append('%s R%d' % (mt['id'], race['no']))
now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=10)   # AEST, no daylight saving
D['meta']['map_pulled'] = now.strftime('%Y-%m-%d %H:%M AEST') + ' (R&S speed map)'
# same layout as build_card.py (indent 1), but each map on ONE line: indent 1 would put
# every number on its own line and add ~30 KB to a file Gavin loads on mobile data.
txt, compact = json.dumps(D, ensure_ascii=False, indent=1), {}
for mt in D['racing']['meetings']:
    for race in mt['races']:
        if 'map' in race:
            key = '@@MAP_%s_%d@@' % (mt['id'], race['no'])
            compact[key] = json.dumps(race['map'], ensure_ascii=False, separators=(',', ':'))
            race['map'] = key
txt = json.dumps(D, ensure_ascii=False, indent=1)
for key, val in compact.items():
    txt = txt.replace('"%s"' % key, val)
open(out, 'w').write(txt)
print('maps written:', done, '| missing:', miss or 'none', '| Sportsbet fields used:', len(field))
