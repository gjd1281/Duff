#!/usr/bin/env python3
"""
add_silks.py — put jockey silks (picture link + colours in words) on every TOP and GEM.

WHAT IT DOES
  Reads saved Ladbrokes/Neds Affiliate API race pages (one per race on the card),
  finds the TOP and GEM runner in each race, and writes into data.json:
      race.silk      / race.silkc       TOP silk 64x64 PNG link / colours in words
      race.gem.silk  / race.gem.silkc   GEM silk 64x64 PNG link / colours in words
  The app (app.js jkb()) shows the picture in front of "🏇 Jockey · B6", and the
  colour words if the picture fails to load.

WHY THIS SOURCE (3 Dec 2026 research, reports/Duffs Way jockey silks.md)
  - Free, no key, no sign-up: https://nedscode.github.io/affiliate-feeds
  - It answers non-Australian fetchers (TAB's API does not), and the silk arrives
    as TEXT inside JSON, so Parallel stripping images does not matter.
  - The phone only loads a plain <img>, so no CORS is needed.

HOW TO RUN (each Tiger card, after build_card.py)
  1. Parallel web_fetch, full_content=true:
       https://api-affiliates.ladbrokes.com.au/affiliates/v1/racing/meetings
         ?date_from=<YYYY-MM-DD>&date_to=<YYYY-MM-DD>&category=T&country=AUS&limit=200
     ALWAYS pass the date (the undated call still listed yesterday's races).
  2. Parallel web_fetch, full_content=true, ≤9 URLs per call:
       https://api-affiliates.ladbrokes.com.au/affiliates/v1/racing/events/<race id>
     for every carded race (race ids from step 1).
  3. python3 tiger/add_silks.py <tool-results dir or files...> [--data data.json]
  The script prints "silks found X of Y picks" and every miss with the reason.

SAFETY RULES (a wrong silk is worse than no silk)
  - Runner matched by saddlecloth number, then CONFIRMED by horse name. If the
    names differ, nothing is written for that pick.
  - Scratched runners are skipped.
  - Only links on cdn.prod.pricekinetics.com are kept (the app checks this too).
  - Parallel's output can put line breaks inside long strings — all whitespace
    is stripped from links.
  - Picks with no match get any old silk/silkc REMOVED, so a re-run never leaves
    a stale silk from an earlier pick on the race.
"""
import json, os, re, sys

SILK_HOST = "https://cdn.prod.pricekinetics.com/"

# ---------------------------------------------------------------------------
# Section 1 — read the saved fetch files
# Two shapes exist: the plain Parallel result {"results":[...]}, and the
# harness "persisted" wrapper [{"type":"text","text":"<that same JSON>"}].
# ---------------------------------------------------------------------------
def load_results(path):
    try:
        o = json.load(open(path, encoding="utf-8"))
    except Exception:
        return []
    if isinstance(o, list):                       # persisted wrapper
        out = []
        for part in o:
            if isinstance(part, dict) and part.get("type") == "text":
                try:
                    out += json.loads(part["text"]).get("results", [])
                except Exception:
                    pass
        return out
    return o.get("results", []) if isinstance(o, dict) else []


def race_pages(paths):
    """Yield the decoded Ladbrokes race JSON ('data.race' + 'data.runners')."""
    files = []
    for p in paths:
        if os.path.isdir(p):
            files += [os.path.join(p, f) for f in sorted(os.listdir(p))]
        else:
            files.append(p)
    for f in files:
        for r in load_results(f):
            fc = r.get("full_content") or ""
            if "/racing/events/" not in (r.get("url") or "") or not fc:
                continue
            try:
                d = json.loads(fc)["data"]
            except Exception:
                print("  ! could not read", r.get("url"))
                continue
            if d.get("race") and d.get("runners"):
                yield d


# ---------------------------------------------------------------------------
# Section 2 — name helpers
# Ladbrokes adds sponsors to meeting names ("Ladbrokes Geelong"); horse names
# can differ in apostrophes/case ("Nothin' Wong Here").
# ---------------------------------------------------------------------------
def norm(s):
    s = (s or "").lower().replace("ladbrokes ", "")
    return re.sub(r"[^a-z0-9]", "", s)


def pick_no_name(horse):
    """'9. Kirkstone' -> (9, 'Kirkstone')."""
    m = re.match(r"\s*(\d+)\.\s*(.+)", horse or "")
    return (int(m.group(1)), m.group(2).strip()) if m else (None, horse or "")


def clean_link(u):
    u = re.sub(r"\s+", "", u or "")
    return u if u.startswith(SILK_HOST) and u.endswith(".png") else ""


# ---------------------------------------------------------------------------
# Section 3 — match each TOP/GEM and write the fields
# ---------------------------------------------------------------------------
def main(argv):
    data_path = "data.json"
    if "--data" in argv:
        i = argv.index("--data"); data_path = argv[i + 1]; del argv[i:i + 2]
    if not argv:
        sys.exit(__doc__)

    # (meeting, race number) -> {saddlecloth: runner}
    book = {}
    for d in race_pages(argv):
        rc = d["race"]
        key = (norm(rc.get("meeting_name")), int(rc.get("race_number") or 0))
        book[key] = {int(x["runner_number"]): x for x in d["runners"]
                     if x.get("runner_number") is not None}
    print(f"Ladbrokes race pages read: {len(book)}")

    card = json.load(open(data_path, encoding="utf-8"))
    found = total = 0
    for m in card["racing"]["meetings"]:
        mname = norm(m.get("name") or m.get("track"))
        for race in m.get("races", []):
            runners = book.get((mname, int(race.get("no") or 0)))
            for label, pick in (("TOP", race), ("GEM", race.get("gem"))):
                if not pick or not pick.get("horse"):
                    continue
                total += 1
                pick.pop("silk", None); pick.pop("silkc", None)   # no stale silks
                where = f"{m.get('name')} R{race.get('no')} {label} {pick['horse']}"
                no, name = pick_no_name(pick["horse"])
                if runners is None:
                    print("  - no Ladbrokes race page:", where); continue
                x = runners.get(no)
                if not x:
                    print("  - number not in field:", where); continue
                if norm(x.get("name")) != norm(name):
                    print(f"  - NAME MISMATCH ({x.get('name')}):", where); continue
                if x.get("is_scratched"):
                    print("  - scratched at Ladbrokes:", where); continue
                link = clean_link(x.get("silk_url_64x64"))
                words = re.sub(r"\s+", " ", x.get("silk_colours") or "").strip()
                if link:
                    pick["silk"] = link
                if words:
                    pick["silkc"] = words
                if link or words:
                    found += 1
                else:
                    print("  - no silk in feed:", where)

    print(f"silks found {found} of {total} picks")
    # Same layout as add_speedmap.py: indent 1, but each speed map on ONE line
    # (placeholder swap) so data.json stays small on mobile data.
    compact = {}
    for mt in card["racing"]["meetings"]:
        for race in mt.get("races", []):
            if "map" in race:
                key = "@@MAP_%s_%d@@" % (mt["id"], race["no"])
                compact[key] = json.dumps(race["map"], ensure_ascii=False, separators=(",", ":"))
                race["map"] = key
    txt = json.dumps(card, ensure_ascii=False, indent=1)
    for key, val in compact.items():
        txt = txt.replace('"%s"' % key, val)
    open(data_path, "w", encoding="utf-8").write(txt)


if __name__ == "__main__":
    main(sys.argv[1:])
