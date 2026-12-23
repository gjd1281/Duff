/* =====================================================================
   DUFFS WAY — app.js  (TIGER V21 card layout, 22 Nov 2026)
   WHAT: renders data.json into the racing card (and the NRL view).
   WHY THIS VERSION:
     - ONE CARD PER RACE: the TOP pick and the GEM pick sit on the same card,
       each with its own W/P/L buttons. Multis sit at the foot of each meeting.
     - VALUE IS OFF THE CARD: no VALUE tab, no VALUE lines. When the TOP pick
       also clears the 1.25 edge test it carries a small "EDGE" tag instead.
     - DAY / NIGHT toggle (top right), remembered on this phone.
     - BACKWARD COMPATIBLE: an old-format data.json (separate "<id>-gem",
       "<id>-multi", "all-multi" blocks and alt VALUE lines) is folded into
       the new layout on load, so nothing breaks before the new data.json ships.
   2 Dec 2026: 🏆 WON badge on a TOP or GEM marked W; GEM BET switch; 🗺 speed map per race.
   NEW data.json KEYS (all optional):
     race.gem  = {horse, price, why, fc}      GEM pick for that race
     race.map  = [[no,"Name",AES,AFS(,"em")]] speed map, fastest away first
     race.jk / race.bar, race.gem.jk / .bar   jockey + barrier (Sportsbet), shown 🏇 Name · B6
     race.silk / race.silkc (and on race.gem) jockey silk 64x64 PNG link + colours in words
                                              (Ladbrokes Affiliate API via tiger/add_silks.py, 3 Dec)
     race.ff / race.fl (and on race.gem)     form figures; [open, latest, time] price move
     race.out = {st, t, pl:[[pos,no,name,win,place]]}   result (tiger/settle_results.py)
     race.stake = true                        TOP also cleared the edge test
     meeting.multi = {legs:[{no,horse,price}], odds}
     racing.combined = {legs:[{track,no,horse,price}], odds}
   ===================================================================== */
var D={meta:{engine:"TIGER v12",generated:"",label:"data.json not loaded",sample:true},racing:{meetings:[]},nrl:{games:[],multis:[]}},mi=0,vw="card",R={},S={},G={};  /* S = $ stakes per pick id (2 Dec), saved as "dwS"; G = how each GEM was backed, "P" place (default) / "E" each-way / "W" win, saved as "dwG" (2 Dec 14:15) */
var $=function(s){return document.querySelector(s)};
var E=function(s){return String(s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})};
/* ---- GEM = WIN BET (15 Dec 2026, Gavin 07:51 "Apply all") ----
   From the 15 Dec card every GEM carries gem.bet in data.json: "W" = back it to WIN
   (its price is $4.01–$21), "-" = no bet (price outside $4–$21). Cards from before
   15 Dec have no gem.bet, so they keep the old default (place bet).
   WHY: repo cards 2–13 Dec, 231 races at card prices — GEM to place −13%, GEM to win +6%,
   GEM to win at $4–$21 +22% (3 of 4 days ahead), GEMs over $21 won 0 from 24.
   gbet(id)  -> the card's gem.bet for a GEM id "<meeting>-<race>-g" ("" if none)
   gt(id)    -> how this GEM is backed: the phone's own BET switch choice (dwG) first,
                otherwise the card's default (W on a gem.bet card, P on an old card)
   glab(id)  -> the label beside 💎 GEM
   gwin()    -> true when today's card is a GEM-to-WIN card (any race has gem.bet);
                home.js then counts a GEM as ✅ only when it WINS, not when it places. */
function gbet(id){var p=String(id).split("-"),r=null;(D.racing.meetings||[]).forEach(function(m){if(m.id==p[0])(m.races||[]).forEach(function(x){if(String(x.no)==p[1])r=x})});return r&&r.gem&&r.gem.bet||""}
function gt(id){return G[id]||(gbet(id)?"W":"P")}
function glab(id){if(!G[id]&&gbet(id)=="-")return"no bet \u00b7 $4\u2013$21 only";return{W:"win bet",E:"each-way",P:"place bet"}[gt(id)]}
function gwin(){return(D.racing.meetings||[]).some(function(m){return(m.races||[]).some(function(r){return r.gem&&r.gem.bet})})}
function ld(){try{R=JSON.parse(localStorage.getItem("dw")||"{}")}catch(e){R={}}try{S=JSON.parse(localStorage.getItem("dwS")||"{}")}catch(e){S={}}try{G=JSON.parse(localStorage.getItem("dwG")||"{}")}catch(e){G={}}}
function sv(){try{localStorage.setItem("dw",JSON.stringify(R))}catch(e){}}
function wet(m){var c=(m.condition||"").toLowerCase();return c.indexOf("soft")>-1||c.indexOf("heavy")>-1}
function adj(r,m){if(!wet(m))return{g:r.gd,d:0};var d=r.pace=="on"?.3:r.pace=="back"?-.3:0;return{g:Math.round((r.gd+d)*100)/100,d:d}}
/* rate(): v16 has no 7.70 win floor. Colour class keys off the edge filter (r.value),
   not the suspended floor. Banker 8.50+ / High 8.20+ kept per the 3 Sep flag-gate fix.
   NOTE: slat() only uses v.c — v.t and v.e are not rendered anywhere. */
function rate(g,o,r){if(o=="ROUGHIE")return{t:"EACH-WAY",e:"\uD83D\uDC34",c:"roughie"};if(g>=8.5)return{t:"BANKER",e:"\uD83C\uDFC6",c:"win"};if(g>=8.2)return{t:"HIGH",e:"\uD83D\uDD25",c:"win"};if(r&&r.value)return{t:"EDGE",e:"\uD83D\uDCB2",c:"win"};return{t:"NO EDGE",e:"",c:"place"}}
function tier(n){n=n||0;return n>=11?"\uD83E\uDD11\uD83E\uDD11\u26A1\u26A1\uD83D\uDCB0":n>=8?"\u26A1\uD83E\uDD11\u26A1":n>=5?"\u26A1\u26A1":n>=1?"\u26A1":""}
function num(p){return parseFloat(String(p).replace(/[^0-9.]/g,""))||0}
function rough(r){return num(r.price)>=12}
function fire(p){var n=num(p);if(!n)return"";return n<3?"\uD83D\uDD25":"\uD83D\uDD25\uD83D\uDD25"}
var FW={"\uD83C\uDF40":3,"\uD83D\uDEAA":3,"\uD83D\uDCAA":3,"\u2699":3,"\uD83C\uDFAF":3,"\uD83D\uDCC9":3,"\uD83C\uDF27":2,"\u26A1":2,"\uD83D\uDCCF":2,"\uD83E\uDDE0":1.5,"\uD83D\uDEA8":1.5,"\uD83D\uDC51":1,"\uD83D\uDC34":1,"\uD83C\uDFC6":1,"\uD83D\uDD25":1,"\u2705":1,"\u26A0":.5,"\uD83D\uDFE2":1.5,"\uD83D\uDD34":1.5};  /* 🟢 FIRMED / 🔴 DRIFTED price moves (2 Dec) */
function fw(f){var s=String(f).replace(/\uFE0F/g,"");for(var k in FW){if(s.indexOf(k)===0)return FW[k]}return 0}
function fsort(a){return(a||[]).slice().sort(function(x,y){return fw(y)-fw(x)})}
/* ---- FLAG EXPLANATIONS ---- keyed on the emoji, same match rule as fw(). Written once here, every future card gets it free. */
var FX={
"\uD83C\uDF40":"Interfered with, blocked, or lost a plate last start. The form line lies about that run.",
"\uD83D\uDEAA":"Drawn outside the rail sweet spot. Has to work early or go back and hope.",
"\uD83D\uDCAA":"First run for a new trainer. Fresh eyes on an old problem.",
"\u2699":"Blinkers, tongue tie or winkers on for the first time. Cheap fix that sometimes works.",
"\uD83C\uDFAF":"A rider above the stable's usual booking. Stables don't hand out rides for nothing.",
"\uD83D\uDCC9":"Dropping in grade off a spell or a hiding. Easier race than the form line reads.",
"\uD83C\uDF27":"Two or more wins on Soft or Heavy. Handles the wet, doesn't just cope with it.",
"\u26A1":"Quickest late splits in the race last start. Finished hard and still didn't win.",
"\uD83D\uDCCF":"Drawn inside the rail bias zone. Track shape is with it, not against it.",
"\uD83E\uDDE0":"Firming without being the obvious favourite. Someone knows something.",
"\uD83D\uDEA8":"Money is walking away, the numbers aren't. One of them is wrong.",
"\uD83D\uDC51":"The model's standout in its own race.",
"\uD83D\uDC34":"$12 or longer with a real profile behind it, not just a long price.",
"\uD83C\uDFC6":"Top of the whole card. 8.50 and above only. Rare, and it should be.",
"\uD83D\uDD25":"High confidence band, 8.20 to 8.49. Strong on the numbers, still not a lock.",
"\u2705":"Clears the bar on form and profile. No fireworks.",
"\u26A0":"Got here on one or two things. Place money, not win money.",
"\uD83D\uDFE2":"FIRMED: price has shortened 5% or more since the card was built. Money has come for it.",
"\uD83D\uDD34":"DRIFTED: price has blown out 5% or more since the card was built. Drifters have won less often for Tiger (12 of 41 to 29 Nov) than firmers (29 of 61)."};
function fx(f,r){var s=String(f).replace(/\uFE0F/g,""),w;
if(r&&r.why){for(w in r.why){if(s.indexOf(String(w).replace(/\uFE0F/g,""))===0)return r.why[w]}}
for(var k in FX){if(s.indexOf(k)===0)return FX[k]}return"No note on this flag yet."}
function chips(){var m=D.racing.meetings;$("#chips").innerHTML=m.map(function(x,i){return'<button class="chip" aria-pressed="'+(i==mi)+'" data-i="'+i+'">'+E(x.track)+'</button>'}).join("")||'<span style="color:var(--dim);font-size:13px">No meetings in data.json</span>'}
function cond(){var m=D.racing.meetings[mi];if(!m)return;if(window.strip2)strip2();$("#cT").textContent=m.track;$("#cC").textContent=m.condition;$("#cR").textContent=m.rail;
var cw=(m.direction||"clockwise")=="clockwise",o=$("#mo");o.setAttribute("keyPoints",cw?"0;1":"1;0");o.parentNode.replaceChild(o.cloneNode(true),o);$("#dir").textContent=cw?"CW":"ACW";
if(wet(m)){$("#pV").textContent="PACE LOCKED \u2014 WET";$("#pD").textContent="On-pace runners +0.30, backmarkers \u22120.30"}
else{$("#pV").textContent="PACE LOCKED \u2014 DRY";$("#pD").textContent="Raw engine scores, no pace adjustment"}}
/* =====================================================================
   RACE CARD 2.0 (3 Dec 2026, Gavin: "Apply all" after the mockups —
   "Show win price and place on gem line. Also W,P,L under top. Do exact for top and gem."
   + "Colour code when score is high or low")
   One card per race. TOP and GEM are drawn by the SAME function (pick2) so they look
   exactly alike: silk | number + name, jockey line | win price, place price, price move,
   then a score badge and their own W / P / L + $ stake row.
   - Classic layout is untouched (slat body below); the theme menu's 📐 LAYOUT switch
     picks one, saved on the phone as "dwLayout" (default "new").
   - Every hook the rest of the app listens to is kept: .res[data-id][data-price]
     buttons (W/P/L taps, Home tally), input.stk (stakes), .gbt (GEM bet switch),
     .gwon[data-gid] (🏆 WON badge), .flagbtn + #fp-<id> (Why panel), mapbox() (🗺 MAP).
   SCORE COLOURS (display only — never changes a pick):
     TOP GD (pace-adjusted, same number Classic shows): 8.50+ BANKER and 8.20+ HIGH = green
       (the app's existing bands), 7.00–8.19 MID = amber, under 7.00 LOW = red.
     GEM points out of 12 (from its why text): 8+ HIGH green, 6–7 MID amber, 5 or less LOW red.
     Colours come from the theme: --neon good, --bulb middle, --red low.
   ===================================================================== */
