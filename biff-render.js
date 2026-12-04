/* ---- THE BIFF: NRL RENDER ENGINE (builds game cards + W/L toggle into #nb) ---- */
(function(){
var BS=document.createElement('style');
BS.textContent=
"#nb .nroundhdr{font:800 13px ui-monospace,monospace;color:#E0B354;letter-spacing:2px;margin-bottom:10px}"
+"#nb .nmulti{border:1px dashed rgba(224,179,84,.5);background:rgba(224,179,84,.06);border-radius:12px;padding:12px 14px;margin-bottom:14px}"
+"#nb .nmt{font:700 11px ui-monospace,monospace;color:#E0B354;letter-spacing:1px;margin-bottom:6px}"
+"#nb .nml{font:600 13px sans-serif;color:#D8D3C9;margin-bottom:4px}"
+"#nb .nmo{font:800 15px ui-monospace,monospace;color:#4ADE80}"
+"#nb .nhero{background:linear-gradient(165deg,rgba(35,38,45,.85),rgba(14,7,7,.9));border:1px solid rgba(255,255,255,.13);border-radius:16px;padding:16px 18px;margin-bottom:14px}"
+"#nb .neye{font:700 10px ui-monospace,monospace;color:#E0B354;letter-spacing:2px;margin-bottom:8px}"
+"#nb .nbig{font:800 clamp(22px,7vw,32px)/1.1 'Barlow Condensed',sans-serif;color:#fff;margin-bottom:4px}"
+"#nb .nbig i{color:#D6272B;font-style:normal;font-size:70%}"
+"#nb .nsub{font:600 13px sans-serif;color:#D8D3C9;margin-bottom:8px}"
+"#nb .nbadges{display:flex;gap:5px;flex-wrap:wrap;margin-bottom:9px}"
+"#nb .nbadge{font:700 9px ui-monospace,monospace;padding:3px 8px;border-radius:10px;background:#2E323B;border:1px solid rgba(255,255,255,.13);color:#D8D3C9}"
+"#nb .nbadge.good{color:#0d2914;background:#7FE0A0;border-color:transparent}"
+"#nb .nbadge.boil{color:#1a1305;background:#E0B354;border-color:transparent}"
+"#nb .nbadge.grudge{color:#fff;background:#D6272B;border-color:transparent}"
+"#nb .nrb{height:7px;border-radius:6px;background:#2E323B;overflow:hidden;margin-bottom:4px}"
+"#nb .nrbf{height:100%;border-radius:6px}"
+"#nb .nconf{font:700 9.5px ui-monospace,monospace;color:#C7CBD3;margin-bottom:10px}"
+"#nb .nrundown{font:400 12.5px/1.55 sans-serif;color:#C7CBD3;border-top:1px solid rgba(255,255,255,.13);padding-top:10px;margin-bottom:10px}"
+"#nb .nrundown b{color:#fff}"
+"#nb .ntry{display:flex;justify-content:space-between;align-items:center;border-top:1px solid rgba(255,255,255,.13);padding-top:9px;flex-wrap:wrap;gap:6px;margin-bottom:10px}"
+"#nb .nmongrel{font:600 11.5px sans-serif;color:#C7CBD3}"
+"#nb .nmongrel b{color:#E0B354}"
+"#nb .ntryodds{display:flex;gap:10px;font:700 10.5px ui-monospace,monospace;color:#D8D3C9}"
+"#nb .nempty{font:600 13px sans-serif;color:#C7CBD3;padding:20px 0}"
+"#nb .nwl{display:flex;border:1px solid rgba(255,255,255,.13);border-radius:9px;overflow:hidden;background:#2E323B}"
+"#nb .nwlbtn{flex:1;text-align:center;padding:8px 3px;font:700 10px ui-monospace,monospace;color:#D8D3C9;cursor:pointer;border-right:1px solid rgba(255,255,255,.13)}"
+"#nb .nwlbtn:last-child{border-right:0}"
+"#nb .nwlbtn.win.on{background:#4ADE80;color:#0d2914}"
+"#nb .nwlbtn.loss.on{background:#D6272B;color:#fff}";
document.head.appendChild(BS);

function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;"}[c]});}

function confBar(c){
  c=Math.max(0,Math.min(100,c||0));
  var col=c>=75?"#4ADE80":c>=55?"#E0B354":"#D6272B";
  return '<div class="nrb"><div class="nrbf" style="width:'+c+'%;background:'+col+'"></div></div>';
}

function loadR(){try{return JSON.parse(localStorage.getItem("dw")||"{}")}catch(e){return{}}}
function saveR(r){try{localStorage.setItem("dw",JSON.stringify(r))}catch(e){}}

function gameCard(g,R){
  var pickName=g.pickSide==="home"?g.home:g.away;
  var badges=(g.badges||[]).map(function(b){
    return '<span class="nbadge '+esc(b[1]||"")+'">'+esc(b[0])+'</span>';
  }).join("");
  var key="nrl-"+g.id;
  var mark=R[key]||"";
  return ''
  +'<div class="nhero" style="border-left:4px solid '+(g.color||"#4ADE80")+'">'
    +'<div class="neye">'+esc(g.venue||"")+' &middot; '+esc(g.time||"")+'</div>'
    +'<div class="nbig">'+esc(g.home)+' <i>v</i> '+esc(g.away)+'</div>'
    +'<div class="nsub">Pick: <b>'+esc(pickName)+'</b> &middot; '+esc(g.odds||"")+'</div>'
    +(badges?'<div class="nbadges">'+badges+'</div>':'')
    +confBar(g.conf)
    +'<div class="nconf">CONFIDENCE '+(g.conf||0)+'%</div>'
    +(g.rundown?'<div class="nrundown">'+g.rundown+'</div>':'')
    +'<div class="ntry">'
      +(g.mongrel?'<div class="nmongrel"><b>Mongrel:</b> '+esc(g.mongrel)+'</div>':'<div></div>')
      +'<div class="ntryodds">'
        +(g.tryFirst?'<span>1st try $'+g.tryFirst+'</span>':'')
        +(g.tryAny?'<span>Any $'+g.tryAny+'</span>':'')
      +'</div>'
    +'</div>'
    +'<div class="nwl" data-key="'+key+'">'
      +'<div class="nwlbtn win'+(mark==="win"?" on":"")+'" data-v="win">WIN</div>'
      +'<div class="nwlbtn loss'+(mark==="loss"?" on":"")+'" data-v="loss">LOSS</div>'
    +'</div>'
  +'</div>';
}

function multiBlock(m){
  if(!m||!m.legs||!m.legs.length) return "";
  return '<div class="nmulti"><div class="nmt">ROUND MULTI</div>'
    +'<div class="nml">'+m.legs.map(esc).join(" + ")+'</div>'
    +'<div class="nmo">'+esc(m.odds||"")+'</div></div>';
}

/* =====================================================================
   OFF-SEASON TIGER (5 Dec 2026)
   WHAT: when the NRL tab is opened in the off-season and there are no games
         in data.json, the tab shows one massive tiger and "LOOK OUT 2027".
   WHY:  Gavin 5 Dec 06:32: "In off season when NRL tab is picked put a massive
         tiger on the page and say 'Look out 2027'".
   RULES:
   - Off-season = November to February (the NRL runs March to early October),
     or data.json nrl.offseason === true to force it. In season with no games
     loaded, the old "No NRL data loaded." line still shows.
   - The year is the NEXT season: Nov-Dec 2026 -> 2027, Jan-Feb 2027 -> 2027.
   - The tiger is an original drawing (plain shapes, no club logo).
   - Day mode inverts the whole page; the wrapper carries data-emo, which is on
     the Day flip-back list in app.js, so the tiger keeps its real colours.
   ===================================================================== */
function offSeason(n){
  if(n&&n.offseason===true) return true;
  var m=new Date().getMonth();                 /* 0 = Jan ... 10 = Nov, 11 = Dec */
  return m>=10||m<=1;
}
function nextSeason(){
  var d=new Date(); return d.getMonth()>=10?d.getFullYear()+1:d.getFullYear();
}
function tigerSVG(){
  /* 240x240 tiger head: ears, orange face, white cheeks/muzzle, black stripes,
     green eyes, pink nose. Colours are fixed hex (it's a picture, not theme UI). */
  return ''
  +'<svg class="tg27svg" viewBox="0 0 240 240" xmlns="http://www.w3.org/2000/svg" aria-label="Tiger">'
  /* ears */
  +'<circle cx="52" cy="58" r="30" fill="#F28C28"/><circle cx="188" cy="58" r="30" fill="#F28C28"/>'
  +'<circle cx="52" cy="58" r="16" fill="#1A1A1A"/><circle cx="188" cy="58" r="16" fill="#1A1A1A"/>'
  +'<circle cx="54" cy="61" r="9" fill="#FFF3E0"/><circle cx="186" cy="61" r="9" fill="#FFF3E0"/>'
  /* head */
  +'<ellipse cx="120" cy="128" rx="96" ry="90" fill="#F28C28"/>'
  /* forehead stripes */
  +'<path d="M120 40 l-9 30 l9 12 l9 -12 z" fill="#1A1A1A"/>'
  +'<path d="M92 46 q6 18 -2 34" stroke="#1A1A1A" stroke-width="7" fill="none" stroke-linecap="round"/>'
  +'<path d="M148 46 q-6 18 2 34" stroke="#1A1A1A" stroke-width="7" fill="none" stroke-linecap="round"/>'
  /* side stripes */
  +'<path d="M26 112 q22 2 34 12" stroke="#1A1A1A" stroke-width="8" fill="none" stroke-linecap="round"/>'
  +'<path d="M28 140 q20 -2 32 4" stroke="#1A1A1A" stroke-width="7" fill="none" stroke-linecap="round"/>'
  +'<path d="M214 112 q-22 2 -34 12" stroke="#1A1A1A" stroke-width="8" fill="none" stroke-linecap="round"/>'
  +'<path d="M212 140 q-20 -2 -32 4" stroke="#1A1A1A" stroke-width="7" fill="none" stroke-linecap="round"/>'
  /* white cheeks + muzzle */
  +'<ellipse cx="88" cy="168" rx="40" ry="32" fill="#FFF3E0"/><ellipse cx="152" cy="168" rx="40" ry="32" fill="#FFF3E0"/>'
  +'<ellipse cx="120" cy="190" rx="30" ry="24" fill="#FFF3E0"/>'
  /* eyes: white, green iris, slit pupil, black brow */
  +'<ellipse cx="86" cy="116" rx="17" ry="13" fill="#fff"/><ellipse cx="154" cy="116" rx="17" ry="13" fill="#fff"/>'
  +'<circle cx="88" cy="117" r="9" fill="#3FBF5F"/><circle cx="152" cy="117" r="9" fill="#3FBF5F"/>'
  +'<ellipse cx="88" cy="117" rx="2.6" ry="8" fill="#111"/><ellipse cx="152" cy="117" rx="2.6" ry="8" fill="#111"/>'
  +'<path d="M64 102 q22 -12 42 2" stroke="#1A1A1A" stroke-width="6" fill="none" stroke-linecap="round"/>'
  +'<path d="M176 102 q-22 -12 -42 2" stroke="#1A1A1A" stroke-width="6" fill="none" stroke-linecap="round"/>'
  /* nose + mouth */
  +'<path d="M104 150 h32 l-16 18 z" fill="#E86A7A"/>'
  +'<path d="M120 168 v10 M120 178 q-12 12 -24 4 M120 178 q12 12 24 4" stroke="#1A1A1A" stroke-width="4" fill="none" stroke-linecap="round"/>'
  /* whisker dots */
  +'<circle cx="86" cy="170" r="2.5" fill="#1A1A1A"/><circle cx="96" cy="178" r="2.5" fill="#1A1A1A"/><circle cx="80" cy="182" r="2.5" fill="#1A1A1A"/>'
  +'<circle cx="154" cy="170" r="2.5" fill="#1A1A1A"/><circle cx="144" cy="178" r="2.5" fill="#1A1A1A"/><circle cx="160" cy="182" r="2.5" fill="#1A1A1A"/>'
  +'</svg>';
}
/* ---- PREMIERSHIP PRICES above the tiger (5 Dec 2026, Gavin 06:37: "Can you put prices for
   premiership in NRL tab over the tiger?"). Reads data.json nrl.premiership =
   {title, source, pulled, teams:[["Penrith Panthers",6.0], ...]} (shortest first). Nothing shows
   if the key is missing. Prices are a snapshot: they only change when Claude re-pulls them. */
function premBoard(n){
  var P=n&&n.premiership; if(!P||!P.teams||!P.teams.length) return '';
  var rows=P.teams.map(function(t,i){
    return '<div class="tgp'+(i===0?' fav':'')+'"><span>'+esc(t[0])+'</span><b>$'+Number(t[1]).toFixed(2)+'</b></div>';
  }).join('');
  return '<div class="tg27prem">'
    +'<div class="tg27pt">'+esc(P.title||'PREMIERSHIP')+'</div>'
    +'<div class="tg27grid">'+rows+'</div>'
    +'<div class="tg27src">'+esc(P.source||'')+(P.pulled?' &middot; '+esc(P.pulled):'')+'</div>'
    +'</div>';
}
function tigerScreen(n){
  return '<div class="tg27" data-emo="1">'
    +'<div class="tg27eye">NRL OFF-SEASON</div>'
    +premBoard(n)
    +tigerSVG()
    +'<div class="tg27big">LOOK OUT '+nextSeason()+'</div>'
    +'</div>';
}
(function(){   /* styles for the off-season tiger (own block, #nb-scoped like the rest of The Biff) */
var TS=document.createElement('style');
TS.textContent=
 "#nb .tg27{text-align:center;padding:18px 0 26px}"
+"#nb .tg27eye{font:700 11px ui-monospace,monospace;letter-spacing:3px;color:#E0B354;margin-bottom:6px}"
/* "massive": the tiger fills the phone width (up to 420px), with a slow breathe */
+"#nb .tg27svg{width:92%;max-width:420px;height:auto;display:block;margin:0 auto;filter:drop-shadow(0 10px 30px rgba(242,140,40,.45));animation:tg27b 3.2s ease-in-out infinite}"
+"#nb .tg27big{font:900 clamp(44px,15vw,76px)/.95 'Barlow Condensed',sans-serif;letter-spacing:1px;color:#F28C28;text-shadow:0 0 22px rgba(242,140,40,.55),0 4px 0 #1A1A1A;margin-top:14px}"
/* premiership board: two columns of team + price, favourite in gold */
+"#nb .tg27prem{margin:6px 0 14px;padding:12px 12px 10px;border:1px solid rgba(255,255,255,.13);border-radius:14px;background:rgba(35,38,45,.85);text-align:left}"
+"#nb .tg27pt{font:800 15px 'Barlow Condensed',sans-serif;letter-spacing:1.5px;color:#F28C28;margin-bottom:8px;text-align:center}"
/* minmax(0,1fr): plain 1fr won't shrink below the longest name, which pushed the right column's prices off-screen (caught in test 5 Dec) */
+"#nb .tg27grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:4px 10px}"
+"#nb .tgp{display:flex;justify-content:space-between;gap:6px;min-width:0;padding:4px 2px;border-bottom:1px solid rgba(255,255,255,.07);font:600 11.5px sans-serif;color:#D8D3C9}"
+"#nb .tgp span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}"
+"#nb .tgp b{flex:none;font:800 11.5px ui-monospace,monospace;color:#fff}"
+"#nb .tgp.fav span,#nb .tgp.fav b{color:#E0B354}"
+"#nb .tg27src{font:600 9.5px ui-monospace,monospace;color:#C7CBD3;margin-top:8px;text-align:center}"
+"@keyframes tg27b{0%,100%{transform:scale(1)}50%{transform:scale(1.035)}}"
+"@media (prefers-reduced-motion:reduce){#nb .tg27svg{animation:none}}";
document.head.appendChild(TS);
})();

window.nrl=function(){
  var host=document.getElementById('nb');
  if(!host) return;
  var n=(window.D && window.D.nrl) || {};
  var games=n.games||[];
  var R=loadR();
  if(!games.length){
    /* Off-season (Nov-Feb, or data.json nrl.offseason:true) -> the big tiger; otherwise the old message */
    host.innerHTML=offSeason(n)?tigerScreen(n):'<div class="nempty">No NRL data loaded.</div>';
    return;
  }
  host.innerHTML =
    '<div class="nroundhdr">'+esc(n.round||"")+'</div>'
    + multiBlock(n.roundMulti)
    + games.map(function(g){return gameCard(g,R);}).join("");

  host.querySelectorAll(".nwl").forEach(function(el){
    el.querySelectorAll(".nwlbtn").forEach(function(btn){
      btn.addEventListener("click",function(){
        var key=el.getAttribute("data-key");
        var v=btn.getAttribute("data-v");
        var cur=loadR();
        cur[key]=(cur[key]===v)?"":v;
        saveR(cur);
        window.nrl();
      });
    });
  });
};
})();
