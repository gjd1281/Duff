/* =====================================================================
   BOOKIES.JS — "my betting apps" for Duffs Way (5 Dec 2026)
   WHAT:
     1. The row of betting-app buttons in the header (nav.bkt) is drawn from
        the list below. ✏️ at the end opens a picker: choose which apps show
        up top, and which one is ⭐ MY APP.
     2. Every TOP and GEM on the race card gets a "⭐ Bet in <my app>" button.
        One tap copies the bet (track, race, horse, bet type, stake, card price)
        and opens my app. For Sportsbet it opens that exact race when the card
        carries the race link (race.sbu, written by tiger/add_links.py);
        every other app opens on its racing page.
   WHY:  Gavin 5 Dec 06:53 "Is there a way to transfer bet from duffs way to
         betting app?" then 06:55 "Do now also give option to put other apps
         there. Eg: choose you app up top!". No Australian bookie lets an
         outside app fill its bet slip, so the bet is copied and the app opened
         as close to the race as each bookie allows.
   SAVED ON THE PHONE (localStorage): dwApps = keys shown up top (in order),
         dwBook = key of MY APP. Nothing goes into data.json.
   LINKS: each url is a path the bookie lists in its apple-app-site-association
         file (fetched 5 Dec 06:45-06:57 AEST), so iPhone opens the app when it
         is installed and the website when it isn't. Palmerbet publishes no
         list, so its link may only open the website.
   ===================================================================== */