var LAYOUT="new";try{LAYOUT=localStorage.getItem("dwLayout")||"new"}catch(e){}
document.documentElement.classList.toggle("lay2",LAYOUT=="new");
/* score band -> [label, css var for text, rgb var for the tint] */
function band2(kind,v){
  if(kind=="top")return v>=8.5?["BANKER","--neon","--neonr"]:v>=8.2?["HIGH","--neon","--neonr"]:v>=7?["MID","--bulb","--bulbr"]:["LOW","--red","--redr"];
  return v>=8?["HIGH","--neon","--neonr"]:v>=6?["MID","--bulb","--bulbr"]:["LOW","--red","--redr"]}
function badge2(txt,b){return'<span class="sc2" style="color:var('+b[1]+');background:rgba(var('+b[2]+'),.14);border:1px solid rgba(var('+b[2]+'),.45)">'+txt+' · '+b[0]+'</span>'}
/* silk box: the Ladbrokes silk, or a saddle-cloth number square if there's no silk or it fails */
function silk2(p){var no=parseInt(p.horse,10)||"",box='<span class="nb2"'+(p.silk?' style="display:none"':'')+'>'+no+'</span>';
  if(!p.silk||String(p.silk).indexOf(SILK_HOST)!==0)return'<div class="sk2">'+box+'</div>';
  var k=p._sk="sk"+(++SKN);
  return'<div class="sk2"><img src="'+E(p.silk)+'" alt="'+E(p.silkc||'silk')+'" referrerpolicy="no-referrer" onerror="this.nextElementSibling.style.display=\'flex\';var s=document.querySelectorAll(\'.'+k+'\');for(var i=0;i<s.length;i++)s[i].style.display=\'inline\';this.remove()">'+box+'</div>'}
/* price move under the price: "backed from $19" green / "drifted from $3.10" red / nothing if steady */
function mv2(p){var f=p.fl;if(!f||!f[0]||!f[1])return"";var ch=(f[1]-f[0])/f[0];if(Math.abs(ch)<.05)return"";
  return'<div class="mv2" style="color:var('+(ch<0?'--neon':'--red')+')">'+(ch<0?'backed':'drifted')+' from $'+(+f[0]).toFixed(2)+'</div>'}
/* one pick row — used for BOTH the TOP and the GEM ("do exact for top and gem") */
function pick2(kind,p,id,price,place,score,cx){   /* cx = {m,r}: meeting + race, for the ⭐ Bet in <my app> button (bookies.js, 5 Dec 2026) */var cu=R[id]||"",isG=kind=="gem";
  return'<div class="pk2 '+(isG?'g2':'t2')+'">'
  +'<div class="ph2"><span class="lb2">'+(isG?'\uD83D\uDCB2 MARKET PICK \u00b7 '+glab(id):'\uD83D\uDC2F ENGINE PICK \u00b7 win bet')   /* 24 Dec 2026 Gavin: engine pick on top, market pick below, no GEM */+'</span>'+(score||'')+'</div>'
  +'<div class="pr2">'+silk2(p)
  +'<div class="nm2"><div class="hn2">'+E(p.horse)+'<span class="gwon" data-gid="'+id+'"'+(cu=="W"?'':' hidden')+' style="margin-left:6px;vertical-align:middle;white-space:nowrap;font:800 10px/1 ui-monospace,monospace;letter-spacing:.06em;color:var(--ink);background:var(--neon);border-radius:20px;padding:3px 7px">🏆 WON</span></div>'
  +'<div class="jk2">'+(p.jk?E(p.jk):'')+(p.bar?' · B'+p.bar:'')+(p.ff?' · form '+E(p.ff):'')+slw(p)+'</div></div>'
  +'<div class="px2"><div class="w2">'+E(price||'—')+'</div><div class="p2">'+(place?'pl $'+(+place).toFixed(2):'pl —')+'</div>'+mv2(p)+'</div></div>'
  +'<div class="res r2" data-id="'+id+'" data-price="'+E(isG?p.price:price)+'"><button data-v="W" class="'+(cu=="W"?"on":"")+'">W</button><button data-v="P" class="'+(cu=="P"?"on":"")+'">P</button><button data-v="L" class="'+(cu=="L"?"on":"")+'">L</button>'
  +'<input class="stk" inputmode="decimal" placeholder="$ stake" data-id="'+id+'" value="'+(S[id]||'')+'"></div>'
  +(isG?(function(){var t=gt(id);return'<div class="gbt" data-id="'+id+'"><span>BET</span>'+[["P","Place"],["E","E-W"],["W","Win"]].map(function(o){return'<button data-t="'+o[0]+'" aria-pressed="'+(t==o[0])+'">'+o[1]+'</button>'}).join("")+(t=="E"?'<span class="gnote">stake each way</span>':'')+'</div>'})():'')
  +(cx&&window.betBtn?window.betBtn(cx.m,cx.r,id,kind,p.horse,price):'')   /* ⭐ Bet in <my app>: copy the bet + open the app (bookies.js) */
  +'</div>'}
