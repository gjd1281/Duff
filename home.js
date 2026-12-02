/* =====================================================================
   DUFFS WAY — home.js  (Home tab + bets, 2 Dec 2026)
   WHAT: adds a HOME tab that opens first and shows, on one screen:
     1. Going alerts   — any meeting with meeting.alert in data.json
     2. Next to jump   — every carded race across all meetings in time order,
                         with a live countdown (red under 10 min), the TOP and
                         GEM with live price and FIRMED/DRIFTED move, and a
                         "multi" tag when the race is a leg of one of your bets
     3. My multis      — the card multis THIS phone has a stake on ("dwM",
                         set in the multi card's "I'm on it" box): legs ✅ / ❌ / ⏳,
                         next leg time, stake → return
     4. Today          — TOP wins, GEM places (+ 🏆 GEMs that won), staked v back and profit
   It also:
     - fills W/P/L from race.res / race.gem.res in data.json (written at settle)
       when you haven't tapped one yourself — your own tap always wins
     - saves the $ stake boxes on each pick (localStorage "dwS")
     - saves how each GEM was backed — Place / E-W / Win switch (localStorage "dwG",
       2 Dec 14:15) — so a GEM winner pays the win price when it was backed to win
   WHY: the card is one meeting at a time; on a five-meeting day the next race
        is usually at a different track. This puts "what's next and how am I
        going" on the first screen without changing the Racing tab.
   NEEDS (from app.js, loaded first): D, R, S, mi, vw, $, E, num, sv, chips,
        cond, racing, strike. app.js calls homeInit() once data.json loads.
   TIMES: race.time is AEST text ("1:20pm") and is read with the phone's own
        clock, so countdowns are right on a phone set to Brisbane time.
   ===================================================================== */
