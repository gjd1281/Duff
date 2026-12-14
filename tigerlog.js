/* =====================================================================
   DUFFS WAY — tigerlog.js  (LOG tab, 15 Dec 2026)
   WHAT: a fourth top tab, "Log", that shows where Tiger's winning % sits:
         win %, top-3 % and ROI for the TOP and the GEM, sliced by price band,
         the system's own rank for the TOP, firmed/drifted, metro/country, going,
         field size, the 🧠 edge tag and by day. The best win % row in each table
         gets a ⭐.
   WHY:  Gavin 15 Dec 07:47 "Can we show tiger log in tab to show where winning %
         sits with algorithm" + 07:51 "Apply all and make tab". He wants to see,
         card after card, which picks really win, not just read Claude's summaries.
   DATA: tiger_log.json at the repo root (one row per settled race), written by
         tiger/tiger_log.py at every settle. Seeded 15 Dec with every settled card
         saved in the repo (2, 5, 12, 13 Dec = 231 races). Prices are CARD prices
         (Sportsbet at card time), so ROI is at card price, not SP.
   COUNTING (same as the Tiger settles):
     TOP  = win bet: W wins; ROI = level $1 at the TOP's card price.
     GEM  = shown three ways: to WIN (any price), to WIN $4–$21 (the bet from
            15 Dec), and to PLACE (W or P pays the card place price).
   NEEDS (from app.js / home.js, loaded first): $, E (html escape).
   Display only: never changes a card, a pick, a stake or a saved tap.
   ===================================================================== */