function slat2(r,m,lbl){var a=adj(r,m),id=m.id+"-"+r.no+(r.alt?"-a":""),g=r.gem,fl=fsort(r.flags),hf=(r.why||(g&&g.why)||fl.length)?1:0,sx=m.sigMax||15;
  var tb=badge2('GD '+a.g.toFixed(2),band2("top",a.g)),gp=g?/(\d+)\/12 points/.exec(g.why||""):null;
  var gw=g?(/\$([\d.]+)/.exec(g.price||"")||[])[1]:null,gpl=g?(/pl \$([\d.]+)/.exec(g.price||"")||[])[1]:null;
  return'<article class="card c2"><div class="rh2"><span class="rn2">'+(lbl?E(m.track)+' · ':'')+'Race <b>'+r.no+'</b></span><span class="rt2">'+E(r.time||'')+'</span></div>'
  +pick2("top",r,id,r.price,r.pl,tb,{m:m,r:r})
  +(g?pick2("gem",g,id+"-g",gw?'$'+(+gw).toFixed(2):g.price,gpl,gp?badge2(gp[1]+'/12 pts',band2("gem",+gp[1])):'',{m:m,r:r}):'')
  +'<div class="ch2">'+(hf?'<button class="flagbtn" data-t="'+id+'">🚩 WHY ▾</button>':'')
  +'<span class="tg2">'+E((r.pace||"mid").toUpperCase())+' PACE</span>'+((r.stake||r.value)?'<span class="tg2" data-emo>🧠 EDGE</span>':'')+'<span class="tg2">SIG '+(r.fc||0)+'/'+sx+'</span></div>'
  +(hf?'<div class="flagpanel" id="fp-'+id+'" hidden style="margin:8px 12px 0;padding:9px 11px;background:rgba(0,0,0,.25);border-top:1px dashed rgba(var(--cyr),.25);font:400 12.5px/1.6 -apple-system,sans-serif;color:var(--txt2)">'
    +(fl.length?'<div style="margin-bottom:6px">'+fl.slice(0,4).map(function(f){return'<span data-emo style="display:inline-block;margin:0 4px 4px 0;font:600 10px/1.4 ui-monospace,monospace;color:var(--cy);border:1px solid rgba(var(--cyr),.3);border-radius:20px;padding:2px 8px">'+E(f)+'</span>'}).join("")+'</div>':'')
    +(r.why?'<div><b style="color:var(--top)">ENGINE PICK</b> — '+E(String(r.why).replace(/^TOP:\s*/,''))+'</div>':'')+(g&&g.why?'<div style="margin-top:6px"><b style="color:var(--gem)">MARKET PICK</b> — '+E(String(g.why).replace(/^GEM \((PLACE|WIN)\)\s*/,''))+'</div>':'')   /* drop the repeated TOP: / GEM (PLACE) label */
    +'<div style="margin-top:6px;font:500 9.5px/1.45 ui-monospace,monospace;color:var(--dim)">Why these, in our words — not a promise they win.</div></div>':'')
  +outl(r)+mapbox(r,m)+'</article>'}
/* one-line meeting strip for the new layout: going chip (green Good / amber Soft / red Heavy), rail, direction, pace */
function strip2(){var m=D.racing.meetings[mi],el=document.getElementById("mstrip");if(!el||!m)return;var c=(m.condition||""),lc=c.toLowerCase(),
  b=lc.indexOf("heavy")>-1?["--red","--redr"]:lc.indexOf("soft")>-1?["--bulb","--bulbr"]:["--neon","--neonr"],gd=/^(\w+\s*\d*)/.exec(c);
  el.innerHTML='<span class="sc2" style="color:var('+b[0]+');background:rgba(var('+b[1]+'),.14);border:1px solid rgba(var('+b[1]+'),.45)">'+E(gd?gd[1]:c||'—')+'</span>'
  +(m.rail&&!/not fetched/i.test(m.rail)?'<span>Rail '+E(m.rail)+'</span>':'')
  +'<span>'+((m.direction||"clockwise")=="clockwise"?"Clockwise":"Anticlockwise")+'</span>'
  +'<span>'+(wet(m)?'Wet pace shift ON':'Dry · raw scores')+'</span>'}
function slat(r,m,lbl){if(LAYOUT=="new")return slat2(r,m,lbl);var a=adj(r,m),v=rate(a.g,rough(r)?"ROUGHIE":r.bet,r),c=v.c,id=m.id+"-"+r.no+(r.alt?"-a":""),cu=R[id]||"",fl=fsort(r.flags),hf=(r.why||fl.length>=2)?1:0,tp=fl.slice(0,3),sx=m.sigMax||15;
return'<article class="card '+c+'"><div class="row"><div class="no" style="color:var(--ink);background:var(--top);text-shadow:none;font-weight:800;box-shadow:0 0 10px rgba(var(--topr),.55);border-color:transparent">R'+r.no+'</div><div>'
+(lbl?'<div class="meet">'+E(m.track)+'</div>':'')
+'<div class="hn">'+sbig(r,34)+E(r.horse)+'<span class="gwon" data-gid="'+id+'"'+(cu=="W"?'':' hidden')+' style="margin-left:6px;vertical-align:middle;white-space:nowrap;font:800 10px/1 ui-monospace,monospace;letter-spacing:.06em;color:var(--ink);background:var(--neon);border-radius:20px;padding:3px 7px">\uD83C\uDFC6 WON</span></div><div class="sub"><span class="pr">'+E(r.price)+'</span>'+(r.time?'<span class="tag">'+E(r.time)+'</span>':'')+'<span class="tag">TAB</span>'+((r.stake||r.value)?'<span class="tag" data-emo style="color:var(--bulb);border-color:rgba(var(--bulbr),.5)">\uD83E\uDDE0 EDGE</span>':'')+'<span class="tag">'+E((r.pace||"mid").toUpperCase())+'-PACE</span></div>'
+(r.jk?'<div style="margin-top:3px">'+jkb(r)+'</div>':'')+(r.fl?'<div>'+flm(r)+'</div>':'')
+'<div class="sig"><span class="em">'+tier(r.fc)+fire(r.price)+'</span><span class="ct">SIG '+(r.fc||0)+'/'+sx+'</span></div>'
+(hf?'<div class="ftop" style="margin-top:6px;display:flex;flex-wrap:wrap;gap:4px">'+tp.map(function(f){return'<span data-emo style="font:600 10px/1.4 ui-monospace,monospace;color:var(--cy);background:rgba(var(--cyr),.07);border:1px solid rgba(var(--cyr),.3);border-radius:20px;padding:2px 8px">'+E(f)+'</span>'}).join("")+'</div>':'')
+(hf?'<div class="flagpanel" id="fp-'+id+'" hidden style="margin-top:8px;padding:9px 11px;font-size:12px;color:var(--txt2);background:rgba(0,0,0,.25);border-top:1px dashed rgba(var(--cyr),.25)">'+(r.why?'<div style="font:400 12.5px/1.65 -apple-system,sans-serif;color:var(--txt2)">'+E(r.why)+'</div>':fl.map(function(f){return'<div style="margin:0 0 8px"><b style="color:var(--cy);font:700 11px/1.5 ui-monospace,monospace">'+E(f)+'</b><br><span style="font:400 11.5px/1.55 -apple-system,sans-serif;color:var(--soft)">'+E(fx(f,r))+'</span></div>'}).join(""))+'<div style="margin-top:2px;padding-top:6px;border-top:1px solid rgba(255,255,255,.07);font:500 9.5px/1.45 ui-monospace,monospace;color:var(--dim)">Why this one, in our words \u2014 not a promise it wins.</div></div>':'')
+'</div><div class="gd"><span style="display:block;font:700 8px \'Barlow Condensed\',sans-serif;letter-spacing:.24em;color:var(--dim);margin-bottom:3px">GD SCORE</span><b style="font-size:20px" class="'+(a.d>0?"up":a.d<0?"dn":"")+'">'+a.g.toFixed(2)+'</b>'
+(hf?'<button class="flagbtn" data-t="'+id+'" style="display:block;margin-top:7px;background:var(--cy);border:0;color:var(--ink);font:800 10px/1 ui-monospace,monospace;letter-spacing:.06em;border-radius:20px;padding:7px 11px;box-shadow:0 0 12px rgba(var(--cyr),.45);cursor:pointer">\uD83D\uDEA9 FLAGS \u25BE</button>':'')
+(hf?'<div class="rundown" style="margin-top:5px;font:500 9.5px/1.3 ui-monospace,monospace;color:var(--dim);text-align:right;max-width:112px">Straight from the numbers, no hype.</div>':'')
+'</div></div>'
+'<div class="res" data-id="'+id+'" data-price="'+E(r.price)+'"><button data-v="W" class="'+(cu=="W"?"on":"")+'">W</button><button data-v="P" class="'+(cu=="P"?"on":"")+'">P</button><button data-v="L" class="'+(cu=="L"?"on":"")+'">L</button>'+'<input class="stk" inputmode="decimal" placeholder="$" data-id="'+id+'" value="'+(S[id]||'')+'" style="width:58px;background:transparent;border:1px solid var(--line);border-radius:8px;color:var(--chalk);font:600 13px ui-monospace,monospace;padding:6px 8px">'+'</div>'
+gemrow(r,m)+outl(r)+mapbox(r,m)+'</article>'}
/* ---- GEM ROW ----
   The race's GEM pick, shown inside the same card as the TOP pick.
   Own W/P/L id (<meeting>-<race>-g) so GEM results are tracked separately.
   2 Dec 14:15 (Gavin: "a gem has won but it only says place"):
     - 🏆 WON badge beside the GEM name when its result is W (tap or settle)
     - BET switch Place / E-W / Win under the stake box, so the Home tally pays
       a winner the way it was actually backed. Place is the default (the engine's
       GEM is a place bet); E-W = the stake box amount on win AND on place. */
/* ---- PICK INFO LINES (2 Dec, all from Sportsbet via tiger/add_speedmap.py) ----
   jkb(p):  "🏇 Jockey · B6 · Form 2x3168"   (p.jk, p.bar, p.ff — form figures, latest run LAST, x = spell)
   flm(p):  "📊 Opened $2.35 → $1.90 · 2:27pm"   (p.fl = [open, latest, "14:27" | "final"])
            green when it has come in 5%+ (backed), red when it has drifted 5%+, grey otherwise.
            "final" = last fixed price before the jump. */