(function(){

/* ---------- helpers ---------- */
// "1:20pm" -> today's Date at that time (phone clock)
function when(t){var m=/^(\d{1,2}):(\d{2})\s*([ap]m)$/i.exec(String(t||"").trim());if(!m)return null;
  var h=+m[1]%12+(m[3].toLowerCase()=="pm"?12:0),d=new Date();d.setHours(h,+m[2],0,0);return d}
// minutes -> "24 min" / "1h 9m"
function left(ms){var m=Math.round(ms/60000);if(m<=0)return"jumping";return m<60?m+" min":Math.floor(m/60)+"h "+(m%60)+"m"}
// place price out of "$5.00 / pl $2.30"
function plc(p){var m=/pl \$([\d.]+)/.exec(String(p||""));return m?+m[1]:0}
// win price = the first $ figure ("$5.00 / pl $2.30" -> 5, "$7" win-only GEM -> 7)
function wpr(p){var m=/\$([\d.]+)/.exec(String(p||""));return m?+m[1]:0}
// first price-move flag on a TOP (🟢 FIRMED / 🔴 DRIFTED)
function mv(r){var f=(r.flags||[]).filter(function(x){return /FIRMED|DRIFTED/.test(x)})[0];
  return f?(/FIRMED/.test(f)?'<span style="color:var(--neon)">firmed</span>':'<span style="color:var(--red)">drifted</span>'):""}
function all(){var out=[];(D.racing.meetings||[]).forEach(function(m,i){(m.races||[]).forEach(function(r){if(!r.alt)out.push({m:m,i:i,r:r,t:when(r.time)})})});
  return out.sort(function(a,b){return(a.t||0)-(b.t||0)})}
function find(track,no){var hit=null;(D.racing.meetings||[]).forEach(function(m){if(m.track==track)(m.races||[]).forEach(function(r){if(r.no==no&&!r.alt)hit={m:m,r:r}})});return hit}
// a TOP leg's state from your W/P/L tap (or the settle result): W = won, P/L = lost
function legState(h){if(!h)return"?";var v=R[h.m.id+"-"+h.r.no];return v=="W"?"W":(v=="P"||v=="L")?"L":"?"}
var ICON={W:"✅",L:"❌","?":"⏳"};

/* ---------- results from data.json (settle writes race.res / race.gem.res) ---------- */
// A = ids whose W/P/L came from the settle, not a tap ("dwA"). A settle result keeps
// following data.json (so a corrected settle replaces it); once you tap, it's yours.
var A={};try{A=JSON.parse(localStorage.getItem("dwA")||"{}")}catch(e){A={}}
function svA(){try{localStorage.setItem("dwA",JSON.stringify(A))}catch(e){}}
function autofill(){var n=0;function put(id,v){if(v&&(!R[id]||A[id])&&R[id]!=v){R[id]=v;A[id]=1;n++}}
  (D.racing.meetings||[]).forEach(function(m){(m.races||[]).forEach(function(r){
  put(m.id+"-"+r.no,r.res);if(r.gem)put(m.id+"-"+r.no+"-g",r.gem.res)})});
  if(n){sv();svA()}return n}
// your own W/P/L tap takes the race off the settle list (runs alongside app.js's tap handler)
document.addEventListener("click",function(e){var b=e.target.closest(".res button");if(!b)return;var id=b.parentNode.dataset.id;if(A[id]){delete A[id];svA()}});

/* ---------- my multis: private to each phone ----------
   dwM = {"<card day>|<meeting id or combined>": stake}. Keyed by card day so yesterday's
   stake never sits on today's multi. Bets are NOT in data.json — everyone sees only their own. */
var M={};try{M=JSON.parse(localStorage.getItem("dwM")||"{}")}catch(e){M={}}
function day(){return String(D.meta.generated||"").slice(0,10)}
window.myStake=function(mid){return M[day()+"|"+mid]||""};
function mine(){var out=[];
  (D.racing.meetings||[]).forEach(function(m){var mu=m.multi,s=M[day()+"|"+m.id];if(mu&&mu.legs&&s)out.push({name:m.track+" multi",stake:s,odds:num(mu.odds),legs:mu.legs.map(function(l){return{track:m.track,no:l.no}})})});
  var c=D.racing.combined,cs=M[day()+"|combined"];if(c&&c.legs&&cs)out.push({name:"Combined multi",stake:cs,odds:num(c.odds),legs:c.legs.map(function(l){return{track:l.track,no:l.no}})});
  return out}
document.addEventListener("input",function(e){var i=e.target;if(!i.classList||!i.classList.contains("mstk"))return;
  var v=parseFloat(i.value),k=day()+"|"+i.dataset.mid;if(v>0)M[k]=v;else delete M[k];
  try{localStorage.setItem("dwM",JSON.stringify(M))}catch(x){}});

/* ---------- money: singles from the stake boxes, multis from this phone's dwM ---------- */
function money(){var st=0,back=0,open=0,k,ix={};
  (D.racing.meetings||[]).forEach(function(m){(m.races||[]).forEach(function(r){ix[m.id+"-"+r.no]={p:num(r.price),g:0};if(r.gem)ix[m.id+"-"+r.no+"-g"]={p:plc(r.gem.price),w:wpr(r.gem.price),g:1}})});
  for(k in S){var s=+S[k]||0,x=ix[k];if(!s||!x)continue;var v=R[k];
    if(!x.g){st+=s;if(!v)open+=s;else if(v=="W")back+=s*x.p;continue}   // TOP is a WIN bet
    // GEM: backed the way its BET switch says (G, from app.js). Default Place.
    //   P place  — W or P pays the place price
    //   W win    — only W pays, at the win price
    //   E e-w    — stake on win + same stake on place (outlay is double the box)
    var t=G[k]||"P",out=t=="E"?2*s:s;st+=out;if(!v){open+=out;continue}
    if(t!="P"&&v=="W")back+=s*x.w;
    if(t!="W"&&(v=="W"||v=="P"))back+=s*x.p}
  mine().forEach(function(b){var s=+b.stake||0;st+=s;var ls=b.legs.map(function(l){return legState(find(l.track,l.no))});
    if(ls.indexOf("L")>-1)return;if(ls.indexOf("?")>-1){open+=s;return}back+=s*(+b.odds||0)});
  return{st:st,back:back,open:open}}

/* ---------- HOME render ---------- */
function home(){var h=$("#hb");if(!h)return;var now=Date.now(),L=all(),legs={};
  mine().forEach(function(b){b.legs.forEach(function(l){legs[l.track+"|"+l.no]=1})});
  // 1. alerts
  var al=(D.racing.meetings||[]).filter(function(m){return m.alert}).map(function(m){return'<div class="bn" style="margin-bottom:8px">⚠️ '+E(m.track)+': '+E(m.alert)+'</div>'}).join("");
  // 2. next to jump (anything jumped in the last 2 min still shows as "jumping")
  var nx=L.filter(function(x){return x.t&&x.t-now>-120000}).slice(0,8);
  var nj=nx.map(function(x){var r=x.r,ms=x.t-now,red=ms<600000,g=r.gem;
    return'<article class="card hgo" data-i="'+x.i+'" data-no="'+r.no+'" style="padding:10px 13px;cursor:pointer">'
    +'<div style="display:flex;justify-content:space-between"><span class="meet">'+E(x.m.track)+' R'+r.no+' · '+E(r.time)+'</span>'
    +'<span class="pr" style="color:'+(red?'var(--red)':'var(--dim)')+'">'+left(ms)+'</span></div>'
    +'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-top:4px"><span class="hn" style="font-size:17px">'+E(r.horse)+'</span>'
    +'<span class="pr">'+E(r.price)+' '+mv(r)+'</span></div>'
    +(g?'<div class="sub" style="margin-top:2px"><span class="tag">💎 GEM</span><span style="font-size:13px">'+E(g.horse)+'</span><span class="pr" style="font-size:12px">pl $'+plc(g.price).toFixed(2)+'</span></div>':'')
    +(legs[x.m.track+"|"+r.no]?'<div class="sub"><span class="tag" style="color:var(--bulb)">💰 in your multi</span></div>':'')
    +'</article>'}).join("")||'<p style="color:var(--dim);font-size:13px">No more races on this card today.</p>';
  // 3. my multis
  var mb=mine().map(function(b){var hs=b.legs.map(function(l){return find(l.track,l.no)}),ls=hs.map(legState),
    won=ls.filter(function(s){return s=="W"}).length,dead=ls.indexOf("L")>-1,done=!dead&&ls.indexOf("?")<0,
    nxt=hs.filter(function(h,j){return ls[j]=="?"&&h&&when(h.r.time)}).sort(function(a,b){return when(a.r.time)-when(b.r.time)})[0];  // earliest unsettled leg by jump time, not list order
    var state=dead?'<span style="color:var(--red)">LOST</span>':done?'<span style="color:var(--neon)">WON</span>':(nxt?'next '+E(nxt.r.time):'live');
    return'<article class="card" style="padding:10px 13px"><div style="display:flex;justify-content:space-between"><span class="meet">'+E(b.name)+' · $'+(+b.odds).toFixed(2)+'</span><span class="pr">'+state+'</span></div>'
    +hs.map(function(h,j){return'<div class="sub" style="margin-top:3px"><span>'+ICON[ls[j]]+'</span><span class="tag">'+(h?E(h.m.track)+' R'+h.r.no:'?')+'</span><span style="font-size:13px">'+(h?E(h.r.horse):'not on card')+'</span></div>'}).join("")
    +'<div class="sub" style="margin-top:5px"><span class="pr">$'+(+b.stake).toFixed(2)+' → $'+(b.stake*b.odds).toFixed(2)+'</span><span class="tag">'+won+' of '+hs.length+' legs won</span></div></article>'}).join("")
    ||'<p style="color:var(--dim);font-size:13px">No multis yet. On the Racing tab, put your stake in the \u201cI\u2019m on it\u201d box under a meeting\u2019s multi (or the combined) and it shows here. Only you see it.</p>';
  // 4. today's tally (from your taps / settle results)
  var tw=0,tn=0,gp=0,gn=0,gw=0;L.forEach(function(x){var a=R[x.m.id+"-"+x.r.no],b=R[x.m.id+"-"+x.r.no+"-g"];if(a){tn++;if(a=="W")tw++}if(b){gn++;if(b!="L")gp++;if(b=="W")gw++}});
  var $m=money(),pl=$m.back-($m.st-$m.open);
  var tile=function(l,v){return'<div class="lg" style="padding:10px 12px"><div class="tag">'+l+'</div><div class="hn" style="font-size:20px;margin-top:3px">'+v+'</div></div>'};
  h.innerHTML=al
    +'<div class="sec" style="margin-top:4px">Next to jump</div>'+nj
    +'<div class="sec">My multis</div>'+mb
    +'<div class="sec">Today</div><div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px">'
    +tile("TOPs won",tw+" / "+tn)+tile("GEMs placed",gp+" / "+gn+(gw?'<span style="display:block;font-size:12px;color:var(--neon);margin-top:2px">\uD83C\uDFC6 '+gw+' won</span>':''))
    +tile("Staked · back","$"+$m.st.toFixed(0)+" · $"+$m.back.toFixed(2))
    +tile("Profit (settled)",'<span style="color:'+(pl>=0?'var(--neon)':'var(--red)')+'">'+(pl>=0?"+":"−")+"$"+Math.abs(pl).toFixed(2)+'</span>')+'</div>'
    +'<p style="color:var(--dim);font-size:11px;margin-top:8px">Bets still running: $'+$m.open.toFixed(2)+'. Stakes and taps are saved on this phone only.</p>'}

/* ---------- mode switch: Home / Racing / NRL (replaces app.js's two-way switch) ---------- */
function mode(k){[["#mH","H"],["#mR","R"],["#mN","N"]].forEach(function(p){var b=$(p[0]);if(b)b.setAttribute("aria-selected",p[1]==k)});
  $("#pH").hidden=k!="H";$("#pR").hidden=k!="R";$("#pN").hidden=k!="N";$("#sb").hidden=k!="R";if(k=="H")home();scrollTo(0,0)}
["H","R","N"].forEach(function(k){var b=$("#m"+k);if(b)b.onclick=function(){mode(k)}});

// tap a next-to-jump card -> that meeting on the Racing tab, scrolled to the race
document.addEventListener("click",function(e){var c=e.target.closest(".hgo");if(!c)return;
  mi=+c.dataset.i;vw="card";document.querySelectorAll(".tabs button").forEach(function(x){x.setAttribute("aria-selected",x.dataset.v=="card")});
  chips();cond();racing();mode("R");
  var m=D.racing.meetings[mi],t=document.querySelector('.res[data-id="'+m.id+'-'+c.dataset.no+'"]');
  // scroll so the whole race card sits below the sticky header (Tester 2 Dec: it hid under it)
  if(t){var card=t.closest(".card"),hd=document.querySelector("header"),off=hd?hd.getBoundingClientRect().bottom:0;
    window.scrollTo(0,card.getBoundingClientRect().top+window.pageYOffset-Math.max(off,0)-10)}});

// stake boxes on the Racing tab: save as you type, refresh the tally
document.addEventListener("input",function(e){var i=e.target;if(!i.classList||!i.classList.contains("stk"))return;
  var v=parseFloat(i.value);if(v>0)S[i.dataset.id]=v;else delete S[i.dataset.id];
  try{localStorage.setItem("dwS",JSON.stringify(S))}catch(x){}});

// GEM BET switch (Place / E-W / Win) on the Racing tab: save on this phone, redraw the switch
document.addEventListener("click",function(e){var b=e.target.closest(".gbt button");if(!b)return;
  var w=b.parentNode,id=w.dataset.id,t=b.dataset.t;if(t=="P")delete G[id];else G[id]=t;
  try{localStorage.setItem("dwG",JSON.stringify(G))}catch(x){}
  w.querySelectorAll("button").forEach(function(x){x.setAttribute("aria-pressed",x==b)});
  var n=w.querySelector(".gnote");if(t=="E"&&!n){n=document.createElement("span");n.className="gnote";n.textContent="stake each way";w.appendChild(n)}else if(t!="E"&&n)n.remove()});

/* ---------- start-up (called by app.js after data.json loads) ---------- */
/* ---------- new card day: archive yesterday's taps ----------
   W/P/L ids are "<meeting>-<race>" (e.g. san-3), so a tap from an earlier Sandown card
   would land on today's san-3. The first time a new card date loads, any saved tap on
   today's ids is moved to "<old day>|<id>" — still counted in the strike rate, but off
   today's card, multis and tally. Stakes for those ids are cleared the same way. */
function newDay(){var day=String(D.meta.generated||"").slice(0,10),was="";try{was=localStorage.getItem("dwDay")||""}catch(e){}
  if(!day||was==day)return 0;var n=0,tag=(was||"before")+"|";
  (D.racing.meetings||[]).forEach(function(m){(m.races||[]).forEach(function(r){[m.id+"-"+r.no,m.id+"-"+r.no+"-g"].forEach(function(id){
    if(R[id]){R[tag+id]=R[id];delete R[id];n++}if(S[id])delete S[id];if(G[id])delete G[id];if(A[id])delete A[id]})})});
  try{localStorage.setItem("dwDay",day);localStorage.setItem("dwS",JSON.stringify(S));localStorage.setItem("dwG",JSON.stringify(G))}catch(e){}sv();svA();return n}
window.homeInit=function(){var moved=newDay();if(autofill()||moved){racing();strike()}mode("H");
  setInterval(function(){if(!$("#pH").hidden)home()},30000)};   // countdowns tick every 30 s
window.homeRender=home;

/* ---------- self-update (2 Dec) ----------
   A Home Screen web app on iPhone keeps the old page open instead of reloading it, so a new
   version never showed up (Gavin 13:15). Now: whenever the app comes back to the front, and
   every 5 minutes while open, it reads version.json (18 bytes, never cached) — a new APP
   version reloads the app. For a new CARD, PRICES or RESULTS it asks GitHub only for
   data.json's headers (a HEAD request, a few hundred bytes) and reloads if its ETag /
   Last-Modified has changed since this page loaded.
   WHY HEAD (2 Dec 14:46, Gavin on mobile data): the old check downloaded the whole data.json
   (~72 KB) every 5 minutes just to compare meta.generated. Any push of data.json — card,
   price patch, going patch, speed map, results — now triggers the reload, no stamp needed.
   It won't reload while you're typing a stake. Reload goes to a NEW address (?v=…), which
   forces iOS to fetch fresh files.
   RULE: bump APP_V here, "v" in version.json and the ?v= tags in index.html together. */
var APP_V="20261202h",DTAG=null;
function tag(){return fetch("data.json?t="+Date.now(),{method:"HEAD",cache:"no-store"}).then(function(r){
  return r.ok?(r.headers.get("ETag")||r.headers.get("Last-Modified")||""):null}).catch(function(){return null})}
tag().then(function(t){DTAG=t});                                 // baseline = the data.json this page loaded
function check(){if(document.hidden)return;var a=document.activeElement;if(a&&a.tagName=="INPUT")return;
  fetch("version.json?t="+Date.now(),{cache:"no-store"}).then(function(r){return r.ok?r.json():null}).then(function(v){
    if(!v)return;
    if(v.v!=APP_V){location.replace(location.pathname+"?v="+v.v);return}
    tag().then(function(t){if(t&&DTAG&&t!=DTAG)location.replace(location.pathname+"?v="+v.v+"&c="+Date.now());else if(t&&!DTAG)DTAG=t})
  }).catch(function(){})}
document.addEventListener("visibilitychange",function(){if(!document.hidden)check()});
setInterval(check,300000);
})();
