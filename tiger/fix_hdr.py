"""fix_hdr.py: puts the going + race line back on Sportsbet pages (the fetch tool strips them).
Going = live Sportsbet header read 7:50-7:52 AEST; distance = Ladbrokes; title = the page's own title."""
import json,glob,re,sys
T=sys.argv[1]; GO={'werribee':'Soft (7)','wagga':'Soft (6)','beaudesert':'Soft (7)'}
ev={};titles={}
for f in glob.glob(T+'/*.txt'):
    try:
        d=json.load(open(f)); d=json.loads(d[0]['text']) if isinstance(d,list) else d
    except Exception: continue
    for r in d.get('results',[]):
        m=re.search(r'australia-nz/([a-z\-]+)/race-(\d+)-',r['url'])
        if m: titles[(m[1],int(m[2]))]=r['title']
        if '/racing/events/' in r['url']:
            q=json.loads(r['full_content'])['data']['race']; ev[(q['meeting_name'].lower(),q['race_number'])]=q
for (t,n),ti in sorted(titles.items()):
    if t not in GO: continue
    q=ev[(t,n)]; fn=f'raw/sbp/{t}_R{n:02d}.txt'; s=open(fn).read()
    if '\n# ' in s[:200]: continue
    tt=re.sub(r'^Race \d+ \w+ ','',ti).split(' Betting Odds')[0]
    open(fn,'w').write(f"\n# {t.title()}\n\n{GO[t]}\n\n## {q['distance']}m R{n} {tt}\n\n"+s)
    print(t,n,q['distance'],tt,'| LB',q['track_condition'],q['rail_position'],q['track_direction'],q['weather'],q['status'])
