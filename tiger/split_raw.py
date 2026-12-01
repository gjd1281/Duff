"""
split_raw.py — TIGER fetch splitter (29 Nov 2026)
WHAT: splits Parallel web_fetch dumps (the saved tool-result files) into one raw
      text file per race:
        raw/ef/<track>_Rnn.txt   R&S enhanced form
        raw/sm/<track>_Rnn.txt   R&S speedmap
        raw/sbp/<track>_Rnn.txt  Sportsbet race page (live prices)
WHY:  Parallel returns 8-20 pages per call as one JSON blob; the parsers need one
      page per race. For R&S it keeps the longest copy (a refetch can come back
      empty); for Sportsbet it processes files oldest-first so a later price
      re-pull always overwrites the earlier one.
"""
import json, re, glob, os, sys

# ---- setup ----
for d in ('raw/ef', 'raw/sm', 'raw/sbp'):
    os.makedirs(d, exist_ok=True)
src = sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-tool-results/0c9c4f29-a357-5ef9-a713-c4e98633d7bf'
files = glob.glob(src + '/*.txt') + glob.glob(src + '/*.json')
files.sort(key=os.path.getmtime)          # oldest first -> newest Sportsbet pull wins
cnt = {'ef': 0, 'sm': 0, 'sbp': 0}

# ---- split ----
for f in files:
    try:
        d = json.loads(open(f).read())
        if isinstance(d, list):            # persisted-output wrapper: [{"type":"text","text":"{...}"}]
            d = json.loads(d[0]['text'])
    except Exception:
        continue
    for r in d.get('results', []):
        u, fc = r['url'], (r.get('full_content') or '')
        m = re.search(r'australia/([a-z\-]+)/\d{4}-\d\d-\d\d/R(\d+)/(enhanced-form|speedmap)', u)
        if m:
            k = 'ef' if m.group(3) == 'enhanced-form' else 'sm'
            fn = f'raw/{k}/{m.group(1)}_R{int(m.group(2)):02d}.txt'
            old = open(fn).read() if os.path.exists(fn) else ''
            if len(fc) > len(old):         # keep the fuller copy
                open(fn, 'w').write(fc); cnt[k] += 1
            continue
        m2 = re.search(r'sportsbet\.com\.au/horse-racing/australia-nz/([a-z\-]+)/race-(\d+)-(\d+)', u)
        if m2 and fc:
            fn = f'raw/sbp/{m2.group(1)}_R{int(m2.group(2)):02d}.txt'
            open(fn, 'w').write(fc); cnt['sbp'] += 1
print(cnt)
