"""
parse_rs.py — TIGER form parser for Racing and Sports pages (29 Nov 2026)
WHAT: turns one R&S "enhanced-form" page and one "speedmap" page per race into
      plain Python dicts: race header (time, distance, going, prize, class) and,
      per runner, career/track/distance/going splits, jockey/trainer/J-T strike
      rates, days since last start, prep stage, prizemoney, form figures and the
      last race runs (position, margin, prize, weight, settle spot, stewards).
WHY:  the engine must be rebuilt from saved code, never from memory (26 Nov
      defect). Every input the Tiger variables use comes out of these two pages.
NOTE: R&S markdown escapes dots and dashes ("11\\.5L") — backslashes are
      stripped first, everything else is read with plain regexes.
"""
import re

# ---------- helpers ----------
def _clean(t):
    return t.replace('\\', '')

def _wps(s):
    """'1-2-7' -> (wins, places, starts). R&S WPS = Wins-Places-Starts."""
    a = [int(x) for x in s.split('-')]
    return {'w': a[0], 'p': a[1], 's': a[2]}

STAT_KEYS = ['Car', '12m', 'Crs', 'Dist', 'Crs & Dist', 'Firm', 'Good', 'Soft', 'Heavy',
             'AW', 'Turf', 'FU', '2U', '3U', 'ClockW', 'AClockW']

# ---------- race header ----------
def parse_header(t):
    h = {}
    m = re.search(r'\n(\d\d:\d\d)  \n\(local\)', t); h['time_local'] = m.group(1) if m else None
    m = re.search(r'\n## ([^\n]+)', t); h['name'] = m.group(1).strip() if m else ''
    m = re.search(r'Type: \*\*([^*]+)\*\*', t); h['type'] = m.group(1).strip() if m else ''
    m = re.search(r'\nAUD \$([\d,]+)\n', t); h['prize'] = int(m.group(1).replace(',', '')) if m else None
    m = re.search(r'\n(\d+)m (TURF|SYNTHETIC|POLY)?\s*([A-Z]+)\s*(\d+)?\n', t)
    if m:
        h['dist'] = int(m.group(1)); h['going_rs'] = (m.group(3) + ' ' + (m.group(4) or '')).strip()
    return h

# ---------- acceptance table (current jockey, claim, barrier, scratched) ----------
def parse_table(t):
    rows = {}
    for line in t.split('\n'):
        m = re.match(r'^\|(\d+) \|([^|]+)\|([\d.]+) \|([^|]*)\|(.*)$', line)
        if not m:
            continue
        tab = int(m.group(1)); rest = m.group(5)
        jm = re.search(r'\[([^\]]+)\]', rest)
        jock = jm.group(1) if jm else ''
        cm = re.search(r'\(a([\d.]+)\)', jock)
        rows[tab] = {'tab': tab, 'name': m.group(2).strip(), 'wt': float(m.group(3)),
                     'bp': m.group(4).strip(), 'jockey': re.sub(r'\s*\(a[\d.]+\)', '', jock).strip(),
                     'claim': float(cm.group(1)) if cm else 0.0, 'scr': '**Scr**' in line}
    return rows

