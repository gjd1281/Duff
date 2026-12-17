"""
parse_sb.py — TIGER price parser for Sportsbet race pages (29 Nov 2026)
WHAT: reads one Sportsbet race page and returns every runner's saddlecloth,
      barrier, weight, jockey (+claim), trainer, open + 2 flucs, live Win fixed
      and Place fixed price, emergency / scratched status, the track rating in
      the page header, the race title and the page's session clock (pull time).
WHY:  Gavin bets with Sportsbet; live Sportsbet prices are the TOP blend input
      and the GEM place price (22 Nov rule). The page header rating is the live
      race-day rating (29 Nov: it showed Soft 6 while R&S/RQ still said Good 4).
NOTE: the "Expert Tips" section repeats runner lines with prices — it is cut off
      before parsing so tips never get read as runners.
"""
import re

def parse_sb(text):
    t = text.replace('\\', '')
    out = {'runners': {}}
    m = re.search(r'\n# [^\n]+\n\n([A-Za-z]+) \((\d+)\)', t)
    out['going'] = f'{m.group(1)} {m.group(2)}' if m else None
    m = re.search(r'\n## (\d+)m R(\d+) ([^\n]+)', t)
    if m: out['dist'], out['race'], out['title'] = int(m.group(1)), int(m.group(2)), m.group(3).strip()
    # The page clock follows wherever the fetch came out: AEDT, AEST, ACDT, ACST or AWST (18 Dec 2026 defect: only
    # AEDT was read, so other pages gave no pull time and the card showed "pulled ?"). Gavin reads AEST, so convert.
    m = re.search(r'Session: [^\n]*?(\d\d):(\d\d):\d\d (AEDT|AEST|ACDT|ACST|AWST)', t)
    if m:
        to_aest = {'AEDT': -60, 'ACDT': -30, 'AEST': 0, 'ACST': 30, 'AWST': 120}[m.group(3)]      # minutes
        hh, mi = divmod((int(m.group(1)) * 60 + int(m.group(2)) + to_aest) % 1440, 60)
        out['pulled'] = f'{hh}:{mi:02d} AEST'
    out['jumped'] = ('Final Results' in t) or ('Interim Results' in t)
    body = t.split('### Expert Tips')[0]
    # 29 Nov defect fix: 4-or-fewer-runner races are WIN-ONLY (no "Fixed Place" column).
    # Reading the last two numbers as win/place there shifted every price one place left.
    out['win_only'] = 'Fixed Place' not in body
    i = body.find('Open Fluc 1 Fluc 2')
    body = body[i:] if i >= 0 else body
    heads = list(re.finditer(r'\n(?:(Em\d)\n\n)?(\d+)\. ([^\n]+?) \((\d+)\)\n', body))
    for k, h in enumerate(heads):
        seg = body[h.end(): heads[k + 1].start() if k + 1 < len(heads) else len(body)]
        no = int(h.group(2))
        r = {'no': no, 'name': re.sub(r'\s*\(\s*[A-Z]{2,3}\s*\)\s*$', '', h.group(3)).strip(),
             'barrier': int(h.group(4)), 'em': bool(h.group(1)), 'scr': seg.lstrip().startswith('Scratched')}
        if r['scr']:
            out['runners'][no] = r; continue
        x = re.search(r'W: ([\d.]+)kg F: ([^\n]*)', seg); r['wt'] = float(x.group(1)) if x else None
        r['figs'] = x.group(2).strip() if x else ''
        x = re.search(r'\nJ: ([^\n]*)', seg); j = x.group(1) if x else ''
        c = re.search(r'\(a([\d.]+)\)', j); r['claim'] = float(c.group(1)) if c else 0.0
        r['jockey'] = re.sub(r'\s*\(a[\d.]+\)', '', j).strip()
        x = re.search(r'\nT: ([^\n]*)', seg); r['trainer'] = x.group(1).strip() if x else ''
        tail = seg[x.end():] if x else seg
        tail = tail.split('\nEW')[0]
        nums = [float(v) for v in re.findall(r'(?<![\w.])(\d+\.\d\d)(?![\w.])', tail)]
        if out['win_only'] and nums:
            r['win'], r['place'] = nums[-1], None
            r['open'] = nums[0]
            r['flucs'] = nums[:-1]
        elif len(nums) >= 2:
            r['win'], r['place'] = nums[-2], nums[-1]
            r['open'] = nums[0] if len(nums) >= 3 else nums[-2]
            r['flucs'] = nums[:-2]
        out['runners'][no] = r
    return out
