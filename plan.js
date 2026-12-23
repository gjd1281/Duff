/* =====================================================================
   BET PLAN — plan.js (3 Dec 2026)
   WHAT: a 💵 BET PLAN box at the top of the Home tab. You enter a BANKROLL and a
   BET SIZE (e.g. $50 in $10 bets = 5 bets, or $50 in $2 bets = 25 bets) and pick a
   plan. The plan chooses WHICH of today's Tiger picks get the bets, shows the full
   list with stakes and returns, and "Fill stakes" puts the amounts into the $ stake
   boxes on the card so the Home tally works as normal.
   WHY: Gavin, 3 Dec 09:52–10:01: "a stake to apply and you suggest where to bet with
   applied amount", "$50 … $10 bets … or $2 bets … best way to beat market … give me
   options", "don't forget multis, Quinellas", "different options for multis A,B,C,D
   conservative to risky", "incorporate in app build".

   PLANS (all use only races that haven't jumped and have no result yet):
     SINGLES — one unit = one bet of BET SIZE
       1 BANKERS      TOPs with the highest GD score (win bets)
       2 SHORT TOPS ⭐ shortest-priced TOPs first (win bets) — the only band with a
                      positive logged record, so it carries the star
       3 GEM PLACES   GEMs with the most points (place bets); place under $1.30 skipped
       4 MIXED        best TOP (win) and best GEM (place), taking turns
       5 MODEL EDGE 🧠 TOPs the model rates above their price (race.value/stake)
       6 GEM WINNERS  GEMs backed to WIN (3 Dec 10:12, Gavin: "Give options for Gem winners also")
       7 GEM EACH-WAY GEMs each-way: the bet size is split, half win and half place
       A plan's 5th field is the GEM bet type it fills: "W" win, "E" each-way, none = place.
       If a plan has fewer picks than bets, the spare units stack on its best picks
       (round robin) instead of adding weaker runners.
     MULTIS — conservative to risky, one bet of BET SIZE on the multi
       A CONSERVATIVE 2 shortest TOPs   B STEADY 3 shortest TOPs
       C BOLD 4 highest-GD TOPs         D RISKY C + the best TOP priced $3 or more
       "market chance" = the product of 1/price: the market's own view, margin included.
     QUINELLA Q — TOP + GEM to fill the first two places, one unit per race, races with
       the strongest TOP and GEM together first. No quinella price is on the card, so the
       slip says "price on Sportsbet".
   Multis and quinellas are a list to place on Sportsbet; they are NOT in the Home tally
   (the tally counts the card's own TOP/GEM stakes and the card multis).
   Saved on this phone only: "dwPlan" = {bank, size, plan}. Nothing goes in data.json.
   Records quoted on each plan come from the Tiger logs (dates given) — a record so far,
   not a promise; nothing here makes a pick more likely to win.
   ===================================================================== */