function hm(t){var m=/^(\d{1,2}):(\d\d)$/.exec(t||"");if(!m)return t||"";var h=+m[1];return(h%12||12)+":"+m[2]+(h<12?"am":"pm")}
/* ---- SILKS (3 Dec; moved 08:46 to sit big beside the number + name) ----
   sbig(p,px): a px-square picture of p.silk placed in front of "9. Kirkstone"
               (TOP 34px, GEM 28px), the colours (p.silkc) as its alt text.
   - Only links on cdn.prod.pricekinetics.com are used (Ladbrokes' silk host), so a
     bad link in data.json can't load anything else.
   - referrerpolicy="no-referrer": the host can't see the request came from github.io.
   - Each picture gets its own key (p._sk). If it fails (host down, link pruned, no
     signal), onerror removes it and shows that pick's "· colours in words" span on
     its 🏇 jockey line (slw). Keys stop a failed GEM silk showing the TOP's words.
   - No silk on the pick (older card, no match): nothing extra, layout as before. */
var SILK_HOST="https://cdn.prod.pricekinetics.com/",SKN=0;
function sbig(p,px){
  if(!p||!p.silk||String(p.silk).indexOf(SILK_HOST)!==0)return'';
  var k=p._sk="sk"+(++SKN);
  return'<img src="'+E(p.silk)+'" width="'+px+'" height="'+px+'" alt="'+E(p.silkc||'silk')+'" referrerpolicy="no-referrer"'
    +' style="vertical-align:middle;margin:-4px 7px -2px 0;border-radius:5px;background:rgba(255,255,255,.08)"'
    +' onerror="var s=document.querySelectorAll(\'.'+k+'\');for(var i=0;i<s.length;i++)s[i].style.display=\'inline\';this.remove()">'}
/* the colours in words, shown only when that pick's picture failed (see sbig) */
function slw(p){return p._sk&&p.silkc?'<span class="'+p._sk+'" style="display:none"> · '+E(p.silkc)+'</span>':''}
function jkb(p){if(!p||!p.jk)return"";return'<span style="font:600 11px/1.3 ui-monospace,monospace;color:var(--soft)">🏇 '+E(p.jk)+(p.bar?' · B'+p.bar:'')+(p.ff?' · Form '+E(p.ff):'')+slw(p)+'</span>'}
function flm(p){var f=p&&p.fl;if(!f||!f[0]||!f[1])return"";var ch=(f[1]-f[0])/f[0],col=ch<=-.05?'var(--neon)':ch>=.05?'var(--red)':'var(--soft)';
  return'<span style="font:600 11px/1.3 ui-monospace,monospace;color:'+col+'">\uD83D\uDCCA Opened $'+(+f[0]).toFixed(2)+' \u2192 $'+(+f[1]).toFixed(2)+(ch<=-.05?' backed':ch>=.05?' drifted':'')+(f[2]?' \u00b7 '+(f[2]=="final"?"final":hm(f[2])):'')+'</span>'}
/* ---- RESULT LINE (race.out from tiger/settle_results.py): 🏁 1st 5 Royal Maximus $6.00 · 2nd 10 Savfield pl $1.30 ... ---- */
function outl(r){var o=r.out;if(!o||!o.pl||!o.pl.length)return"";var ord=["","1st","2nd","3rd","4th"];
  return'<div style="padding:0 13px 8px;font:600 11.5px/1.5 ui-monospace,monospace;color:var(--chalk)">\uD83C\uDFC1 '
  +o.pl.map(function(x){return ord[x[0]]+' '+x[1]+' '+E(x[2])+(x[0]==1&&x[3]?' $'+(+x[3]).toFixed(2):'')+(x[0]>1&&x[4]?' pl $'+(+x[4]).toFixed(2):'')}).join(' \u00b7 ')
  +' <span style="color:var(--dim)">('+E(o.st)+(o.t?' '+E(o.t):'')+')</span></div>'}
function gemrow(r,m){var g=r.gem;if(!g)return"";var id=m.id+"-"+r.no+"-g",cu=R[id]||"";
return'<div style="margin-top:10px;padding:9px 11px;border-top:1px dashed rgba(var(--gemr),.35);background:rgba(var(--gemr),.06)">'
+'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px"><div><span data-emo style="font:800 10px/1 ui-monospace,monospace;letter-spacing:.08em;color:var(--gem)">\uD83D\uDCB2 MARKET</span> '
+sbig(g,28)+'<b style="font-size:15px">'+E(g.horse)+'</b>'
+'<span class="gwon" data-gid="'+id+'"'+(cu=="W"?'':' hidden')+' style="margin-left:6px;white-space:nowrap;font:800 10px/1 ui-monospace,monospace;letter-spacing:.06em;color:var(--ink);background:var(--neon);border-radius:20px;padding:3px 7px">\uD83C\uDFC6 WON</span>'
+'</div><span class="pr">'+E(g.price)+'</span></div>'
+(g.jk?'<div style="margin-top:2px">'+jkb(g)+'</div>':'')+(g.fl?'<div>'+flm(g)+'</div>':'')
+(g.why?'<div style="margin-top:4px;font:400 11.5px/1.5 -apple-system,sans-serif;color:var(--soft)">'+E(g.why)+'</div>':'')
+'<div class="res" data-id="'+id+'" data-price="'+E(g.price)+'" style="margin-top:6px"><button data-v="W" class="'+(cu=="W"?"on":"")+'">W</button><button data-v="P" class="'+(cu=="P"?"on":"")+'">P</button><button data-v="L" class="'+(cu=="L"?"on":"")+'">L</button>'+'<input class="stk" inputmode="decimal" placeholder="$" data-id="'+id+'" value="'+(S[id]||'')+'" style="width:58px;background:transparent;border:1px solid var(--line);border-radius:8px;color:var(--chalk);font:600 13px ui-monospace,monospace;padding:6px 8px">'+'</div>'
+(function(){var t=gt(id);return'<div class="gbt" data-id="'+id+'"><span>BET</span>'+[["P","Place"],["E","E-W"],["W","Win"]].map(function(o){return'<button data-t="'+o[0]+'" aria-pressed="'+(t==o[0])+'">'+o[1]+'</button>'}).join("")+(t=="E"?'<span class="gnote">stake each way</span>':'')+'</div>'})()
+'</div>'}
/* ---- SPEED MAP (2 Dec 14:21, Gavin: "apply speed map to app") ----
   race.map = [[saddlecloth,"Name",AES,AFS(,"em")],...] from tiger/add_speedmap.py:
   R&S speed map, fastest early speed first, scratched runners removed (Sportsbet).
   AES = average early speed m/s (how fast it begins), AFS = average finishing speed.
   Bands use the ENGINE'S OWN rule (build_card.py race.pace) so the map agrees with the
   TOP's ON/MID/BACK tag: rank 1 = LEAD; rank <= max(1, n/3) = ON PACE; rank > n - n/3 =
   BACK; the rest MIDFIELD (n = field size, emergencies not counted). No-figure runners (first
   starters etc.) are listed last. TOP shown yellow 🎯, GEM purple 💎, emergencies "EM".
   Hidden behind a 🗺 MAP button so the card stays short; display only, no score change. */
function mapbox(r,m){var mp=r.map;if(!mp||!mp.length)return"";var id="mp-"+m.id+"-"+r.no;
var top=parseInt(r.horse,10),gem=r.gem?parseInt(r.gem.horse,10):-1;
var rk=mp.filter(function(x){return x[2]!=null}),n=mp.filter(function(x){return x[4]!="em"}).length,on=Math.max(1,Math.floor(n/3)),bk=n-Math.floor(n/3);  /* n = field size, as the engine counts it */
var B=[["LEAD",[]],["ON PACE",[]],["MIDFIELD",[]],["BACK",[]],["NO FIGURES",[]]];
rk.forEach(function(x,i){var k=i+1;B[k==1?0:k<=on?1:k>bk?3:2][1].push(x)});
mp.filter(function(x){return x[2]==null}).forEach(function(x){B[4][1].push(x)});
function chip(x){var t=x[0]==top,g=x[0]==gem;
  return'<span style="display:inline-block;margin:0 4px 4px 0;padding:3px 7px;border-radius:12px;font:600 11px/1.3 ui-monospace,monospace;'
  +(t?'background:var(--top);color:var(--ink)':g?'background:var(--gem);color:var(--ink)':'background:rgba(var(--cyr),.07);color:var(--txt2);border:1px solid rgba(var(--cyr),.25)')+'">'
  +(t?'\uD83C\uDFAF ':g?'\uD83D\uDC8E ':'')+x[0]+' '+E(x[1])+(x[2]!=null?' <b>'+x[2].toFixed(1)+'</b>':'')+(x[4]=="em"?' EM':'')+'</span>'}
return'<div style="padding:0 13px 10px"><button class="mapbtn" data-t="'+id+'" style="background:transparent;border:1px solid rgba(var(--cyr),.45);color:var(--cy);font:800 10px/1 ui-monospace,monospace;letter-spacing:.06em;border-radius:20px;padding:6px 10px;cursor:pointer">\uD83D\uDDFA MAP \u25BE</button>'
+'<div id="'+id+'" hidden style="margin-top:8px;padding:9px 11px;background:rgba(0,0,0,.25);border-top:1px dashed rgba(var(--cyr),.25)">'
+'<div style="font:500 10px/1.4 ui-monospace,monospace;color:var(--dim);margin-bottom:6px">R&amp;S speed map \u00b7 number = early speed m/s (higher = quicker away) \u00b7 '+n+' runners</div>'
+B.filter(function(b){return b[1].length}).map(function(b){return'<div style="margin-bottom:4px"><div style="font:800 9.5px/1 ui-monospace,monospace;letter-spacing:.1em;color:var(--cy);margin:4px 0">'+b[0]+'</div>'+b[1].map(chip).join("")+'</div>'}).join("")
+'</div></div>'}
/* ---- MULTI CARD ----
   One block at the foot of a meeting: its 3-leg multi, then the day's combined multi. */