# ---------- one past race run ----------
RUN_RE = re.compile(r'\n(\d+) of (\d+)\n')
def parse_runs(block):
    runs = []
    starts = [m for m in RUN_RE.finditer(block)]
    for i, m in enumerate(starts):
        seg = block[m.start(): starts[i + 1].start() if i + 1 < len(starts) else len(block)]
        r = {'pos': int(m.group(1)), 'field': int(m.group(2))}
        d = re.search(r'(\d\d \w{3} \d{4}) \([^)]*\) \[([^\]]+?)(?: \([A-Z ]+\))?:\]', seg)
        if d: r['date'] = d.group(1); r['track'] = d.group(2).strip()
        x = re.search(r'Margin ([\d.]+)L', seg); r['margin'] = float(x.group(1)) if x else None
        x = re.search(r'Distance (\d+)m', seg); r['dist'] = int(x.group(1)) if x else None
        x = re.search(r'SOT ([A-Z]) ?(\d+)?', seg); r['sot'] = (x.group(1) + (x.group(2) or '')) if x else ''
        x = re.search(r' Prize AUD \$([\d,]+)', seg); r['prize'] = int(x.group(1).replace(',', '')) if x else None
        x = re.search(r'Weight ([\d.]+)', seg); r['wt'] = float(x.group(1)) if x else None
        x = re.search(r'SP \$([\d.]+)', seg); r['sp'] = float(x.group(1)) if x else None
        x = re.search(r'Stewards (.*?)(?: Inrunning Position| Tempo| Race/Horse| Video Comments|\n)', seg)
        r['stewards'] = x.group(1).strip() if x else ''
        x = re.search(r'(\d+)\w\w Place on settling', seg); r['settle'] = int(x.group(1)) if x else None
        runs.append(r)
    return runs

# ---------- runners ----------
HORSE_RE = re.compile(r'\n(\d+)\n\n([^\n]*)\n\n(?:\[\$[^\]]*\]\([^)]*\)\n\n)?\[([^\]]+)\]\(https://www\.racingandsports\.com\.au/thoroughbred/horse/[^)]+\) (\d+)yo ([^\n(]*)\(BP: ([^)]*)\) ([\d.]+)kg')
def parse_runners(t):
    out = {}
    ms = list(HORSE_RE.finditer(t))
    for i, m in enumerate(ms):
        blk = t[m.start(): ms[i + 1].start() if i + 1 < len(ms) else len(t)]
        tab = int(m.group(1))
        r = {'tab': tab, 'figs': m.group(2).strip(), 'name': m.group(3).strip(), 'age': int(m.group(4)),
             'sexcol': m.group(5).strip()}
        # strike rates in page order: J Last50, T Last50, J/H, J Last350, J/T, T Last350
        pcts = re.findall(r'\n(\d+)%-(\d+)%-(\d+)\n', blk)
        keys = ['j50', 't50', 'jh', 'j350', 'jt', 't350']
        for k, p in zip(keys, pcts):
            r[k] = {'w': int(p[0]), 'p': int(p[1]), 'n': int(p[2])}
        for k in STAT_KEYS:
            x = re.search(r'\n' + re.escape(k) + r'  \n(\d+-\d+-\d+)\n', blk)
            r[k] = _wps(x.group(1)) if x else {'w': 0, 'p': 0, 's': 0}
        x = re.search(r'\nCar PM  \n\$?([\d.]+)(k|m)?', blk)
        r['carpm'] = (float(x.group(1)) * (1000 if x.group(2) == 'k' else 1e6 if x.group(2) == 'm' else 1)) if x else 0.0
        x = re.search(r'\nDLS  \n(\d+)', blk); r['dls'] = int(x.group(1)) if x else None
        x = re.search(r'\nDOD  \n(\w+)', blk); r['dod'] = x.group(1) if x else None
        r['runs'] = parse_runs(blk)
        out[tab] = r
    return out

# ---------- speedmap ----------
def parse_speedmap(t):
    t = _clean(t); out = {}
    for line in t.split('\n'):
        m = re.match(r'^\|(\d+) \| \|\[[^\]]+\].*\|([\d.]+|-) \|(\d+|-) \|([\d.]+|-) \|([\d.]+|-) \|\s*$', line)
        if m:
            f = lambda v: None if v == '-' else float(v)
            out[int(m.group(1))] = {'aes': f(m.group(4)), 'afs': f(m.group(5))}
    return out

def parse_race(ef_text, sm_text=None):
    t = _clean(ef_text)
    race = parse_header(t)
    race['table'] = parse_table(t)
    race['runners'] = parse_runners(t)
    race['speed'] = parse_speedmap(sm_text) if sm_text else {}
    return race