(function(){
var $=function(s){return document.querySelector(s)};
var esc=function(s){return String(s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})};
var ST={bank:50,size:10,plan:"2"};try{var sv0=JSON.parse(localStorage.getItem("dwPlan")||"null");if(sv0)ST=sv0}catch(e){}
function save(){try{localStorage.setItem("dwPlan",JSON.stringify(ST))}catch(e){}}
function money(x){return"$"+(Math.round(x*100)/100).toFixed(2)}

/* ---- race clock: "2:25pm" (AEST, the phone's own clock in QLD) -> Date today ---- */
function when(t){var m=/(\d{1,2}):(\d\d)\s*(am|pm)/i.exec(t||"");if(!m)return null;var h=+m[1]%12+(m[3].toLowerCase()=="pm"?12:0),d=new Date();d.setHours(h,+m[2],0,0);return d}

/* ---- today's open picks (race not jumped, no W/P/L yet) ---- */
function picks(){var T=[],G=[],now=Date.now();
  (D.racing.meetings||[]).forEach(function(m){(m.races||[]).forEach(function(r){if(r.alt)return;var id=m.id+"-"+r.no,t=when(r.time);
    if((t&&t.getTime()<=now)||R[id]||r.res)return;
    var base={m:m,r:r,track:m.track,no:r.no,time:r.time||""};
    T.push(Object.assign({id:id,kind:"top",horse:r.horse,win:num(r.price),pl:r.pl||0,gd:r.gd||0,edge:!!(r.value||r.stake)},base));
    var g=r.gem;if(g){var w=/\$([\d.]+)/.exec(g.price||""),p=/pl \$([\d.]+)/.exec(g.price||""),pt=/(\d+)\/12 points/.exec(g.why||"");
      G.push(Object.assign({id:id+"-g",kind:"gem",horse:g.horse,win:w?+w[1]:0,pl:p?+p[1]:0,pts:pt?+pt[1]:0},base))}})});
  return{T:T,G:G}}
function byGd(a,b){return b.gd-a.gd}function byPrice(a,b){return a.win-b.win}

/* ---- plan definitions ---- */
var PLANS=[
 ["1","Bankers","Engine picks with the highest engine score, win bets. New from 24 Dec, no record yet.",function(P){return P.T.slice().sort(byGd)}],
 ["2","Short engine picks","Shortest engine picks first, win bets. The old short-TOP record was mostly favourites, so it does not carry over.",function(P){return P.T.slice().sort(byPrice)}],
 ["3","Market places","Market picks to place, shortest first (place under $1.30 skipped). New from 24 Dec, no record yet.",function(P){return P.G.filter(function(g){return g.pl>=1.3}).sort(function(a,b){return b.pts-a.pts||a.win-b.win})}],
 ["4","Mixed","Best engine pick to win and best market pick to place, taking turns.",function(P){var a=P.T.slice().sort(byGd),b=P.G.filter(function(g){return g.pl>=1.3}).sort(function(x,y){return y.pts-x.pts}),o=[];for(var i=0;i<Math.max(a.length,b.length);i++){if(a[i])o.push(a[i]);if(b[i])o.push(b[i])}return o}],
 ["5","Model edge 🧠","Engine picks the engine rates well above their price. Old record: the value line went 1 of 26 (−46%) on 21 Nov.",function(P){return P.T.filter(function(t){return t.edge}).sort(byGd)}],
 ["6","Market winners","Market picks backed to WIN, shortest first. New from 24 Dec, no record yet.",function(P){return P.G.filter(function(g){return g.win>0}).sort(function(a,b){return b.pts-a.pts||a.win-b.win})},"W"],
 ["7","Market each-way","Market picks each-way: half the bet to win, half to place, shortest first. Pays something on a 2nd or 3rd, more on a win.",function(P){return P.G.filter(function(g){return g.pl>0&&g.win>0}).sort(function(a,b){return b.pts-a.pts||a.win-b.win})},"E"]];
var MULTIS=[
 ["A","Conservative","2 shortest engine picks",function(P){return P.T.slice().sort(byPrice).slice(0,2)}],
 ["B","Steady","3 shortest engine picks",function(P){return P.T.slice().sort(byPrice).slice(0,3)}],
 ["C","Bold","4 highest-scored engine picks",function(P){return P.T.slice().sort(byGd).slice(0,4)}],
 ["D","Risky","C + the best engine pick at $3 or more",function(P){var c=P.T.slice().sort(byGd).slice(0,4),x=P.T.filter(function(t){return t.win>=3&&c.indexOf(t)<0}).sort(byGd)[0];return x?c.concat([x]):c}]];

/* spread n units over a ranked list: 1 each down the list; if the list is shorter, extras stack round robin from the top */
function units(list,n){var u=[];if(!list.length||n<1)return u;for(var i=0;i<n;i++){var k=i%list.length;if(!u[k])u[k]={p:list[k],n:0};u[k].n++}return u}

/* ---- render ---- */
function draw(){var box=$("#planBox");if(!box||!D||!D.racing)return;var P=picks(),n=Math.floor((+ST.bank||0)/(+ST.size||1)),sz=+ST.size||0,out="",staked=0,fill=null;
  var btn=function(k,lab){return'<button data-plan="'+k+'" aria-pressed="'+(ST.plan==k)+'">'+lab+'</button>'};
  var pl=PLANS.filter(function(x){return x[0]==ST.plan})[0],mu=MULTIS.filter(function(x){return x[0]==ST.plan})[0];
  if(pl){var u=units(pl[3](P),n);fill=u;
    out='<div class="pn">'+esc(pl[2])+'</div>'+(u.length?u.map(function(x){var p=x.p,amt=x.n*sz,isG=p.kind=="gem",gm=isG?(pl[4]||"P"):"",pr=isG?(gm=="W"?p.win:p.pl):p.win;staked+=amt;
      return'<div class="prow"><span class="pw">'+esc(p.track)+' R'+p.no+' · '+esc(p.time)+'</span><b>'+esc(p.horse)+'</b><span>'+(!isG?'WIN '+money(pr):gm=='W'?'MKT WIN '+money(p.win):gm=='E'?'E-W '+money(p.win)+' / pl '+money(p.pl):'PLACE pl '+money(pr))+'</span>'+'<span class="pa">'+money(amt)+(x.n>1?' ('+x.n+'×)':'')+' → '+(gm=='E'?money(amt/2*p.win+amt/2*p.pl)+' win / '+money(amt/2*p.pl)+' place':money(amt*pr))+'</span></div>'   /* E-W: the bet is split half win, half place; shows what a win and a place return */}).join(""):'<div class="pn">No open races for this plan right now.</div>')}
  else if(mu){var legs=mu[3](P),o=1,c=1;legs.forEach(function(l){o*=l.win;c*=1/l.win});staked=legs.length>1?sz:0;
    out='<div class="pn">'+mu[0]+' '+esc(mu[1])+' — '+esc(mu[2])+'. One '+money(sz)+' multi on Sportsbet (not in the tally). Record: card multis 1 of 6 won on 2 Dec.</div>'
    +(legs.length>1?legs.map(function(l){return'<div class="prow"><span class="pw">'+esc(l.track)+' R'+l.no+' · '+esc(l.time)+'</span><b>'+esc(l.horse)+'</b><span>WIN '+money(l.win)+'</span></div>'}).join("")
      +'<div class="prow tot"><b>Multi odds '+money(o)+'</b><span>'+money(sz)+' returns '+money(sz*o)+'</span><span>market chance '+Math.round(c*100)+'%</span></div>':'<div class="pn">Not enough open races for this multi.</div>')}
  else{var q=P.T.map(function(t){var g=P.G.filter(function(x){return x.id==t.id+"-g"})[0];return g?{t:t,g:g,s:t.gd+g.pts/2}:null}).filter(Boolean).sort(function(a,b){return b.s-a.s}).slice(0,n);staked=q.length*sz;
    out='<div class="pn">Quinella: engine pick + market pick fill the first two places (either order), one '+money(sz)+' bet per race, strongest pairs first. Price on Sportsbet (not on the card, not in the tally). New pairing from 24 Dec, no record yet.</div>'
    +(q.length?q.map(function(x){return'<div class="prow"><span class="pw">'+esc(x.t.track)+' R'+x.t.no+' · '+esc(x.t.time)+'</span><b>'+esc(x.t.horse)+' + '+esc(x.g.horse)+'</b><span class="pa">'+money(sz)+' quinella</span></div>'}).join(""):'<div class="pn">No open races right now.</div>')}
  box.innerHTML='<article class="card plan"><div class="ph">💵 BET PLAN</div>'
  +'<div class="pin"><label>Bankroll $<input id="pBank" inputmode="decimal" value="'+esc(ST.bank)+'"></label><label>Bet size $<input id="pSize" inputmode="decimal" value="'+esc(ST.size)+'"></label><span class="pn">'+(n>0?n+' bets':'set both')+'</span></div>'
  +'<div class="pgrp"><span>SINGLES</span>'+PLANS.map(function(x){return btn(x[0],x[0]+' '+x[1])}).join("")+'</div>'
  +'<div class="pgrp"><span>MULTIS — safe → risky</span>'+MULTIS.map(function(x){return btn(x[0],x[0]+' '+x[1])}).join("")+'</div>'
  +'<div class="pgrp"><span>QUINELLA</span>'+btn("Q","Q Engine + Market")+'</div>'
  +out
  +'<div class="prow tot"><b>Staked '+money(staked)+'</b><span>left '+money(Math.max(0,(+ST.bank||0)-staked))+'</span></div>'
  +(fill&&fill.length?'<button id="pFill" class="pfill">Fill stakes on the card</button><div class="pn">Replaces the $ stake on races still to run. You can still change any box.</div>':'')
  +'<div class="pn">Model output, not advice. Bet what you can afford to lose — 1800 858 858.</div></article>';
  box._fill=fill}

/* ---- events ---- */
document.addEventListener("click",function(e){var b=e.target.closest("#planBox [data-plan]");if(b){ST.plan=b.dataset.plan;save();draw();return}
  if(e.target.id=="pFill"){var f=$("#planBox")._fill||[],sz=+ST.size||0,P=picks();
    P.T.concat(P.G).forEach(function(p){delete S[p.id]});                 // clear open races first
    var gm=(PLANS.filter(function(q){return q[0]==ST.plan})[0]||[])[4]||"P";
    f.forEach(function(x){var amt=x.n*sz;if(x.p.kind!="gem"){S[x.p.id]=amt;return}
      if(gm=="E"){S[x.p.id]=amt/2;G[x.p.id]="E"}else if(gm=="W"){S[x.p.id]=amt;G[x.p.id]="W"}else{S[x.p.id]=amt;delete G[x.p.id]}});   // GEM bet switch follows the plan; E-W box = half (the card doubles it each way)
    try{localStorage.setItem("dwS",JSON.stringify(S));localStorage.setItem("dwG",JSON.stringify(G))}catch(x){}
    if(window.racing)racing();if(window.homeRedraw)homeRedraw();
    if(window.toast)toast("Stakes filled: "+f.length+" bets",0)}});
document.addEventListener("change",function(e){if(e.target.id=="pBank"||e.target.id=="pSize"){var v=parseFloat(e.target.value);
  if(e.target.id=="pBank")ST.bank=v>0?v:0;else ST.size=v>0?v:0;save();draw()}});

/* ---- start: wait for app.js to load data.json, then draw; redraw every minute (races jump) ---- */
function start(){var h=$("#hb");if(!h)return setTimeout(start,300);if(!$("#planBox")){var d=document.createElement("div");d.id="planBox";h.parentNode.insertBefore(d,h)}
  if(!D||!D.meta||D.meta.sample&&!(D.racing.meetings||[]).length)return setTimeout(start,500);draw()}
window.planDraw=draw;start();setInterval(function(){if(!$("#pH").hidden&&!(document.activeElement&&/^p(Bank|Size)$/.test(document.activeElement.id)))draw()},60000);
})();