/* mid = key for this phone's own stake on the multi ("<meeting id>" or "combined"), saved by home.js as "dwM" */
/* ---- MULTI LEG RESULTS (13 Dec 2026) ----
   WHY: Gavin 13 Dec 06:31 on the 15-leg combined multi: "None of them are marked to tell me which one
   won/lost". The multi cards only listed the legs; results showed only under Home > My multis, and only
   for multis with an "I'm on it" stake. Now every leg carries its own mark and the card title says
   whether the multi LANDED, LOST or is still RUNNING.
   HOW: a leg is a WIN bet on that race's TOP, so it reads the same result store as the race card (R,
   keyed "<meeting id>-<race no>": his tap, or the auto-filled result from data.json race.res).
   W = ✅ won · P or L = ❌ (a placed leg still loses a multi) · no result yet = ⏳.
   Meeting multis have no track on their legs, so the meeting's own track (dtrack) is used. */
function mlegState(track,no){var id=null;(D.racing.meetings||[]).forEach(function(m){if(m.track==track)(m.races||[]).forEach(function(r){if(r.no==no&&!r.alt)id=m.id+"-"+r.no})});
  var v=id&&R[id];return v=="W"?"W":(v=="P"||v=="L")?"L":"?"}
var MSYM={W:"\u2705",L:"\u274C","?":"\u23F3"};
function multicard(title,mu,showTrack,mid,dtrack){if(!mu||!mu.legs||!mu.legs.length)return"";var ms=window.myStake?myStake(mid):"";
var st=mu.legs.map(function(l){return mlegState(l.track||dtrack,l.no)}),won=st.filter(function(x){return x=="W"}).length,
  lost=st.indexOf("L")>-1,stat=lost?'<span style="color:var(--red)">\u274C LOST</span>':won==st.length?'<span style="color:var(--neon)">\u2705 LANDED</span>':'<span style="color:var(--dim)">\u23F3 '+won+' of '+st.length+' in</span>';
return'<article class="card"><div class="meet">'+E(title)+(mu.odds?' \u00b7 \u2248 '+E(mu.odds):'')+'</div>'
+'<div class="sub" style="margin-top:4px;font-weight:700">'+stat+' <span class="tag">'+won+'/'+st.length+' legs won</span></div>'
+mu.legs.map(function(l,i){var c=st[i]=="W"?"var(--neon)":st[i]=="L"?"var(--red)":"inherit";return'<div class="sub" style="margin-top:4px"><span data-emo>'+MSYM[st[i]]+'</span> <span class="tag">'+(showTrack&&l.track?E(l.track)+' ':'')+'R'+E(l.no)+'</span> <span style="color:'+c+'">'+E(l.horse)+'</span> <span class="pr">'+E(l.price)+'</span></div>'}).join("")
+(mid?'<div class="sub" style="margin-top:8px"><span class="tag">I\u2019m on it \u2014 stake</span><input class="mstk" inputmode="decimal" placeholder="$" data-mid="'+mid+'" value="'+(ms||'')+'" style="width:64px;background:transparent;border:1px solid var(--line);border-radius:8px;color:var(--chalk);font:600 13px ui-monospace,monospace;padding:6px 8px"><span class="tag">only on this phone</span></div>':'')+'</article>'}
function racing(){var b=$("#rb");
/* SHORT (2 Dec): every TOP at $2.20 or shorter, all meetings, in jump order — the only band that has made money (30 of 48 to 29 Nov) */
if(vw=="short"){var sh=[];D.racing.meetings.forEach(function(m){(m.races||[]).forEach(function(r){if(!r.alt&&num(r.price)>0&&num(r.price)<=2.2)sh.push({r:r,m:m})})});
b.innerHTML=sh.map(function(x){return slat(x.r,x.m,1)}).join("")||'<p style="color:var(--dim)">No TOPs at $2.20 or shorter on this card.</p>';strike();return}
if(vw=="rough"){var out="",any=0;D.racing.meetings.forEach(function(m){(m.races||[]).forEach(function(r){if(!r.alt&&rough(r)){out+=slat(r,m,1);any++}})});
b.innerHTML=any?out:'<p style="color:var(--dim)">No runners at $12 or longer across today\u2019s meetings.</p>';strike();return}
var m=D.racing.meetings[mi];if(!m){b.innerHTML='<p style="color:var(--dim)">No meeting data.</p>';return}
if(vw=="quick"){b.innerHTML=quick(m);strike();return}
b.innerHTML=(m.races||[]).filter(function(r){return !r.alt}).map(function(r){return slat(r,m,0)}).join("")
+multicard(m.track+" \uD83D\uDCB0 MULTI",m.multi,0,m.id,m.track)+multicard("\uD83D\uDCB0 COMBINED MULTI",D.racing.combined,1,"combined");strike()}
function nrl(){var n=D.nrl||{},g=(n.games||[]).slice().sort(function(a,b){return b.gd-a.gd}),t3={};g.slice(0,3).forEach(function(x){t3[x.home+x.away]=1});
$("#nb").innerHTML='<div class="sec" style="margin-top:2px">'+E(n.engine||"GD ALGO V1")+" \u00b7 "+E(n.round||"")+'</div>'+(g.map(function(x){var tp=t3[x.home+x.away],ph=x.pick==x.home;
return'<article class="card'+(tp?" win":"")+'"><div class="row" style="grid-template-columns:1fr auto"><div><div class="hn">'+(ph?'<span style="color:var(--bulb)">'+E(x.home)+'</span>':E(x.home))+" v "+(!ph?'<span style="color:var(--bulb)">'+E(x.away)+'</span>':E(x.away))+'</div><div class="sub"><span class="tag">'+E(x.line)+" "+E(x.odds)+'</span><span class="tag">TRY '+E(x.tryScorer)+'</span>'+(tp?'<span class="meet">TOP 3</span>':"")+'</div></div><div class="gd"><b>'+x.gd.toFixed(2)+'</b></div></div></article>'}).join("")||'<p style="color:var(--dim)">No games in data.json</p>')
+'<div class="sec">Multis</div>'+(n.multis||[]).map(function(m){return'<article class="card"><div class="row" style="grid-template-columns:1fr auto"><div><div class="hn">'+E(m.name)+'</div><div class="sub"><span class="tag">'+m.legs.map(E).join(" \u00b7 ")+'</span></div></div><div class="gd"><b>'+E(m.odds)+'</b></div></div></article>'}).join("")
+'<p style="color:var(--dim);font-size:12px">Suggested only \u2014 you finalise the multis.</p>'}
function strike(){var v=[],k;for(k in R)v.push(R[k]);var n=v.length,h=0,w=0;v.forEach(function(x){if(x!="L")h++;if(x=="W")w++});
if(!n){$("#sr").textContent="\u2014";$("#sc").textContent="No races marked";return}
$("#sr").textContent=Math.round(h/n*100)+"%";$("#sc").textContent=w+" win \u00b7 "+(h-w)+" place \u00b7 "+(n-h)+" loss of "+n}
function toast(msg,bad){var t=$("#toast");$("#toastText").textContent=msg;t.className=(bad?"bad ":"")+"show";clearTimeout(window._tt);window._tt=setTimeout(function(){t.className=""},2600)}
$("#chips").onclick=function(e){var b=e.target.closest(".chip");if(b){mi=+b.dataset.i;chips();cond();racing()}};
document.querySelector(".tabs").onclick=function(e){var b=e.target.closest("button");if(b){vw=b.dataset.v;document.querySelectorAll(".tabs button").forEach(function(x){x.setAttribute("aria-selected",x==b)});racing()}};
$("#rb").onclick=function(e){
var fb=e.target.closest(".flagbtn");
var mpb=e.target.closest(".mapbtn");   /* 🗺 MAP open / close */
if(mpb){var mpp=document.getElementById(mpb.getAttribute("data-t"));if(mpp){var mpo=mpp.hidden;mpp.hidden=!mpo;mpb.innerHTML=mpo?"\uD83D\uDDFA MAP \u25B4":"\uD83D\uDDFA MAP \u25BE"}return}
if(fb){var pnl=document.getElementById("fp-"+fb.getAttribute("data-t"));if(pnl){var was=pnl.hidden;pnl.hidden=!was;fb.innerHTML=fb.innerHTML.replace(was?"\u25BE":"\u25B4",was?"\u25B4":"\u25BE")   /* flip the arrow only, so WHY (new card) and FLAGS (classic) keep their own words */}return}
var b=e.target.closest(".res button");if(!b)return;var wrap=b.parentNode,id=wrap.dataset.id,v=b.dataset.v;
if(R[id]==v){delete R[id];b.classList.remove("on")}else{R[id]=v;wrap.querySelectorAll("button").forEach(function(x){x.classList.remove("on")});b.classList.add("on");
var pr=num(wrap.dataset.price);
if(v=="W"&&pr>=12)toast("Your shout",0);
/* 5 Dec 2026 Gavin: "remove 'don't back against me' when tab is pressed" — the L-tap toast on a
   sub-$3 pick is gone. "Your shout" on a $12+ winner stays (not asked to remove). */
}
var gw=document.querySelector('.gwon[data-gid="'+id+'"]');if(gw)gw.hidden=R[id]!="W";   /* GEM \uD83C\uDFC6 WON badge follows the tap (2 Dec) */
sv();strike()};
$("#rst").onclick=function(){R={};sv();racing();strike()};
[["#mR",1],["#mN",0]].forEach(function(p){$(p[0]).onclick=function(){$("#mR").setAttribute("aria-selected",!!p[1]);$("#mN").setAttribute("aria-selected",!p[1]);$("#pR").hidden=!p[1];$("#pN").hidden=!!p[1];$("#sb").hidden=!p[1];scrollTo(0,0)}});
fetch("data.json",{cache:"no-store"}).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(d){D=d}).catch(function(){$("#bn").hidden=false;$("#bn").textContent="data.json didn\u2019t load."}).then(function(){
$("#stamp").innerHTML=E(D.meta.engine||"TIGER v12")+"<br>"+E(D.meta.generated||"");
/* Race card 2.0 header line (3 Dec): "Thu 3 Dec · card 8:13am" under the logo, replaces the long stamp */
(function(){var g=/^(\d{4})-(\d\d)-(\d\d) (\d\d):(\d\d)/.exec(D.meta.generated||""),el=document.getElementById("sub2");if(!el||!g)return;
  var dt=new Date(+g[1],+g[2]-1,+g[3]),h=+g[4];el.textContent=["Sun","Mon","Tue","Wed","Thu","Fri","Sat"][dt.getDay()]+" "+(+g[3])+" "+["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][+g[2]-1]+" \u00b7 card "+((h%12)||12)+":"+g[5]+(h<12?"am":"pm")})();
if(D.meta.sample){$("#bn").hidden=false;$("#bn").textContent=D.meta.label||"Sample card"}
fold();ld();chips();cond();racing();nrl();strike();if(window.homeInit)homeInit()});  /* homeInit: Home tab (home.js) */
/* ---- FOLD ----
   Turns an old-format data.json (14-21 Nov style) into the one-card layout:
   "<id>-gem" blocks -> race.gem on the matching race; "<id>-multi" -> meeting.multi;
   "all-multi" -> racing.combined; alt lines whose why starts "VALUE" are dropped
   (VALUE is off the card); a TOP whose why starts "STAKE" gets race.stake. */
function fold(){var ms=D.racing.meetings||[],keep=[],by={};
ms.forEach(function(m){if(!/-gem$|-multi$|^all-multi$/.test(m.id))by[m.id]=m});
ms.forEach(function(m){var id=m.id||"";
 if(id=="all-multi"){if(!D.racing.combined)D.racing.combined={legs:(m.races||[]).map(function(x){return{track:(String(x.why).match(/\u2014 ([^(]+) \(/)||[])[1],no:x.no,horse:x.horse,price:x.price}}),odds:mo(m.races)};return}
 if(/-gem$/.test(id)){var t=by[id.replace(/-gem$/,"")];if(t)(m.races||[]).forEach(function(g){var r=(t.races||[]).filter(function(x){return x.no==g.no&&!x.alt})[0];
   if(r&&!r.gem)r.gem={horse:g.horse,price:g.price,why:String(g.why||"").replace(/^GEM:\s*/,""),fc:g.fc}});return}
 if(/-multi$/.test(id)){var t2=by[id.replace(/-multi$/,"")];if(t2&&!t2.multi)t2.multi={legs:(m.races||[]).map(function(x){return{no:x.no,horse:x.horse,price:x.price}}),odds:mo(m.races)};return}
 m.races=(m.races||[]).filter(function(r){return !(r.alt&&/^VALUE/.test(r.why||""))});
 m.races.forEach(function(r){if(/^STAKE/.test(r.why||""))r.stake=true});
 keep.push(m)});
D.racing.meetings=keep}
/* ---- QUICK VIEW (2 Dec 15:00, /app-build "make this amazing") ----
   The whole meeting on one screen: one tight row per race — race no + time, the TOP
   with its price, the GEM with its place price, and its result (✅ won / 🥈 placed /
   ❌ lost / ⏳ to run) from your taps or the auto results. Tap a row to open that
   race's full card. WHY: the full cards are long; on a 7-8 race meeting you scroll a
   lot to see where you're at. Display only — uses the same data and W/P/L taps. */
function qi(v){return v=="W"?"\u2705":v=="P"?"\uD83E\uDD48":v=="L"?"\u274C":"\u23F3"}
function quick(m){var rs=(m.races||[]).filter(function(r){return !r.alt});
  return'<div class="qhead">'+E(m.track)+' \u00b7 tap a race for the full card</div>'
  +rs.map(function(r){var id=m.id+"-"+r.no,g=r.gem,w=r.out&&r.out.pl&&r.out.pl[0];
    return'<div class="qrow" data-no="'+r.no+'">'
    +'<div class="qn">R'+r.no+'<small>'+E(r.time||"")+'</small></div>'
    +'<div class="qp"><div><span class="qi">'+qi(R[id])+'</span>\uD83C\uDFAF <b>'+E(r.horse)+'</b> <span class="pr">'+E(r.price)+'</span></div>'
    +(g?'<div><span class="qi">'+qi(R[id+"-g"])+'</span>\uD83D\uDC8E '+E(g.horse)+' <span class="pr">pl $'+(function(){var x=/pl \$([\d.]+)/.exec(g.price||"");return x?x[1]:"\u2013"})()+'</span></div>':'')
    +(w?'<div class="qw">\uD83C\uDFC1 '+w[1]+' '+E(w[2])+(w[3]?' $'+(+w[3]).toFixed(2):'')+'</div>':'')
    +'</div></div>'}).join("")}
$("#rb").addEventListener("click",function(e){var q=e.target.closest(".qrow");if(!q)return;   /* quick row -> full card */
  vw="card";document.querySelectorAll(".tabs button").forEach(function(x){x.setAttribute("aria-selected",x.getAttribute("data-v")=="card")});racing();
  var m=D.racing.meetings[mi],t=document.querySelector('.res[data-id="'+m.id+'-'+q.dataset.no+'"]');
  if(t){var c=t.closest(".card"),hd=document.querySelector("header"),off=hd?hd.getBoundingClientRect().bottom:0;window.scrollTo(0,c.getBoundingClientRect().top+window.pageYOffset-Math.max(off,0)-10)}});
/* multi odds = product of the legs' prices, shown as "$x.xx" */
function mo(legs){var p=1;(legs||[]).forEach(function(x){p*=num(x.price)||1});return"$"+p.toFixed(2)}
(function(){
var tb=document.querySelector(".tabs");
var b=document.createElement("button");
b.setAttribute("data-v","top5");
b.textContent="TOP 5";
tb.appendChild(b);
var qb=document.createElement("button");qb.setAttribute("data-v","quick");qb.textContent="Quick";tb.insertBefore(qb,tb.firstChild.nextSibling);  /* QUICK view (2 Dec) */
var sb2=document.createElement("button");sb2.setAttribute("data-v","short");sb2.textContent="\u2264$2.20";tb.appendChild(sb2);  /* SHORT view (2 Dec) */
function top5(){
var all=[];
(D.racing.meetings||[]).forEach(function(m){
(m.races||[]).forEach(function(r){if(!r.alt)all.push({r:r,m:m})})});
all.sort(function(x,y){return y.r.gd-x.r.gd});
$("#rb").innerHTML=all.slice(0,5).map(function(x){
return slat(x.r,x.m,1)}).join("")||'<p style="color:var(--dim)">No data.</p>';
strike()}
tb.onclick=function(e){
var x=e.target.closest("button");if(!x)return;
vw=x.getAttribute("data-v");
tb.querySelectorAll("button").forEach(function(y){
y.setAttribute("aria-selected",y===x)});
if(vw=="top5"){top5()}else{racing()}};
})();
/* ---- DUFFS WAY: MOUTH v3 ---- */
(function(){
  const W=["🏆 FUCKIN OATH! Pay the man 💰",
    "🐅 Like the Tigers in '05 — come from fuckin nowhere!",
    "💸 Get in ya beauty ya bloody legend!",
    "🔥 Filthy. Absolutely fuckin filthy.",
    "🥇 Bang! Straight to the bank ya good thing",
    "🍺 Beers are on Duffy. Fuckin ripper!",
    "🚀 Bolted in! Didn't even raise a sweat",
    "😤 Told ya! Fuckin TOLD ya!",
    "💥 Cleaned em up. Pay up ya mugs",
    "🐎 Ya beauty! What a fuckin horse"];
  const L=["😡 Fucken barstered",
    "🐕 Fuckin dog! Useless prick",
    "🗑️ Bin the fuckin lot of em",
    "🐌 He's STILL fuckin running",
    "🤬 Couldn't beat a bloke on a bike",
    "💩 Absolute rubbish. Waste of a fuckin stamp",
    "😤 Robbed! Fuckin robbed I tell ya",
    "🥴 Legs must've fallen off",
    "🧨 Bastard of a thing",
    "🙈 Never leaving the fuckin barrier again"];
  const K=["📣 KICK IT HOME YA BEAUTY!!",
    "🏇 GO ON! GO ON! GOOOO ON!",
    "😱 RIDE IT! FUCKIN RIDE IT!",
    "💨 HOLD ON! HOLD FUCKIN ON!",
    "🔊 GET UP! GET UP YA GOOD THING!",
    "🐅 COME ON! DO A TIGERS ON EM!",
    "🙏 ONE MORE STRIDE! ONE MORE!",
    "⚡ SPLIT EM! GO THROUGH EM!",
    "🗣️ RUN YA BASTARD! RUUUUN!",
    "🔥 KICK! KICK! FUCKIN KICK!"];

  const p=document.createElement('div');
  p.style.cssText="position:fixed;left:50%;bottom:150px;transform:translate(-50%,12px);background:var(--neon);color:var(--void);font:800 15px/1.3 -apple-system,sans-serif;padding:12px 20px;border-radius:4px;opacity:0;transition:.2s;pointer-events:none;z-index:9999;max-width:88vw;text-align:center";
  document.body.appendChild(p);
  let t;
  function say(list,col){
    p.textContent=list[Math.floor(Math.random()*list.length)];
    p.style.background=col;
    p.style.opacity=1;p.style.transform="translate(-50%,0)";
    clearTimeout(t);t=setTimeout(function(){p.style.opacity=0;p.style.transform="translate(-50%,12px)"},2200);
  }

  const b=document.createElement('div');
  b.id="dwBar";
  b.style.cssText="position:fixed;left:0;right:0;bottom:0;display:flex;gap:6px;padding:10px;background:rgba(6,11,9,.96);border-top:1px solid rgba(var(--neonr),.18);z-index:9998";
  const st="flex:1;background:transparent;font:700 9.5px/1.1 ui-monospace,monospace;letter-spacing:.04em;padding:14px 2px;border-radius:2px;";
  b.innerHTML='<button id="dwL" style="'+st+'border:1px solid rgba(var(--bulbr),.45);color:var(--bulb)">💀 BARSTERED</button>'+
    '<button id="dwK" style="'+st+'border:1px solid rgba(255,255,255,.35);color:#FFFFFF">📣 KICK IT HOME</button>'+
    '<button id="dwW" style="'+st+'border:1px solid rgba(var(--neonr),.45);color:var(--neon)">🏆 YA BEAUTY</button>';
  document.body.appendChild(b);
  document.getElementById('dwL').onclick=function(){say(L,"var(--bulb)")};
  document.getElementById('dwK').onclick=function(){say(K,"#FFFFFF")};
  document.getElementById('dwW').onclick=function(){say(W,"var(--neon)")};

  function lift(){
    const h=b.offsetHeight;
    document.body.style.paddingBottom=(h+20)+"px";
    document.querySelectorAll('body *').forEach(function(el){
      if(el===b||b.contains(el)||el===p)return;
      const s=getComputedStyle(el);
      if(s.position==='fixed'&&(s.bottom==='0px'||parseFloat(s.bottom)<8)) el.style.bottom=h+"px";
    });
  }
  lift();
  window.addEventListener('resize',lift);
})();
/* ---- THEME PICKER (replaces the day/night toggle, 2 Dec 14:51) ----
   Gavin: "Give options like sun and moon but add more eg fluro". The round button top
   right now opens a small menu: 🌙 Night (the original look), ☀️ Day, ⚡ Fluro, 🏇 Turf,
   🏉 Maroon. Colours live in style.css THEMES (html[data-theme=…]); Day keeps the old
   trick of flipping the Night palette (invert + hue-rotate), with anything holding
   emoji flipped back so emoji keep their real colours.
   Choice is remembered on this phone ("dwTheme"); an old "dwMode"=day choice carries
   over; a first visit follows the phone's own light/dark setting. */
(function(){
  /* 3 Dec defect fix: Day's invert also flipped the jockey silk pictures (img[src*=pricekinetics]) — they are in the flip-back list now */
  var css=document.createElement("style");
  css.textContent="html.day{filter:invert(1) hue-rotate(180deg);background:#fff}"
    +"html.day .em,html.day #dwBar,html.day #dnBtn,html.day #thPick,html.day [data-emo],html.day #silkBg,html.day img[src*=pricekinetics]{filter:invert(1) hue-rotate(180deg)}";
  document.head.appendChild(css);
  var T=[["night","\uD83C\uDF19","Night"],["day","\u2600\uFE0F","Day"],["fluro","\u26A1","Fluro"],["turf","\uD83C\uDFC7","Turf"],["maroon","\uD83C\uDFC9","Maroon"]];
  var BG={night:"#04120E",day:"#FFFFFF",fluro:"#000000",turf:"#05180B",maroon:"#170409"};
  var btn=document.createElement("button");
  btn.id="dnBtn";
  btn.style.cssText="position:fixed;top:10px;right:10px;z-index:9997;width:40px;height:40px;border-radius:20px;border:1px solid rgba(var(--neonr),.45);background:rgba(var(--voidr),.9);font-size:18px;line-height:1;cursor:pointer";
  document.body.appendChild(btn);
  var pk=document.createElement("div");pk.id="thPick";pk.hidden=true;
  pk.innerHTML=T.map(function(t){return'<button data-th="'+t[0]+'"><span>'+t[1]+'</span>'+t[2]+'</button>'}).join("");
  document.body.appendChild(pk);
  function set(k){var h=document.documentElement;h.classList.toggle("day",k=="day");
    if(k=="day"||k=="night")h.removeAttribute("data-theme");else h.setAttribute("data-theme",k);
    var t=T.filter(function(x){return x[0]==k})[0]||T[0];btn.textContent=t[1];
    pk.querySelectorAll("button").forEach(function(b){b.setAttribute("aria-pressed",b.dataset.th==k)});
    var mt=document.querySelector('meta[name="theme-color"]');if(mt)mt.setAttribute("content",BG[k]||BG.night);
    try{localStorage.setItem("dwTheme",k)}catch(e){}}
  var saved=null,old=null;try{saved=localStorage.getItem("dwTheme");old=localStorage.getItem("dwMode")}catch(e){}
  set(saved||(old?old:(window.matchMedia&&matchMedia("(prefers-color-scheme: light)").matches?"day":"night")));
  btn.onclick=function(e){e.stopPropagation();pk.hidden=!pk.hidden};
  /* only theme buttons carry data-th; the CHAMPION SILKS buttons below handle themselves */
  pk.onclick=function(e){var b=e.target.closest("button");if(b&&b.dataset.th){set(b.dataset.th);pk.hidden=true}};
  document.addEventListener("click",function(e){if(!pk.hidden&&!e.target.closest("#thPick"))pk.hidden=true});
})();
/* ---- CHAMPION SILKS WALLPAPER (3 Dec 2026) ----
   Gavin: "past champion horses to pick from, when picked the colours are administered as
   behind screen colours and shapes as silk" + "keep already active picks" + "not as bold
   but almost see through background".
   - A second section in the theme menu (🏆 CHAMPION SILKS). It sits ON TOP of whichever
     theme is picked (Night/Day/Fluro/Turf/Maroon all stay); "No silk" turns it off.
   - The wallpaper is one fixed layer (#silkBg) behind everything at SILK_OP strength (.30 since 09:19)
     (almost see-through). Cards, prices and the TOP/GEM/win/loss colours are untouched.
   - Remembered on this phone as "dwSilk". In Day mode the layer is flipped back
     (see html.day #silkBg in the theme picker) so the real colours show.
   COLOURS + SOURCES (each tile is drawn from the registered description, no logos):
     Black Caviar  salmon, black spots, salmon and black spots cap   (Wikipedia, Black Caviar)
     Winx          dark blue, white "M" and epaulettes               (cwallerracing.com)
     Phar Lap      red, red/black/white hooped sleeves, red cap (1930) (VRC "Racing's colourful history")
     Tulloch       red and white stripes, black sleeves               (VRC "Racing's colourful history")
     Carbine       black, white sleeves, red cap (1890 Cup)           (VRC "Racing's colourful history")
     Makybe Diva   royal blue, white Southern Cross, red-and-white checks (2026 Melbourne Cup Carnival mag; VRC)
   Each tile: [key, name, tile width, tile height, SVG body]. */
(function(){
  var SILK_OP=.3;    /* wallpaper strength (3 Dec 09:19 Gavin: "more visible" -> .30, was .13); higher = bolder */
  var C=[
   ["caviar","Black Caviar",44,44,'<rect width="44" height="44" fill="#F4A08A"/><circle cx="11" cy="11" r="6" fill="#111"/><circle cx="33" cy="33" r="6" fill="#111"/>'],
   ["winx","Winx",64,56,'<rect width="64" height="56" fill="#1A2A5E"/><path d="M14 42V16l10 14 10-14v26" fill="none" stroke="#fff" stroke-width="5" stroke-linejoin="round"/><path d="M42 6h18l-9 9z" fill="#fff"/>'],
   ["pharlap","Phar Lap",60,60,'<rect width="60" height="60" fill="#B5121B"/><rect y="22" width="60" height="7" fill="#111"/><rect y="29" width="60" height="7" fill="#fff"/>'],
   ["tulloch","Tulloch",48,48,'<rect width="48" height="48" fill="#fff"/><rect width="12" height="48" fill="#C8102E"/><rect x="24" width="12" height="48" fill="#C8102E"/><rect y="40" width="48" height="8" fill="#111"/>'],
   ["carbine","Carbine",56,56,'<rect width="56" height="56" fill="#141414"/><path d="M-4 60L60-4" stroke="#fff" stroke-width="9"/><circle cx="42" cy="42" r="6" fill="#C8102E"/>'],
   ["makybe","Makybe Diva",120,120,'<rect width="120" height="120" fill="#1D3FA5"/><g fill="#fff"><circle cx="30" cy="18" r="4"/><circle cx="16" cy="42" r="4"/><circle cx="46" cy="40" r="4"/><circle cx="30" cy="66" r="4"/><circle cx="38" cy="52" r="2.5"/></g><g fill="#D52B1E"><rect x="0" y="96" width="12" height="12"/><rect x="24" y="96" width="12" height="12"/><rect x="48" y="96" width="12" height="12"/><rect x="72" y="96" width="12" height="12"/><rect x="96" y="96" width="12" height="12"/><rect x="12" y="108" width="12" height="12"/><rect x="36" y="108" width="12" height="12"/><rect x="60" y="108" width="12" height="12"/><rect x="84" y="108" width="12" height="12"/><rect x="108" y="108" width="12" height="12"/></g><g fill="#fff"><rect x="12" y="96" width="12" height="12"/><rect x="36" y="96" width="12" height="12"/><rect x="60" y="96" width="12" height="12"/><rect x="84" y="96" width="12" height="12"/><rect x="108" y="96" width="12" height="12"/><rect x="0" y="108" width="12" height="12"/><rect x="24" y="108" width="12" height="12"/><rect x="48" y="108" width="12" height="12"/><rect x="72" y="108" width="12" height="12"/><rect x="96" y="108" width="12" height="12"/></g>']
  ];
  /* tile -> CSS background-image (SVG data URI) */
  function img(c){return'url("data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="'+c[2]+'" height="'+c[3]+'">'+c[4]+'</svg>')+'")'}
  /* the wallpaper layer: fixed, behind everything (z-index -1), never catches taps */
  /* LAYER ORDER FIX (3 Dec test): a z-index:-1 layer paints UNDER the body's own
     background whenever <html> has a background (Day mode sets one), so the silk was
     hidden. While a silk is on (html.silk), the app background (colour + grid lines)
     moves to <html> and <body> goes clear, so the order is always:
     html background -> #silkBg -> cards. Day's invert still flips html as before. */
  var st=document.createElement("style");
  st.textContent="html.silk,html.silk.day{background-color:var(--void);background-image:linear-gradient(rgba(var(--neonr),.035) 1px,transparent 1px),linear-gradient(90deg,rgba(var(--neonr),.035) 1px,transparent 1px);background-size:34px 34px;background-attachment:fixed}"
    +"html.silk body{background:transparent}";
  document.head.appendChild(st);
  var bg=document.createElement("div");bg.id="silkBg";
  bg.style.cssText="position:fixed;top:0;left:0;right:0;bottom:0;z-index:-1;pointer-events:none;opacity:"+SILK_OP;
  document.body.insertBefore(bg,document.body.firstChild);
  /* menu section, added under the existing theme buttons */
  var pk=document.getElementById("thPick");if(!pk)return;
  var h='<div style="margin:4px 2px 0;font:700 10px/1.6 ui-monospace,monospace;letter-spacing:.12em;color:var(--dim)">🏆 CHAMPION SILKS</div>'
    +'<div id="silkOpRow" style="display:flex;align-items:center;gap:8px;padding:4px 4px 6px;font:700 10px ui-monospace,monospace;letter-spacing:.08em;color:var(--dim)">STRENGTH<input id="silkOp" type="range" min="5" max="80" step="5" style="flex:1;min-width:90px;accent-color:var(--neon)"><span id="silkOpV" style="min-width:30px;text-align:right;color:var(--chalk)"></span></div>'
    +'<button data-silk="none"><span>✖</span>No silk</button>'
    +C.map(function(c){return'<button data-silk="'+c[0]+'"><span style="display:inline-block;width:20px;height:20px;border-radius:5px;border:1px solid rgba(255,255,255,.35);background-image:'+img(c).replace(/"/g,"&quot;")+';background-size:'+Math.round(c[2]/2)+'px '+Math.round(c[3]/2)+'px"></span>'+c[1]+'</button>'}).join("");
  pk.insertAdjacentHTML("beforeend",h);
  pk.style.maxHeight="calc(100vh - 70px)";pk.style.overflowY="auto";   /* 12 buttons: scroll if the phone is short */
  function put(k){var c=C.filter(function(x){return x[0]==k})[0];
    bg.style.backgroundImage=c?img(c):"none";
    document.documentElement.classList.toggle("silk",!!c);
    pk.querySelectorAll("[data-silk]").forEach(function(b){b.setAttribute("aria-pressed",b.dataset.silk==(c?k:"none"))});
    try{localStorage.setItem("dwSilk",c?k:"none")}catch(e){}}
  var s=null;try{s=localStorage.getItem("dwSilk")}catch(e){}
  put(s||"none");
  pk.addEventListener("click",function(e){var b=e.target.closest("[data-silk]");if(b){put(b.dataset.silk);pk.hidden=true}});
  /* STRENGTH SLIDER (3 Dec 09:23, Gavin: "make a slide to enhance on screen").
     5%–80% in 5% steps; changes the wallpaper live while dragging (menu stays open so
     you can see it), saved on this phone as "dwSilkOp". Default = SILK_OP (30%). */
  var sl=document.getElementById("silkOp"),sv=document.getElementById("silkOpV");
  function op(v){v=Math.max(5,Math.min(80,Math.round(+v||SILK_OP*100)));
    bg.style.opacity=v/100;sl.value=v;sv.textContent=v+"%";
    try{localStorage.setItem("dwSilkOp",v)}catch(e){}}
  var so=null;try{so=localStorage.getItem("dwSilkOp")}catch(e){}
  op(so||SILK_OP*100);
  sl.addEventListener("input",function(){op(sl.value)});
})();
/* ---- 📐 LAYOUT SWITCH (3 Dec, Race card 2.0) ----
   New = Race card 2.0 (default), Classic = the card as it was. Saved as "dwLayout".
   Switching redraws the Racing tab straight away; nothing else changes. */
(function(){var pk=document.getElementById("thPick");if(!pk)return;
  pk.insertAdjacentHTML("beforeend",'<div style="margin:6px 2px 0;font:700 10px/1.6 ui-monospace,monospace;letter-spacing:.12em;color:var(--dim)">\uD83D\uDCD0 LAYOUT</div>'
    +'<button data-lay="new"><span>\u2728</span>New card</button><button data-lay="classic"><span>\uD83D\uDCDC</span>Classic</button>');
  function mark(){pk.querySelectorAll("[data-lay]").forEach(function(b){b.setAttribute("aria-pressed",b.dataset.lay==LAYOUT)})}
  mark();
  pk.addEventListener("click",function(e){var b=e.target.closest("[data-lay]");if(!b)return;LAYOUT=b.dataset.lay;
    try{localStorage.setItem("dwLayout",LAYOUT)}catch(x){}document.documentElement.classList.toggle("lay2",LAYOUT=="new");
    mark();pk.hidden=true;if(D.racing.meetings.length){cond();racing()}})})();

/* 3 Dec: GEM label on Race card 2.0 follows its BET switch (place bet / win bet / each-way) */
document.addEventListener("click",function(e){var b=e.target.closest(".pk2 .gbt button");if(!b)return;
  setTimeout(function(){var pk=b.closest(".pk2"),lb=pk&&pk.querySelector(".lb2"),id=b.parentNode.dataset.id;if(lb)lb.textContent="\uD83D\uDCB2 MARKET PICK \u00b7 "+glab(id)   /* 15 Dec: label from glab() (win-bet cards) */},0)});
