"""
settle_lb.py — writes race results into data.json from the Ladbrokes Affiliate API (12 Dec 2026)

WHAT: reads saved Parallel web_fetch dumps (full_content=true) of
        https://api-affiliates.ladbrokes.com.au/affiliates/v1/racing/events/<race id>
      and, for every carded race that has run, writes the SAME fields as settle_results.py:
        race.out     = {"st": "Interim"|"Final", "t": "1:26pm", "pl": [[pos, no, "Name", win, place], ...]}
                       top 4, Ladbrokes final fixed WIN price on the winner(s) and the
                       Ladbrokes final fixed PLACE price on every horse that paid a place (else null)
        race.res     = "W" / "P" / "L" for the TOP
        race.gem.res = "W" / "P" / "L" for the GEM
      plus meta.res_at (pull time) and meta.res_src (where the results came from) — info only.
WHY:  Gavin 12 Dec 15:13 "Can you update on duffs way w/p/l?". The Ladbrokes events page
      gives finishing order, final fixed prices and tote dividends for a race in ONE fetch
      (route proven on the 12 Dec mid-day checks), so no Sportsbet page re-pull is needed.
      The app fills race.res / race.gem.res itself (home.js autofill) unless Gavin has
      tapped that race — his tap always wins.
RULES (same as settle_results.py):
  - W = finished 1st (a dead heat for 1st counts as W).
  - P = finished inside the places paid. Places paid: 8+ starters = 3, 5-7 starters = 2,
    4 or fewer = no place betting. So a 3rd in a field of 7 is L (no 3rd dividend).
    A TOP that runs 2nd is P (lost the win bet; the app's tally reads it that way).
  - A scratched pick gets no result (void) — its old result, if any, is removed.
  - "Interim" results are written now and re-written on the next run.
NOTE: the events JSON is ~35-45 KB a race; Parallel's `excerpts` cut off at 25,000
      characters, so ALWAYS read `full_content` (fetch with full_content=true).
USAGE: python3 tiger/settle_lb.py <tool-results dir> [data.json]
"""
import json, os, sys, glob, datetime

src = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else 'data.json'

# ---------- read every saved events dump (newest copy of each race wins) ----------
found = {}                                            # (track, race no) -> event data
for f in sorted(glob.glob(os.path.join(src, '*')), key=os.path.getmtime):
    try:
        d = json.load(open(f))
        if isinstance(d, list):                       # tool-result wrapper [{"type":"text","text":...}]
            d = json.loads(d[0]['text'])
    except Exception:
        continue
    for r in (d.get('results') or []) if isinstance(d, dict) else []:
        if '/racing/events/' not in r.get('url', '') or not r.get('full_content'):
            continue
        try:
            ev = json.loads(r['full_content'])['data']
        except Exception:
            continue
        race = ev.get('race') or {}
        if race.get('status') not in ('Final', 'Interim') or not ev.get('results'):
            continue                                  # not run yet
        track = race['meeting_name'].replace('Ladbrokes ', '').strip()
        found[(track, race['race_number'])] = ev

# ---------- turn one event into race.out + a W/P/L verdict function ----------
def build(ev):
    runners = {e['runner_number']: e for e in ev['runners']}
    starters = sum(1 for e in ev['runners'] if not e['is_scratched'])
    places = 3 if starters >= 8 else 2 if starters >= 5 else 0
    res = sorted(ev['results'], key=lambda e: e['position'])
    pl = []
    for e in res[:4]:
        odds = runners.get(e['runner_number'], {}).get('odds') or {}
        pos = e['position']
        pl.append([pos, e['runner_number'], e['name'],
                   odds.get('fixed_win') if pos == 1 else None,
                   odds.get('fixed_place') if pos <= places else None])
    st = ev['race'].get('actual_start_string') or ev['race'].get('advertised_start_string', '')
    t = ''
    try:                                              # "2026-12-12 01:26:06 +0000 UTC" -> AEST "11:26am"
        u = datetime.datetime.strptime(st[:19], '%Y-%m-%d %H:%M:%S') + datetime.timedelta(hours=10)
        t = '%d:%02d%s' % (u.hour % 12 or 12, u.minute, 'am' if u.hour < 12 else 'pm')
    except ValueError:
        pass
    posof = {e['runner_number']: e['position'] for e in res}
    def verdict(no):
        if runners.get(no, {}).get('is_scratched'):
            return None                               # void
        p = posof.get(no)
        return 'W' if p == 1 else ('P' if p and p <= places else 'L')
    return {'st': ev['race']['status'], 't': t, 'pl': pl}, verdict

# ---------- write into data.json (keeps add_speedmap.py's one-line maps) ----------
D = json.load(open(out))
n = 0
for mt in D['racing']['meetings']:
    for race in mt['races']:
        ev = found.get((mt['track'], race['no']))
        if not ev:
            continue
        race['out'], verdict = build(ev)
        for pick in (race, race.get('gem')):
            if not pick:
                continue
            v = verdict(int(pick['horse'].split('.')[0]))
            if v is None:
                pick.pop('res', None)
            else:
                pick['res'] = v
        n += 1
D['meta']['res_at'] = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=10)).strftime('%H:%M AEST')
D['meta']['res_src'] = 'Ladbrokes Affiliate API events (final fixed win/place)'
compact = {}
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