(function () {

  /* ---------- the bookies (key, name, app link, letters if the icon fails, site for the icon) ---------- */
  var BOOKIES = [
    ['sb',  'Sportsbet', 'https://www.sportsbet.com.au/racing-schedule',  'SB',   'sportsbet.com.au'],
    ['tab', 'TAB',       'https://www.tab.com.au/',                       'TAB',  'tab.com.au'],
    ['lad', 'Ladbrokes', 'https://www.ladbrokes.com.au/next-to-go',       'LAD',  'ladbrokes.com.au'],
    ['neds','Neds',      'https://www.neds.com.au/next-to-go',            'NEDS', 'neds.com.au'],
    ['b365','Bet365',    'https://www.bet365.com.au/',                    '365',  'bet365.com.au'],
    ['pb',  'PointsBet', 'https://pointsbet.com.au/racing',               'PB',   'pointsbet.com.au'],
    ['betr','Betr',      'https://www.betr.com.au/Australian-Racing/',    'BETR', 'betr.com.au'],
    ['blue','BlueBet',   'https://www.bluebet.com.au/Australian-Racing/', 'BB',   'bluebet.com.au'],
    ['uni', 'Unibet',    'https://www.unibet.com.au/racing',              'UNI',  'unibet.com.au'],
    ['bf',  'Betfair',   'https://www.betfair.com.au/racing',             'BF',   'betfair.com.au'],
    ['dab', 'Dabble',    'https://www.dabble.com.au/',                    'DAB',  'dabble.com.au'],
    ['pal', 'Palmerbet', 'https://www.palmerbet.com/',                    'PAL',  'palmerbet.com']
  ];
  var DEF_APPS = ['sb', 'tab', 'lad', 'neds', 'b365'], DEF_MINE = 'sb';
  function bk(k) { for (var i = 0; i < BOOKIES.length; i++) if (BOOKIES[i][0] == k) return BOOKIES[i]; return null }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c] }) }

  /* ---------- saved choices (try/catch: storage can be blocked) ---------- */
  function apps() { try { var a = JSON.parse(localStorage.getItem('dwApps') || 'null'); if (a && a.length) return a.filter(bk) } catch (e) {} return DEF_APPS.slice() }
  function mine() { try { var m = localStorage.getItem('dwBook'); if (m && bk(m)) return m } catch (e) {} return DEF_MINE }
  function save(a, m) { try { localStorage.setItem('dwApps', JSON.stringify(a)); localStorage.setItem('dwBook', m) } catch (e) {} }

  /* ---------- one app tile: icon (Google favicon service, letters on failure) + name ---------- */
  function tile(b, star) {
    return '<a href="' + b[2] + '" target="_blank" rel="noopener"' + (star ? ' class="mine"' : '') + '>'
      + '<i data-emo="1"><img src="https://www.google.com/s2/favicons?domain=' + b[4] + '&amp;sz=64" alt="" referrerpolicy="no-referrer" onerror="this.parentNode.textContent=\'' + b[3] + '\'"></i>'
      + (star ? '<s class="bkst" data-emo="1">⭐</s>' : '')   /* small star badge on MY APP's icon (a star in the name crowded the row) */
      + '<b>' + esc(b[1]) + '</b></a>';
  }

  /* ---------- header row: chosen apps (MY APP first) + ✏️ edit ---------- */
  function drawTop() {
    var nav = document.querySelector('nav.bkt'); if (!nav) return;
    var m = mine(), a = apps(), order = [m].concat(a.filter(function (k) { return k != m }));
    nav.innerHTML = order.map(function (k) { return tile(bk(k), k == m) }).join('')
      + '<button type="button" class="bked" aria-label="Choose your apps"><i>✏️</i><b>Edit</b></button>';
  }

  /* ---------- picker sheet: tick = show up top, ⭐ = my app ---------- */
  function openPicker() {
    var a = apps(), m = mine(), sh = document.createElement('div');
    sh.className = 'bksh';
    sh.innerHTML = '<div class="bkbox"><div class="bkt1">YOUR BETTING APPS</div>'
      + '<div class="bkt2">Tick the apps to show up top. Tap ⭐ for the one the Bet buttons open.</div>'
      + BOOKIES.map(function (b) {
          return '<div class="bkrow" data-k="' + b[0] + '"><label><input type="checkbox"' + (a.indexOf(b[0]) > -1 ? ' checked' : '') + '> ' + esc(b[1]) + '</label>'
            + '<button type="button" class="bkstar' + (b[0] == m ? ' on' : '') + '">⭐ My app</button></div>';
        }).join('')
      + '<div class="bkbtns"><button type="button" class="bkcancel">Cancel</button><button type="button" class="bksave">Save</button></div></div>';
    document.body.appendChild(sh);
    sh.addEventListener('click', function (e) {
      var st = e.target.closest('.bkstar');
      if (st) {   /* one MY APP; picking it also ticks it so it shows up top */
        sh.querySelectorAll('.bkstar').forEach(function (x) { x.classList.remove('on') });
        st.classList.add('on'); st.parentNode.querySelector('input').checked = true; return;
      }
      if (e.target.closest('.bkcancel') || e.target === sh) { sh.remove(); return }
      if (e.target.closest('.bksave')) {
        var na = [], nm = DEF_MINE;
        sh.querySelectorAll('.bkrow').forEach(function (r) {
          if (r.querySelector('input').checked) na.push(r.dataset.k);
          if (r.querySelector('.bkstar').classList.contains('on')) nm = r.dataset.k;
        });
        if (na.indexOf(nm) < 0) na.unshift(nm);
        save(na, nm); sh.remove(); drawTop();
        if (window.racing) window.racing();   /* redraw the card so every Bet button names the new app */
      }
    });
  }

  /* ---------- Bet button HTML for one pick (called from app.js pick2) ----------
     m = meeting, r = race, id = pick id ("mor-3" / "mor-3-g"), kind "top"/"gem", horse, price text */
  window.betBtn = function (m, r, id, kind, horse, price) {
    var b = bk(mine());
    var exact = (b[0] == 'sb' && r && r.sbu) ? 1 : 0;
    return '<button type="button" class="bbet" data-id="' + esc(id) + '" data-k="' + kind + '" data-trk="' + esc(m.track) + '" data-no="' + r.no
      + '" data-h="' + esc(horse) + '" data-p="' + esc(price || '') + '" data-u="' + esc(exact ? r.sbu : b[2]) + '">⭐ Bet in ' + esc(b[1])
      + '<span>' + (exact ? 'opens this race · bet copied' : 'opens the app · bet copied') + '</span></button>';
  };

  /* ---------- tap a Bet button: copy the bet, open the app ---------- */
  document.addEventListener('click', function (e) {
    if (e.target.closest('.bked')) { e.preventDefault(); openPicker(); return }
    var bt = e.target.closest('.bbet'); if (!bt) return;
    var id = bt.dataset.id, isG = bt.dataset.k == 'gem';
    var g = (window.G || {})[id] || 'P', st = (window.S || {})[id];
    var type = isG ? ({ P: 'PLACE', E: 'EACH-WAY', W: 'WIN' }[g] || 'PLACE') : 'WIN';
    var txt = bt.dataset.trk + ' R' + bt.dataset.no + ' · ' + bt.dataset.h + ' · ' + type + (st ? ' $' + st : '') + (bt.dataset.p ? ' · card ' + bt.dataset.p : '');
    try { if (navigator.clipboard) navigator.clipboard.writeText(txt).catch(function () {}) } catch (x) {}
    window.open(bt.dataset.u, '_blank');   /* same tap as the copy, so iPhone allows both */
    if (window.toast) window.toast('📋 Bet copied · opening ' + bk(mine())[1], 0);   /* short: the app's toast is big type */
  });

  /* ---------- styles (own block, theme variables). The sheet sits at z-index 10000: the bottom
     BARSTERED / KICK IT HOME / YA BEAUTY bar covered its Save button at 99 (caught in test). ---------- */
  var cs = document.createElement('style');
  cs.textContent =
    '.bkt a{position:relative}.bkt a.mine i{box-shadow:0 0 0 2px var(--bulb),0 2px 8px rgba(0,0,0,.35)}'
    + '.bkt .bkst{position:absolute;top:-6px;left:50%;margin-left:10px;font-size:13px;text-decoration:none;line-height:1}'
    + '.bkt .bked{flex:1;display:flex;flex-direction:column;align-items:center;gap:3px;background:none;border:0;padding:0;min-width:0;cursor:pointer}'
    + '.bkt .bked i{width:34px;height:34px;border-radius:9px;display:flex;align-items:center;justify-content:center;font-style:normal;font-size:16px;border:1px dashed var(--line);background:var(--deep)}'
    + '.bkt .bked b{font:600 9.5px Inter,sans-serif;color:var(--dim)}'
    + '.bksh{position:fixed;inset:0;z-index:10000;background:rgba(0,0,0,.55);display:flex;align-items:flex-end;justify-content:center}'
    + '.bkbox{width:100%;max-width:480px;max-height:85vh;overflow:auto;background:var(--deep);border:1px solid var(--line);border-radius:16px 16px 0 0;padding:16px 16px calc(16px + env(safe-area-inset-bottom))}'
    + '.bkt1{font:800 16px "Barlow Condensed",sans-serif;letter-spacing:.14em;color:var(--chalk);margin-bottom:4px}'
    + '.bkt2{font:400 12.5px/1.4 Inter,sans-serif;color:var(--dim);margin-bottom:10px}'
    + '.bkrow{display:flex;justify-content:space-between;align-items:center;padding:9px 2px;border-bottom:1px solid var(--line)}'
    + '.bkrow label{font:600 14px Inter,sans-serif;color:var(--chalk);display:flex;align-items:center;gap:10px}'
    + '.bkrow input{width:20px;height:20px}'
    + '.bkstar{font:700 11px Inter,sans-serif;padding:6px 10px;border-radius:20px;border:1px solid var(--line);background:none;color:var(--dim)}'
    + '.bkstar.on{background:var(--bulb);color:#111;border-color:transparent}'
    + '.bkbtns{display:flex;gap:10px;margin-top:14px}.bkbtns button{flex:1;padding:12px;border-radius:10px;font:800 14px "Barlow Condensed",sans-serif;letter-spacing:.12em;border:1px solid var(--line);background:none;color:var(--chalk)}'
    + '.bkbtns .bksave{background:var(--neon);color:#111;border-color:transparent}'
    + '.bbet{display:block;width:100%;margin-top:8px;padding:9px 10px;border-radius:10px;border:1px solid rgba(var(--bulbr),.5);background:rgba(var(--bulbr),.12);color:var(--bulb);font:800 13px "Barlow Condensed",sans-serif;letter-spacing:.1em;text-align:center}'
    + '.bbet span{display:block;font:500 10px Inter,sans-serif;letter-spacing:0;color:var(--dim);margin-top:2px}';
  document.head.appendChild(cs);

  /* ---------- start ---------- */
  if (document.readyState == 'loading') document.addEventListener('DOMContentLoaded', drawTop); else drawTop();
})();