(function(){
var LOG=null, busy=false;   // LOG = parsed tiger_log.json (fetched once per app open, refreshed on each tab tap)

/* ---------- maths: one slice -> {n, w, top3, roi} ---------- */
// rows  : the races in this slice
// kind  : "top"  = TOP to win at card price
//         "gw"   = GEM to win at its card win price
//         "gp"   = GEM to place at its card place price (W or P pays)
function stat(rows,kind){var n=0,w=0,t3=0,back=0;
  rows.forEach(function(x){
    if(kind=="top"){n++;if(x.res=="W"){w++;back+=x.price||0}if(x.res!="L")t3++;return}
    if(!x.gem_res)return;                                   // GEM void / unsettled
    if(kind=="gp"&&!x.gem_pl)return;                         // no place market = no place bet
    n++;if(x.gem_res=="W")w++;if(x.gem_res!="L")t3++;
    if(kind=="gw"&&x.gem_res=="W")back+=x.gem_win||0;
    if(kind=="gp"&&x.gem_res!="L")back+=x.gem_pl||0});
  return{n:n,w:w,t3:t3,roi:n?(back-n)/n:0}}

function pc(a,b){return b?Math.round(100*a/b)+"%":"—"}
/* ---- ROI is PRIVATE (15 Dec 2026 08:28, Gavin: "Remove roi, that's for me to look at") ----
   ROI is hidden on the Log tab by default, so mates looking at the app see win % only.
   A small 🔒 ROI switch at the foot of the tab shows it again on THIS phone only
   (localStorage "dwRoi" = "1"). Nothing is removed from tiger_log.json. */
function roiOn(){try{return localStorage.getItem("dwRoi")=="1"}catch(e){return false}}
function roiTxt(r,n){if(!n)return"—";var v=Math.round(100*r);return'<span style="color:'+(v>=0?'var(--neon)':'var(--red)')+'">'+(v>=0?"+":"")+v+"%</span>"}

/* ---------- one table: rows of [label, filter] for one kind of bet ---------- */
// COLS(): column widths — 5 columns with ROI showing, 4 without (ROI is private, see roiOn)
function COLS(){return roiOn()?"minmax(0,1.7fr) .9fr .8fr .8fr .8fr":"minmax(0,1.9fr) 1fr .9fr .9fr"}
// The row with the best win % (min 10 bets, so one lucky winner can't top it) gets a ⭐.
function table(title,note,kind,defs){var L=LOG.races,out=[],best=-1,bi=-1;
  defs.forEach(function(d,i){var s=stat(L.filter(d[1]),kind);out.push([d[0],s]);
    if(s.n>=10&&s.w/s.n>best){best=s.w/s.n;bi=i}});
  return'<div class="sec">'+E(title)+'</div>'+(note?'<div style="color:var(--dim);font-size:12px;margin:-4px 0 6px">'+note+'</div>':'')
   +'<div style="border:1px solid var(--line);border-radius:12px;overflow:hidden">'
   +'<div style="display:grid;grid-template-columns:'+COLS()+';gap:4px;padding:7px 10px;font:700 10px/1.2 ui-monospace,monospace;letter-spacing:.06em;color:var(--dim)"><span>SLICE</span><span>WINS</span><span>WIN %</span><span>TOP 3</span>'+(roiOn()?'<span>ROI</span>':'')+'</div>'
   +out.map(function(o,i){var s=o[1];
      return'<div style="display:grid;grid-template-columns:'+COLS()+';gap:4px;padding:8px 10px;border-top:1px solid var(--line);font:600 13px/1.25 ui-monospace,monospace;color:var(--chalk)'+(i==bi?';background:rgba(255,255,255,.05)':'')+'">'
       +'<span style="font-family:-apple-system,sans-serif">'+(i==bi?'<span data-emo>⭐ </span>':'')+E(o[0])+'</span>'
       +'<span>'+s.w+'/'+s.n+'</span><span style="color:'+(i==bi?'var(--top)':'var(--chalk)')+'">'+pc(s.w,s.n)+'</span><span>'+pc(s.t3,s.n)+'</span>'+(roiOn()?'<span>'+roiTxt(s.roi,s.n)+'</span>':'')+'</div>'}).join("")
   +'</div>'}

/* ---------- slice definitions ---------- */
function between(a,b,k){return function(x){var p=x[k||"price"];return p!=null&&p>a&&p<=b}}
var PRICE=[["$2.00 or less",between(0,2)],["$2.01–$2.50",between(2,2.5)],["$2.51–$3.00",between(2.5,3)],["$3.01–$4.00",between(3,4)],["$4.01–$6.00",between(4,6)],["Over $6",between(6,999)]];

/* ---------- OVERALL % hero (15 Dec 2026 08:26, Gavin: "Put in an overall % to make it look good!!") ----------
   The big number = races where Tiger had the WINNER on the card: the TOP won or the GEM won.
   TOP and GEM are never the same horse, so the two win counts simply add up.
   Under it: races where the TOP or GEM ran top 3, and the ROI of every bet on the card
   (TOP to win + GEM to win at $4–$21, level $1, card prices) so the headline stays honest. */
function hero(L){var n=L.length,t=0,g=0,t3=0,bets=0,back=0;
  L.forEach(function(x){if(x.res=="W"){t++;back+=x.price||0}
    if(x.gem_res=="W")g++;if(x.res!="L"||x.gem_res=="W"||x.gem_res=="P")t3++;bets++;
    if(x.gem_res&&x.gem_win>4&&x.gem_win<=21){bets++;if(x.gem_res=="W")back+=x.gem_win}});
  var roi=bets?(back-bets)/bets:0;
  return'<div class="lg" data-hero style="padding:16px 14px;margin-bottom:8px;text-align:center;border:1px solid var(--neon);background:rgba(var(--neonr),.08)">'
   +'<div class="tag" style="letter-spacing:.14em">🏆 WINNER ON THE CARD</div>'
   +'<div class="hn" style="font-size:54px;line-height:1;margin:6px 0 4px;color:var(--neon)">'+pc(t+g,n)+'</div>'
   +'<div style="font-size:13px;color:var(--chalk)">TOP or GEM won <b>'+(t+g)+'</b> of '+n+' races <span style="color:var(--dim)">(TOP '+t+' · GEM '+g+')</span></div>'
   +'<div style="display:flex;justify-content:center;gap:16px;margin-top:8px;font:600 12px/1.3 ui-monospace,monospace;color:var(--dim)">'
   +'<span>TOP 3: <b style="color:var(--chalk)">'+pc(t3,n)+'</b></span>'+(roiOn()?'<span>ALL BETS ROI: '+roiTxt(roi,bets)+'</span>':'')+'</div></div>'}

/* ---------- draw the tab ---------- */
function draw(){var b=$("#lb");if(!b)return;var L=LOG.races;
  if(!L.length){b.innerHTML='<p style="color:var(--dim)">No settled races in the log yet.</p>';return}
  var days=L.map(function(x){return x.date}).filter(function(v,i,a){return a.indexOf(v)==i}).sort();
  // tile: headline = win % (place tile: placed %, since a place bet is landed by W or P)
  var tile=function(l,s,sub,plc){return'<div class="lg" style="padding:10px 12px"><div class="tag">'+l+'</div><div class="hn" style="font-size:19px;margin-top:3px">'+(plc?pc(s.t3,s.n):pc(s.w,s.n))+(roiOn()?' <span style="font-size:13px">'+roiTxt(s.roi,s.n)+'</span>':'')+'</div><div style="color:var(--dim);font-size:11px;margin-top:2px">'+(plc?s.t3+' placed from '+s.n:s.w+' wins from '+s.n)+(sub?' · '+sub:'')+'</div></div>'};
  var top=stat(L,"top"),gw=stat(L,"gw"),gb=stat(L.filter(between(4,21,"gem_win")),"gw"),gp=stat(L,"gp");
  b.innerHTML=
    '<div class="sec" style="margin-top:4px">Tiger log</div>'
   +'<div style="color:var(--dim);font-size:12px;margin:-4px 0 8px">'+L.length+' settled races · '+days.length+' cards ('+days[0]+' to '+days[days.length-1]+') · card prices · updated '+E(LOG.updated||"")+'</div>'
   +hero(L)
   +'<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px">'
   +tile("🎯 TOP · win",top)+tile("💎 GEM · win $4–$21",gb,"the GEM bet")+tile("💎 GEM · win, any price",gw)+tile("💎 GEM · place",gp,"old bet",1)+'</div>'
   +table("TOP by price","Where the win % sits by the TOP's card price.","top",PRICE)
   +table("TOP by the system's own rank","Rank = where Tiger's ratings (before the price) put the TOP horse.","top",[
      ["System #1",function(x){return x.mrank==1}],["System #2",function(x){return x.mrank==2}],["System #3",function(x){return x.mrank==3}],["System #4 or lower",function(x){return x.mrank>=4}]])
   +table("TOP: system #1 v the price","Best % so far: Tiger's #1 that is also $2.50 or shorter.","top",[
      ["System #1 · $2.50 or less",function(x){return x.mrank==1&&x.price<=2.5}],["System #1 · $2.51–$4",function(x){return x.mrank==1&&x.price>2.5&&x.price<=4}],
      ["System #1 · over $4",function(x){return x.mrank==1&&x.price>4}],["Not #1 · $2.50 or less",function(x){return x.mrank>=2&&x.price<=2.5}],["Not #1 · over $2.50",function(x){return x.mrank>=2&&x.price>2.5}]])
   +table("TOP by market move","Opening price v card price (5% or more).","top",[["🟢 Firmed",function(x){return x.move=="firm"}],["Steady",function(x){return x.move=="same"}],["🔴 Drifted",function(x){return x.move=="drift"}]])
   +table("TOP by meeting","","top",[["Metro",function(x){return x.metro==1}],["Country / provincial",function(x){return x.metro==0}]])
   +table("TOP by going","","top",[["Good",function(x){return x.band=="Good"}],["Soft",function(x){return x.band=="Soft"}],["Heavy",function(x){return x.band=="Heavy"}]].filter(function(d){return L.some(d[1])}))
   +table("TOP by field size","Runners on the card's speed map.","top",[["8 or fewer",function(x){return x.field&&x.field<=8}],["9 to 11",function(x){return x.field>=9&&x.field<=11}],["12 or more",function(x){return x.field>=12}]])
   +table("TOP by 🧠 edge tag","🧠 = system rated the TOP well above its price.","top",[["🧠 tagged",function(x){return x.brain==1}],["No tag",function(x){return x.brain==0}]])
   +table("GEM to win, by price","The GEM is bet to WIN from 15 Dec, only at $4–$21.","gw",[
      ["$4.00 or less",between(0,4,"gem_win")],["$4.01–$6",between(4,6,"gem_win")],["$6.01–$10",between(6,10,"gem_win")],
      ["$10.01–$21",between(10,21,"gem_win")],["Over $21",between(21,9999,"gem_win")]])
   +table("GEM to win, by form points","Points out of 12 from the GEM's own form algorithm.","gw",[["0–5 points",function(x){return x.gem_pts!=null&&x.gem_pts<=5}],["6–7 points",function(x){return x.gem_pts==6||x.gem_pts==7}],["8–12 points",function(x){return x.gem_pts>=8}]])
   +table("TOP by card day","","top",days.map(function(d){return[d,function(x){return x.date==d}]}))
   +'<div style="color:var(--dim);font-size:11px;margin:10px 0 4px">⭐ = best win % in that table (10+ bets). Small samples move a lot — a slice needs 100+ bets before it means much.</div>'
   +'<button id="roiSw" style="margin:6px 0 10px;padding:6px 12px;border-radius:99px;border:1px solid var(--line);background:none;color:var(--dim);font:700 11px/1 ui-monospace,monospace;letter-spacing:.08em">🔒 ROI '+(roiOn()?'SHOWN':'HIDDEN')+' · THIS PHONE</button>'}

/* ---------- load tiger_log.json (no-store, so a new settle shows straight away) ---------- */
// 🔒 ROI switch: show/hide ROI on this phone only, then redraw
document.addEventListener("click",function(e){if(!e.target.closest("#roiSw"))return;
  try{localStorage.setItem("dwRoi",roiOn()?"0":"1")}catch(x){}if(LOG)draw()});
window.tigerLog=function(){var b=$("#lb");if(!b||busy)return;
  if(LOG)draw();else b.innerHTML='<p style="color:var(--dim)">Loading the Tiger log…</p>';
  busy=true;fetch("tiger_log.json?t="+Date.now(),{cache:"no-store"}).then(function(r){return r.json()})
   .then(function(j){LOG=j;LOG.races=LOG.races||[];draw()})
   .catch(function(){if(!LOG)b.innerHTML='<p style="color:var(--red)">Couldn’t load the Tiger log. Pull down to refresh, or try again in a minute.</p>'})
   .then(function(){busy=false})};
})();
