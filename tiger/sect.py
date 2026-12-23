"""
sect.py - TIGER real sectionals (24 Dec 2026, Gavin: "Get sectionals for scoring")

WHAT IT DOES
  1. Reads each past run on the R&S enhanced-form pages (race time, last-600m race time, margins, sectionals).
  2. Horse's own last 600m (L600):
        REAL      = the "H:" time R&S prints for that horse (Victorian and some NSW tracks)
        ESTIMATED = race last 600m + C x (lengths behind at the finish - lengths behind at the turn),
                    for runs with no horse time. The turn margin comes from the video comment.
  3. Turns each L600 into a FIGURE: seconds faster (+) or slower (-) than normal for that distance, going,
     track and early pace. So a quick last 600m off a dawdling tempo gets no free credit.
  4. Averages a horse's last 3 usable runs (newest counts most, real counts more than estimated).

WHY
  parse_rs.py never read any of this. The engine's SECTIONALS input was only R&S's average finishing-speed rank.
CAREFUL
  "L600m (H:34.44 - 7th: 3.38L)" -> 7th and 3.38L are the horse's POSITION AND MARGIN at the 600m mark,
  not its rank for speed (misread in the 23 Dec test).
"""
import re, glob, math, datetime
import numpy as np
from parse_rs import _clean, HORSE_RE, parse_runs, RUN_RE

# ---------------------------------------------------------------- small readers
def _sec(s):                                   # '1:08.73' -> 68.73
    p = s.split(':'); return float(p[-1]) + (60 * int(p[0]) if len(p) > 1 else 0)
def _len(s):                                   # '2.25', '3/4', '1/2' -> lengths
    try:
        if '/' in s: a, b = s.split('/'); return float(a) / float(b)
        return float(s)
    except Exception: return None

TURN = re.compile(r'\b(turn|corner|bend|lane|straight entrance)\b')
def turn_margin(v):
    """Lengths behind the leader at the turn, from the video comment. None if the comment doesn't say."""
    m = TURN.search(v)
    if not m: return None
    head = v[:m.end()]; tail = v[m.end():m.end() + 40]
    nums = [(x.start(), _len(x.group(1))) for x in re.finditer(r'(\d+/\d+|\d+(?:\.\d+)?)L\b', head)]
    after = re.match(r'[^,.]{0,25}?(\d+/\d+|\d+(?:\.\d+)?)L\b', tail)
    if after: pos, val = m.end(), _len(after.group(1))
    elif nums: pos, val = nums[-1]
    else: return None
    near = v[max(0, pos - 45):pos + 8]
    if re.search(r'\b(lead|led|leader by|charge|clear)\b', near) and not re.search(r'off|behind', near): return 0.0
    return val

# ---------------------------------------------------------------- one page -> runs with raw sectional facts
def read(fn):
    t = _clean(open(fn).read()); ms = list(HORSE_RE.finditer(t)); out = {}
    for i, m in enumerate(ms):
        blk = t[m.start(): ms[i + 1].start() if i + 1 < len(ms) else len(t)]
        st = list(RUN_RE.finditer(blk)); runs = parse_runs(blk)
        for j, (r, s) in enumerate(zip(runs, st)):
            g = blk[s.start(): st[j + 1].start() if j + 1 < len(st) else len(blk)]
            x = re.search(r'Race Time ([\d:.]+)', g); r['rt'] = _sec(x.group(1)) if x else None
            x = re.search(r'Sec Time ([\d.]+) \(600m\)', g); r['r600'] = float(x.group(1)) if x else None
            x = re.search(r'L600m \(R: [\d.\-]+\) \(H: ?([\d.]+)', g); r['h600'] = float(x.group(1)) if x else None
            x = re.search(r'Video Comments (.*)', g); r['tm'] = turn_margin(x.group(1)) if x else None
            r['beaten'] = 0.0 if r['pos'] == 1 else r.get('margin')
            r['key'] = (m.group(3).strip(), r.get('date'))
        out[int(m.group(1))] = dict(name=m.group(3).strip(), runs=runs)
    return out

# ---------------------------------------------------------------- fit the two small models on the day's pages
class Model:
    def __init__(self, pages):
        runs = {}
        for d in pages:
            for h in d.values():
                for r in h['runs']: runs[r['key']] = r
        self.runs = list(runs.values())
        # -- seconds per length, from runs that have BOTH a real time and a turn margin (outliers over 2.5s dropped)
        cal = [(r['beaten'] - r['tm'], r['h600'] - r['r600']) for r in self.runs
               if r['h600'] and r['r600'] and r['tm'] is not None and r['beaten'] is not None and abs(r['h600'] - r['r600']) < 2.5]
        a = np.array(cal); self.C, self.C0 = np.polyfit(a[:, 0], a[:, 1], 1)
        res = a[:, 1] - (self.C * a[:, 0] + self.C0); self.cal_n, self.cal_sd = len(a), float(res.std())
        self.cal_r = float(np.corrcoef(a.T)[0, 1])
        for r in self.runs: self._l600(r)
        # -- normal L600 for distance, going, early pace, track (ridge: small tracks lean to the average)
        use = [r for r in self.runs if r['l600']]
        cnt = {}
        for r in use: cnt[r['track']] = cnt.get(r['track'], 0) + 1
        self.tracks = {k: i for i, k in enumerate(sorted(k for k, n in cnt.items() if n >= 5))}
        X = np.array([self._x(r) for r in use]); y = np.array([r['l600'][0] for r in use])
        w = np.ones(len(use))
        for _ in range(8):                                   # robust: far-out times count less
            P = np.diag([1e-6] + [1e-3] * 4 + [6.0] * len(self.tracks))
            b = np.linalg.solve((X * w[:, None]).T @ X + P, (X * w[:, None]).T @ y)
            e = y - X @ b; sd = 1.4826 * np.median(abs(e - np.median(e))); w = np.minimum(1, 1.5 * sd / np.maximum(abs(e), 1e-6))
        self.b, self.sd = b, sd
        for r in self.runs: r['fig'] = self._fig(r)

    def _l600(self, r):
        r['l600'] = None
        if not r['r600'] or not r.get('dist') or r['dist'] < 800 or not r['rt'] or not r.get('track'): return
        if r['h600'] and abs(r['h600'] - r['r600']) < 4: r['l600'] = (r['h600'], 'real')
        elif r['tm'] is not None and r['beaten'] is not None and r['beaten'] < 25:
            r['l600'] = (r['r600'] + self.C * (r['beaten'] - r['tm']) + self.C0, 'est')

    def _x(self, r):
        m = re.match(r'([A-Z])(\d+)?', r.get('sot') or 'G4'); g = {'F': 2, 'G': 4, 'S': 6, 'H': 9}.get(m.group(1), 4) if m else 4
        g = int(m.group(2)) if m and m.group(2) else g
        early = (r['rt'] - r['r600']) / (r['dist'] - 600) * 200              # seconds per 200m before the last 600
        v = [1, (r['dist'] - 1300) / 400, ((r['dist'] - 1300) / 400) ** 2, g - 4, early - 12.2] + [0] * len(self.tracks)
        if r['track'] in self.tracks: v[5 + self.tracks[r['track']]] = 1
        return v

    def _fig(self, r):
        """+ = faster than normal. Limited to +/-2.0s so one mistimed race can't run the show."""
        if not r['l600']: return None
        return float(np.clip(np.dot(self._x(r), self.b) - r['l600'][0], -2.0, 2.0))

    def horse(self, runs, n=3):
        """-> (figure, runs used, how many were real) or None. Newest run counts most; estimates count 70%."""
        got = [(r['fig'], (1.0, 0.7, 0.5)[k] * (1.0 if r['l600'][1] == 'real' else 0.7), r['l600'][1])
               for k, r in enumerate([r for r in runs if r.get('fig') is not None][:n])]
        if not got: return None
        W = sum(g[1] for g in got); return sum(g[0] * g[1] for g in got) / W, len(got), sum(g[2] == 'real' for g in got)


# ---------------------------------------------------------------- the one call the builder and checker use
def figures(files):
    """form pages -> {page path: {saddlecloth: figure or None}}"""
    pages = {f: read(f) for f in files}; M = Model(pages.values()); out = {}
    for f, d in pages.items():
        out[f] = {}
        for no, h in d.items():
            for r in h['runs']:
                if 'fig' not in r: M._l600(r); r['fig'] = M._fig(r)
            x = M.horse(h['runs']); out[f][no] = x[0] if x else None
    return out
